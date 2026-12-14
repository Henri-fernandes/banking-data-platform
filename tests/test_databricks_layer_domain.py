from contextlib import closing, redirect_stderr, redirect_stdout
import base64
import copy
import io
import json
from pathlib import Path
import re
import sqlite3
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import databricks_layer_domain as remote
import customer_geography_scale as scale
from test_customer_geography import state_payload


class LayoutClient:
    """Model UC/DDL/MERGE transport; run projections, joins and pagination in SQLite."""
    def __init__(self, plan):
        self.plan = plan
        self.user = 'test-user'
        self.resources = {'raw': dict(full_name='raw', owner=self.user, catalog_type='MANAGED_CATALOG', comment=remote.RAW_COMMENT)}
        self.calls, self.lookups, self.statements = [], [], []
        self.fail_on = None
        self.stopped = False
        self.db = sqlite3.connect(':memory:')
        self.db.row_factory = sqlite3.Row
        self.db.create_function('base64', 1, lambda b: base64.b64encode(b).decode('ascii'))
        self.db.create_function('date_format', 2, lambda value, fmt: remote.shared.timestamp(value))

    def preflight(self):
        pass

    def stop_if_started(self):
        self.stopped = True
        return 'STOPPED'

    def lookup(self, kind, name):
        self.lookups.append((kind, name))
        return copy.deepcopy(self.resources.get(name))

    def translated(self, statement):
        for target in sorted(remote.TARGETS.values(), key=len, reverse=True):
            statement = statement.replace(target, '"' + target.replace('.', '_') + '"')
        return re.sub(r'CAST\((\w+) AS STRING\)', r'CAST(\1 AS TEXT)', statement)

    def metadata(self, logical):
        is_view = logical == remote.legacy.VIEW
        return dict(full_name=remote.TARGETS[logical], owner=self.user,
                    table_type='VIEW' if is_view else 'MANAGED', data_source_format='DELTA',
                    properties={remote.legacy.MARKER: '1', 'bdp.customer_geography.layout': remote.LAYOUT_ID},
                    columns=[dict(name=self.plan['layout']['columns'][c], type_name=t, nullable=n)
                             for c, t, n in self.plan['expected']['columns'][logical]],
                    view_definition=self.plan['ddl'][logical].split(' AS\n', 1)[1] if is_view else None)

    def sql(self, statement, values=None):
        self.calls.append((statement, values))
        if self.fail_on and statement.startswith(self.fail_on):
            raise RuntimeError('controlled transport failure')
        if statement.startswith(('CREATE CATALOG', 'CREATE SCHEMA')):
            kind, name = statement.split()[1:3]
            if name in self.resources:
                raise RuntimeError('concurrent namespace collision')
            self.resources[name] = dict(full_name=name, owner=self.user, comment=remote.COMMENT, catalog_type='MANAGED_CATALOG')
            return []
        if statement.startswith(('CREATE TABLE', 'CREATE VIEW')):
            target = statement.split()[2]
            logical = next(k for k, v in remote.TARGETS.items() if v == target)
            sql = self.translated(statement)
            if logical != remote.legacy.VIEW:
                sql = sql.split(' USING DELTA ', 1)[0]
                sql = re.sub(r'\b(?:STRING|DATE|TIMESTAMP)\b', 'TEXT', sql)
                sql = re.sub(r'\bBINARY\b', 'BLOB', sql)
            self.db.execute(sql)
            self.resources[target] = self.metadata(logical)
            return []
        if statement.startswith('MERGE INTO'):
            target = statement.split()[2]
            logical = next(k for k, v in remote.TARGETS.items() if v == target)
            incoming = {}
            for parameter, value in values.items():
                row, column = parameter.split('_', 1)
                incoming.setdefault(row, {})[column] = value
            cols = [(self.plan['layout']['columns'][c], t, n) for c, t, n in self.plan['expected']['columns'][logical]]
            rows = remote.legacy.normalize(list(incoming.values()), cols)
            keys = [self.plan['layout']['columns'][k] for k in self.plan['layout']['objects'][logical]['keys']]
            name = '"' + target.replace('.', '_') + '"'
            for row in rows:
                for c, t, _ in cols:
                    if t == 'BINARY':
                        row[c] = base64.b64decode(row[c], validate=True)
                fields = list(row)
                self.db.execute(f"INSERT INTO {name} ({','.join(fields)}) SELECT {','.join('?' for _ in fields)} "
                                f"WHERE NOT EXISTS (SELECT 1 FROM {name} WHERE {' AND '.join(k + '=?' for k in keys)})",
                                [*row.values(), *(row[k] for k in keys)])
            return []
        if statement.startswith(('SELECT', 'UPDATE')):
            return [dict(row) for row in self.db.execute(self.translated(statement), values or {})]
        raise AssertionError('unexpected SQL transport operation')

    def count(self, logical):
        return self.db.execute('SELECT COUNT(*) FROM "' + remote.TARGETS[logical].replace('.', '_') + '"').fetchone()[0]

    def mutating(self):
        return [s for s, _ in self.calls if s.startswith(('CREATE', 'MERGE', 'UPDATE'))]


class LayerDomainTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='bdp layer domain ')
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / 'scale.sqlite3'
        with closing(remote.local.open_database(self.path)) as db:
            scale.run_batch(db, remote.local.make_capture(state_payload(), '2026-12-10T12:00:00+00:00'))
        self.plan = remote.build_plan(remote.legacy.load_scale_snapshot(self.path))

    def client(self, prepared=False):
        client = LayoutClient(self.plan)
        self.addCleanup(client.db.close)
        if prepared:
            remote.prepare(client, self.plan)
            client.calls.clear()
        return client

    def test_plan_is_deterministic_readonly_and_scoped(self):
        before = self.path.read_bytes()
        self.assertEqual(self.plan, remote.build_plan(remote.legacy.load_scale_snapshot(self.path)))
        self.assertEqual(before, self.path.read_bytes())
        self.assertEqual(len(self.plan['stage_merges']), 97)
        self.assertEqual(len(self.plan['schemas']), 5)
        self.assertEqual([x['name'] for x in self.plan['catalogs']], ['bronze', 'silver'])
        self.assertEqual(len(self.plan['dependencies']), len(remote.DEPENDENCIES))
        for step in [*self.plan['stage_merges'], self.plan['release_merge']]:
            self.assertNotIn('workspace.', step['statement'])
            request = dict(warehouse_id='existing', statement=step['statement'], wait_timeout='0s', disposition='INLINE',
                           format='JSON_ARRAY', row_limit=50, byte_limit=20000,
                           parameters=[dict(name=k, value=v) for k, v in step['parameters'].items()])
            import subprocess
            self.assertLess(len(subprocess.list2cmdline(['C:/existing/databricks.exe', 'api', 'post', '/api/2.0/sql/statements', '--json', json.dumps(request, separators=(',', ':')), '--profile', 'test'])), 24000)

    def test_layout_coverage_collision_identifier_and_target_refused(self):
        layout = self.plan['layout']
        cases = []
        missing = copy.deepcopy(layout); missing['columns'].pop('sha256'); cases.append(missing)
        duplicate = copy.deepcopy(layout); duplicate['columns']['sha256'] = 'id_cliente'; cases.append(duplicate)
        invalid = copy.deepcopy(layout); invalid['columns']['sha256'] = 'x; DROP TABLE t'; cases.append(invalid)
        foreign = copy.deepcopy(layout); foreign['objects']['raw_artifact']['target'] = 'workspace.default.x'; cases.append(foreign)
        key = copy.deepcopy(layout); key['objects']['dataset_release']['keys'] = ['reference_date']; cases.append(key)
        for data in cases:
            path = Path(self.temp.name) / 'layout.json'; path.write_text(json.dumps(data), encoding='utf-8')
            with self.subTest(data=data), patch.object(remote, 'LAYOUT', path), self.assertRaises(ValueError):
                remote.build_plan(self.plan['expected'])

    def test_changed_ddl_signature_refused(self):
        path = Path(self.temp.name) / 'ddl.sql'
        source = remote.DDL.read_text(encoding='utf-8')
        for before, after in (('qt_bytes BIGINT NOT NULL', 'qt_bytes STRING'), ('AND s.sg_uf = c.sg_uf', 'AND s.sg_uf = s.sg_uf')):
            path.write_text(source.replace(before, after), encoding='utf-8')
            with self.subTest(before=before), patch.object(remote, 'DDL', path), self.assertRaises(ValueError):
                remote.build_plan(self.plan['expected'])

    def test_dependency_change_invalidates_review_before_authentication(self):
        dependency = Path(self.temp.name) / 'dependency.txt'
        dependency.write_text('first', encoding='utf-8')
        with patch.object(remote, 'DEPENDENCIES', (*remote.DEPENDENCIES, str(dependency))):
            reviewed = remote.build_plan(self.plan['expected'])
            dependency.write_text('second', encoding='utf-8')
            self.assertNotEqual(reviewed['plan_sha256'], remote.build_plan(self.plan['expected'])['plan_sha256'])
            with patch.object(remote, 'Client') as factory, redirect_stderr(io.StringIO()):
                self.assertEqual(remote.main(self.execute_args(Path(self.temp.name) / 'report.json', reviewed['plan_sha256'])), 1)
            factory.assert_not_called()

    def test_offline_entry_does_not_instantiate_transport(self):
        output = Path(self.temp.name) / 'plan.json'
        with patch.object(remote, 'Client', side_effect=AssertionError('credentials forbidden')), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(['--database', str(self.path), '--plan-output', str(output)]), 0)
            before = output.read_bytes()
            self.assertEqual(remote.main(['--database', str(self.path), '--plan-output', str(output)]), 0)
        self.assertEqual(before, output.read_bytes())
        self.assertEqual(json.loads(before)['plan_sha256'], self.plan['plan_sha256'])

    def test_foreign_output_collision_oversize_and_hash_guard_before_authentication(self):
        output = Path(self.temp.name) / 'output.json'
        for content in ('{"pipeline_id":"other"}', 'x' * (2 * 1024 * 1024 + 1)):
            output.write_text(content, encoding='utf-8')
            with patch.object(remote, 'Client') as factory, redirect_stderr(io.StringIO()):
                self.assertEqual(remote.main(['--database', str(self.path), '--plan-output', str(output)]), 1)
            factory.assert_not_called(); self.assertEqual(output.read_text(encoding='utf-8'), content)
        with patch.object(remote, 'Client') as factory, redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(['--database', str(self.path), '--plan-output', str(self.path)]), 1)
            self.assertEqual(remote.main(self.execute_args(Path(self.temp.name) / 'report.json', '0' * 64)), 1)
        factory.assert_not_called()

    def test_real_sqlite_roundtrip_and_readonly_replay(self):
        client = self.client()
        remote.prepare(client, self.plan)
        counts = remote.publish(client, self.plan)
        self.assertEqual(counts['silver_rows'], 900)
        for table in remote.TARGETS:
            expected = self.plan['expected']['view'] if table == remote.legacy.VIEW else self.plan['expected']['tables'][table]
            self.assertEqual(sorted(map(remote.local.canonical, remote.read_table(client, self.plan, table))), sorted(map(remote.local.canonical, expected)))
        client.calls.clear()
        remote.prepare(client, self.plan)
        self.assertEqual(remote.publish(client, self.plan), counts)
        self.assertFalse(client.mutating())
        self.assertTrue(all('workspace.' not in s for s, _ in client.calls))

    def test_partial_staging_resumes_without_release_leak(self):
        client = self.client(prepared=True)
        client.fail_on = 'MERGE INTO bronze.cadastro.cliente'
        with self.assertRaises(RuntimeError):
            remote.publish(client, self.plan)
        self.assertEqual(client.count('dataset_release'), 0)
        self.assertEqual(client.count(remote.legacy.VIEW), 0)
        self.assertEqual({r['status'] for r in remote.read_table(client, self.plan, 'raw_artifact')}, {'pending'})
        client.fail_on = None
        remote.prepare(client, self.plan)
        self.assertEqual(remote.publish(client, self.plan)['releases'], 3)

    def test_failure_after_promotion_resumes_without_premature_publication(self):
        client = self.client(prepared=True)
        client.fail_on = 'MERGE INTO silver.controle.publicacao'
        with self.assertRaises(RuntimeError):
            remote.publish(client, self.plan)
        self.assertEqual(client.count(remote.legacy.VIEW), 0)
        self.assertEqual({r['status'] for r in remote.read_table(client, self.plan, 'raw_artifact')}, {'published'})
        client.fail_on = None
        self.assertEqual(remote.publish(client, self.plan)['silver_rows'], 900)

    def test_partial_ddl_resume_creates_only_missing_view(self):
        client = self.client()
        client.fail_on = 'CREATE VIEW'
        with self.assertRaises(RuntimeError):
            remote.prepare(client, self.plan)
        client.fail_on = None; client.calls.clear()
        remote.prepare(client, self.plan)
        self.assertEqual(len(client.mutating()), 1)
        self.assertTrue(client.mutating()[0].startswith('CREATE VIEW silver.cadastro.cliente_uf'))

    def test_foreign_resources_and_metadata_drift_block_all_mutations(self):
        cases = [('raw', 'owner', 'other'), ('bronze', 'comment', 'foreign'),
                 ('silver.cadastro', 'owner', 'other'), (remote.TARGETS['raw_artifact'], 'owner', 'other'),
                 (remote.TARGETS['raw_artifact'], 'table_type', 'EXTERNAL'),
                 (remote.TARGETS['raw_artifact'], 'data_source_format', 'PARQUET'),
                 (remote.TARGETS['raw_artifact'], 'properties', {remote.legacy.MARKER: '1'}),
                 (remote.TARGETS[remote.legacy.VIEW], 'view_definition', 'SELECT 1')]
        for name, key, value in cases:
            with self.subTest(name=name, key=key):
                client = self.client(prepared=True)
                client.resources[name][key] = value
                with self.assertRaises(ValueError):
                    remote.prepare(client, self.plan)
                self.assertFalse(client.mutating())
        client = self.client(prepared=True)
        client.resources[remote.TARGETS['raw_artifact']]['columns'][0]['nullable'] = True
        with self.assertRaises(ValueError):
            remote.prepare(client, self.plan)
        self.assertFalse(client.mutating())

    def test_missing_raw_ambiguous_lookup_and_creation_race_refused(self):
        missing = self.client(); missing.resources.clear()
        with self.assertRaises(ValueError):
            remote.prepare(missing, self.plan)
        self.assertFalse(missing.mutating())
        ambiguous = self.client()
        with patch.object(ambiguous, 'lookup', side_effect=RuntimeError('absence unconfirmed')), self.assertRaises(RuntimeError):
            remote.prepare(ambiguous, self.plan)
        self.assertFalse(ambiguous.mutating())
        raced = self.client()
        original = raced.sql
        def collision(statement, values=None):
            if statement.startswith('CREATE CATALOG bronze'):
                raced.resources['bronze'] = dict(owner='other')
            return original(statement, values)
        with patch.object(raced, 'sql', side_effect=collision), self.assertRaises(RuntimeError):
            remote.prepare(raced, self.plan)
        self.assertEqual(len(raced.mutating()), 1)
        self.assertNotIn('silver', raced.resources)

    def test_corrupt_unpublished_raw_blocks_mutations(self):
        client = self.client(prepared=True); client.fail_on = 'MERGE INTO bronze.cadastro.cliente'
        with self.assertRaises(RuntimeError):
            remote.publish(client, self.plan)
        client.fail_on = None
        client.db.execute("UPDATE raw_ingestao_artefato SET conteudo=X'00'")
        client.calls.clear()
        with self.assertRaises(ValueError):
            remote.prepare(client, self.plan)
        self.assertFalse(client.mutating())

    def test_divergent_duplicate_extra_or_missing_published_row_is_not_repaired(self):
        for sql in ("UPDATE bronze_cadastro_cliente SET sg_uf='ZZ' WHERE nr_registro=300",
                    'INSERT INTO bronze_cadastro_cliente SELECT * FROM bronze_cadastro_cliente LIMIT 1',
                    'DELETE FROM bronze_cadastro_cliente WHERE nr_registro=300',
                    "DELETE FROM silver_controle_publicacao WHERE dt_referencia='2026-03-31'"):
            with self.subTest(sql=sql):
                client = self.client(prepared=True); remote.publish(client, self.plan)
                client.db.execute(sql); client.calls.clear()
                with self.assertRaises(ValueError):
                    remote.prepare(client, self.plan)
                self.assertFalse(client.mutating())

    def test_missing_source_after_promotion_blocks_release(self):
        client = self.client(prepared=True)
        original = client.sql
        def lost_source(statement, values=None):
            rows = original(statement, values)
            if statement.startswith('UPDATE'):
                client.db.execute('DELETE FROM bronze_cadastro_cliente WHERE nr_registro=300')
            return rows
        with patch.object(client, 'sql', side_effect=lost_source), self.assertRaises(ValueError):
            remote.publish(client, self.plan)
        self.assertEqual(client.count('dataset_release'), 0)

    def test_oversized_page_refused(self):
        client = self.client(prepared=True); remote.publish(client, self.plan)
        original = client.sql
        def oversized(statement, values=None):
            if ' FROM bronze.cadastro.cliente ' in statement:
                statement = statement.replace('LIMIT 25', 'LIMIT 26')
            return original(statement, values)
        with patch.object(client, 'sql', side_effect=oversized), self.assertRaises(ValueError):
            remote.read_table(client, self.plan, 'bronze_customer_reference')

    def execute_args(self, output, digest=None):
        return ['--database', str(self.path), '--execute', '--profile', 'test', '--host', 'https://expected.example',
                '--warehouse', 'existing', '--report-output', str(output), '--expected-plan-sha256', digest or self.plan['plan_sha256']]

    def test_simulated_execution_and_failure_cleanup_preserve_previous_report(self):
        output = Path(self.temp.name) / 'report.json'
        client = self.client()
        with patch.object(remote, 'Client', return_value=client), redirect_stdout(io.StringIO()):
            self.assertEqual(remote.main(self.execute_args(output)), 0)
        self.assertTrue(client.stopped)
        before = output.read_bytes()
        failed = self.client(); failed.fail_on = 'MERGE INTO bronze.cadastro.cliente'
        with patch.object(remote, 'Client', return_value=failed), redirect_stderr(io.StringIO()):
            self.assertEqual(remote.main(self.execute_args(output)), 1)
        self.assertTrue(failed.stopped)
        self.assertEqual(output.read_bytes(), before)


