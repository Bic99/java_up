# Review: JA-08 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **The scenario "above the documented maximum, a clear error" is not implemented.** See `tests/unit/test_limits.py:1-5`.
   - The author was right not to invent a cap while Q-07 is open. That keeps the story open; it does not make it Done.
   - The Product Owner needs a Q-07 ruling, then an ADR that sets the cap, then an implementation and a test.
   - Verify: a test aligns sequences above the cap and asserts an error whose message contains the limit and both actual lengths.

2. **Q-07 has been partly settled in code without an ADR.** See `src/jaligner_py/core/matrix.py:118-121`.
   - The original stores gap sizes in `short`, which wraps above 32,767. Its `m*n` is an `int` that overflows above about 46,341 per side, and it uses 5 bytes per cell.
   - The port does none of these things. It uses `array("l")` (4 or 8 bytes) twice plus a bytearray, which is 9 bytes per cell on Windows and 17 on Linux, and it does not wrap.
   - The comment admits the difference and moves on. Q-07's options were: (1) reproduce, (2) raise above a documented maximum, (3) Hirschberg. The port has quietly taken a fourth path: run to completion with different results above the short threshold, and a different memory ceiling.
   - Q-07 is unanswered, and settling an unanswered question in code is grounds for rejection. Here it can be fixed once the ruling exists.
   - Verify: an ADR records which behaviour the port has above each Q-07 threshold, and the code matches it. Until the cap exists, this difference has to be listed as an open deviation in `docs/adr/README.md`.

## Non-blocking

1. The timing assertion is a 0.5 s wall-clock threshold (`tests/unit/test_limits.py:31-32`). On a loaded CI runner it can fail intermittently. My measurements were 0.013 s (dyadic penalties) and 0.031 s (non-dyadic), so loosen the threshold or mark the test.
2. Performance is below ADR 0004 and 0005's planning figure (about 1.1 s for 2000×2000). I measured 3.2 s with dyadic penalties and 8.5 s with non-dyadic ones (10.1/0.3), where every operation is rounded to float32. ADR 0005 says this blocks only when a workload is cited, and none is. The ADR's figure should still be corrected so the PO is not relying on a number the port does not achieve.

## Evidence checked

- **Golden:** `long-2000` at 271.0 (10/0.5) and 50.0 (12/2.0) as the story states, plus 68 (10/1.0) and 1181.5 (BLOSUM50). Strings match (`test_corpus_alignments`).
- **Cross-check:** `long-2000` is AGREE three ways at all four settings, in both the committed and the re-run report.
- **Extra jar probe:** `long-2000` at 10.1/0.3 gives 454.3035 from the jar and float32-identical 454.3034973144531 from the port, with identity 368, gaps 1195 and identical strings.
- **Java:** the allocation of `pointers` and the two size arrays at `m*n` (`SmithWatermanGotoh.java:91-107`) and the `(short)` casts (`:189`, `:198`), against `core/matrix.py:117-121`.
