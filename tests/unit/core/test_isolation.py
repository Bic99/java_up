"""ADR 0001 guard: ``jaligner_py.core`` must not reach for ``io``/``cli``/the filesystem.

The ADR suggests poisoning ``jaligner_py.io`` in ``sys.modules`` and importing
``core``. That cannot work here: importing any ``jaligner_py.core.*`` first runs
the package ``__init__``, which is the public API and imports ``io``. The same
rule is enforced statically instead, over the actual import statements.
"""

from __future__ import annotations

import ast
from pathlib import Path

CORE = Path(__file__).resolve().parents[3] / "src" / "jaligner_py" / "core"
FORBIDDEN_PREFIXES = ("jaligner_py.io", "jaligner_py.cli", "os", "pathlib", "io", "shutil", "glob")


def _imports(path: Path) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.add(node.module)
    return found


def test_core_modules_import_only_stdlib_core_and_errors() -> None:
    modules = sorted(CORE.glob("*.py"))
    assert modules
    for path in modules:
        for name in _imports(path):
            for forbidden in FORBIDDEN_PREFIXES:
                assert name != forbidden and not name.startswith(forbidden + "."), (
                    f"{path.name} imports {name}: core must not depend on io/cli/filesystem"
                )


def test_core_never_calls_open() -> None:
    for path in CORE.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                assert node.func.id != "open", f"{path.name} calls open()"
