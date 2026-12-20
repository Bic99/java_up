# 0002. Affine gap penalty convention

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-01
Supersedes: nothing

## Context

`jaligner.SmithWatermanGotoh` contains a direct contradiction between its class
Javadoc and its implementation.

The Javadoc states the horizontal-gap recurrence as:

```
E(i, j) = max{ E(i, j-1) + Ws , V(i, j-1) + Wg + Ws }
```

which charges `open + extend` to open a gap of length 1. The code in
`construct()` does something different:

```java
h1 = h - e;             // extend an existing gap
h2 = v[j - 1] - o;      // open a new gap: 'o' only, no '- e'
v[j] = maximum(f, g[j], h, 0);
```

One of the two is authoritative and we must choose which the port follows,
before any scoring code is written.

### Evidence

Measured by compiling the legacy core (`harness/build_legacy.sh`) and driving
`SmithWatermanGotoh.align()` directly. 40-residue self-alignment with a
deletion at offset 20, BLOSUM62, open 10.0, extend 0.5:

| case | score | drop from 232.0 | residues lost | implied gap cost |
|---|---|---|---|---|
| identical | 232.0 | — | — | — |
| gap of 1 | 218.0 | 14.0 | 4 (A:A) | **10.0** |
| gap of 2 | 208.5 | 23.5 | 13 (A,C) | 10.5 |
| gap of 3 | 202.0 | 30.0 | 19 (A,C,D) | 11.0 |
| gap of 5 | 190.0 | 42.0 | 30 (A,C,D,E,F) | 12.0 |

Self-scores read from `src/jaligner/matrix/matrices/BLOSUM62`:
`A:A=4, C:C=9, D:D=6, E:E=5, F:F=6`.

A length-1 gap costs exactly the open penalty. The fitted formula is:

```
gap penalty (length L) = open + (L - 1) x extend
```

### Independent cross-check

Three implementations, by three unrelated authors, at matched penalties
(BLOSUM62, open 10, extend 1):

| case | JAligner | Biopython 1.89 | parasail 1.3.4 | agree |
|---|---|---|---|---|
| identical | 232.0 | 232.0 | 232 | yes |
| substitution | 225.0 | 225.0 | 225 | yes |
| gap of 1 | 218.0 | 218.0 | 218 | yes |
| gap of 2 | 208.0 | 208.0 | 208 | yes |
| gap of 3 | 201.0 | 201.0 | 201 | yes |
| gap of 5 | 188.0 | 188.0 | 188 | yes |

Unanimous. A further detail worth noting: at extend 0.5 parasail still returned
218 for the length-1 gap, identical to its result at extend 1.0. The extend
penalty has no effect on a length-1 gap in any of the three — which is the
cleanest possible confirmation that opening does not include an extend.

> **Still outstanding:** EMBOSS `water` was not installable in the environment
> where this was measured. It remains the fourth witness named in the
> Definition of Done. Run `harness/crosscheck_sweep.sh` once EMBOSS is present
> and append its column. Three-way unanimity makes a contrary EMBOSS result
> unlikely, but "unlikely" is not "checked".

## Options

**Option 1 — follow the code.** `open + (L-1) x extend`.
Cost: none. Matches all three reference implementations and the installed jar,
so the golden master passes unchanged. Requires accepting that the shipped
documentation is defective.

**Option 2 — follow the Javadoc.** `open + L x extend`.
Cost: every gap-containing score shifts by the extend penalty. The golden
master would have to be recaptured against a *corrected* jar that does not
exist, so there would be no reference implementation to test against. It would
also put the port at odds with Biopython, parasail and any downstream
comparison a scientist might make.

**Option 3 — make it configurable.** Expose both conventions via an enum,
defaulting to Option 1.
Cost: doubles the test matrix, and invites a caller to pick the wrong one.
Defensible only if real inputs arrive from a tool using the other convention,
which nothing so far suggests.

## Decision

**Option 1.** The port implements `open + (L-1) x extend`, matching the code.

The Javadoc is recorded as defective. The port's own docstring will state the
formula correctly and note the discrepancy in the original, so that nobody
reading both is misled.

## Consequences

**Makes easy:** golden-master equivalence is achievable with no adjustment;
results are directly comparable with Biopython, parasail and EMBOSS output that
scientists may already hold.

**Makes hard:** nothing identified.

**Must revisit if:** the outstanding EMBOSS check disagrees. That would not
change this decision — the port must still match the jar — but it would make
the divergence a reportable finding rather than a closed question, and the port
would need a documented note about comparing its scores with EMBOSS output.

**Guard:** `tests/golden/` must contain an explicit assertion that a length-1
gap costs exactly the open penalty, with no extend component. Without it, a
future refactor can silently drift towards the documented formula and every
gap-containing score moves by half a point.

## Numerical impact

**Yes — this decision governs every gap-containing score in the tool.** It is
the reason this ADR must be accepted before implementation begins.

Under the chosen option the port reproduces the legacy jar exactly, so the
*observable* impact relative to the original is nil. The impact of choosing
wrongly would be a half-point error on every alignment containing a gap, which
is small enough to pass casual review and large enough to change a ranking of
candidate variants.
