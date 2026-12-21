# Architecture Decision Records

Format: see `.claude/agents/ba-architect.md`.

| ADR | Title | Status | Resolves | Numerical impact |
|---|---|---|---|---|
| [0001](0001-package-layout.md) | Package layout and public API | **Accepted** | Q-08 | No |
| [0002](0002-affine-gap-penalty-convention.md) | Affine gap penalty convention | **Accepted** | Q-01 | **Yes — every gap-containing score** |
| [0003](0003-traceback-tie-breaking.md) | Traceback tie-breaking | **Accepted** | Q-06 | No (alignments, not scores) |
| [0004](0004-scoring-matrix-representation.md) | Scoring matrix representation | **Accepted** | part of Q-04 | Yes, via 0008 |
| [0005](0005-dependency-policy.md) | Dependency policy | **Accepted** | — | No |
| [0006](0006-error-model-for-degenerate-input.md) | Error model for degenerate input | **Accepted** | Q-02 | Yes, one declared deviation |
| [0007](0007-residue-alphabet.md) | Residue alphabet — J and O | **Accepted** | Q-03 | No |
| [0008](0008-gap-and-stop-characters-in-input.md) | Gap and stop characters in input | **Accepted** | Q-04 | Yes, one declared deviation |
| [0009](0009-emboss-length-1-alignment-witness-defect.md) | EMBOSS water misreports length-1 alignments (witness defect) | **Accepted** | Q-10 | No on the port; changes cross-check verdicts only. Not a deviation |
| [0010](0010-whitelisted-residue-absent-from-matrix.md) | Whitelisted residue absent from the matrix scores 0.0 (`U`) | **Accepted** | Q-11 | No against the original; amends 0004 and 0007 |
| [0011](0011-core-dependencies-and-align-matrix-loading.md) | `core/` may import `errors.py`; `align()` may load its matrix | **Accepted** | review JA-01 r1 | No; amends 0001 |
| [0012](0012-maximum-sequence-length.md) | Maximum sequence length: 5,000 residues | **Accepted** | Q-07 | None within the cap; above it, one declared deviation |

The full set of six required by `CLAUDE.md` is now drafted, plus 0007 and 0008
which arose from the register.

**All twelve are Accepted as of 2026-12-20.** Sprint 2 may build against
the whole set. 0009 (Option 3)
concerns the EMBOSS cross-check, not the port, and is deliberately absent from
the deviations table below. Any further decision needs a new ADR; none of these may be changed
in passing by an implementing agent.

## Declared deviations from the original

| case | deviation | ADR |
|---|---|---|
| `corpus/empty-a` | raises `EmptySequenceError` instead of returning `-Infinity` | 0006 |
| `corpus/gapped-input` | raises `GapCharacterInInputError` instead of scoring `-` as 0.0 | 0008 |
| any sequence over 5,000 residues (no corpus case) | raises `SequenceTooLongError`; the original aligns it until its heap or index limits | 0012 |

Three. The first two change the result for a corpus case. The third is a size
limit the Product Owner ruled on (Q-07); it changes no result at or below 5,000
residues. It was first recorded as "no new deviation" and corrected after review
JA-08 round 3 (see ADR 0012, Errata).

That is about the limit of what can honestly be called a faithful port. Each
further deviation needs its own ADR and a conversation about whether this is
still a port at all.

## Open questions still without an ADR

Q-05 (lowercase silently uppercased — reproduce, but confirm nothing upstream
relies on case) is a question for the two bioinformaticians rather than a
design decision. Q-07 is ruled by ADR 0012.
