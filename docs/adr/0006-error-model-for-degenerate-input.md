# 0006. Error model for degenerate input

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-02

## Context

`jaligner.util.SequenceParser.parse(String)` guards against an empty sequence,
but the `File` overload does not reach that guard. An empty FASTA record
therefore flows into `SmithWatermanGotoh.construct()`, which initialises
`g[0] = Float.NEGATIVE_INFINITY` and never assigns the traceback cell.

Observed, aligning an empty record against a 20-residue sequence:

```
SCORE=-Infinity
IDENTITY=0
GAPS=0
LEN=0
A1=
A2=
```

No exception is raised. The caller receives a float that survives arithmetic,
propagates through any aggregation, and corrupts a report silently. A
`-Infinity` in a column of alignment scores will quietly become the minimum of
any ranking it enters.

An empty file is not an exotic input. It is what you get from a failed export,
a truncated download, or a `touch` that was meant to be a `cat`.

## Options

**Option 1 — reproduce `-Infinity` exactly.**
Cost: perfect golden-master equivalence, but the port ships a known trap. Every
downstream consumer inherits the obligation to check for it, and most will not.

**Option 2 — raise an exception for degenerate input.**
Cost: one golden-master case stops matching, and the harness must be told that
this is intentional rather than a defect. In exchange the failure is loud,
immediate, and attributable.

**Option 3 — return `-inf` with a warning.**
Cost: warnings are routinely suppressed in pipelines and invisible in a
notebook. It pays the cost of Option 2 without buying the benefit — the bad
value still escapes.

## Decision

**Option 2.** The port raises on degenerate input:

| input | behaviour |
|---|---|
| empty sequence (either side) | `EmptySequenceError`, a subclass of `ValueError` |
| whitespace-only record | same — it reduces to empty after parsing |
| length-1 sequence | **no error.** This aligns legitimately in the original and must keep doing so |

The exception message names which of the two sequences was empty and the file
it came from, because "sequence is empty" without a filename is useless at the
bottom of a batch log.

`corpus/empty-a` is marked in its `meta.json` as an **expected deviation**, with
this ADR referenced. `harness/compare.py` must treat a declared expected
deviation as satisfied by the documented exception rather than reporting
`PORT_DIVERGES` — otherwise the cross-check report shows a permanent red row
and everyone learns to ignore it.

## Consequences

**Makes easy:** failures surface at the point of cause. A caller who passes a
truncated file learns immediately, by filename.

**Makes hard:** the golden master is no longer a pure identity relation. There
is now one documented exception to "the port reproduces the jar", and the
harness needs the machinery to express that. This is a real cost and the reason
Option 1 is defensible — but a port that faithfully reproduces a silent
data-corruption bug is not a port anyone should want.

**Precedent set:** this is the first declared deviation. The bar for adding
more must stay high, and each one needs its own ADR. Two or three are a
considered engineering position; a dozen means the port has quietly become a
rewrite and the golden master no longer means anything.

**Must revisit if:** anything upstream in the biologics pipeline actually relies
on receiving `-Infinity` rather than an error. Unlikely, but the two
bioinformaticians are the people who would know.

## Numerical impact

**Yes, but confined to one declared case.** No score changes for any input the
original handled meaningfully. One input that previously produced `-Infinity`
now produces an exception instead.
