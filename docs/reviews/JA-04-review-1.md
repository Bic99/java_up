# Review: JA-04 (round 1)

Verdict: CHANGES REQUIRED

## Blocking

1. **The scenario "the harness records this as intentional" passes only by accident.**
   - Where: `corpus/empty-a/meta.json` (no expected-deviation marker at all), and `harness/compare.py:237-238` (no declared-deviation verdict).
   - ADR 0006 requires `corpus/empty-a` to be marked in `meta.json` as an expected deviation, and requires `compare.py` to treat that row as satisfied by the documented exception.
   - Neither exists. The four rows show `INCOMPLETE` only because the port produced no JSON. `compare.py` returns `INCOMPLETE` for any missing port result, so a port that crashed with an unrelated bug would get exactly the same verdict.
   - The scenario's Given ("is marked as an expected deviation") is false, and its Then holds only by coincidence.
   - This is harness and corpus work owned by QA, but this story cannot be Done until it lands.
   - Verify: `meta.json` carries a machine-readable deviation marker that cites ADR 0006. The sweep gives these rows a dedicated verdict, which requires the port to raise `EmptySequenceError` specifically. A deliberately different port exception on `empty-a` must not get that verdict.

2. **The golden-master suite is red on this story's corpus case.**
   - Where: `tests/golden/test_golden_master.py:50-78`.
   - `test_port_reproduces_legacy_score[empty-a[...]]` fails at all four settings.
   - The Definition of Done requires the golden-master tests to pass. "The QA-owned test cannot express a deviation" explains the failure. It does not discharge the requirement.
   - Verify: `PYTHONUTF8=1 python -m pytest -q tests/golden` passes, with `empty-a` asserted as raising `EmptySequenceError`, not skipped.

## Non-blocking

1. When `align()` is called with strings, the message is "sequence A is empty", with no source (`core/alignment.py:56-58`). That is acceptable because there is no file, but the docstring should say file naming applies only to `align_files` and the CLI.
2. The original raised (through an NPE) on a zero-line file, and returned −∞ only for a header-only or blank record. The port documents this in `io/sequence.py:79-81`. No action needed. Noted so that nobody describes the empty-file case as a deviation.

## Evidence checked

- **Captures:** `corpus/empty-a/expected/*.txt`, all four `SCORE=-Infinity`, LEN=0 (read directly). `corpus/empty-a/a.fasta` is a header plus an empty line.
- **Java:** `SequenceParser.parse(File)` (the null first line throws; a header-only record yields an empty sequence) and `construct()` (`g[0] = -inf`, and the cell is never set).
- **Tests:**
  - all four settings raise `EmptySequenceError` naming "sequence A" and the file path
  - an empty B names "sequence B"
  - five empty or whitespace-only variants, including `">h\n   \n \t \n"`
  - the CLI exits 1 with the message on stderr
  - `EmptySequenceError` is a `ValueError`
- **Single residue:** golden rows match (5.0 under BLOSUM62 ×3, 7.0 under BLOSUM50). Re-running the sweep showed `WITNESS_DEFECT_DOCUMENTED`, with the ADR 0009 matrix-row oracle agreeing (5.0 and 7.0), so these rows do not rest on jar-versus-port alone.
- **Cross-check:** `empty-a` is INCOMPLETE ×4 in both the committed and the re-run report.
