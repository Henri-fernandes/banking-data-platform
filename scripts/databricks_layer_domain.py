"""Prepare the Portuguese layer/domain layout offline; execution needs separate authorization."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
import time

import databricks_customer_geography as legacy

local, shared = legacy.local, legacy.shared
ROOT = Path(__file__).resolve().parents[1]
LAYOUT = ROOT / 'metadata/customer_geography_layout.v1.json'
DDL = ROOT / 'sql/databricks/004_customer_geography_layer_domain.sql'
PIPELINE_ID = 'prepared.databricks.layer_domain.customer_scale.v1'
LAYOUT_ID = 'layer_domain_pt_v1'
COMMENT = 'Banking Data Platform: ' + LAYOUT_ID
RAW_COMMENT = 'Banking Data Platform: originais e proveniencia; DATA-013'
TARGETS = dict(zip((*legacy.TABLES, legacy.VIEW), (
    'raw.ingestao.artefato', 'bronze.referencia.uf', 'bronze.cadastro.cliente',
    'silver.controle.publicacao', 'silver.cadastro.cliente_uf')))
SCHEMAS = ('raw.ingestao', 'bronze.referencia', 'bronze.cadastro', 'silver.controle', 'silver.cadastro')
DEPENDENCIES = (
    'scripts/databricks_layer_domain.py', 'scripts/databricks_customer_geography.py',
    'scripts/databricks_customer_fixture.py', 'scripts/customer_geography.py',
    'scripts/customer_geography_scale.py', 'scripts/customer_contract.py',
    'metadata/customer_geography_layout.v1.json', 'metadata/customer_geography_scale.v1.json',
    'metadata/customer_geography.v1.json', 'metadata/customer_reference.v1.json',
    'metadata/ibge_states.v1.json', 'sql/local/002_customer_geography.sql', 'sql/databricks/002_customer_geography.sql',
    'sql/databricks/004_customer_geography_layer_domain.sql',
    'fixtures/customer_reference/2026-01-31_v2.csv')


def layout_for(bundle):
    spec = json.loads(LAYOUT.read_text(encoding='utf-8'), object_pairs_hook=local.unique_object)
    if (not isinstance(spec, dict) or set(spec) != {'layout_id', 'version', 'columns', 'objects'}
            or spec['layout_id'] != LAYOUT_ID or type(spec['version']) is not int or spec['version'] != 1
            or not isinstance(spec['objects'], dict) or set(spec['objects']) != set(TARGETS)):
        raise ValueError('unsupported physical layout')
    columns = spec['columns']
    wanted = {c for cols in bundle['columns'].values() for c, _, _ in cols}
    if not isinstance(columns, dict) or any(not isinstance(v, str) or not re.fullmatch('[a-z][a-z0-9_]*', v) for v in columns.values()):
        raise ValueError('invalid physical column identifier')
    if set(columns) != wanted or len(set(columns.values())) != len(columns):
        raise ValueError('layout must cover every column with unique aliases')
    keys = dict(raw_artifact=['artifact_id'], bronze_state_reference=['artifact_id', 'state_id'],
                bronze_customer_reference=['artifact_id', 'customer_id'], dataset_release=['release_id'],
                silver_customer_geography=['release_id', 'customer_id'])
    for logical, obj in spec['objects'].items():
        if not isinstance(obj, dict) or set(obj) != {'target', 'keys'} or obj['target'] != TARGETS[logical] or obj['keys'] != keys[logical]:
            raise ValueError('layout target or key differs from approved scope')
    return spec


def ddl_for(bundle, layout):
    text = re.sub(r'--[^\n]*', '', DDL.read_text(encoding='utf-8'))
    statements = [s.strip() for s in text.split(';') if s.strip()]
    if len(statements) != 5:
        raise ValueError('five DDL objects required')
    result = {}
    for logical, statement in zip((*legacy.TABLES, legacy.VIEW), statements):
        target = TARGETS[logical]
        if logical == legacy.VIEW:
            if not statement.startswith('CREATE VIEW ' + target + ' AS\n'):
                raise ValueError('view DDL target differs from layout')
            source = legacy.ddl_statements('workspace')[-1].split(' AS\n', 1)[1]
            for table in legacy.TABLES:
                source = source.replace('workspace.' + legacy.SCHEMA + '.' + table, TARGETS[table])
            source = re.sub(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', lambda m: layout['columns'].get(m[0], m[0]), source)
            if re.sub(r'\s+', '', source) != re.sub(r'\s+', '', statement.split(' AS\n', 1)[1]):
                raise ValueError('view projection or joins differ from the approved relationship')
        else:
            match = re.fullmatch(r'CREATE TABLE ([\w.]+) \((.*?)\) USING DELTA TBLPROPERTIES \((.*?)\)', statement, re.S)
            if not match or match[1] != target:
                raise ValueError('table DDL target differs from layout')
            actual = []
            for part in match[2].split(','):
                column = re.fullmatch(r'\s*(\w+)\s+(\w+)(\s+NOT NULL)?\s*', part)
                if not column:
                    raise ValueError('unsupported DDL column')
                actual.append((column[1], 'LONG' if column[2] == 'BIGINT' else column[2], not bool(column[3])))
            expected = [(layout['columns'][c], t, nullable) for c, t, nullable in bundle['columns'][logical]]
            properties = dict(re.findall(r"'([^']+)'\s*=\s*'([^']+)'", match[3]))
            if actual != expected or properties != {legacy.MARKER: '1', 'bdp.customer_geography.layout': LAYOUT_ID}:
                raise ValueError('DDL signature or markers differ from layout')
        result[logical] = statement
    return result


def build_plan(bundle):
    if bundle.get('cohort') != 'scale' or bundle['counts'] != dict(
            raw_artifacts=4, states=27, customers=900, releases=3, silver_rows=900, distinct_customers=300):
        raise ValueError('only the reviewed scale cohort is supported')
    layout = layout_for(bundle)
    ddl = ddl_for(bundle, layout)
    steps, groups = [], {}
    class Recorder:
        def sql(self, statement, values=None):
            steps.append(dict(statement=statement, parameters=values or {}))
    for table in legacy.TABLES:
        start = len(steps)
        rows = [{layout['columns'][c]: ('pending' if table == 'raw_artifact' and c == 'status' else value)
                 for c, value in row.items()} for row in bundle['tables'][table]]
        casts = {}
        for c, kind, _ in bundle['columns'][table]:
            cast = {'LONG': 'CAST(:value AS BIGINT)', 'DATE': 'CAST(:value AS DATE)',
                    'TIMESTAMP': 'CAST(:value AS TIMESTAMP)', 'BINARY': 'unbase64(:value)'}.get(kind)
            if cast:
                casts[layout['columns'][c]] = cast
        chunk = 1 if table == 'raw_artifact' else 10
        keys = [layout['columns'][k] for k in layout['objects'][table]['keys']]
        for offset in range(0, len(rows), chunk):
            shared.merge_rows(Recorder(), TARGETS[table], rows[offset:offset + chunk], casts, keys)
        groups[table] = steps[start:]
    pins = {f'a{i}': row['artifact_id'] for i, row in enumerate(bundle['tables']['raw_artifact'])}
    status, artifact = layout['columns']['status'], layout['columns']['artifact_id']
    plan = dict(pipeline_id=PIPELINE_ID, layout=layout, expected=bundle, ddl=ddl,
                catalogs=[dict(name=n, statement=f"CREATE CATALOG {n} COMMENT '{COMMENT}'") for n in ('bronze', 'silver')],
                schemas=[dict(name=n, statement=f"CREATE SCHEMA {n} COMMENT '{COMMENT}'") for n in SCHEMAS],
                stage_merges=[step for t in legacy.TABLES[:-1] for step in groups[t]],
                promote=dict(statement=f"UPDATE {TARGETS['raw_artifact']} SET {status}='published' WHERE {status}='pending' "
                             f"AND {artifact} IN ({','.join(':' + k for k in pins)})", parameters=pins),
                release_merge=groups['dataset_release'][0],
                dependencies={name: local.digest((ROOT / name).read_bytes()) for name in DEPENDENCIES})
    plan['plan_sha256'] = local.digest(local.canonical(plan).encode())
    return plan


class Client(shared.Client):
    """CLI transport with explicit metadata absence and bounded cleanup; no login/install."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = None
        self.sql_attempted = False
        self.cancellation_requested = False

    def preflight(self):
        super().preflight()
        user = json.loads(self.command('current-user', 'me', '--output', 'json'))
        if user.get('active') is not True or not isinstance(user.get('userName'), str) or not user['userName']:
            raise ValueError('active named identity required')
        self.user = user['userName']

    def lookup(self, kind, name):
        if kind not in ('catalogs', 'schemas', 'tables') or not re.fullmatch('[a-z][a-z0-9_.]*', name):
            raise ValueError('metadata lookup refused')
        try:
            response = subprocess.run([self.cli, 'api', 'get', '/api/2.1/unity-catalog/' + kind + '/' + name,
                                       '--profile', self.profile], capture_output=True, text=True, encoding='utf-8', timeout=45)
        except (OSError, subprocess.TimeoutExpired):
            raise RuntimeError('metadata transport unavailable; raw details suppressed') from None
        if response.returncode == 0:
            obj = json.loads(response.stdout)
            if not isinstance(obj, dict) or not obj:
                raise RuntimeError('invalid metadata response; absence not established')
            return obj
        singular = kind[:-1]
        error = response.stdout + '\n' + response.stderr
        explicit = re.search(r'\b' + singular + r"\s+['`\"]?" + re.escape(name) + r"['`\"]?\s+(?:does not exist|not found)\b", error, re.I)
        if explicit or singular.upper() + '_DOES_NOT_EXIST' in error:
            return None
        raise RuntimeError('metadata absence not established; raw details suppressed')

    def sql(self, statement, values=None):
        self.sql_attempted = True
        before = len(self.statements)
        try:
            return super().sql(statement, values)
        except (OSError, ValueError, KeyError, RuntimeError, TimeoutError):
            if len(self.statements) > before:
                try:
                    sid = self.statements[-1]
                    reply = self.api('get', '/api/2.0/sql/statements/' + sid)
                    if reply.get('status', {}).get('state') in ('PENDING', 'RUNNING'):
                        self.api('post', '/api/2.0/sql/statements/' + sid + '/cancel')
                        self.cancellation_requested = True
                except (OSError, ValueError, KeyError, RuntimeError, TimeoutError):
                    pass  # Preserve the original error; cleanup still runs.
            raise

    def stop_if_started(self):
        if self.initial_state is None:
            return 'not_started'
        path = '/api/2.0/sql/warehouses/' + self.warehouse
        if self.initial_state != 'STOPPED' or not self.sql_attempted:
            return self.api('get', path)['state']
        for attempt in range(2):
            try:
                if attempt == 0:
                    self.api('post', path + '/stop')
                else:
                    self.command('warehouses', 'stop', self.warehouse, '--no-wait')
                end = time.monotonic() + 60
                while True:
                    if self.api('get', path)['state'] == 'STOPPED':
                        return 'STOPPED'
                    if time.monotonic() >= end:
                        break
                    time.sleep(2)
            except (OSError, ValueError, KeyError, RuntimeError, TimeoutError):
                if attempt:
                    raise
        raise TimeoutError('warehouse stop not confirmed after two requests')


