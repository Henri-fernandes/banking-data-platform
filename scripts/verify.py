from __future__ import annotations

import argparse
from collections.abc import Iterator
from pathlib import Path
import sys
import unittest

import bootstrap


def iter_cases(suite: unittest.TestSuite) -> Iterator[unittest.TestCase]:
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            yield from iter_cases(test)
        else:
            yield test


def run(root: Path) -> int:
    if Path(sys.prefix).resolve() != (root / ".venv").resolve():
        print("verify: use this checkout's .venv interpreter", file=sys.stderr)
        return 1
    if bootstrap.run(root, "check") != 0:
        return 1
    loader = unittest.TestLoader()
    try:
        suite = loader.discover(str(root / "tests"), pattern="test_*.py")
    except (ImportError, OSError, ValueError) as error:
        print(f"verify: discovery failed: {error}", file=sys.stderr)
        return 1
    if loader.errors:
        print("verify: discovery failed", file=sys.stderr)
        for error in loader.errors:
            print(error, file=sys.stderr)
        return 1
    count = suite.countTestCases()
    if count == 0:
        print("verify: no tests discovered", file=sys.stderr)
        return 1
    # Keep cases alive while the runner releases entries from the suite.
    cases = tuple(iter_cases(suite))
    case_ids = {id(test) for test in cases}
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    print(f"verify: discovered={count} executed={result.testsRun} skipped={len(result.skipped)}")
    skipped_cases = sum(id(test) in case_ids for test, _ in result.skipped)
    if result.testsRun <= skipped_cases:
        print("verify: no tests executed without skip", file=sys.stderr)
        return 1
    return 0 if result.wasSuccessful() else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the local venv and run all tests")
    parser.parse_args(argv)
    return run(Path(__file__).resolve().parents[1])


if __name__ == "__main__":
    raise SystemExit(main())
