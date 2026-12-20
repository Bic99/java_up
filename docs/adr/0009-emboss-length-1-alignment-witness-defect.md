# 0009. EMBOSS water misreports the score of length-1 alignments

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-10
Related: 0006 (length-1 input is legitimate), story JA-04 ("a single residue is
NOT degenerate")

## Context

`./harness/crosscheck_sweep.sh` reports `corpus/single-residue` as the only
case where JAligner and EMBOSS `water` disagree for reasons not already covered
by an ADR. (`corpus/gapped-input` also disagrees. That is ADR 0008.)

| setting | JAligner (golden master) | EMBOSS water 6.6.0.0 |
|---|---|---|
| BLOSUM62 / 10.0 / 0.5 | `SCORE=5.0`, `M`/`M` | `# Score: -340282346638528859811704183484516925440.0` |
| BLOSUM62 / 10.0 / 1.0 | `SCORE=5.0`, `M`/`M` | same |
| BLOSUM62 / 12.0 / 2.0 | `SCORE=5.0`, `M`/`M` | same |
| BLOSUM50 / 10.0 / 0.5 | `SCORE=7.0`, `M`/`M` | same |

Sources: `corpus/single-residue/expected/*.txt` (legacy commit
`127ddf74545cefdebbc61d91ebb63906f3353ec8`) and
`build/crosscheck/single-residue/emboss-*.water`.

EMBOSS still prints the **correct alignment**: `M 1` against `M 6`, Identity
1/1, Length 1. Only the score is wrong. The number it prints is exactly
`-FLT_MAX`, the most negative finite IEEE-754 single:

```
$ python -c "import struct; print('%.1f' % -struct.unpack('<f', bytes.fromhex('ffff7f7f'))[0])"
-340282346638528859811704183484516925440.0
```

### JAligner is the one that is right

`a` is the single residue `M`. A local alignment can include at most that one
residue, and a gap can only lower the score. So the Smith-Waterman optimum is
`max(0, max over j of s(M, b_j))`. `b` contains `M`. From the legacy matrix
files:

```
$ grep -E '^\s*M ' legacy/src/jaligner/matrix/matrices/BLOSUM62
M -1 -1 -2 -3 -1  0 -2 -3 -2  1  2 -1  5  0 -2 -1 -1 -1 -1  1 -3 -1 -1 -4
$ grep -E '^\s*M ' legacy/src/jaligner/matrix/matrices/BLOSUM50
M -1 -2 -2 -4 -2  0 -2 -3 -1  2  3 -2  7  0 -3 -2 -1 -1  0  1 -3 -1 -1 -5
```

The `M` column is the 13th: `M:M = 5` (BLOSUM62) and `7` (BLOSUM50). Both are
the largest entries in their rows, so the optimum is 5.0 and 7.0, which is what
JAligner reports. EMBOSS uses the same values. Its own matrix in WSL
(`/usr/share/EMBOSS/data/EBLOSUM62`) has the identical `M` row, so the cause is
not a matrix difference.

### Characterisation — where the defect starts and stops

Probe inputs are the 60-residue `b` from `corpus/single-residue/b.fasta`
(called `LONG` below) and short `a` sequences. Each probe was run once through
both tools at BLOSUM62 / 10.0 / 0.5, with the extra extend-1.0 run marked.
`LONG` contains no `C`.

| # | a | b | EMBOSS score (Length) | JAligner score (LEN, alignment) |
|---|---|---|---|---|
| p1 | `M` | `M` | −FLT_MAX (1) | 5.0 (1, M/M) |
| p2 | `M` | LONG | −FLT_MAX (1) | 5.0 (1, M/M) |
| p3 | LONG | `M` | −FLT_MAX (1) | 5.0 (1, M/M) |
| p8 | `W` | LONG | −FLT_MAX (1) | 11.0 (1, W/W) |
| p9 | `M` | `L` | −FLT_MAX (1) | 2.0 (1, M/L) |
| p6 | `C` (absent from b) | LONG | −FLT_MAX (1, C/W) | 0.0 (0, empty) |
| p7 | `MC` | LONG | **4.0** (1, M/M) | 5.0 (1, M/M) |
| p11 | LONG | `MC` | **4.0** (1, M/M) | 5.0 (1, M/M) |
| p7′ | `MC` @ 10.0/**1.0** | LONG | **4.0** (1, M/M) | 5.0 (1, M/M) |
| p10 | `CM` | LONG | 5.0 (1, M/M) | 5.0 (1, M/M) |
| p4 | `MV` | LONG | 9.0 (2) | 9.0 (2, MV/MV) |
| p5 | `TMV` | LONG | 14.0 (3) | 14.0 (3, TMV/TMV) |
| p12 | `MVC` | LONG | 9.0 (2) | 9.0 (2, MV/MV) |

What the probes establish:

1. **Either input has length 1 → EMBOSS prints −FLT_MAX.** This holds in both
   orientations, for an identical pair, a positive mismatch (`M:L`), and a
   residue with no positive partner in `b`. The corpus case shows it for all
   three gap settings and BLOSUM50 too. Gap parameters make no difference.
2. **Both inputs ≥ 2, reported alignment has length 1 → EMBOSS can print a
   finite wrong score.** This is the more dangerous symptom, because the number
   looks plausible. For `MC` against `LONG`, EMBOSS prints the alignment `M`/`M`
   but scores it 4.0. That equals `M:M (5) + C:V (−1)`, where `C:V` is the
   residue pair right after the printed alignment (`b` has `MV` at 6–7). The
   value is taken from the EBLOSUM62 `C` row. The arithmetic fits EMBOSS
   scoring one diagonal cell beyond the alignment it reports. That is a
   **hypothesis**: the EMBOSS source was not inspected.
3. **The same length-1 alignment at the end of `a` (`CM`) is scored
   correctly.** That fits the hypothesis in (2), since there is no following
   pair.
4. **Alignments of length ≥ 2 are scored correctly** in every probe,
   including one followed by more residues (`MVC`). They are also correct in all
   56 other corpus rows where the two tools agree.

**The boundary is therefore the length of the reported alignment, not the
length of the input.** An input-length threshold does not capture it, because
p7/p11 use 2- and 60-residue inputs.

**A trap in the harness:** at BLOSUM62 / 10.0 / 1.0 the p7 delta is 1.0, exactly
the extend penalty. The hint in `harness/compare.py`'s `IMPLEMENTATIONS_DIVERGE`
reason would send an investigator to the affine-gap convention (ADR 0002) for
an alignment that has no gap.

**Not tested:** a length-1 alignment at the end of `b` but not of `a`; other
EMBOSS versions; `needle`. Whether any realistic biologics input produces a
length-1 optimum is a question for the bioinformaticians. It needs either a
1-residue query or a pair of sequences with essentially no similarity.

### This is not a deviation of the port

The port reproduces JAligner here, and JAligner is correct. This ADR does
**not** add a row to the "Declared deviations from the original" table in
`docs/adr/README.md`, and it does not count toward the two-deviation limit set
by ADRs 0006 and 0008. The defect is in the **witness**, not the original or
the port.

### Reproduce

`build/` is gitignored, so the probes are regenerated from this script (Git
Bash, repo root, after `./harness/build_legacy.sh`):

```bash
B=$(sed -n 2p corpus/single-residue/b.fasta); R=build/adr0009
mk(){ mkdir -p $R/$1; printf '>%s_a\n%s\n' $1 "$2" >$R/$1/a.fasta; printf '>%s_b\n%s\n' $1 "$3" >$R/$1/b.fasta; }
mk p1 M M; mk p2 M "$B"; mk p3 "$B" M; mk p4 MV "$B"; mk p5 TMV "$B"; mk p6 C "$B"
mk p7 MC "$B"; mk p8 W "$B"; mk p9 M L; mk p10 CM "$B"; mk p11 "$B" MC; mk p12 MVC "$B"
for c in $R/p*; do
  ./harness/run_emboss_water.sh $c EBLOSUM62 10.0 0.5 $c/e.water >/dev/null
  ./harness/run_jaligner.sh     $c BLOSUM62  10.0 0.5 $c/j.txt   >/dev/null
  echo "$c  EMBOSS $(grep '^# Score' $c/e.water)  JAligner $(head -1 $c/j.txt)"
done
```

Toolchain used: EMBOSS 6.6.0.0 under WSL (`water -version`), OpenJDK 21.0.13.1.

## Options

**Option 1 — JAligner is correct; record a documented witness defect.**
The port reproduces JAligner (5.0 / 7.0) unchanged. `compare.py` gains a verdict
such as `WITNESS_DEFECT_DOCUMENTED` for rows that match this ADR's signature.
Such a row is neither `AGREE` nor `IMPLEMENTATIONS_DIVERGE`.
Cost: one new verdict and one predicate in the harness. The real cost is that
for these rows **the only agreement left is jar-versus-port**, which is exactly
what `CLAUDE.md` says is not enough. Without a second oracle, a defect shared by
the jar and the port on length-1 alignments would go unseen.

**Option 2 — exclude sequences below some length from the EMBOSS cross-check.**
Cost: it does not work. p7 and p11 show a finite wrong score from 2- and
60-residue inputs, so no input-length cut-off bounds the defect. A cut-off at 2
would hide the −FLT_MAX rows and still leave the plausible 4.0 rows, which are
the worse ones. It also silently removes cases from cross-check coverage. That
is the "smoothed away" outcome `CLAUDE.md` forbids. Not recommended.

**Option 3 — Option 1, plus a substitute witness for the affected rows.**
Rows matching the signature are checked against Biopython (`harness/bio_align.py`,
already a test-only witness under ADR 0005 and used as evidence for ADR 0002)
instead of EMBOSS. The verdict is `AGREE (substitute witness)` or a real
divergence. A cheap analytical oracle backs this up: for a length-1 input the
expected score is `max(0, max_j s(a_1, b_j))`, read straight from the matrix
file as in the Context above.
Cost: the harness has a second witness path. Biopython is **not installed** in
the current Windows Python (`ModuleNotFoundError: No module named 'Bio'`), so
**its result on these cases has not been observed**. It must be installed and
run before this option can be accepted, and if it also fails on length-1 input,
this option reduces to Option 1.

**Option 4 — leave the rows as `IMPLEMENTATIONS_DIVERGE` permanently.**
Cost: none to build. But it creates the permanent red row ADR 0006 warns
against, and people learn to ignore it. With the extend-penalty coincidence
above, it is also an open invitation to misdiagnose.

**Option 5 — report the defect upstream to EMBOSS.**
This is not an alternative, but it can go with any of the options above. Cost:
an hour to write a minimal report (p1 and p7 are sufficient). It does not
unblock this project.

## Decision

**Option 3, accepted by the Product Owner on 2026-12-20.** Treat JAligner's score as correct; the port reproduces it. The
harness classifies these rows as a documented EMBOSS defect, keyed on
**alignment length 1** rather than input length. Those rows must still agree
with a substitute witness, Biopython or the matrix-row oracle, so that no row
in the report rests on jar-versus-port agreement alone.
If Biopython cannot be installed or also fails, fall back to Option 1 with the
matrix-row oracle as the second check, and record that in this ADR.

**Substitute witness: the matrix-row oracle** (Product Owner, 2026-12-20).
Biopython (allowed by ADR 0005 as a test-only witness) is not used here. For a
row with the defect signature, the oracle score is the largest substitution
score over every residue pair (x from a, y from b), read from the legacy
matrix file in `legacy/src/jaligner/matrix/matrices/`. A one-residue local
alignment can score no more than the best single pair, and the best single
pair is itself a valid local alignment, so when the optimum has length 1 its
score must equal that maximum. JAligner (and the port) must match it.

## Consequences

**Port:** no change. Story JA-04's scenario "a single residue is NOT
degenerate" (score 5.0) stands, and the golden master is untouched.

**Harness changes this implies.** These are described here and not made: the
harness is outside this ADR's remit, and the change to `compare.py` is follow-up
work for the qa-goldenmaster agent now that the ruling is made. ADR 0005 already
allows Biopython as a test-only witness; the Product Owner chose the matrix-row
oracle instead (see Decision).

- A new verdict, e.g. `WITNESS_DEFECT_DOCUMENTED`, documented in the module
  docstring alongside the existing four.
- The predicate is the **signature**, not the case name. The EMBOSS report has
  `Length: 1` and its score differs from JAligner's. The −FLT_MAX value
  (`abs(score) > 1e38`) is a sufficient but not necessary marker, as p7 shows.
  Keying on the case name would miss any future corpus case that happens to
  produce a length-1 optimum.
- The verdict must still require jar and port to agree. A `PORT_DIVERGES` on
  such a row stays `PORT_DIVERGES`.
- Under Option 3: route signature rows to `bio_align.py`, and/or assert the
  matrix-row oracle for length-1 inputs.
- `corpus/single-residue/meta.json` may carry an `emboss_known_defect: "0009"`
  annotation for the reader, but the harness should not depend on it.
- Amend the `IMPLEMENTATIONS_DIVERGE` hint so that it checks for gaps before it
  suggests the gap convention.
- Optionally add `MC` against `LONG` (p7) as a corpus case. It is the only
  probe where EMBOSS returns a plausible wrong number, and that is the
  symptom most likely to mislead.

**Makes easy:** the report stops showing a red row for a case where the
original is right. The finding stays visible as a named, explained defect
instead of disappearing.

**Makes hard:** the cross-check is no longer one uniform rule. There is now a
documented class of rows where EMBOSS is not trusted. The bar must stay high:
each such class needs its own ADR, an empirical boundary and a substitute
check.

**Must revisit if:** a newer EMBOSS is adopted (re-run the reproduce script),
or the bioinformaticians report that length-1 optima occur in real data. In
that case the plausible-wrong symptom (p7) matters beyond this harness, to
anyone in the organisation who uses `water` directly.

## Numerical impact

**None on the port.** No port score changes and no golden-master value changes.
This is **not** a declared deviation and does not enter the deviations table.
The impact is on the **cross-check verdict** for rows whose optimal alignment
has length 1: today 4 rows (`corpus/single-residue` × 4 settings).
