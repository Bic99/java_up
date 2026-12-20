# 0008. Gap and stop characters in input sequences

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-04
Related: 0007 (residue alphabet)

## Context

`SequenceParser.prepare()`'s whitelist admits both `-` and `*` as sequence
characters. A pre-gapped sequence — a row lifted from an existing multiple
alignment — therefore passes validation untouched, and the gap character is
carried into the alignment and scored as though it were a residue.

The two characters behave quite differently, and the difference decides this ADR.

### `-` is not in the scoring matrix

`BLOSUM62`'s header is:

```
A R N D C Q E G H I L K M F P S T W Y V B Z X *
```

`-` is absent. `MatrixLoader` allocates `float[127][127]` and populates only the
pairs the file defines, so `scores['-'][x]` is the array's default **0.0** for
every `x`. A gap character scores as a perfectly neutral match against any
residue.

Observed, `ACD-FGHIK` against `ACDEFGHIKLMNPQRSTVWY`:

```
SCORE=48.0    A1=ACD-FGHIK
```

Verified arithmetic: `A:4 + C:9 + D:6 + (-):0 + F:6 + G:6 + H:8 + I:4 + K:5 = 48`.
The dash contributes exactly nothing, neither reward nor penalty, and the
aligner treats the position as free.

### `*` *is* in the scoring matrix

`*` appears in the header, with `*:* = 1` and `*:E = -4`.

Observed, `ACD*FGHIK` against the same target:

```
SCORE=44.0
```

Verified arithmetic: `4 + 9 + 6 + (-4) + 6 + 6 + 8 + 4 + 5 = 44`. The stop
codon is scored from a real matrix value, as intended.

So `*` is a legitimate, matrix-defined character behaving correctly. `-` is a
formatting artefact that the parser mistakes for data.

## Why this matters more than it looks

Feeding an aligned row into a pairwise aligner is an ordinary mistake — it is
one copy-paste from a Jalview window. The result is not an error, not a
warning, and not obviously wrong: it is a plausible-looking score that is too
high, because every gap position scored zero instead of being penalised. In a
ranking of candidate variants, the sequence with the most formatting artefacts
rises.

## Options

**Option 1 — reproduce exactly.** Accept `-`, score it 0.0.
Cost: ships a silent scoring error. Faithful, and wrong.

**Option 2 — reject `-` in input sequences.**
Cost: one golden-master case becomes a declared deviation. A caller who
genuinely wants to align a gapped row must strip the gaps themselves, which is
one line and makes their intent explicit.

**Option 3 — strip `-` silently and align the ungapped residues.**
Cost: the input the user supplied and the alignment the tool reports no longer
correspond. Column positions shift without explanation. This is the worst of
the three: it produces a *correct* score for a sequence the user did not
knowingly submit.

## Decision

Split by character, because they are different problems:

| character | decision | rationale |
|---|---|---|
| `-` | **Reject** — `GapCharacterInInputError` | not scorable; the matrix has no entry and 0.0 is an accident of array initialisation, not a value |
| `*` | **Accept** — score from the matrix, as the original does | legitimately denotes a stop codon and is properly defined in BLOSUM62 |

The exception for `-` names the character's position and says what to do about
it: strip gap characters if the input came from an existing alignment.

If the matrix in use *does* define `-` (a user-supplied matrix might), the port
accepts it and scores it from that definition. The objection is to scoring an
undefined character as zero, not to the character itself.

`corpus/gapped-input` must be added as a new case and flagged as an expected
deviation, referencing this ADR. `corpus/nonstandard-residues` already covers
`*` and keeps its legacy reference value.

> **Erratum (2026-12-20).** The sentence above, that `corpus/nonstandard-residues`
> "already covers `*`", is false. That case contains X, B, Z and U and no `*`
> (132.0 and 165.0 are scores for those). `*` is covered by `corpus/star-residue`
> (`ACD*FGHIK` against `ACDEFGHIKLMNPQRSTVWY`, 44.0 at BLOSUM62 10.0/0.5), added
> after review JA-05 rounds 1 and 2 (`docs/reviews/JA-05-review-1.md`,
> `docs/reviews/JA-05-review-2.md`). The decision above is unchanged.

## Consequences

**Makes easy:** a whole class of silent, plausible-looking wrong answers becomes
impossible. This is the kind of defect that is nearly undetectable in review and
obvious in retrospect.

**Makes hard:** a second declared deviation, on top of ADR 0006. The golden
master now has two documented exceptions. That is close to the limit of what
can be called a faithful port — a third should prompt a conversation about
whether the project is still a port at all.

**Generalises to:** the underlying defect is that `MatrixLoader` cannot
distinguish "defined as 0.0" from "never defined". The port's matrix
representation (ADR 0004) should make that distinction explicit — a sparse
mapping that raises on a missing pair, rather than a dense array with a
zero default. Flagged here so ADR 0004 picks it up.

## Numerical impact

**No change to any score for input the original handled correctly**, `*`
included. Input containing `-` previously produced a silently inflated score
and now raises instead.
