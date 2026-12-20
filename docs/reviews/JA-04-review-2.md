# Review: JA-04 (round 2)

Verdict: APPROVED

## Round-1 findings

1. **"The harness records this as intentional" passed only by accident: RESOLVED.**
   - `corpus/empty-a/meta.json` and `corpus/gapped-input/meta.json` carry `declared_deviation {adr, expected_error}`.
   - `harness/make_corpus.py` `EXTRA_META` regenerates the markers. I regenerated the corpus into `build/review2/corpus`, and it is byte-identical to `corpus/` (outside `expected/`).
   - `compare.py` `_declared_verdict` checks the exact class name.
   - I ran `compare.py` against the real `empty-a` case with crafted port outputs:

     | Port output | Verdict | Exit |
     |---|---|---|
     | `SequenceError` | PORT_DIVERGES | 1 |
     | empty (crash) | INCOMPLETE | 1 |
     | a score of 0.0 | PORT_DIVERGES | 1 |
     | `EmptySequenceError` | DECLARED_DEVIATION | 0 |
     | `EmptySequenceError`, no `--case-dir` | PORT_DIVERGES | 1 |

2. **The golden suite was red on `empty-a`: RESOLVED.**
   - `pytest tests/golden`: 74 passed.
   - `empty-a[*]` ×4 and `gapped-input[*]` ×4 assert `pytest.raises(<declared>)` plus `type(...) is expected_error`. They are not skipped.

## Blocking

None.

## Non-blocking

1. **QA commit hygiene, against CLAUDE.md's one-logical-change rule:**
   - At `4892c0b` and `6ad7dec` the golden suite does not collect (`ModuleNotFoundError: No module named 'compare'`). The `conftest.py` it needs arrived later in `140a2ea`. I reproduced this from `git archive` trees in `build/review2/at-*`.
   - `4892c0b` also carries three stories' changes under one JA-04 ID: declared exceptions, the JA-06 J/O test and the JA-02 guard.
   - `aa53612` bundles the verdict with unrelated ruff fixes and a `make_corpus.py` line-ending change.
   - Squash `140a2ea` into `4892c0b` before merge, or the history keeps two commits whose test suite does not collect.
2. **A false commit-message claim.** `4892c0b` says "lint-clean without the pyproject per-file ignores". That is true (I verified it with `ruff --isolated`), but `pyproject.toml:30-34` still carries the ignores and the unfounded comment "reported to the Product Owner". Remove both.
3. **The original's value is missing from the report.**
   - `compare.py`'s `_JALIGNER_SCORE` cannot parse `SCORE=-Infinity`.
   - So the report shows "—" in the jaligner column for every `empty-a` row, and every sweep prints `could not convert string to float: '-'`.
   - The row that documents the deviation therefore omits the original's value (−∞).
4. **Two sources of truth.** `tests/unit/test_corpus_alignments.py:17` hard-codes `DECLARED_DEVIATIONS` instead of reading `meta.json`, so a future declaration must be added in two places owned by two agents.
5. **Unchanged from round 1:** the `align()` / `align_sequences` docstring still does not say that file naming applies only to `align_files` and the CLI (round-1 non-blocking 1).

## Evidence checked

- **Sweep re-run** (`build/review2/report-rerun.md`): identical to the committed `41a3254` report apart from the timestamp.
  - AGREE 56, DECLARED_DEVIATION 8, WITNESS_DEFECT_DOCUMENTED 4, PORT_DIVERGES 0, INCOMPLETE 0.
  - `empty-a` ×4 and `gapped-input` ×4 are DECLARED_DEVIATION.
  - `single-residue`: 5/5/5 and 7, WITNESS_DEFECT_DOCUMENTED, with oracle agreement.
- **Scenarios:**
  - −∞ capture: `test_empty_input.py:23-28`
  - names sequence and file: `:32-62`
  - whitespace-only: `:65`
  - single residue 5.0: `:85-90` plus golden
  - harness: the verdict probes above
- **CLI:** `--json` on `empty-a` emits `{"error":"EmptySequenceError",...}` with exit 1 (`test_empty_input.py:93-101`).
