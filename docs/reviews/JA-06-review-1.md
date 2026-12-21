# Review: JA-06 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **The residue-whitelist outline's outcome "accepted, scored from the matrix" is never checked.**
   - Where: `tests/unit/io/test_residues.py:32-37`. The only assertion is `result.score > 0`.
   - That cannot tell a matrix score from the silent 0.0 default, which is the exact defect class ADRs 0004, 0008 and 0010 are about.
   - With BLOSUM62 at 10/0.5:
     - `A*C` scores 14.0 (4+1+9). If `*` defaulted to 0.0 it would score 13.0.
     - `AXC` scores 12.0 (4−1+9), against 13.0 if X defaulted to 0.0.
     - Both pass `> 0`.
   - I confirmed `AXC` = 12.0 on both jar and port (probe `x`).
   - Verify: each of X, B, Z and `*` is asserted to equal the exact jar value, and a mutation that scores any of them 0.0 fails the test.

2. **The matrix-with-J/O test ADR 0007 requires is missing.**
   - ADR 0007, Consequences: "tests must cover at least one matrix with and one without the characters".
   - `tests/unit/io/test_residues.py:40-47` covers only BLOSUM62, which has no J or O. No bundled matrix defines J or O, and no test uses a custom one, so the acceptance half of ADR 0007's decision is untested.
   - The port does accept J when the matrix defines it: my probe with `A J / A 4 -1 / J -1 6` scored `AJA`/`AJA` = 14.0. Nothing pins that behaviour.
   - ADR 0007's note also requires a new J/O corpus entry flagged as having no legacy reference. None exists (QA).
   - Verify: a test aligns a J- or O-bearing sequence with a matrix that defines them and asserts the exact score. A corpus entry or question is raised for the QA-owned case.

## Non-blocking

1. The Examples row for `U` says "accepted, scored from the matrix". Under ADR 0010, U scores 0.0 because BLOSUM62 has no U row, and `test_residues.py:50-54` correctly asserts 0.0. ADR 0010 says "the stories ... stand unchanged", but the Gherkin text no longer describes the behaviour. The story owner should amend the row, and the story header ("Governed by: ADRs 0001–0008") should add 0009 and 0010.
2. The port accepts any character the loaded matrix defines (`io/residues.py:29-30`), not only J and O. ADR 0004's "one rule" framing arguably sanctions this, but ADR 0007's decision text is scoped to J and O. Record this explicitly.
3. Q-05 (lowercase) is still open. `align()`'s docstring mentions upper-casing, but `align_files()`'s does not (`src/jaligner_py/__init__.py:61-64`), although Q-05's recommendation asks for it in the public API docs.

## Evidence checked

- **Java:** `SequenceParser.prepare()` and `parse(File)`, compared with `io/sequence.py`: trimming with Java `trim()` semantics (chars ≤ ' '), upper-casing, skipping chars 9, 10, 13 and 32, the first-line FASTA header rule, and the last `|` token as the name. The whitelist is reproduced in `io/residues.py:23`, with `-` handled separately.
- **Golden and cross-check:** `lowercase` 339 = `identical` 339 (BLOSUM62 ×3), and 430 under BLOSUM50, AGREE three ways. `nonstandard-residues` (X, B, Z, U) is AGREE at 132 and 165.
- **Jar vs port probes (`build/review/`):**
  - `u1` (AUC/AUC): 13.0 from both
  - `u2` (U/W): 0.0 from both, empty alignment
  - `x` (AXC): 12.0 from both
  - `ws` (whitespace inside the sequence): 34.0 from both
  - EDNAFULL on `identical` (28.0) and `nonstandard-residues` (26.0): identical. This shows ADR 0010's zero-scoring applies to every whitelisted residue a matrix lacks, as the Decision text states.
- **Tests:** the J/O error message contains the residue, `position 3` and `BLOSUM62`.