def checked_metadata(client, plan):
    found = {}
    for kind, names in (('catalogs', ('raw', 'bronze', 'silver')), ('schemas', SCHEMAS), ('tables', tuple(TARGETS.values()))):
        for name in names:
            parent = name.rsplit('.', 1)[0] if '.' in name else None
            obj = None if parent and found[parent] is None else client.lookup(kind, name)
            found[name] = obj
            if obj is None:
                if name == 'raw':
                    raise ValueError('the previously created raw catalog is required')
                continue
            full_name = obj.get('full_name') or '.'.join(filter(None, (obj.get('catalog_name'), obj.get('schema_name'), obj.get('name'))))
            if obj.get('owner') != client.user or full_name != name:
                raise ValueError('existing resource owner or name differs from scope')
            if kind == 'catalogs':
                if obj.get('catalog_type') != 'MANAGED_CATALOG' or obj.get('comment') != (RAW_COMMENT if name == 'raw' else COMMENT):
                    raise ValueError('catalog is not marked for the reviewed layout')
            elif kind == 'schemas':
                if obj.get('comment') != COMMENT:
                    raise ValueError('schema is not marked for the reviewed layout')
            else:
                logical = next(k for k, v in TARGETS.items() if v == name)
                is_view = logical == legacy.VIEW
                if obj.get('table_type') != ('VIEW' if is_view else 'MANAGED'):
                    raise ValueError('unexpected object kind')
                columns = obj.get('columns', [])
                actual = [(c.get('name'), str(c.get('type_name', '')).upper(), c.get('nullable')) for c in columns]
                expected = [(plan['layout']['columns'][c], t, nullable) for c, t, nullable in plan['expected']['columns'][logical]]
                if ([(c, t) for c, t, _ in actual] != [(c, t) for c, t, _ in expected]
                        or (not is_view and actual != expected)):
                    raise ValueError('physical column signature differs from plan')
                if is_view:
                    clean = lambda s: re.sub(r'\s+', '', s.lower().replace('`', '')).rstrip(';')
                    if clean(obj.get('view_definition', '')) != clean(plan['ddl'][logical].split(' AS\n', 1)[1]):
                        raise ValueError('view definition differs from plan')
                elif (str(obj.get('data_source_format', '')).upper() != 'DELTA'
                      or obj.get('properties', {}).get(legacy.MARKER) != '1'
                      or obj.get('properties', {}).get('bdp.customer_geography.layout') != LAYOUT_ID):
                    raise ValueError('table format or physical layout markers differ')
    return {logical for logical, name in TARGETS.items() if found[name] is not None}, found


