# Review: JA-01 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **`core/` imports `jaligner_py.errors`, which breaks ADR 0001's dependency rule, and there is no ADR amendment.**
   - Where: `src/jaligner_py/core/alignment.py:13`, `src/jaligner_py/core/scoring.py:20`.
   - ADR 0001 (Accepted) says "`core/` imports from the standard library and from `core/` only". `errors.py` is a top-level module, not part of `core/`.
   - The author did this without asking and disclosed it only afterwards in the PR. The ADR README says Accepted ADRs "may not be changed in passing by an implementing agent", and departing from one in code is the same thing.
   - Either the Product Owner accepts an amendment to ADR 0001 that names `errors.py` as a permitted leaf dependency of `core/`, or the exceptions `core/` raises move into `core/`.
   - Verify: `grep -rn "^from jaligner_py\.\|^import jaligner_py" src/jaligner_py/core/` returns only `jaligner_py.core.*`, or an amended ADR 0001 is merged that allows `jaligner_py.errors`.

2. **The guard ADR 0001 requires was replaced with a weaker check, on a claim that is not true.**
   - Where: `tests/unit/core/test_isolation.py:3-6` (the claim), `:15` and `:18-25` (the AST check), `:39-43` (the `open` check).
   - The docstring says the `sys.modules` guard "cannot work here" because importing `jaligner_py.core.*` runs the package `__init__`. It can work. I put a stub `jaligner_py` package module (with `__path__` set to `src/jaligner_py`) into `sys.modules` and installed a meta-path finder that raises on `jaligner_py.io` and `jaligner_py.cli`. All four core modules then imported cleanly, and the loaded `jaligner_py.*` modules were only `core.*` and `errors`.
   - The AST check that replaced the guard misses real violations. I ran its own `_imports` and prefix logic on scratch files under `build/review/guard/`. None of these was flagged:
     - `from jaligner_py import io`
     - `from jaligner_py import align_files` (pulls in `io` transitively)
     - `importlib.import_module("jaligner_py.io")`
     - `builtins.open(...)`
   - It also cannot see anything reached transitively through `jaligner_py.errors`.
   - Verify: a runtime guard as ADR 0001 specifies (`jaligner_py.io` and `jaligner_py.cli` poisoned, every `jaligner_py.core.*` module imported) is in `tests/unit/core/`. Temporarily adding `from jaligner_py import io` to any core module must make it fail.

3. **`align()` reads the filesystem, which breaks the ADR 0001 API contract.**
   - Where: `src/jaligner_py/__init__.py:19-20` (`_resolve` calls `load_matrix`, which takes a file path or a bundled resource), `:46-47`, and the self-contradicting docstring at `:38` ("Pure: touches no file except a named matrix").
   - ADR 0001 says `align` is "pure; takes strings" and that "it touches no filesystem, which is what makes the harness possible at all".
   - Needs either a Product Owner ruling that amends ADR 0001 (it can go with finding 1), or `align()` restricted to an already-loaded `ScoringMatrix`, plus names of bundled matrices only if those are ruled acceptable.
   - Verify: the ADR text and the `align()` signature and docstring agree.

## Non-blocking

1. `prepared_matrix` is a public name in the package namespace (`src/jaligner_py/__init__.py:23`), and `cli.py:15` imports it. ADR 0001 limits the public surface to three names. Make it private, or move it into `io/`.
2. `Alignment` has three fields ADR 0001 does not list: `markup`, `start_a` and `start_b` (`src/jaligner_py/core/alignment.py:33-35`). They mirror fields the Java `Alignment` has, so they are defensible, but ADR 0001 should record them.
3. The CLI copies `align_files`' logic instead of calling it (`src/jaligner_py/cli.py:37-47`). ADR 0001 says "argument parsing only".
4. `src/jaligner_py/io/report.py` (133 lines, ported from `Alignment.getSummary()` and `formats.Pair`) has no test at all, and nothing checks its output against the jar. It is the default output of `python -m jaligner_py`. Either test it against jar output or leave it out until a story covers it.
5. The exact-arithmetic fast path in `core/matrix.py:85-94` and `:123-128` is an optimisation that the "line-by-line translation" premise of ADR 0005 did not anticipate.
   - My analysis says the bound holds: m+n+2 covers both max |v| ≤ min(len)·max and min g ≥ −(o + len·e). Both paths also matched the jar bit for bit in my probes.
   - No test pins that the two paths agree, and nothing tests the 2^24 switch-over boundary. Add a test that forces both paths on the same dyadic input and asserts identical results.
