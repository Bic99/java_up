# Review: JA-02 (round 1)

Verdict: APPROVED

## Blocking

None.

## Non-blocking

1. ADR 0002's Guard says the length-1 assertion must live in `tests/golden/`. It is in `tests/unit/test_gap_convention.py:32-35`. It works, but the ADR's wording is not met. The QA owner should add the assertion to `tests/golden/`, or ADR 0002 should be amended to accept the unit-test location.
2. `test_raising_open_moves_a_length_one_gap_by_exactly_the_open_change` (`tests/unit/test_gap_convention.py:38-40`) only repeats two rows of the parametrised table. It never computes the 2.0 difference the scenario describes. Asserting `s(10,0.5) - s(12,2.0) == 2.0` would state the intent.
3. This approval covers the gap-convention behaviour only. The code it rests on (`core/matrix.py`) comes from the JA-01 commit, and JA-01 carries open structural findings. Approving JA-02 does not make the PR mergeable.

## Evidence checked

- **Code:** `core/matrix.py:146-160` against `SmithWatermanGotoh.java:185-201`. Opening a gap costs `v - o` with no extend term, and extending costs `g - e` or `h - e`. The size arrays update only when strictly `>`. This matches the code, not the Javadoc, as ADR 0002 rules. The docstrings in `core/matrix.py:16-19` and `core/alignment.py:48-49` record that the Javadoc is defective.
- **Arithmetic hand check against the captured strings:**
  - `single-gap-1` deletes I (I:I=4): 339−4−10 = 325, and 339−4−12 = 323.
  - `single-gap-2` deletes IS (4+4): 339−8−10.5 = 320.5, and 339−8−14 = 317.
  - `single-gap-3` deletes ISI (12): 339−12−11 = 316, then 315 at 10/1.0 and 311 at 12/2.0.
  - All consistent with `open + (L−1)·extend`.
- **Golden master:** `single-gap-1`, `single-gap-2`, `single-gap-3` and `long-gap-20` at all four settings (16 rows). Each capture has GAPS = 1, 2, 3 or 20 respectively, so the cases do contain the gap they claim. Score and strings match.
- **Cross-check:** all 16 of those rows are AGREE three ways, including `single-gap-1` at 325 for both 10/0.5 and 10/1.0. That is the extend-independence signature, confirmed by EMBOSS.
- **Additional jar probes at non-dyadic penalties** (`build/review/`) match bit for bit: `single-gap-3` 10.1/0.3 → 316.29998779296875, and `long-gap-20` 7.7/0.1 → 221.40002.
- **Tests:** every Examples row is asserted with the story's number (`tests/unit/test_gap_convention.py:13-29`), and so is the extend-1.0 guard (`:32-35`).
