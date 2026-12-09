from __future__ import annotations

import argparse
import configparser
import json
from pathlib import Path
import re
import subprocess
import sys
import venv

try:
    import tomllib
except ImportError:
    tomllib = None


class BootstrapError(Exception):
    pass


def load_version(root: Path) -> tuple[int, int, int]:
    if tomllib is None:
        raise BootstrapError("Python 3.11+ is required to read configuration")
    with (root / "pyproject.toml").open("rb") as stream:
        expression = tomllib.load(stream)["project"]["requires-python"]
    match = re.fullmatch(r"==([0-9]+)\.([0-9]+)\.([0-9]+)", expression) \
        if isinstance(expression, str) else None
    if match is None:
        raise BootstrapError("requires-python must be exactly ==X.Y.Z")
    return tuple(int(part) for part in match.groups())


def reject_link(path: Path) -> None:
    if path.is_symlink() or path.is_junction():
        raise BootstrapError("environment destination is a link or junction")


def inspect_environment(target: Path, expected: tuple[int, int, int]) -> None:
    reject_link(target)
    executable = target / ("Scripts/python.exe" if sys.platform == "win32"
                           else "bin/python")
    config_path = target / "pyvenv.cfg"
    if not target.is_dir() or not config_path.is_file() or not executable.is_file():
        raise BootstrapError("environment structure is missing or incomplete")
    config = configparser.ConfigParser(interpolation=None)
    config.read_string("[venv]\n" + config_path.read_text(encoding="utf-8"))
    if config.get("venv", "include-system-site-packages", fallback="").lower() \
            != "false":
        raise BootstrapError("global site-packages must be disabled")
    code = (
        "import json,sys; print(json.dumps({"
        "'implementation':sys.implementation.name,"
        "'version':list(sys.version_info[:3]),"
        "'releaselevel':sys.version_info.releaselevel,"
        "'prefix':sys.prefix,'base_prefix':sys.base_prefix}))"
    )
    result = subprocess.run(
        [str(executable), "-I", "-B", "-c", code],
        check=True, capture_output=True, text=True, timeout=15, shell=False,
    )
    data = json.loads(result.stdout)
    if data["implementation"] != "cpython" or data["version"] != list(expected) \
            or data["releaselevel"] != "final":
        raise BootstrapError("environment interpreter is incompatible")
    prefix, base = Path(data["prefix"]).resolve(), Path(data["base_prefix"]).resolve()
    if prefix != target.resolve() or prefix == base:
        raise BootstrapError("interpreter is not isolated in this checkout")


def run(root: Path, mode: str) -> int:
    try:
        expected = load_version(root)
        if sys.implementation.name != "cpython" \
                or tuple(sys.version_info[:3]) != expected \
                or sys.version_info.releaselevel != "final":
            raise BootstrapError("calling interpreter is incompatible")
        target = root / ".venv"
        reject_link(target)
        created = False
        if not target.exists():
            if mode == "check":
                raise BootstrapError("environment is absent; use create")
            venv.EnvBuilder(
                with_pip=False, system_site_packages=False, clear=False,
                upgrade=False, upgrade_deps=False,
            ).create(target)
            created = True
        inspect_environment(target, expected)
        version = ".".join(map(str, expected))
        print(f"{mode}: {'created' if created else 'valid'} CPython {version}")
        return 0
    except (BootstrapError, OSError, ValueError, KeyError, TypeError,
            configparser.Error, subprocess.SubprocessError) as error:
        print(f"{mode}: error: {error}", file=sys.stderr)
        return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check or create the local venv")
    parser.add_argument("mode", choices=("check", "create"))
    args = parser.parse_args(argv)
    return run(Path(__file__).resolve().parents[1], args.mode)


if __name__ == "__main__":
    raise SystemExit(main())
