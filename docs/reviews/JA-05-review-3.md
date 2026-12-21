# Review: JA-05 (round 3)

Verdict: APPROVED

Reviewed at `d4a2993`. The relevant commit since round 2 is `8252cf9` (docs only).

## Round-2 findings

1. **The acceptance criterion for `*` was false as written: RESOLVED.**
   - `docs/stories/alignment-core.md:201-208` now names `star-residue`, with 44.0 at BLOSUM62 10.0/0.5. It says explicitly that `nonstandard-residues` covers X, B, Z and U, not `*`.
   - `corpus/star-residue` is `ACD*FGHIK` against `ACDEFGHIKLMNPQRSTVWY`, as the scenario states. Neither FASTA file of `corpus/nonstandard-residues` contains a `*`.
   - I re-ran the pair through the jar and the port. Both give 44.0 (BLOSUM62) and 58.0 (BLOSUM50).
   - `docs/adr/0008-gap-and-stop-characters-in-input.md:103-108` carries a dated erratum. The false sentence stays visible above it, and the decision text is unchanged.

## Blocking

None.

## Non-blocking

1. Unchanged from rounds 1 and 2:
   - `81b93ab` mixed two changes
   - ADR 0004's "falls out" claim
   - the wording "residue position"
2. `corpus/PROVENANCE.md` still records a `JAVA_TOOL_OPTIONS` proxy string on its `JDK:` line instead of a JDK version.
   - That line is already on `main`, so this PR does not introduce it.
   - It should not block. Owner: QA.

## Evidence checked

- **Jar and port, re-run:** `star-residue` pair, BLOSUM62 and BLOSUM50 at 10.0/0.5.
- **Cross-check sweep, re-run:**
  - `star-residue` AGREE ×4 (44/44/44/58, all three implementations)
  - `gapped-input` DECLARED_DEVIATION ×4
  - `nonstandard-residues` AGREE ×4 (132/132/132/165)
- **Test suite:** 465 passed, including the golden rows for these cases.
