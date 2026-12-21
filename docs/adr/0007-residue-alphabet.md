# 0007. Residue alphabet — handling of J and O

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted** (amended by [0010](0010-whitelisted-residue-absent-from-matrix.md))
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-03

## Context

`SequenceParser.prepare()` validates each character against an explicit
whitelist:

```
A B C D E F G H I K L M N P Q R S T U V W Y Z X - *
```

`J` and `O` are absent. Observed:

```
SequenceParserException: Invalid sequence character: 'J'
SequenceParserException: Invalid sequence character: 'O'
```

Both are legitimate in current usage:

- **`J`** — the Leu/Ile ambiguity code, used where mass spectrometry cannot
  distinguish the two isobaric residues. Directly relevant to peptide mapping.
- **`O`** — pyrrolysine, the 22nd proteinogenic amino acid.

Neither was in common circulation when this whitelist was written in 2003.
`U` (selenocysteine) *is* accepted, which suggests the list was meant to be
current and has simply aged.

This is a **product question, not a technical one**. The technical answer is
easy; what matters is whether sequences reaching this tool will ever carry
these characters, and what should happen when they do.

## Options

**Option 1 — reproduce the rejection exactly.**
Cost: the port rejects valid modern data on day one. If any upstream system
emits `J`, this is a defect shipped deliberately.

**Option 2 — accept both, scoring from the matrix where defined, else as `X`.**
Cost: the behaviour now depends on which matrix is loaded, which is a subtle
thing to explain and to test. Silently treating an unknown residue as `X` also
means a typo that happens to be a letter scores as "any residue" rather than
failing.

**Option 3 — accept only when the loaded matrix defines them.**
Cost: the same input succeeds or fails depending on the matrix, which is
surprising — but it is surprising in the *safe* direction: nothing is ever
silently scored by a substituted value.

## Decision

**Option 3**, with a caveat. The port accepts `J` and `O` when, and only when,
the loaded scoring matrix defines a row and column for them. Otherwise it
raises `UnknownResidueError` naming the character, its position, and the matrix
that lacks it.

Rationale: a residue the matrix cannot score is not scorable, and quietly
substituting `X` invents a number. The error message is actionable — it tells
the user precisely which matrix to change.

**However:** this is the one decision in this set that genuinely turns on
information the agents do not have. The two bioinformaticians who brought the
30 legacy tools across will know whether `J` ever appears in real input. If the
answer is "never", Option 1 is cheaper and strictly more faithful, and this ADR
should be superseded.

## Consequences

**Makes easy:** correct handling of modern sequence data without inventing
scores.

**Makes hard:** the valid alphabet becomes matrix-dependent rather than fixed,
so tests must cover at least one matrix with and one without the characters.
Golden-master cases using `J` or `O` have no legacy reference value at all —
the jar simply refuses them — so they can only be tested against the port's own
specified behaviour.

**Note:** `corpus/nonstandard-residues` currently exercises `X B Z U`, all of
which the original accepts. A `J`/`O` case must be added as a new corpus entry
flagged as having no legacy reference.

## Numerical impact

**No change to any score the original could compute.** Inputs the original
rejected may now be accepted, but only where the matrix supplies a real value,
so no score is invented.