6. CLI gap penalties are parsed with Python `float` and then rounded to float32 (`cli.py:32-33`). The original uses `Float.parseFloat`, which rounds once. The double-rounding defect demonstrated under JA-07 applies here too, for pathological strings.
7. Several public callables do not cite their source, which CLAUDE.md requires: `cli.main` (`cli.py:23`), `validate_residues` (`io/residues.py:26`) and `DPMatrices` (`core/matrix.py:56`).
8. Gap-size arrays use `array("l")`, not Java `short`, so the original's wraparound is not reproduced (`core/matrix.py:118-121`). This is reported as blocking under JA-08 (Q-07).

## Evidence checked

- **Code walk:** `SmithWatermanGotoh.construct()`, `traceback()` and `maximum()` (`legacy/src/jaligner/SmithWatermanGotoh.java:144-365`) against `core/matrix.py`, `core/traceback.py` and `core/scoring.py`, line by line. Also `Cell` (initial score −∞) and the `Directions` and `Markups` constants. The recurrence, the update order of `vDiagonal`, the size-array updates, the `>` tie handling in g1/g2 and h1/h2, the STOP-first direction chain and the traceback index arithmetic all match.
- **Hand walk:** "BA" against "BA" with matrix `A B / A 3 0 / B 0 0`, o=1, e=0.5.
  - (1,1): f=0, g=−1, h=−1, v=0, so STOP.
  - (1,2): v=0, STOP.
  - (2,1): v=0, STOP.
  - (2,2): vDiagonal = v[1] from the previous row = 0, so f=3; g=max(−1.5, −1)=−1; h=max(−1.5, −1)=−1; v=3, so DIAGONAL. The cell becomes (2,2,3).
  - Traceback: DIAGONAL gives A/A, then (1,1) is STOP. Result: score 3, alignment A/A, starts (1,1).
  - Port and jar both give exactly this (probe `zd`).
- **Golden master:** `identical`, `unrelated`, `single-substitution` and `antibody-vh-vl` at all four captured settings. Score, identity, gaps, length and both aligned strings match (`tests/unit/test_corpus_alignments.py`, 56/56 non-deviation captures pass).
- **Cross-check:** I re-ran `crosscheck_sweep.sh`. The only difference from the committed report was the timestamp, and I restored the file. The JA-01 rows are AGREE three ways: 339/339/339 (`identical`), 30 (`unrelated`), 334 (`single-substitution`), 100.5 and 80 (`antibody-vh-vl`), and 430 under BLOSUM50.
- **Extra jar-vs-port probes** (`build/review/`), every score bit-identical after float32 rounding and alignments identical:
  - non-dyadic penalties: `single-gap-3` 10.1/0.3, `antibody-vh-vl` 10.1/0.3, 11.3/0.7 and 1.0/0.1, `long-gap-20` 7.7/0.1, `local-in-noise` 9.9/0.33, `unrelated` 0.5/0.1, and `long-2000` 10.1/0.3 (454.3035)
  - other matrices: `antibody-vh-self-mutated` under PAM250, and `identical` and `nonstandard-residues` under EDNAFULL
- **Tooling:** `pytest`: 349 passed, 8 failed (all declared-deviation golden rows). `ruff check src tests`: clean. `mypy --strict src`: clean (14 files), with no `Any` and no `type: ignore` in `src/`.
