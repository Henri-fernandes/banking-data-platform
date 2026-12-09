from __future__ import annotations

import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import venv

ROOT = Path(__file__).resolve().parents[1]
VERIFY = ROOT / "scripts" / "verify.py"
PASS = "import unittest\nclass Sample(unittest.TestCase):\n def test_ok(self): self.assertEqual(2 + 2, 4)\n"


def snapshot(root: Path) -> dict[str, str]:
    return {
        str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in root.rglob("*") if p.is_file()
    }


class VerifyTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(VERIFY.is_file(), "Verifier implementation is missing")
        self.temp = tempfile.TemporaryDirectory(prefix="bdp verify ")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "checkout with spaces"
        (self.root / "scripts").mkdir(parents=True)
        (self.root / "tests").mkdir()
        for name in ("bootstrap.py", "verify.py"):
            shutil.copyfile(ROOT / "scripts" / name, self.root / "scripts" / name)
        shutil.copyfile(ROOT / "pyproject.toml", self.root / "pyproject.toml")
        self.write(PASS)

    def write(self, source, name="test_sample.py"):
        (self.root / "tests" / name).write_text(source, encoding="utf-8")

    def environment(self):
        target = self.root / ".venv"
        if not target.exists():
            venv.EnvBuilder(with_pip=False).create(target)
        return target / ("Scripts/python.exe" if sys.platform == "win32"
                         else "bin/python")

    def cli(self, *args, executable=None, cwd=None):
        python = executable if executable is not None else self.environment()
        return subprocess.run(
            [str(python), "-B", str(self.root / "scripts" / "verify.py"), *args],
            cwd=cwd, capture_output=True, text=True, timeout=60,
        )

    def guard_suite(self):
        self.write(
            "from pathlib import Path\n"
            "Path(__file__).with_name('suite_imported').write_text('unexpected')\n"
            + PASS
        )

    def assert_not_imported(self):
        self.assertFalse((self.root / "tests" / "suite_imported").exists())

    def test_pass_outside_root_and_preserve_checkout(self):
        self.environment()
        before = snapshot(self.root)
        result = self.cli(cwd=self.root.parent)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("discovered=1 executed=1 skipped=0", result.stdout)
        self.assertEqual(snapshot(self.root), before)

    def test_failure_and_runtime_error(self):
        for body in ("self.fail('controlled failure')", "raise RuntimeError('controlled error')"):
            with self.subTest(body=body):
                self.write("import unittest\nclass Sample(unittest.TestCase):\n def test_bad(self): " + body + "\n")
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("executed=1", result.stdout)

    def test_discovery_errors(self):
        for source in ("raise ImportError('controlled import')\n",
                       "def load_tests(loader, tests, pattern):\n raise RuntimeError('controlled hook')\n"):
            with self.subTest(source=source):
                self.write(source)
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("discovery failed", result.stderr)

    def test_empty_and_missing_test_directory(self):
        (self.root / "tests" / "test_sample.py").unlink()
        self.assertEqual(self.cli().returncode, 1)
        (self.root / "tests").rmdir()
        self.assertEqual(self.cli().returncode, 1)

    def test_all_skipped_and_class_skip(self):
        for source in (
            "import unittest\nclass Sample(unittest.TestCase):\n @unittest.skip('controlled')\n def test_skip(self): pass\n",
            "import unittest\nclass Sample(unittest.TestCase):\n @classmethod\n def setUpClass(cls): raise unittest.SkipTest('controlled class')\n def test_skip(self): pass\n",
        ):
            with self.subTest(source=source):
                self.write(source)
                result = self.cli()
                self.assertEqual(result.returncode, 1)
                self.assertIn("no tests executed without skip", result.stderr)

    def test_partial_skip_is_visible(self):
        self.write(PASS)
        cases = (
            ("import unittest\n@unittest.skip('controlled partial skip')\nclass Skipped(unittest.TestCase):\n def test_skip(self): pass\n", 2, 1),
            ("import unittest\nclass Skipped(unittest.TestCase):\n @classmethod\n def setUpClass(cls): raise unittest.SkipTest('controlled partial skip')\n def test_skip(self): pass\n", 1, 1),
            ("import unittest\nclass Partial(unittest.TestCase):\n def test_partial(self):\n  for n in range(2):\n   with self.subTest(n=n): self.skipTest('controlled partial skip')\n  self.assertEqual(2 + 2, 4)\n", 2, 2),
        )
        for source, executed, skipped in cases:
            with self.subTest(executed=executed):
                self.write(source, "test_skip.py")
                result = self.cli()
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertIn(f"discovered=2 executed={executed} skipped={skipped}", result.stdout)
                self.assertIn("controlled partial skip", result.stderr)

    def test_missing_environment_and_wrong_caller(self):
        self.guard_suite()
        self.assertEqual(self.cli(executable=sys.executable).returncode, 1)
        self.assertFalse((self.root / ".venv").exists())
        self.assert_not_imported()
        self.environment()
        self.assertEqual(self.cli(executable=sys.executable).returncode, 1)
        self.assert_not_imported()

    def test_invalid_environment_and_config_preserved(self):
        executable = self.environment()
        self.guard_suite()
        cfg = self.root / ".venv" / "pyvenv.cfg"
        valid = cfg.read_text(encoding="utf-8")
        cfg.write_text(valid.replace("include-system-site-packages = false",
                                     "include-system-site-packages = true"), encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli(executable=executable).returncode, 1)
        self.assert_not_imported()
        self.assertEqual(snapshot(self.root), before)
        cfg.write_text(valid, encoding="utf-8")
        config = self.root / "pyproject.toml"
        config.write_text('[project]\nrequires-python = "==0.0.0"\n', encoding="utf-8")
        before = snapshot(self.root)
        self.assertEqual(self.cli(executable=executable).returncode, 1)
        self.assert_not_imported()
        self.assertEqual(snapshot(self.root), before)

    def test_invalid_usage(self):
        result = self.cli("unexpected")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
