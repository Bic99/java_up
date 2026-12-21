# Review: JA-07 (round 2)

Verdict: CHANGES REQUIRED

## Round-1 findings

1. **Double rounding and no hex floats: RESOLVED, as the Verify step was written.**
   - `io/javafloat.py` rounds an exact `Fraction` once, ties to even, and accepts hex floats.
   - `test_javafloat.py:20-30` pins DBLROUND = 1.00000011920928955078125.
   - I confirmed the author's other two jar captures: the hex matrix gives AB/AB = 10.0, and `1.5e-1d` gives 0.15.
   - The parser is still not equivalent to the jar for long tokens. See new Blocking 1.

2. **`core/scoring.py` imports `errors`: RESOLVED, by Product Owner ruling (ADR 0011).** The code matches.

## Blocking

1. **`parse_float32` diverges from the jar's `Float.parseFloat` on long tokens, sometimes silently, and depends on interpreter configuration. There is no ADR.**
   - Where:
     - `src/jaligner_py/io/javafloat.py:37-41` (`_EXP_CLAMP = 100_000`)
     - `:86` (hex: the clamp is applied before the digit count is subtracted)
     - `:93-94` (decimal: `int()` on the whole digit string)
   - **Decimal tokens with more than 4300 digits raise `MatrixError "invalid score"`.** Cause: Python's int string-conversion limit. Jar against port, matrix `A / A <token>`, A vs A, in `build/review2/pf/`:

     | Token | Jar | Port |
     |---|---|---|
     | `LONGDEC5000`: `1.` + 5000 zeros | 1.0 | `MatrixError` |
     | `LONGSTICKY`: midpoint + 5000 zeros + `1` | 1.0000001 | `MatrixError` |
     | `LONGTIE` | 1.0 | `MatrixError` |
     | `LEADZERODEC`: 5000 zeros + `2` | 2.0 | `MatrixError` |

     - The boundary is exactly 4300/4301 digits.
     - With `PYTHONINTMAXSTRDIGITS=0`, `LONGSTICKY` gives 1.0000001. So the same file loads differently depending on interpreter settings.
   - **Hex tokens are silently wrong under the default configuration.** Hex parsing is not subject to the int limit, so the clamp is reachable (`build/review2/pf2/`):

     | Token | Jar | Port |
     |---|---|---|
     | `HEXCLAMP`: `0x0.`+30000 zeros+`1p120000` | 0.0625 | 0.0 (empty alignment) |
     | `HEXCLAMP2`: `0x1`+30000 zeros+`p-119999` | 2.0 | Infinity |

   - **The same applies to decimals once the limit is lifted.** `CLAMP` (`0.`+150000 zeros+`1e150001`) gives 1.0 from the jar. The port gives 0.0 with `PYTHONINTMAXSTRDIGITS=0`, and `MatrixError` by default.
   - These inputs are contrived. Round 1 used the same standard for the same story: "my matrix file loads exactly as it did before", and an undeclared difference is a finding.
   - The CLI penalty path (`cli._penalty`) shares the defect.
   - Fix, either:
     - reproduce Java's handling: leading and trailing zeros out of the digit count, a significant-digit cap with a sticky digit, and the exponent applied after the digit count rather than clamped first; or
     - draft an ADR declaring a maximum token length and raising above it, for the Product Owner to rule.
   - Verify:
     - every probe in `build/review2/pf/mat/` and `build/review2/pf2/` gives the jar's value (or the ADR's declared error), with and without `PYTHONINTMAXSTRDIGITS=0`
     - a unit test pins at least one long decimal and one long hex token against jar captures

## Non-blocking

1. **The provenance is overstated.**
   - The module docstring says the grammar and rounding are "ported from" `FloatingDecimal.readJavaFormatString`. The author says the grammar was partly reproduced from memory, not from the JDK source.
   - State what was verified against the jar.
   - `test_accepted_forms` and `test_rejected_forms` expected values are author-derived, not jar captures.
   - My 19 agreeing probes could be committed as jar captures: HEXSTICKY, HEXTIE, HEXTIE3, OVFBELOW, OVFMID, MINSUB, HALFSUB_UP/DN, DEC_SUBN, EXPLEADZ, EXPOVF, PLUSHEX, HEXNOINT, SUFFIXD_HEX, DOTONLYEXP, plus lowercase `infinity` and `nan` rejected by both, plus the hex matrix and `1.5e-1d`.
2. **The reference JDK should be recorded.** The behaviour being reproduced is JDK-version-specific. My understanding is that `Float.parseFloat` became correctly rounded only in JDK 8 (not verified here). The reference is OpenJDK 21.0.13, which `corpus/PROVENANCE.md` does not record (see JA-05 non-blocking 2).
3. **Round-1 non-blocking items still open:**
   - 2: the comment-line trim set, and bundled-vs-path detection
   - 3: the stale `pyproject.toml` ignores and comment (see JA-04)
   - 5: the dense-vs-sparse assertion that is true by construction
4. **The story's "undefined residue pair raises" scenario is still unreachable through `align()`** (round-1 non-blocking 1). For the story owner.

## Evidence checked

- **Jar probes:** 21 single-token matrices plus 5 more, run with `build/review2/pf/run.sh` and `pf2/run*.sh` on OpenJDK 21.0.13. The disagreements are exactly those listed in Blocking 1; all others agree bit for bit.
- **Tests:** `test_javafloat.py` read in full. BLOSUM50 `identical` = 430, AGREE three ways. Byte identity of the 71 matrices was not re-checked; they were not touched since round 1.
