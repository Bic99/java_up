# Review: JA-02 (round 2)

Verdict: APPROVED

Re-reviewed because a round-2 commit touched this story's tests: `4892c0b` adds an ADR 0002 guard to `tests/golden`. The gap-convention code was not touched in behaviour; `core/matrix.py` changed in a docstring only (`bbbdc9e`).

## Round-1 findings

Round 1 had no blocking findings.

- Non-blocking 1 (the ADR 0002 guard must live in `tests/golden/`) is **addressed**: `tests/golden/test_golden_master.py::test_length_one_gap_costs_open_only_adr_0002_guard`.
- Non-blocking 2 is still open (see below).

## Blocking

None.

## Non-blocking

1. Round-1 non-blocking 2 is unchanged. `test_gap_convention.py:38-40` still does not assert the 2.0 difference itself, `s(10,0.5) - s(12,2.0) == 2.0`.
2. This approval still does not make the PR mergeable (see the summary).

## Evidence checked

- **Mutation:** in a copy of the package (`build/review2/mut2`) I changed the gap-open cost to `v - o - e`. The new golden guard fails, as it should.
- **CLI penalty parsing:** the grid penalties (10.0, 12.0, 0.5, 1.0, 2.0) are exact in float32, and the sweep re-run gives the same 16 gap-case rows, all AGREE three ways.
- **Golden:** `single-gap-1/2/3` and `long-gap-20` at all four settings pass.
