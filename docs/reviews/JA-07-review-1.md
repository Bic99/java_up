# Review: JA-07 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **Matrix numbers are not read the way `Float.parseFloat` reads them, and the difference is undeclared.**
   - Where: `src/jaligner_py/io/matrices.py:55` (`to_float32(float(body))`), `:38` (the regex excludes hex floats), and the docstring claim at `:16-18`.
   - Java rounds the decimal string to float once. The port rounds it to a double and then to float32. Double rounding gives a different value when the decimal lies just off a float32 rounding midpoint.
   - Demonstrated: a matrix `A / A 1.000000059604644775390625000000001`, aligning A against A. The jar gives `SCORE=1.0000001`; the port gives `1.0` (`build/review/mat/DBLROUND`, `build/review/dr.jar`).
   - Java also accepts hex floats (for example `0x1p3`), and the port rejects them with `MatrixError`. Only a docstring mentions this; there is no ADR.
   - The inputs are contrived and no bundled matrix triggers either case. But the story's promise is "my matrix file loads exactly as it did before", and these are undeclared differences from the original.
   - Fix: round the decimal to float32 exactly once (for example from an exact rational), and either accept hex floats or record an ADR.
   - Verify: the DBLROUND probe gives 1.0000001 (float32 1.00000011920928955078125) from the port, and there is a unit test for it.

2. **`core/scoring.py:20` imports `jaligner_py.errors`.** This is the ADR 0001 dependency-rule violation reported as JA-01 blocking 1. It was introduced in this story's commit (`4a02167`). Resolve it once, but this story cannot be Done until it is resolved.

## Non-blocking

1. The scenario "an undefined residue pair raises rather than scoring zero" is tested only at `ScoringMatrix.score` level (`tests/unit/io/test_matrices.py:65-71`).
   - Through `align()`, with the same `tiny` matrix (`A B`), the pair ('A','C') scores 0.0 silently, because C is whitelisted (ADR 0010).
   - `UndefinedResiduePairError` cannot be reached through `align()` or `align_files()` with any parsed matrix. Validation and `complete_matrix` cover every case first.
   - That is consistent with ADR 0010, but the Gherkin, read as user-facing behaviour, no longer holds. The story owner should amend it.
2. Comment-line detection strips only `" \t\r\n\f"` (`io/matrices.py:70`), where Java's `trim()` strips every char ≤ ' '. Bundled-vs-path detection (`io/matrices.py:107`) differs from Java's `StringTokenizer(matrix, File.separator).countTokens()`. For example, `/BLOSUM62` on POSIX is a bundled lookup in Java and a path in the port, and `dir/BLOSUM62` on Windows is a resource lookup in Java. Both differences are loud, not silent.
3. `pyproject.toml:30-34` suppresses F401, I001 and E501 in the QA-owned `tests/golden/*` and `tests/harness/*` with the comment "reported to the Product Owner". No such report exists in `docs/`. I found 17 suppressed findings. "Ruff clean" is partly produced by suppression. Report them or remove the comment.
4. The PR description says 67 matrices. There are 71, and all 71 are present and identical.
5. The dense-vs-sparse test's final assertion (`test_matrices.py:39`) is true by construction and proves nothing. Lines 36-37 carry the real check.

## Evidence checked

- **Byte identity:** I computed `git hash-object --no-filters` for all 71 files in `legacy/src/jaligner/matrix/matrices/` and compared them with the committed blobs in `src/jaligner_py/matrices/` at HEAD: 71/71 identical. `-text` is set for the bundled matrices, so CRLF is preserved.
- **Java:** `MatrixLoader.load(String)` and `load(NamedInputStream)` against `io/matrices.py`: the comment skip, header first-char tokens, row label first char, extra tokens ignored, too few tokens raising, a blank data line raising, and asymmetric storage `[row][col]`.
- **Tests:** byte identity, plus load and dense=sparse for all 71. Comments and irregular spacing, asymmetric matrix, a pair defined as zero, float32 rounding of 0.1, and malformed files.
- **Golden and cross-check:** BLOSUM50 `identical` = 430, AGREE three ways. All 16 BLOSUM50 rows are AGREE apart from the declared deviations and the ADR 0009 rows.
- **Other matrices against the jar:** PAM250 (471.0), EDNAFULL (28.0 and 26.0), IDENTITY and MATCH (the tie cases), and the custom files TINY, DASHY and ZERODIAG. All match.
