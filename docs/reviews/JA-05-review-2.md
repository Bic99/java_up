# Review: JA-05 (round 2)

Verdict: CHANGES REQUIRED

## Round-1 findings

1. **The '*' scenario never touched a '*': RESOLVED in code and evidence. NOT RESOLVED in the story.**
   - `test_star_is_scored_from_the_matrix_adr_0008_example` (`tests/unit/io/test_gap_characters.py:58-68`) asserts 44.0 and `ACD*FGHIK`/`ACDEFGHIK`. A 0.0 `*` would give 48.0, so the Verify step passes.
   - The misnamed test was renamed `test_nonstandard_residues_xbzu_score_132_and_165`.
   - QA added `corpus/star-residue`. I recaptured all four settings from the jar (`build/review2/star/`); all are byte-identical to `expected/`. EMBOSS agrees: 44/44/44/58, AGREE three ways.
   - The story's Given is still "the corpus case `nonstandard-residues` … 132.0" (`docs/stories/alignment-core.md:201-205`). That case contains no `*`. The fix list I set in round 1 included correcting it, and it is not done. See Blocking 1.

2. **The declared deviation was not machine-readable, and the golden suite was red: RESOLVED.**
   - `corpus/gapped-input/meta.json` declares ADR 0008 / `GapCharacterInInputError`.
   - The sweep gives DECLARED_DEVIATION ×4. The jar's 321/321/321/407 is shown beside the port error.
   - The golden rows `gapped-input[*]` assert the exact exception and pass.
   - The `compare.py` probes (see JA-04) show that a different exception is PORT_DIVERGES.

## Blocking

1. **The acceptance criterion for `*` is still false as written. Owner: story owner (docs only).**
   - Where: `docs/stories/alignment-core.md:201-205`.
   - The scenario says `*` is proven by `nonstandard-residues` at 132.0. That case has no `*`, so the number tests X, B, Z and U.
   - A story cannot be accepted against a criterion whose Given does not contain its subject.
   - Verify: the scenario names `star-residue` with 44.0 (BLOSUM62 10/0.5), which `test_gap_characters.py:58-68` and the golden rows already assert. ADR 0008's sentence "`corpus/nonstandard-residues` already covers `*`" is corrected in the same change.

## Non-blocking

1. Round-1 non-blocking items 1, 2 and 3 are unchanged:
   - `81b93ab` mixed two changes
   - ADR 0004's "falls out" claim
   - the wording "residue position"
2. `corpus/PROVENANCE.md` (edited in `8c173f3`) has two problems:
   - It says `star-residue` used the "same build and commit". The file's `JDK:` line records a Linux `JAVA_TOOL_OPTIONS` proxy warning, not a JDK version. So the capture JDK is unrecorded for every capture. This one was taken on OpenJDK 21.0.13 on Windows.
   - The same line puts sandbox proxy configuration into the repository.

   The sweep shows that today's jar reproduces all 64 original captures, so there is no numerical impact. QA should record `java -version` and remove the proxy string. This matters more now that JA-07 reproduces JDK-specific `Float.parseFloat` behaviour.

## Evidence checked

- **Jar:**
  - `star-residue` ×4 recaptured, byte-identical
  - `dash` 48.0 from round 1
  - the ADR 0008 example 44.0
- **Port:**
  - `GapCharacterInInputError` at position 3 (`test_gap_characters.py:36-38`)
  - the `--json` error object (`test_cli_errors.py`)
- **Cross-check rows:**
  - `star-residue`: AGREE ×4
  - `gapped-input`: DECLARED_DEVIATION ×4, EMBOSS 310/309/305/396
  - `nonstandard-residues`: AGREE at 132 and 165
