# Review: JA-08 (round 3)

Verdict: APPROVED

Reviewed at `d4a2993`. The relevant commits since round 2 are `4c77f8f` (cap), `d46a140` (ADR 0012) and `ef09cbd` (story wording).

## Round-2 findings

1. **The cap was missing: RESOLVED.**
   - The Product Owner ruled Q-07, and ADR 0012 records it: 5,000 maximum, 160 realistic workload.
   - I tested 4,999, 5,000 and 5,001 residues as sequence A and as sequence B, through `align()`, `align_files()` and the CLI with `--json`. I also ran the CLI without `--json` with the long sequence as A.
     - 4,999 and 5,000 are accepted everywhere.
     - 5,001 raises `SequenceTooLongError` everywhere. The message gives the limit, both lengths and which sequence is over. The CLI exits 1.
   - Whitespace is not counted: files with trailing spaces and tabs on every line gave the same boundary.
   - **The check precedes DP allocation.** With a spy on `construct()`, it is never called above the cap. Peak memory was 0.05 to 0.16 MB at 5,001 residues.
   - Changing `>` to `>=`, or 5000 to 5001, makes a test fail.

2. **The undeclared storage difference was unlisted: RESOLVED by the ruling.**
   - My Verify step asked for an "open, pending Q-07" entry in the ADR index. Q-07 is now ruled, so that entry is no longer needed.
   - ADR 0012 records the `short` versus `array("l")` difference, and the cap makes it unreachable.

## ADR 0012's claims within the cap

**"The port and the original agree exactly": holds in every case I ran.** Score, identity, gaps, length and both aligned strings are equal in all nine:

| Input (BLOSUM62) | Open/extend | Score | Gaps |
|---|---|---|---|
| random, 5,000 x 5,000 | 10.0/0.5 | 526.0 | 2,561 |
| mutated copy, 5,000 x 5,000 | 10.0/0.5 | 16352.0 | 465 |
| mutated copy, 5,000 x 5,000 | 10.1/0.3 | 16377.567 | 469 |
| identical, 5,000 x 5,000 | 12.0/2.0 | 28867.0 | 0 |
| 5,000 x 120, one long gap | 1.0/0.0 | 697.0 | 4,880 |
| 120 x 5,000, one long gap | 1.0/0.0 | 697.0 | 4,880 |
| 5,000 x 120, one long gap | 10.0/0.01 | 639.16235 | 4,880 |
| 120 x 5,000, one long gap | 10.0/0.01 | 639.16235 | 4,880 |
| `W` x 5,000 against `WWW` | 10.0/0.5 | 33.0 | 0 |

**"None of the three failures can occur":**
- Wraparound and index overflow: true.
- Heap: true only with enough heap. The original fails at 5,000 x 5,000 with `-Xmx64m` and succeeds from `-Xmx128m` up.

## Blocking

None.

## Non-blocking

1. **ADR 0012 does not record how slow the port is at the cap. Owner: architect.**
   - A 5,000 x 5,000 alignment took the port 18 to 20 s, and 53 s with penalties 10.1/0.3, which need per-operation float32 rounding.
   - The jar took 0.7 s including JVM start on the random 10.0/0.5 pair.
   - The Product Owner should know this, although it is far from the 160-residue workload.
2. **"The size the tool is designed and timed for" is not yet true.** The timing test and its story scenario still use 120 x 120.
   - I timed 160 x 160 at about 27 ms, well inside the 0.5 s threshold, so there is no hidden failure.
   - Move the test and scenario to 160.
3. **The published timing figures are optimistic** (round-1 non-blocking 2).
   - The story says 120 x 120 is "a few ms" and ADR 0005 says "single-digit milliseconds". I measured 18 to 27 ms.
   - "Well under a second" still holds.
4. **ADR 0012 contradicts itself on deviations. Owner: architect.**
   - It says "no new declared deviation", and also that inputs the original would have aligned are now rejected. The jar does align 5,001 `W` against `WWW` (33.0).
   - The deviation is ruled and documented, so it is not silent. But the table in `docs/adr/README.md`, titled "Declared deviations from the original", omits it. List it there, or say that the table covers corpus cases only.
5. **Heap wording:** ADR 0012 should say "with at least 128 MB of heap" rather than that heap failure cannot occur.
6. The 0.5 s wall-clock threshold may still be flaky (round-1 non-blocking 1).

## Evidence checked

- **Jar against port:** the nine alignments above.
- **Cross-check sweep, re-run:** `long-2000` AGREE ×4 (271, 68, 50, 1181.5).
- **Story scenarios:** all four are exercised by `tests/unit/test_limits.py` with the story's numbers (271.0, 50.0; 5,001 and 60; 5,000 against `WWW` = 33.0).
- **Suite:** 465 passed.