class TransportGuardsTests(unittest.TestCase):
    def test_metadata_error_requires_explicit_absence(self):
        client = remote.Client('existing-cli', 'test', 'existing', 'https://expected.example')
        import subprocess
        for message, missing in (("Error: Catalog 'bronze' does not exist.", True), ('Error: Permission denied', False), ('unknown transport failure', False)):
            reply = subprocess.CompletedProcess([], 1, '', message)
            with patch.object(remote.subprocess, 'run', return_value=reply):
                if missing:
                    self.assertIsNone(client.lookup('catalogs', 'bronze'))
                else:
                    with self.assertRaises(RuntimeError):
                        client.lookup('catalogs', 'bronze')
        for body in ('null', '{}', '[]'):
            with patch.object(remote.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, body, '')), self.assertRaises(RuntimeError):
                client.lookup('catalogs', 'bronze')

    def test_cleanup_retries_stop_and_confirms_final_state(self):
        client = remote.Client('existing-cli', 'test', 'existing', 'https://expected.example')
        client.initial_state = 'STOPPED'; client.sql_attempted = True
        with patch.object(client, 'api', side_effect=[{}, {'state': 'RUNNING'}, {'state': 'STOPPED'}]) as api, patch.object(client, 'command') as command, patch.object(remote.time, 'monotonic', side_effect=[0, 61, 62]):
            self.assertEqual(client.stop_if_started(), 'STOPPED')
        command.assert_called_once_with('warehouses', 'stop', 'existing', '--no-wait')
        self.assertEqual(api.call_count, 3)

    def test_initial_running_is_not_stopped(self):
        client = remote.Client('existing-cli', 'test', 'existing', 'https://expected.example')
        client.initial_state = 'RUNNING'; client.sql_attempted = True
        with patch.object(client, 'api', return_value={'state': 'RUNNING'}) as api, patch.object(client, 'command') as command:
            self.assertEqual(client.stop_if_started(), 'RUNNING')
        self.assertEqual(api.call_args.args[0], 'get'); command.assert_not_called()

    def test_unconfirmed_stop_fails_instead_of_reporting_success(self):
        client = remote.Client('existing-cli', 'test', 'existing', 'https://expected.example')
        client.initial_state = 'STOPPED'; client.sql_attempted = True
        with patch.object(client, 'api', side_effect=[{}, {'state': 'RUNNING'}, {'state': 'RUNNING'}]), patch.object(client, 'command'), patch.object(remote.time, 'monotonic', side_effect=[0, 61, 62, 123]), self.assertRaises(TimeoutError):
            client.stop_if_started()

    def test_pending_statement_cancelled_after_transport_failure(self):
        client = remote.Client('existing-cli', 'test', 'existing', 'https://expected.example')
        def broken(*args):
            client.statements.append('synthetic-statement')
            raise RuntimeError('controlled read failure')
        with patch.object(remote.shared.Client, 'sql', side_effect=broken), patch.object(client, 'api', side_effect=[{'status': {'state': 'RUNNING'}}, {}]) as api, self.assertRaises(RuntimeError):
            client.sql('SELECT 1')
        self.assertTrue(client.cancellation_requested)
        self.assertEqual(api.call_args.args[:2], ('post', '/api/2.0/sql/statements/synthetic-statement/cancel'))


if __name__ == '__main__':
    unittest.main()
