# 0011. `core/` may import `errors.py`; `align()` may load its matrix

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | drafted by Claude from review JA-01 round 1
Amends: 0001 (dependency rule, `align()` contract)
Stories: JA-01, JA-07

## Context

The round-1 review of PR #4 (`docs/reviews/JA-01-review-1.md`, blocking 1 and
3; `JA-07-review-1.md`, blocking 2) found that the port departs from two
rules in ADR 0001, without a decision record:

1. **Dependency rule.** ADR 0001 says `core/` imports "from the standard
   library and from `core/` only". `core/alignment.py:13` and
   `core/scoring.py:20` import from the top-level `jaligner_py/errors.py`,
   which ADR 0001 itself lists as "the exception hierarchy".
2. **`align()` contract.** ADR 0001 says `align()` is "pure; takes strings"
   and "touches no filesystem". In the port, `align(..., matrix=...)` accepts
   a bundled matrix name or a matrix file path and loads it
   (`__init__.py`, `_resolve` → `io.matrices.load_matrix`).

The review also found that the test guarding the dependency rule was replaced,
without asking, by an AST check that misses real violations, on the claim that
ADR 0001's `sys.modules` guard "cannot work". The reviewer showed that it can.

The Product Owner was offered two options: amend ADR 0001 to match the code,
or change the code to match ADR 0001.

## Decision

**Amend ADR 0001 to match the code, ruled by the Product Owner on 2026-12-20.**

1. **`errors.py` is a permitted dependency of `core/`.** `core/` imports from
   the standard library, from `core/`, and from `jaligner_py.errors` only.
   `errors.py` must itself import nothing but the standard library, so that it
   stays a leaf and cannot pull I/O into `core/` transitively. `core/` still
   must not import `io/`, `cli`, or anything that touches a filesystem.
2. **`align()` may load the scoring matrix it is given by name.** Its `matrix`
   argument is an already-loaded `ScoringMatrix`, a bundled matrix name, or a
   matrix file path. Reading that one matrix is the only filesystem access
   `align()` may make. The sequences are always strings; `align()` never reads
   a sequence file (that is `align_files()`). The matrix loading happens in
   the package's `__init__`, not in `core/`.

ADR 0001's **Guard paragraph stands unchanged in intent**: a runtime test that
imports every `jaligner_py.core.*` module with `jaligner_py.io` and
`jaligner_py.cli` made to raise on import. It is not satisfied by the current
AST check. The reviewer's working approach is a stub `jaligner_py` package in
`sys.modules` plus a meta-path finder that raises on those two names.

## Consequences

**Code:** no change for points 1 and 2. Still required for the guard:

- Add the runtime guard to `tests/unit/core/`. Temporarily adding
  `from jaligner_py import io` to any core module must make it fail.
- Add a check that `errors.py` imports only the standard library.
- Correct the false claim in `tests/unit/core/test_isolation.py` that the
  runtime guard cannot work. The AST check may stay as an extra check.
- Correct `align()`'s docstring ("Pure: touches no file except a named
  matrix") to state this ADR's contract.

**Makes easy:** the exception hierarchy lives in one place for `core/`, `io/`
and `cli`; callers can name a bundled matrix without loading it first.

**Makes hard:** `align()` is no longer filesystem-free when given a name or a
path. A test or harness that needs it filesystem-free must pass a loaded
`ScoringMatrix`.

**Not decided here:** the reviewer's non-blocking JA-01 points (the public
`prepared_matrix` name, the extra `Alignment` fields `markup`, `start_a` and
`start_b`, and the CLI duplicating `align_files`).

## Numerical impact

**None.** Structure and API contract only.
