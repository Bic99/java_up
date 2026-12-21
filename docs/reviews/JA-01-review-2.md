# Review: JA-01 (round 2)

Verdict: APPROVED

## Round-1 findings

1. **`core/` imports `jaligner_py.errors`: RESOLVED, by Product Owner ruling.**
   - ADR 0011 (Accepted) permits `jaligner_py.errors` as a dependency of `core/`, on condition that `errors.py` imports only the standard library.
   - Checked:
     - `grep` of `src/jaligner_py/core/*.py`: the only non-`core` package imports are `errors` at `core/alignment.py:13` and `core/scoring.py:20`.
     - `errors.py` imports only `__future__`.
     - `tests/unit/core/test_import_guard.py:89-98` enforces the stdlib-only rule.
   - ADR 0001's status line now reads "amended by 0011", and `docs/adr/README.md` indexes 0011.

2. **The ADR 0001 runtime guard was replaced by a weaker AST check: RESOLVED.**
   - `tests/unit/core/test_import_guard.py` has three parts:
     - it installs a stub `jaligner_py` package and a meta-path finder that raises on `jaligner_py.io` / `jaligner_py.cli`
     - it imports every `core.*` module in an isolated subprocess (`-I`)
     - it carries a self-test that appends `from jaligner_py import io` to a copy of the package
   - I ran my own mutants of `core/traceback.py` and `core/alignment.py` (`build/review2/guard/probe.py`). The guard caught each of these:
     - `from jaligner_py import io`
     - `from jaligner_py import align_files`
     - `importlib.import_module("jaligner_py.io")`
     - `from .. import io`
     - `from ..cli import main`
     - `import jaligner_py.__main__`
   - The false "cannot work" claim is gone from `test_isolation.py`.

3. **`align()` reads the filesystem: RESOLVED, by Product Owner ruling.**
   - ADR 0011 point 2 allows `align()` to load the one matrix it is given.
   - The `align()` docstring (`src/jaligner_py/__init__.py:38-48`) now states that contract.
   - The loading happens in `__init__` via `io`, never in `core/`.

## Blocking

None.

## Non-blocking

1. **The guard is import-only.**
   - These were not caught by any test: `import builtins; builtins.open`, `import os`, and a lazy `from jaligner_py import io` inside a function body.
   - `test_isolation.py`'s AST check catches `import os` but not `builtins.open`, `__import__("os")`, or function-level imports.
   - ADR 0011 says `core/` must not import "anything that touches a filesystem", so this residual gap should be closed or acknowledged.

2. **Commit `bbbdc9e` bundles four changes**, against CLAUDE.md's one-logical-change rule:
   - the guard
   - the docstring
   - a new CLI feature: the `--json` error object, which QA's `aa53612` then depends on
   - round-1 non-blocking 7's docstrings in `io/residues.py` and `core/matrix.py`

   The `{error, message}` CLI contract is now a harness interface, but it is recorded only in `cli.main`'s docstring and `harness/README.md`, not in ADR 0001's CLI description.

3. **CLI gap penalties now go through `parse_float32`** (`cli.py:24-33`, commit `6ad7dec`). That resolves round-1 non-blocking 6, but it inherits the JA-07 round-2 blocking finding (long tokens). The JA-07 fix must cover this path and test it.

4. **Round-1 non-blocking items 1, 2, 3, 4 and 5 are unchanged.** ADR 0011 explicitly leaves 1, 2 and 3 undecided.
   - public `prepared_matrix`
   - extra `Alignment` fields
   - the CLI duplicating `align_files`
   - `io/report.py` has no direct test; it is exercised only incidentally by `test_javafloat.py:101-111`
   - no test pins the exact-arithmetic fast path against the general path

## Evidence checked

- **Tooling:**
  - `python -m pytest -q`: 430 passed
  - `ruff check src tests harness`: clean, and also clean with `--isolated` (no per-file ignores)
  - `mypy --strict src`: clean, 15 files
- **Golden master:** `identical`, `unrelated`, `single-substitution` and `antibody-vh-vl` rows pass in `tests/golden`.
- **Cross-check:** my sweep re-run is identical to the committed report apart from the timestamp. The JA-01 rows are AGREE three ways: 339, 30, 334, 100.5 and 80; 430 under BLOSUM50.
- **CLI error contract:** `tests/unit/test_cli_errors.py` read. I drove `compare.py` with fake port outputs (see JA-04).
