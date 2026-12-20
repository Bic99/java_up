# 0012. Maximum sequence length: 5,000 residues

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | drafted by Claude from Q-07
Resolves: Q-07
Stories: JA-08
Related: 0005 (no NumPy; pure-Python performance)

## Context

`jaligner.SmithWatermanGotoh` allocates three `m x n` arrays per alignment
(`byte[] pointers`, `short[] sizesOfVerticalGaps`, `short[] sizesOfHorizontalGaps`).
Q-07 records three undocumented limits that follow:

| limit | threshold | original's failure |
|---|---|---|
| `short` gap size | gap longer than 32,767 | silent wraparound, wrong score |
| `int` index `m * n` | both sequences about 46,341 | integer overflow, negative array size |
| heap at 5 bytes/cell | 20,000 x 20,000 failed with `-Xmx1g`; 5,000 x 5,000 succeeded (623.5) | `OutOfMemoryError` |

The port stores gap sizes in `array("l")`, not `short`, so it does not wrap and
has a different memory ceiling (review JA-08 round 1, blocking 2). With no cap,
the port and the original behave differently above 32,767.

Q-07's options: (1) reproduce the limits, including the wraparound; (2) raise
a clear error above a documented maximum; (3) Hirschberg linear-space
traceback, which the register advised against as a different project.

The Product Owner gave the realistic workload as **160 residues**. A hard cap at
160 would have rejected `corpus/long-2000`, made it a third declared deviation,
and rejected inputs the original handles correctly.

## Decision

**Option 2, ruled by the Product Owner on 2026-12-20.**

- **Realistic workload: 160 residues per sequence.** Recorded as the size the
  tool is designed and timed for.
- **Maximum: 5,000 residues per sequence.** `align()`, `align_files()` and the
  CLI raise `SequenceTooLongError` (a `SequenceError`) when either prepared
  sequence is longer than 5,000 residues. 5,000 itself is accepted.
- The error message names the limit and both actual lengths, and which
  sequence is over.
- The check happens after the input is prepared (whitespace removed, as
  `SequenceParser.prepare()` does), and before any DP arrays are allocated.

Below the cap, none of the original's three failures can occur: no gap can
exceed 5,000 (far below 32,767), `m * n` is at most 25,000,000 (far below
`int` overflow), and 5,000 x 5,000 is the size the original was measured to
complete. So **within the cap the port and the original agree exactly**, and the
port's `array("l")` storage is not a behavioural difference.

## Consequences

**Port:** add the length check and `SequenceTooLongError`; with `--json` it is
reported as `{"error": "SequenceTooLongError", ...}`. `corpus/long-2000`
(2,000 x 2,000) stays inside the cap and keeps its golden-master scores. No
new declared deviation; the deviations table stays at two.

**Above the cap:** inputs the original would still have aligned (5,001 to
roughly 14,000 residues, depending on heap) are now rejected. This is a
deliberate, documented, loud limit, not a silent difference, and it is
31 times the realistic workload.

**Makes easy:** a clear error instead of a wraparound, an overflow or an
out-of-memory failure; the `short`-versus-`array("l")` difference needs no
further record.

**Makes hard:** anyone with sequences above 5,000 residues needs a new ruling
(and probably Option 3, which is a separate project).

**Must revisit if:** the bioinformaticians' realistic maximum grows past a few
thousand residues.

## Numerical impact

**None within the cap.** Every corpus case is at most 2,000 residues and keeps
its captured value.
