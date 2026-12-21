# Review: JA-08 (round 2)

Verdict: CHANGES REQUIRED

## Round-1 findings

1. **"Above the documented maximum, a clear error" is not implemented: NOT RESOLVED. Blocked on the Product Owner.**
   - Q-07 is still open (`docs/questions/alignment-core-questions.md:6`).
   - `tests/unit/test_limits.py` is unchanged and still states the omission honestly.
   - Nothing for the author to do until the ruling.

2. **Q-07 settled in code without an ADR: NOT RESOLVED. Partly actionable now.**
   - `core/matrix.py:121-125` still uses `array("l")`, with the comment admitting the difference from Java's `short`.
   - The ADR waits on the Q-07 ruling.
   - But my Verify step also required the interim step: list the port's current behaviour above each Q-07 threshold as an open deviation in `docs/adr/README.md`. That does not need the ruling, and it is not done. README "Open questions still without an ADR" mentions Q-07 but not that the port already behaves differently (no wraparound; different memory ceiling).

## Blocking

1. **The cap is missing.**
   - Owner: Product Owner (the Q-07 ruling), then dev (ADR, implementation, test).
   - Verify: a test aligns sequences above the cap and asserts an error naming the limit and both lengths.
2. **The undeclared difference is unlisted.**
   - Owner: story owner or architect, now; it does not need the ruling.
   - Verify: `docs/adr/README.md` lists the short-wraparound and `int`-index divergence as open and pending Q-07.

## Non-blocking

1. Round-1 non-blocking 1 is unchanged: the 0.5 s wall-clock threshold may be flaky.
2. Round-1 non-blocking 2 is unchanged: the ADR 0004/0005 performance figure is still optimistic.

## Evidence checked

- `long-2000` golden rows pass: 271.0, 50.0, 68, 1181.5.
- Cross-check AGREE ×4 in the re-run.
- `git diff 1ca4f79 HEAD` shows no change to `test_limits.py`, and only a docstring change to `core/matrix.py`.
