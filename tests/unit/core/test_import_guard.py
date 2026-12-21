"""ADR 0001 runtime guard (as kept by ADR 0011).

Every ``jaligner_py.core.*`` module is imported with a stub ``jaligner_py``
package (so the real ``__init__``, which imports ``io``, never runs) and a
meta-path finder that raises on ``jaligner_py.io`` and ``jaligner_py.cli``.
The test runs in a subprocess so that the real package, already imported by
other tests, cannot mask a violation.
"""

from __future__ import annotations

import ast
import subprocess
import sys
import textwrap
from pathlib import Path

SRC = Path(__file__).resolve().parents[3] / "src"
PKG = SRC / "jaligner_py"

_GUARD = textwrap.dedent(
    """
    import importlib
    import importlib.abc
    import pkgutil
    import sys
    import types

    pkg_dir = sys.argv[1]
    stub = types.ModuleType("jaligner_py")
    stub.__path__ = [pkg_dir]
    sys.modules["jaligner_py"] = stub

    class Poison(importlib.abc.MetaPathFinder):
        def find_spec(self, name, path=None, target=None):
            if name in ("jaligner_py.io", "jaligner_py.cli") or name.startswith(
                ("jaligner_py.io.", "jaligner_py.cli.")
            ):
                raise ImportError("ADR 0001: core must not import " + name)
            return None

    sys.meta_path.insert(0, Poison())

    core = importlib.import_module("jaligner_py.core")
    names = [m.name for m in pkgutil.iter_modules(core.__path__, "jaligner_py.core.")]
    assert names, "no core modules found"
    for name in names:
        importlib.import_module(name)
    loaded = sorted(n for n in sys.modules if n.startswith("jaligner_py"))
    print("\\n".join(loaded))
    """
)


def _run_guard(package_dir: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-I", "-c", _GUARD, str(package_dir)],
        capture_output=True,
        text=True,
        check=False,
    )


def test_core_imports_with_io_and_cli_poisoned() -> None:
    result = _run_guard(PKG)
    assert result.returncode == 0, result.stderr
    loaded = set(result.stdout.split())
    allowed = {"jaligner_py", "jaligner_py.errors"}
    assert {n for n in loaded if not n.startswith("jaligner_py.core")} <= allowed


def test_guard_catches_a_core_module_importing_io(tmp_path: Path) -> None:
    """Prove the guard bites: copy the package, add ``from jaligner_py import io``."""
    copy = tmp_path / "jaligner_py"
    copy.mkdir()
    for src in PKG.rglob("*.py"):
        target = copy / src.relative_to(PKG)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
    victim = copy / "core" / "scoring.py"
    victim.write_text(
        victim.read_text(encoding="utf-8") + "\nfrom jaligner_py import io\n", encoding="utf-8"
    )
    result = _run_guard(copy)
    assert result.returncode != 0
    assert "ADR 0001" in result.stderr


def test_errors_module_imports_only_the_standard_library() -> None:
    tree = ast.parse((PKG / "errors.py").read_text(encoding="utf-8"))
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, "errors.py must not use relative imports"
            imported.add((node.module or "").split(".")[0])
    assert imported <= set(sys.stdlib_module_names), imported - set(sys.stdlib_module_names)
