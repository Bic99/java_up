# Review: JA-06 (round 2)

Verdict: APPROVED

## Round-1 findings

1. **"Accepted, scored from the matrix" was checked only by `score > 0`: RESOLVED.**
   - `tests/unit/io/test_residues.py:34-46` asserts exact scores and both strings: X 12.0, `*` 14.0, B 17.0, Z 17.0.
   - I recaptured all four from the jar (`build/review2/wl_*`), and each matches.
   - A 0.0 default would give 13.0 for every one of them, so each assertion would fail.

2. **The ADR 0007 matrix-with-J/O test was missing: RESOLVED.**
   - `test_a_matrix_defining_j_and_o_accepts_them_and_scores_from_it` asserts `AJOA` = 21.0 with a custom matrix. The value is derived, not captured, and the test says so honestly.
   - `corpus/residue-j-o` carries `no_legacy_reference`. The sweep lists it under "Cases with no legacy reference" instead of dropping it.
   - `tests/golden` asserts `UnknownResidueError` under BLOSUM62 and BLOSUM50.
   - I ran the jar on `residue-j-o`: `SequenceParserException: Invalid sequence character: 'J'`, which confirms the no-reference claim.

## Blocking

None.

## Non-blocking

1. **The `U` Examples row is still wrong (story owner).** It says "accepted, scored from the matrix", but under ADR 0010 U scores 0.0 because BLOSUM62 has no U, and the test asserts 0.0. The header "Governed by: ADRs 0001–0008" also still omits 0009, 0010 and 0011.
2. Round-1 non-blocking 2 and 3 are unchanged:
   - the port accepts any matrix-defined character, not only J and O, and no ADR records it
   - `align_files()`'s docstring does not mention upper-casing (Q-05)

## Evidence checked

- **Jar:** `AXC` 12.0, `A*C` 14.0, `ABC` 17.0, `AZC` 17.0; `residue-j-o` rejected.
- **Golden and cross-check:** `lowercase` 339 = `identical` 339, AGREE. `nonstandard-residues` 132 and 165, AGREE. `residue-j-o[BLOSUM62|BLOSUM50]` pass.
- **Tests:** the J/O error message names the residue, `position 3` and `BLOSUM62`.
