from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "bootstrap.py"


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


class BootstrapTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SCRIPT.is_file(), "Bootstrap implementation is missing")
        self.temp = tempfile.TemporaryDirectory(prefix="bdp bootstrap ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "checkout with spaces"
        (self.root / "scripts").mkdir(parents=True)
        shutil.copyfile(SCRIPT, self.root / "scripts" / "bootstrap.py")
        self.config = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
        (self.root / "pyproject.toml").write_text(self.config, encoding="utf-8")
        spec = importlib.util.spec_from_file_location("bdp_bootstrap_test", SCRIPT)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def cli(self, mode, cwd=None):
        return subprocess.run(
            [sys.executable, "-I", "-B",
             str(self.root / "scripts" / "bootstrap.py"), mode],
            cwd=cwd, capture_output=True, text=True, timeout=60,
        )

    def call_run(self, mode):
        with contextlib.redirect_stdout(io.StringIO()), \
             contextlib.redirect_stderr(io.StringIO()):
            return self.module.run(self.root, mode)

    def fake_environment(self):
        target = self.root / ".venv"
        executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                               else "bin/python")
        executable.parent.mkdir(parents=True)
        executable.write_bytes(b"probe fixture, never executed")
        (target / "pyvenv.cfg").write_text(
            "include-system-site-packages = false\n", encoding="utf-8")
        return target, executable

    def test_invalid_configs_preserve_checkout(self):
        configs = [None, "[", "", "[project]\nrequires-python = 12\n",
                   '[project]\nrequires-python = ">=3.12"\n']
        for content in configs:
            with self.subTest(content=content):
                config = self.root / "pyproject.toml"
                if config.exists():
                    config.unlink()
                if content is not None:
                    config.write_text(content, encoding="utf-8")
                before = snapshot(self.root)
                result = self.cli("create")
                self.assertEqual(result.returncode, 1)
                self.assertNotIn("Traceback", result.stderr)
                self.assertEqual(snapshot(self.root), before)
                self.assertFalse((self.root / ".venv").exists())

    def test_incompatible_caller(self):
        config = self.root / "pyproject.toml"
        config.write_text(self.config.replace("==3.12.10", "==0.0.0"),
                          encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)

    def test_missing_check_and_invalid_usage(self):
        before = snapshot(self.root)
        self.assertEqual(self.cli("check").returncode, 1)
        self.assertEqual(self.cli("unknown").returncode, 2)
        self.assertEqual(snapshot(self.root), before)

    def test_invalid_existing_destination_is_preserved(self):
        target = self.root / ".venv"
        target.write_bytes(b"existing file")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)
        target.unlink()
        target.mkdir()
        (target / "sentinel").write_bytes(b"preserve directory")
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(self.root), before)

    def test_real_create_reuse_and_check_from_other_directory(self):
        self.assertEqual(self.cli("create").returncode, 0)
        target = self.root / ".venv"
        executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                               else "bin/python")
        probe = subprocess.run(
            [str(executable), "-I", "-B", "-c",
             "import importlib.metadata as m; assert not list(m.distributions())"],
            capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(probe.returncode, 0, probe.stderr)
        before = snapshot(self.root)
        self.assertEqual(self.cli("create").returncode, 0)
        self.assertEqual(self.cli("check", cwd=self.root.parent).returncode, 0)
        self.assertEqual(snapshot(self.root), before)

    def test_symlink_is_rejected_when_supported(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "sentinel").write_bytes(b"outside preserved")
        try:
            (self.root / ".venv").symlink_to(outside, target_is_directory=True)
        except OSError as error:
            self.skipTest(f"real symlink unavailable: {error}")
        before = snapshot(outside)
        self.assertEqual(self.cli("check").returncode, 1)
        self.assertEqual(self.cli("create").returncode, 1)
        self.assertEqual(snapshot(outside), before)

    def test_simulated_junction_is_rejected(self):
        with mock.patch.object(Path, "is_junction", return_value=True):
            self.assertEqual(self.call_run("create"), 1)
        self.assertFalse((self.root / ".venv").exists())

    def test_probe_failures_are_reported(self):
        target, executable = self.fake_environment()
        version = self.module.load_version(self.root)
        valid = dict(implementation="cpython", version=list(version),
                     releaselevel="final", prefix=str(target),
                     base_prefix=str(self.root / "base"))
        failures = [
            subprocess.TimeoutExpired("probe", 15),
            subprocess.CalledProcessError(1, "probe"),
            subprocess.CompletedProcess([], 0, "invalid json", ""),
            subprocess.CompletedProcess([], 0, json.dumps({}), ""),
        ]
        for key, value in [("prefix", str(self.root)),
                           ("base_prefix", str(target)),
                           ("version", [0, 0, 0]), ("releaselevel", "beta"),
                           ("implementation", "other")]:
            failures.append(subprocess.CompletedProcess(
                [], 0, json.dumps({**valid, key: value}), ""))
        before = snapshot(target)
        for result in failures:
            with self.subTest(result=result):
                options = ({"side_effect": result} if isinstance(result, Exception)
                           else {"return_value": result})
                with mock.patch.object(self.module.subprocess, "run",
                                       **options) as probe:
                    self.assertEqual(self.call_run("check"), 1)
                    args, kwargs = probe.call_args
                    self.assertEqual(args[0][:3],
                                     [str(executable), "-I", "-B"])
                    self.assertEqual(kwargs["timeout"], 15)
                    self.assertFalse(kwargs.get("shell", False))
                self.assertEqual(snapshot(target), before)

    def test_global_packages_and_incomplete_structure_are_rejected(self):
        target, executable = self.fake_environment()
        for cfg in ["", "include-system-site-packages = true\n"]:
            with self.subTest(cfg=cfg):
                (target / "pyvenv.cfg").write_text(cfg, encoding="utf-8")
                with mock.patch.object(self.module.subprocess, "run") as probe:
                    self.assertEqual(self.call_run("check"), 1)
                    probe.assert_not_called()
        executable.unlink()
        self.assertEqual(self.call_run("check"), 1)

    def test_simulated_partial_creation_is_preserved(self):
        target = self.root / ".venv"
        def fail(path):
            Path(path).mkdir()
            (Path(path) / "sentinel").write_bytes(b"partial creation")
            raise OSError("simulated creation failure")
        with mock.patch.object(self.module.venv.EnvBuilder, "create",
                               side_effect=fail):
            self.assertEqual(self.call_run("create"), 1)
        before = snapshot(target)
        self.assertEqual(self.call_run("create"), 1)
        self.assertEqual(snapshot(target), before)


if __name__ == "__main__":
    unittest.main()
