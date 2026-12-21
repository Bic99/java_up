# Review: JA-03 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **No test exercises the scenario "a vertical gap beats a tying horizontal gap", and the end-to-end "tie" tests mostly contain no tie.**
   - Where: `tests/unit/core/test_traceback.py:36-38`, `:3-7` and `:64-91`.
   - The unit test calls `choose_direction(4.0, f=2.0, g=4.0)`. The function has no `h` parameter, so the horizontal tie exists only in a comment. The test would pass whatever h was.
   - The module docstring says the parametrised cases are "inputs that produce ties". I recomputed the recurrence and recorded the tie class of every cell the traceback visits (`build/review/ties.py`):
     - 5 of the 6 cases visit no tied cell at all. Only `ACDEACDE`/`ACDDEACDE` visits one, a DIAGONAL=LEFT tie.
     - Across the whole corpus, the only tie on any traceback path is DIAGONAL=UP (`antibody-vh-vl` at 10/1.0 and 12/2.0, and `single-gap-2` at all three BLOSUM62 settings).
     - No test and no corpus case ever visits an UP=LEFT tie.
   - So the UP > LEFT precedence (ADR 0003, Guard paragraph) has no evidence against the original.
   - I searched for real UP=LEFT ties on the traceback path and checked three against the jar (BLOSUM62, 2.0/1.0). The port matches each one, so the code is right but the evidence is missing:
     - `WWAWCWC`/`WCCW` → 29.0, `WAWCW`/`WC-CW`
     - `WACAWA`/`CWCACWC` → 31.0, `W-ACAW`/`WCAC-W`
     - `AACCW`/`WCCAACW` → 26.0, `AACCW`/`AA-CW`
   - Fix: add an end-to-end case whose traceback visits an UP=LEFT tie, with values captured from the jar, and correct the docstring claim.
   - Verify: instrumentation like `build/review/ties.py` reports `UP=LEFT` on that case's traceback path, and the test asserts the jar's aligned strings.

## Non-blocking

1. ADR 0003 chose Option 3: an explicit priority sequence walked by index, so that "the float comparison disappears from the hot path". `core/traceback.py:57-64` is the Option 1 if-chain inside a function. The behaviour is identical and the precedence is stated in one place, but the implementation is not the Option that was accepted. Record this in ADR 0003 or align the code.
2. `test_direction_values_are_the_originals` is fine, but nothing asserts that `pointers` bytes are compared against a captured Java pointer array. ADR 0003 gave that as the reason for keeping the numeric values. Low priority.

## Evidence checked

- **Code:** `core/traceback.py:40-64` and `core/matrix.py:162-166` against `SmithWatermanGotoh.java:203-215`. The cell value is assigned by `maximum()` and then compared against the stored `f` and `g[j]`, STOP first, LEFT last. The comment explaining why exact `==` is safe is present, as ADR 0003 requires.
- **Jar reruns of every end-to-end case in `test_traceback.py` (`build/review/t1`–`t6` and `zd`).** Port and jar agree on score, identity, gaps and both strings in all seven. That includes the zero-diagonal STOP case (BA/BA → A/A, score 3.0), where I also walked the DP by hand (see the JA-01 review).
- **Scenario 1 (DIAGONAL beats UP):** unit test, plus corpus traceback paths that really visit DIAGONAL=UP ties. Those captures' strings match.
- **Scenario 3 (zero diagonal at a zero cell stops):** unit test plus the end-to-end `zd` case, checked against the jar.
- **Scenario 4 (strings match captures):** `tests/unit/test_corpus_alignments.py`, 56/56 non-deviation captures with A1 and A2 equal.
