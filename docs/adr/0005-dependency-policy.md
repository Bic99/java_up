# 0005. Dependency policy

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Related: 0004 (matrix representation)

## Context

`CLAUDE.md` requires an ADR before any dependency is added, and singles out
NumPy as needing justification. The reasoning given there is that premature
vectorisation hides scoring bugs — a vectorised wavefront implementation is
much harder to compare line-by-line against the Java, which is the whole basis
of acceptance.

Against that sits the obvious worry: is pure Python fast enough? Smith-Waterman
is O(mn) with a genuine loop-carried dependency, which is exactly the shape that
Python is worst at and NumPy cannot trivially fix.

This decision was made from measurement, not instinct.

## Measurement

A pure-Python Gotoh loop, structured like the Java (`-O`-free CPython 3.13,
two cores, no GPU):

| sequences | cells | time | rate |
|---|---|---|---|
| 200 x 200 | 40,000 | 0.01 s | 5.3M cells/s |
| 500 x 500 | 250,000 | 0.05 s | 5.2M cells/s |
| 1000 x 1000 | 1,000,000 | 0.20 s | 5.0M cells/s |
| 2000 x 2000 | 4,000,000 | 1.10 s | 3.6M cells/s |

The legacy Java on the same 2000x2000 input, with the real BLOSUM62 matrix,
took **0.296 s wall clock including JVM startup**. So Java is roughly 4x faster
end to end, and pure Python takes about a second on the largest case in the
corpus.

Put against the actual workload — antibody variable domains, roughly 120
residues, about 14,400 cells — a pure-Python alignment is **single-digit
milliseconds**. A screening run of ten thousand such pairs is well under a
minute.

> The timing harness was a simplified loop with a flat +4/-1 substitution
> function, not a faithful port. It measures the *shape* of the computation
> (loop overhead, arithmetic, comparisons per cell), which is what this
> decision turns on. It is not evidence about correctness and was not used as
> such.

## Options

**Option 1 — pure standard library.**
Cost: roughly 4x slower than the Java. Irrelevant at the real sequence lengths;
noticeable only above a few thousand residues, which ADR 0007/Q-07 suggests is
outside the intended use.

**Option 2 — NumPy for the DP matrix.**
Cost: the loop-carried dependency means naive vectorisation is impossible. A
correct NumPy version needs an anti-diagonal wavefront, which reorders the
computation, obscures the correspondence with the Java, and makes a line-by-line
review of the recurrence effectively impossible. It would also not obviously be
faster at 120 residues, where per-call array overhead dominates.

**Option 3 — pure stdlib now, with a documented path to a native extension.**
Keep the reference implementation readable and provably equivalent; if a real
performance need appears, add a C or Rust extension *behind the same
golden-master tests*, so equivalence is proven rather than hoped for.

## Decision

**Option 3.** The port depends on the Python standard library alone at runtime.

| purpose | allowed |
|---|---|
| runtime | **stdlib only** |
| testing | `pytest`, plus `biopython` and `parasail` as cross-check witnesses |
| linting | `ruff`, `mypy` |

`biopython` and `parasail` are test-only and must never be imported from
`src/jaligner_py/`. They are independent witnesses (see ADR 0002), not
libraries the port builds on — importing Biopython's aligner into the port
would make the cross-check circular and worthless.

NumPy is **not** adopted. If performance ever becomes a real constraint, the
route is a native extension validated against the existing golden master, as a
separate story with its own ADR — not a vectorisation of the reference
implementation.

## Consequences

**Makes easy:** the Python reads as a line-by-line translation of the Java, so
the reviewer agent can walk the recurrence and compare it directly against the
original. Installation is trivial, which matters for a tool that two
bioinformaticians and several scientists will install themselves. No wheel
availability problems, no ABI pinning, no NumPy major-version churn.

**Makes hard:** sequences beyond a few thousand residues are slower than the
Java. Given ADR 0007's note that the realistic ceiling is roughly 120 residues,
this is theoretical. Confirm with the bioinformaticians before relying on it.

**Must revisit if:** a real workload appears with long sequences in bulk —
whole-protein or nucleotide alignment rather than variable domains. Then
Option 3's second half applies: a native extension, behind the same tests.

**Note for the reviewer:** "this would be faster with NumPy" is not a blocking
finding against this ADR. "This is measurably too slow for workload X" is, and
should cite the workload.

## Numerical impact

**None.** This decision concerns implementation only. It does, however, protect
numerical equivalence: the chief argument for stdlib is that a readable
translation can be proven equivalent, and a wavefront cannot easily be.
