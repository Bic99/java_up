# Review: JA-05 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **The scenario "'*' is accepted, because BLOSUM62 defines it" never touches a `*`.**
   - Where: `tests/unit/io/test_gap_characters.py:46-55` (`test_star_is_accepted_and_nonstandard_residues_score_132`) and `corpus/nonstandard-residues/a.fasta` / `b.fasta` (`MXBZUAWNYTTMVGYGHNSGRSVYEM`, which has no `*`).
   - The test name asserts `*` handling it does not exercise.
   - No golden-master capture and no EMBOSS row in the whole corpus contains `*`. ADR 0008's statement that "`corpus/nonstandard-residues` already covers `*`" is false, and the story's Given is defective.
   - The author should have raised this to `docs/questions/` instead of writing a test that matches the story's number while missing its subject.
   - For the record, the behaviour itself is correct. I ran ADR 0008's own example, `ACD*FGHIK` against `ACDEFGHIKLMNPQRSTVWY` with BLOSUM62 10/0.5, and got 44.0 from both jar and port, with identical strings.
   - Fix:
     - add a test asserting the exact jar value on a `*`-bearing input (44.0 for the ADR 0008 example)
     - raise a question so that QA adds a `*` corpus case with a capture and an EMBOSS row, and the story owner corrects the Given
     - rename the test
   - Verify: an assertion that would fail if `*` scored 0.0 (that would give 48.0 for the ADR example).

2. **The declared deviation is not expressed anywhere the harness can read, and the golden suite is red.**
   - Where: `corpus/gapped-input/meta.json` (the deviation appears only as free text in the `testing` field), `harness/compare.py:237-238`, and `tests/golden/test_golden_master.py:50-78` (four failures, `gapped-input[...]`).
   - ADR 0008 requires `gapped-input` to be "flagged as an expected deviation", and ADR 0006 sets the harness mechanism.
   - The cross-check shows INCOMPLETE ×4. That verdict cannot be told apart from a port crash. The Definition of Done's golden-master item is not met.
   - Verify: a machine-readable marker, a dedicated sweep verdict that requires `GapCharacterInInputError` specifically, and `pytest tests/golden` passing on these four rows.

## Non-blocking

1. Commit `81b93ab` puts two logical changes in one commit (ADR 0008 `-` rejection and ADR 0010 `U` scoring), which breaks CLAUDE.md's one-change-per-commit rule. It also implements ADR 0010 before the ADR is committed in `35cfb0e`, so bisecting gives a tree whose code cites an ADR that does not yet exist.
2. ADR 0004 promised that `-` rejection would "fall out as a consequence rather than a special case". `io/residues.py:31` is a special case for `-`. It is needed for the tailored message, but ADR 0004's claim should be corrected.
3. The `-` message gives a 1-based position within the prepared (whitespace-stripped) sequence, not within the file. That is fine, but the message should say "residue position".

## Evidence checked

- **Captures:** `gapped-input` BLOSUM62 10/0.5 = 321.0, and `single-gap-3` = 316.0 (read directly, and asserted in `test_gap_characters.py:16-20`).
- **Jar vs port probes (`build/review/`):**
  - `dash` (ADR 0008's `ACD-FGHIK`): jar 48.0, port raises `GapCharacterInInputError` at position 4, with advice to strip.
  - `dashy` (a matrix defining `-`): jar 6.0, port 6.0, strings identical.
  - `star`: 44.0 from both.
- **Golden and cross-check:** `nonstandard-residues` 132.0 (BLOSUM62 ×3) and 165.0 (BLOSUM50), AGREE three ways. `gapped-input` is INCOMPLETE ×4, with EMBOSS at 310/309/305/396, which differs from the jar's 321/407. That is a witness difference and has no bearing on the port.
- **Tests:** position, `'-'` and the strip advice are present in the message, and the position is 1-based.
