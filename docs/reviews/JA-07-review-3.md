# Review: JA-07 (round 3)

Verdict: APPROVED

Reviewed at `d4a2993`. The relevant commits since round 2 are `d4a2993` (parser) and `ef09cbd` (story wording).

## Round-2 findings

1. **`parse_float32` diverged from the jar on long tokens and depended on interpreter configuration: RESOLVED.**
   - **Round-2 probes.** I ran the port on every single-token probe in `build/review2/pf/mat/` and `pf2/` (25 matrices), with `PYTHONINTMAXSTRDIGITS` unset and set to 0. Every result matches the round-2 jar capture, and the two settings agree. That includes `LONGDEC5000`, `LONGSTICKY`, `LONGTIE`, `LEADZERODEC`, `CLAMP`, `HEXCLAMP` and `HEXCLAMP2`.
   - **Unit tests pin the fix.** Under the `41a3254` parser, 10 tests in `test_javafloat.py` fail, covering long decimals, long hex and the interpreter limit.
   - **New differential test.** I compared 340,075 new tokens bit for bit against both `Float.parseFloat` and the original's own `MatrixLoader.load`: **0 mismatches**, under both interpreter settings. Both sides rejected the same 97,481 tokens. The tokens covered:
     - exact float32 midpoints, and midpoints nudged by a digit up to 600 places further on
     - the smallest subnormals, powers of two and the `MAX_VALUE` edge
     - significant-digit counts of about 195 to 206, around Java's 200-digit cut
     - exponents within 3 of `expLimit`, and around `Integer.MAX_VALUE / 10` and `Integer.MAX_VALUE`
     - hex ties, and hex tokens with long zero runs
     - random and mutated malformed strings, including non-ASCII digits and control characters
     - tokens of up to about 400,000 characters

## Is one `Fraction` rounding really Java's result?

Yes, from the source and from the test above. I read `FloatingDecimal.java` from the installed JDK's `src.zip`; the extract in `build/jdksrc/` is identical to it.

- **Short inputs** (`floatValue`, up to 7 digits) use one float operation on exact operands, so there is one rounding.
- **Medium inputs** (digits plus exponent up to 15) are computed exactly in double, then rounded once.
- **Everything else** goes through the correction loop. It compares the candidate with the exact decimal value and stops only within half an ulp, with ties to even. The halved ulp below a power of two and the fall-off to zero or infinity are both handled there.
- **The cut-offs** at `decExponent > 39` and `< -46` agree with exact rounding.
- **The 200-digit cut plus sticky `1`** cannot change a result, because a float32 midpoint has far fewer than 200 significant digits. The port reproduces the cut anyway.
- **Hex:** the round and sticky logic at 2378-2408 is exact nearest-even.

The line numbers I checked in the module docstring are correct.

## Blocking

None.

## Non-blocking

1. **One ported branch has no test.** Replacing `expLimit = 324 + nDigits + nTrailZero` with plain `324` (`javafloat.py`, `_parse_decimal`) leaves all 76 tests in the two changed test files passing.
   - My differential test covers this branch and passes, so the code is right, but a regression would go unseen.
   - Add a case such as `"1" + "0"*1000 + "e-1000"`.
   - The nine other mutations I tried in the parser and the length cap were all caught.
2. **`test_accepted_forms` and `test_rejected_forms` still do not say their expected values are author-derived.** The new block marked "JAR CAPTURES" is accurate: I put its 22 tokens through the original's loader again and all agree.
3. **The story comment on `UndefinedResiduePairError` is slightly misleading** (`alignment-core.md:297-299`). It says the error "remains for … residues the original itself would reject". Through `align()` those residues raise `UnknownResidueError` first, so in practice the error is reachable only through the matrix API.
4. **The reference JDK is recorded only in the module docstring, not in `corpus/PROVENANCE.md`.** The JVM now reports itself as `21.0.13.1+2-LTS`; record the full string.
5. **Still open from earlier rounds:**
   - the comment-line trim set, and bundled-versus-path detection
   - the stale `pyproject.toml` ignores and comment; `ruff --isolated` with the same rules passes without them
   - the dense-versus-sparse assertion that is true by construction

## Evidence checked

- **JDK source:** `readJavaFormatString`, `floatValue` and `parseHexString`, read against the port.
- **Bundled matrices:** every distinct score token in the 71 files parses identically in the port and the original's loader.
- **Suite and tools:** 465 passed; `ruff check` clean; `mypy --strict src` clean.
- **Cross-check sweep, re-run:** `identical` BLOSUM50 = 430, AGREE three ways; no PORT_DIVERGES rows.