def read_table(client, plan, logical):
    columns = plan['expected']['columns'][logical]
    aliases = plan['layout']['columns']
    parts = []
    for name, kind, _ in columns:
        field = aliases[name]
        expression = (f'base64({field})' if kind == 'BINARY' else f'CAST({field} AS STRING)' if kind == 'DATE'
                      else f'date_format({field}, "yyyy-MM-dd\'T\'HH:mm:ss.SSSSSSXXX")' if kind == 'TIMESTAMP' else field)
        parts.append(f'{expression} AS {name}')
    prefix = f"SELECT {', '.join(parts)} FROM {TARGETS[logical]}"
    expected = plan['expected']['view'] if logical == legacy.VIEW else plan['expected']['tables'][logical]
    size, rows = (1 if logical == 'raw_artifact' else 25), []
    while True:
        page = legacy.normalize(client.sql(f"{prefix} ORDER BY {', '.join(aliases[c] for c, _, _ in columns)} LIMIT {size} OFFSET {len(rows)}"), columns)
        if len(page) > size or len(rows) + len(page) > len(expected):
            raise ValueError('page or total count exceeds the reviewed cohort')
        rows.extend(page)
        if len(page) < size:
            return rows


def reconcile(client, plan, present=None, *, complete=False, pending=False, sources_complete=False):
    present = set(TARGETS) if present is None else present
    seen = {}
    for table in legacy.TABLES:
        rows = read_table(client, plan, table) if table in present else []
        seen[table] = rows
        comparable = [dict(row, status='published') if pending and table == 'raw_artifact' and row['status'] == 'pending' else row for row in rows]
        actual = Counter(map(local.canonical, comparable))
        expected = Counter(map(local.canonical, plan['expected']['tables'][table]))
        if actual - expected or ((complete or (sources_complete and table != 'dataset_release')) and actual != expected):
            raise ValueError('target content differs from reviewed scale snapshot')
    if complete:
        if legacy.VIEW not in present or Counter(map(local.canonical, read_table(client, plan, legacy.VIEW))) != Counter(map(local.canonical, plan['expected']['view'])):
            raise ValueError('target Silver differs from reviewed scale snapshot')
    return seen


