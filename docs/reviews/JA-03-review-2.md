# Review: JA-03 (round 2)

Verdict: APPROVED

## Round-1 findings

1. **No test exercised an UP=LEFT tie: RESOLVED.**
   - `tests/unit/core/test_traceback.py:103-122` adds `WWAWCWC`/`WCCW`, `WACAWA`/`CWCACWC` and `AACCW`/`WCCAACW` (BLOSUM62, 2.0/1.0).
   - Instrumentation (`build/review2/ties/t2.py`, based on `build/review/ties.py`) reports the tie classes on each traceback path:
     - `WWAWCWC`/`WCCW`: DIAG=LEFT and UP=LEFT
     - `WACAWA`/`CWCACWC`: UP=LEFT only
     - `AACCW`/`WCCAACW`: DIAG=UP and UP=LEFT

     This matches the inline comments.
   - Recaptured from the jar: 29.0 `WAWCW`/`WC-CW`; 31.0 `W-ACAW`/`WCAC-W`; 26.0 `AACCW`/`AA-CW`. Identity and gaps match the test.
   - **Mutation:** in a copy of the package (`build/review2/mut`), LEFT preferred over UP when `v == h`. All three new cases fail; the other 12 tests pass.
   - The module docstring no longer claims the older cases produce ties.

## Blocking

None.

## Non-blocking

1. **The evidence tool is not in the repo.**
   - The test docstring (`test_traceback.py:8-9`) and commit `fd5cd7f` cite `build/review/ties.py` as the evidence that each case visits an UP=LEFT tie.
   - That file is my round-1 reviewer scratch, under the git-ignored `build/`. A maintainer cannot rerun it.
   - Commit an equivalent under `harness/` or `tests/`, or drop the citation.
2. `test_vertical_gap_beats_a_tying_horizontal_gap` (`:46-48`) still cannot express `h`. Acceptable now that the end-to-end cases carry the scenario.
3. Round-1 non-blocking 1 (ADR 0003 Option 3 against the if-chain) and 2 are unchanged.

## Evidence checked

- Jar reruns of the three new cases (`build/review2/ties/*/jar.txt`).
- The mutation run described above.
- Scenario coverage:
  - Scenario 1: DIAGONAL=UP on corpus paths, plus the unit test
  - Scenario 2: the three new cases
  - Scenario 3: the `zd` case and the unit test
  - Scenario 4: `tests/unit/test_corpus_alignments.py`, including the new `star-residue` captures
