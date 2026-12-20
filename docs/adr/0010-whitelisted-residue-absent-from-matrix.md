# 0010. A whitelisted residue absent from the matrix scores 0.0

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | drafted by Claude from Q-11
Resolves: Q-11
Amends: 0004 (undefined pairs), 0007 (which residues are accepted)
Stories: JA-05, JA-06

## Context

The original's `jaligner.util.SequenceParser` whitelist accepts
`ABCDEFGHIKLMNPQRSTUVWYZX-*`. BLOSUM62 and BLOSUM50 define rows and columns
for every one of those except `U` (selenocysteine) and `-`. `-` is already
decided by ADR 0008.

`jaligner.matrix.MatrixLoader` (line 118) builds
`new float[Matrix.SIZE][Matrix.SIZE]` with `Matrix.SIZE = 127`, and fills only
the pairs the matrix file lists. Java zero-initialises arrays, so in the
original `U` scores **0.0 against every residue, including itself**.

ADR 0004 says an undefined pair raises `UndefinedResiduePairError`, and ADR 0007
says a residue is accepted only when the matrix defines it. Read literally, the
port would raise on `U`. That contradicts stories JA-05 and JA-06 and the
captured `corpus/nonstandard-residues` golden master (132.0 under BLOSUM62,
165.0 under BLOSUM50), and would add a third declared deviation.

## Evidence

- Golden master, `corpus/nonstandard-residues/expected/`: 132.0 (BLOSUM62, all
  three gap settings) and 165.0 (BLOSUM50).
- EMBOSS `water` 6.6.0.0, whose `EBLOSUM62` also has no `U` row
  (`/usr/share/EMBOSS/data/EBLOSUM62`), gives the **same** scores on all four
  rows (`docs/cross-check-report.md`). The independent witness agrees with the
  original.

## Options

See Q-11 in `docs/questions/alignment-core-questions.md`: (1) follow ADRs
0004/0007 and declare a third deviation; (2) follow the original and score the
residue 0.0; (3) another rule, such as allowing only `U:U`.

## Decision

**Option 2, ruled by the Product Owner on 2026-12-20.**

A residue that the original's whitelist accepts, but the selected scoring
matrix does not define, scores **0.0** against every residue, itself included,
exactly as the original's zero-initialised array does.

- This applies only to residues the original accepts. `J` and `O` are still
  rejected (ADR 0007), and `-` is still rejected (ADR 0008).
- For BLOSUM62 and BLOSUM50 the only such residue is `U`.
- `UndefinedResiduePairError` (ADR 0004) remains for residues the original
  would itself reject; it is no longer raised for a whitelisted residue.

## Consequences

**Port:** `corpus/nonstandard-residues` must reproduce 132.0 and 165.0 exactly.
No new declared deviation; the deviations table stays at two.

**Makes easy:** the port matches both the original and the independent
witness on this case, and the stories and golden master stand unchanged.

**Makes hard:** the silent-zero behaviour that ADR 0008 removed for `-` is kept
for `U`. A `U` in a protein scores neutrally against everything, which is not
biologically meaningful. The behaviour is now documented and tested rather
than accidental.

**Must revisit if:** the bioinformaticians need selenocysteine scored
meaningfully, or a matrix that defines `U` is adopted as a default.

## Numerical impact

**None against the original.** It preserves the captured scores. The change is
relative to a literal reading of ADRs 0004 and 0007, which the port never
shipped.