def prepare(client, plan):
    present, found = checked_metadata(client, plan)
    seen = reconcile(client, plan, present, pending=True)
    if seen['dataset_release']:
        reconcile(client, plan, present, complete=True)
    for step in (*plan['catalogs'], *plan['schemas']):
        if found[step['name']] is None:
            client.sql(step['statement'])
    for logical in (*legacy.TABLES, legacy.VIEW):
        if logical not in present:
            client.sql(plan['ddl'][logical])
    present, _ = checked_metadata(client, plan)
    if present != set(TARGETS):
        raise ValueError('target objects not confirmed after preparation')


def publish(client, plan):
    seen = reconcile(client, plan, pending=True)
    if seen['dataset_release']:
        reconcile(client, plan, complete=True)
        return dict(plan['expected']['counts'])
    for step in plan['stage_merges']:
        client.sql(step['statement'], step['parameters'])
    reconcile(client, plan, pending=True, sources_complete=True)
    client.sql(plan['promote']['statement'], plan['promote']['parameters'])
    reconcile(client, plan, sources_complete=True)
    client.sql(plan['release_merge']['statement'], plan['release_merge']['parameters'])
    reconcile(client, plan, complete=True)
    return dict(plan['expected']['counts'])


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', type=Path, default=ROOT / 'artifacts/customer_geography_scale_pilot.sqlite3')
    parser.add_argument('--plan-output', type=Path, default=ROOT / 'artifacts/databricks_layer_domain_scale_plan.json')
    parser.add_argument('--report-output', type=Path, default=ROOT / 'artifacts/databricks_layer_domain_scale_report.json')
    parser.add_argument('--execute', action='store_true')
    parser.add_argument('--cli', default='databricks')
    for option in ('profile', 'host', 'warehouse', 'expected-plan-sha256'):
        parser.add_argument('--' + option)
    args = parser.parse_args(argv)
    if args.execute and not all((args.profile, args.host, args.warehouse, args.expected_plan_sha256)):
        parser.error('--execute requires profile, host, warehouse and --expected-plan-sha256')
    import bootstrap
    if Path(sys.prefix).resolve() != (ROOT / '.venv').resolve() or bootstrap.run(ROOT, 'check'):
        return 1
    client, failed = None, False
    try:
        paths = (args.database, args.plan_output, args.report_output, *(ROOT / p for p in DEPENDENCIES))
        if len({p.resolve() for p in paths}) != len(paths):
            raise ValueError('snapshot, outputs and sources must be distinct')
        for output in (args.plan_output, args.report_output):
            if any(output.resolve().is_relative_to(ROOT / d) for d in ('.git', '.venv', 'scripts', 'sql', 'metadata', 'fixtures', 'tests', 'docs', 'specs')):
                raise ValueError('output cannot overwrite project sources or environment')
        output = args.report_output if args.execute else args.plan_output
        if output.exists():
            with output.open('rb') as stream:
                data = stream.read(2 * 1024 * 1024 + 1)
            if len(data) > 2 * 1024 * 1024:
                raise ValueError('existing output exceeds 2 MiB')
            old = json.loads(data.decode('utf-8'), object_pairs_hook=local.unique_object)
            if not isinstance(old, dict) or old.get('pipeline_id') != PIPELINE_ID:
                raise ValueError('output belongs to another application')
        plan = build_plan(legacy.load_scale_snapshot(args.database))
        if not args.execute:
            local.write_report(output, plan)
            print(json.dumps(dict(mode='prepared_only', pipeline_id=PIPELINE_ID, plan_sha256=plan['plan_sha256'], targets=TARGETS, counts=plan['expected']['counts'])))
            return 0
        if args.expected_plan_sha256 != plan['plan_sha256']:
            raise ValueError('reviewed plan differs from current snapshot, layout or dependencies')
        client = Client(args.cli, args.profile, args.warehouse, args.host)
        client.preflight()
        prepare(client, plan)
        first, replay = publish(client, plan), publish(client, plan)
        report = dict(pipeline_id=PIPELINE_ID, plan_sha256=plan['plan_sha256'], targets=TARGETS,
                      first_load=first, replay=replay, statement_ids=client.statements)
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, TimeoutError, sqlite3.Error) as error:
        print(f'Layer/domain preparation: {error}', file=sys.stderr)
        failed = True
    finally:
        if client is not None:
            try:
                stopped = client.stop_if_started()
            except (OSError, ValueError, KeyError, RuntimeError, TimeoutError):
                print('warehouse cleanup not confirmed; do not repeat the load', file=sys.stderr)
                failed = True
    if failed:
        return 1
    report['warehouse_final'] = stopped
    try:
        local.write_report(output, report)
    except OSError:
        print('report could not be saved; remote publication may already exist', file=sys.stderr)
        return 1
    print(json.dumps({k: v for k, v in report.items() if k != 'statement_ids'}))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
