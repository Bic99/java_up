# 0004. Scoring matrix representation and loading

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted** (amended by [0010](0010-whitelisted-residue-absent-from-matrix.md))
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: part of Q-04 (forwarded from ADR 0008)
Related: 0007 (residue alphabet), 0008 (gap and stop characters)

## Context

`jaligner.matrix.MatrixLoader` allocates a dense array indexed by raw character
code:

```java
float[][] scores = new float[Matrix.SIZE][Matrix.SIZE];   // SIZE = 127
...
scores[acid][acids[i]] = ...
```

This has three consequences, all of them defects rather than design.

### 1. "Defined as zero" is indistinguishable from "never defined"

A `float[127][127]` initialises to `0.0`. Any residue pair the matrix file does
not define therefore scores `0.0` — a perfectly neutral match — rather than
raising. This is the root cause of the `-` problem ruled on in ADR 0008: `-` is
absent from BLOSUM62's header, so it scores `0.0` against every residue and the
aligner treats the position as free.

Measured: `ACD-FGHIK` against `ACDEFGHIKLMNPQRSTVWY` scores `48.0`, which is
exactly `A:4 + C:9 + D:6 + (-):0 + F:6 + G:6 + H:8 + I:4 + K:5`. The dash
contributes nothing in either direction.

By contrast `*` **is** in the header (`*:* = 1`, `*:E = -4`), and
`ACD*FGHIK` scores `44.0` = `4 + 9 + 6 + (-4) + 6 + 6 + 8 + 4 + 5`. Correct
behaviour, from a real value.

The array cannot tell these two situations apart. Nor can anyone reading its
output.

### 2. A character above 126 throws an unhelpful exception

Indexing by raw `char` means any character outside the array bounds — an
accented letter, a non-ASCII byte from a mis-encoded file — produces
`ArrayIndexOutOfBoundsException` from deep inside the scoring loop, naming
nothing useful.

In practice `SequenceParser` validates before this point, so the path is
currently unreachable from the CLI. It is reachable from the library API, which
is how this port will mostly be used.

### 3. Memory is wasted but irrelevant

16,129 floats per matrix, of which ~600 are meaningful. At 64 KB per matrix this
costs nothing and is not a reason to change anything. Noted only so nobody
cites it as one.

## Options

**Option 1 — reproduce the dense array.**
Cost: inherits the zero-default defect, which ADR 0008 has already ruled must
not reach the user for `-`. Would require special-casing `-` in the parser while
leaving every other undefined pair silently scored as `0.0`. Treats the symptom.

**Option 2 — sparse mapping that raises on an undefined pair.**
A `dict[tuple[str, str], float]` or equivalent, with an explicit lookup that
raises `UndefinedResiduePairError` naming both residues and the matrix.
Cost: a dict lookup per cell instead of an array index. See *Performance* below.

**Option 3 — dense array plus a parallel "defined" bitmap.**
Cost: array-index speed with correct semantics, but two structures to keep in
step, which is a bug waiting to happen.

## Decision

**Option 2.** The port loads matrices into a sparse mapping and raises on an
undefined residue pair, naming both residues and the matrix file.

This makes ADR 0008's ruling fall out as a consequence rather than a
special case: `-` is rejected because BLOSUM62 does not define it, not because
the parser keeps a list of forbidden characters. If a user supplies a matrix
that *does* define `-`, it works, which is the behaviour ADR 0008 asked for.
It also gives ADR 0007 its mechanism for `J` and `O` for free.

Loading must preserve the original's file-format tolerance exactly — comment
lines, flexible whitespace, and asymmetric matrices (where `scores[a][b]` and
`scores[b][a]` differ) are all accepted by the original and must stay accepted.
The bundled matrices are copied verbatim from
`src/jaligner/matrix/matrices/` and are **not** regenerated, reformatted or
"tidied".

### Performance

Measured on this workload (see ADR 0005): a pure-Python inner loop runs at
roughly 3.6M cells/second, so a 2000x2000 alignment takes about 1.1 seconds.
A dict lookup per cell is a constant factor on top of that, and the realistic
workload — antibody variable domains of roughly 120 residues — is about 14,400
cells, or single-digit milliseconds either way.

For the hot path the loader additionally materialises a small dense
`list[list[float]]` indexed by a compact residue ordinal, built *after*
validation so that every entry in it is known-defined. Undefined pairs are
caught at sequence-validation time, once per alignment, not once per cell. This
gets array-index speed without the zero-default defect, and unlike Option 3 the
two structures cannot drift, because the dense one is derived from the sparse
one at load.

## Consequences

**Makes easy:** undefined pairs become loud and attributable. ADRs 0007 and
0008 both reduce to "is this pair in the matrix?", which is one rule instead of
three lists.

**Makes hard:** two representations exist (sparse for truth, dense for speed).
The derivation must be a single function with a test asserting they agree on
every defined pair, or this becomes Option 3 with extra steps.

**Must revisit if:** profiling shows the per-alignment validation pass is itself
hot for very short sequences run in bulk — plausible for a screening workload
of thousands of short peptides. Measure before changing anything.

## Numerical impact

**No change to any score the original computed from a defined pair.** Pairs the
original silently scored as `0.0` because they were undefined now raise. Per
ADR 0008, `corpus/gapped-input` is the declared deviation covering this.
