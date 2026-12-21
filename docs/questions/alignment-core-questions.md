# Ambiguity register — alignment core

Module: `jaligner.SmithWatermanGotoh`, `jaligner.util.SequenceParser`,
`jaligner.matrix.MatrixLoader`
Raised by: `ba-architect`
Status: Q-01 to Q-04 **ruled and accepted** (ADRs 0002, 0006, 0007, 0008). Q-06 and Q-08 drafted (0003, 0001). Q-05 still open — a question for the bioinformaticians. Q-07 **ruled and accepted** (ADR 0012: cap 5,000 residues; realistic workload 160). Q-10 **ruled and accepted** (ADR 0009, Option 3).

Every finding below was obtained by reading the source at
`github.com/ahmedmoustafa/JAligner` and by running the compiled classes. No
expected value in this document was calculated by hand or recalled; each one
carries the command that produced it.

**Reference values** used throughout, read from
`src/jaligner/matrix/matrices/BLOSUM62`: `A:A = 4`, `C:C = 9`, `D:D = 6`,
`E:E = 5`, `F:F = 6`.

**Test sequence** (`base`, 40 residues) =
`ACDEFGHIKLMNPQRSTVWYACDEFGHIKLMNPQRSTVWY`, aligned against itself with a
deletion starting at offset 20. BLOSUM62, open 10.0, extend 0.5 throughout.

---

## Q-01 — The Javadoc and the code disagree about gap-open cost

**Severity: high. This changes every gap-containing score.**

The class Javadoc states the recurrence as:

```
E(i, j) = max{ E(i, j-1) + Ws , V(i, j-1) + Wg + Ws }
```

That charges **`open + extend`** to open a gap of length 1. The implementation
in `construct()` does not do that:

```java
h1 = h - e;             // extend an existing gap
h2 = v[j - 1] - o;      // OPEN a new gap -- 'o' only, no '- e'
```

So the code charges **`open`** alone for the first gap position.

### Evidence

| case | deletion | JAligner score | drop from 232.0 | residues lost | implied gap cost |
|---|---|---|---|---|---|
| `identical` | — | 232.0 | — | — | — |
| `gap1` | 1 residue (A) | 218.0 | 14.0 | 4 | **10.0** |
| `gap2` | 2 (A,C) | 208.5 | 23.5 | 13 | 10.5 |
| `gap3` | 3 (A,C,D) | 202.0 | 30.0 | 19 | 11.0 |
| `gap5` | 5 (A,C,D,E,F) | 190.0 | 42.0 | 30 | 12.0 |

A length-1 gap costs exactly **10.0**, the open penalty, not 10.5. The fitted
formula is:

```
gap penalty (length L) = open + (L - 1) x extend
```

Reproduce:
```bash
java -cp build:driver Drive gap1/a.fasta gap1/b.fasta BLOSUM62 10.0 0.5
```

### Cross-check — three independent implementations agree

At matched penalties (BLOSUM62, open 10, extend 1):

| case | JAligner | Biopython 1.89 | parasail 1.3.4 | agree |
|---|---|---|---|---|
| identical | 232.0 | 232.0 | 232 | yes |
| substitution | 225.0 | 225.0 | 225 | yes |
| gap of 1 | 218.0 | 218.0 | 218 | yes |
| gap of 2 | 208.0 | 208.0 | 208 | yes |
| gap of 3 | 201.0 | 201.0 | 201 | yes |
| gap of 5 | 188.0 | 188.0 | 188 | yes |

Unanimous. parasail is a C/SIMD implementation by a different author again, so
these are three unrelated codebases. Additionally, at extend 0.5 parasail still
returned 218 for the length-1 gap — identical to its result at extend 1.0. The
extend penalty has no effect on a length-1 gap in any of the three, which is
the cleanest confirmation available that opening does not include an extend.

So the *code's* convention is the mainstream one and the *Javadoc* is wrong.

Reproduce with `harness/bio_align.py` and `harness/para_align.py`.

> **Still outstanding:** EMBOSS `water` was not installable in the environment
> where this was measured. Run `harness/crosscheck_sweep.sh` once EMBOSS is
> present and append its column. Three-way unanimity makes a contrary result
> unlikely, but unlikely is not checked.

### Options

1. **Follow the code.** `open + (L-1) x extend`. Matches Biopython, matches the
   installed jar, so the golden master passes unchanged.
2. **Follow the Javadoc.** `open + L x extend`. Every gap-containing score
   shifts by the extend penalty, and the golden master would have to be
   recaptured against a corrected jar.

### Recommendation

**Option 1**, and raise an ADR recording that the Javadoc is defective. The
port must reproduce observed behaviour, not aspirational documentation. Add a
test asserting the length-1 case at 10.0 specifically, so a future refactor
cannot drift back towards the documented formula.

**Product Owner ruling required before any scoring code is written.**

---

## Q-02 — An empty sequence returns `-Infinity` instead of raising

**Severity: high. Silent nonsense beats a loud failure in exactly the wrong way.**

`SequenceParser.parse(String)` guards against an empty sequence, but the `File`
overload reaches the aligner, where `construct()` initialises
`g[0] = Float.NEGATIVE_INFINITY` and never sets the traceback cell.

Observed:
```
SCORE=-Infinity
IDENTITY=0
A1=
```

No exception. A downstream consumer gets a float that propagates through any
arithmetic and poisons a report.

### Options

1. Reproduce `-Infinity` exactly, to keep golden-master equivalence absolute.
2. Raise `ValueError` for an empty input and record it as a deliberate
   deviation.
3. Return `-inf` but emit a warning.

### Recommendation

**Option 2.** This is a defect, not a specification — a local alignment of
nothing has no defined score, and `-Infinity` is not a biologist's answer. Mark
the golden-master case `empty-a` as an **expected deviation** with an ADR, so
the harness records it as intentional rather than reporting `PORT_DIVERGES`.

---

## Q-03 — `J` and `O` are rejected as invalid residues

`SequenceParser.prepare()` validates against an explicit character whitelist:

```
A B C D E F G H I K L M N P Q R S T U V W Y Z X - *
```

`J` and `O` are absent. Observed: `SequenceParserException: Invalid sequence
character: 'J'` (and likewise `'O'`).

Both are legitimate in modern usage — `J` for the Leu/Ile ambiguity, `O` for
pyrrolysine — and both appear in sequences exported from current tooling. A
2003 whitelist predates their adoption.

### Options

1. Reproduce the rejection exactly.
2. Accept `J` and `O`, scoring them from the matrix if present and treating
   them as `X` otherwise.
3. Accept them only when the loaded matrix defines them.

### Recommendation

**Option 3**, but this is a product decision rather than a technical one, and
it affects real inputs. Will biologics sequences reaching this tool ever carry
`J` or `O`? If yes, Option 1 ships a port that rejects valid data on day one.

---

## Q-04 — `-` and `*` are accepted *into* the sequence and scored

The same whitelist admits `-` and `*`. A pre-gapped (already aligned) sequence
therefore passes validation and the gap character is scored as though it were a
residue.

Observed, `ACD-FGHIK` against `ACDEFGHIKLMNPQRSTVWY`:
```
SCORE=48.0    A1=ACD-FGHIK
```

`-` is not in the BLOSUM62 header, so `scores['-'][x]` is the array's default
`0.0` — a gap character scores as a neutral match against anything. `*` scores
44.0 by the same route unless the matrix defines it.

This will bite anyone who feeds in a row from an existing alignment, which is
a common thing to do by accident.

### Options

1. Reproduce exactly — `-` and `*` admitted, scored as 0.0 when undefined.
2. Reject `-` in input, since a gap in an *input* sequence is almost certainly
   a mistake.
3. Strip `-` silently, treating the input as an unaligned sequence.

### Recommendation

**Option 2** for `-`, **Option 1** for `*` (which legitimately denotes a stop
codon and is defined in some matrices). Option 3 is the trap: silently changing
the input means the user's sequence and the reported alignment no longer
correspond.

---

## Q-05 — Lowercase input is silently uppercased

`prepare()` calls `toUpperCase()` before validation. Observed: the lowercase
20-mer and its uppercase equivalent both score **116.0** against the same
target — identical.

This matters because lowercase conventionally marks soft-masked or
low-complexity regions. Uppercasing discards that distinction without telling
anyone.

### Recommendation

**Reproduce the behaviour** (the golden master requires it), but document it in
the public API docstring. If masking information matters to the science, that
is a new feature request against the *port*, not a change to it. Worth asking
the two bioinformaticians whether anything upstream relies on case.

---

## Q-06 — Traceback tie-breaking is by float equality

`construct()` assigns the traceback direction like this:

```java
v[j] = maximum(f, g[j], h, 0);
if      (v[j] == 0)    pointers[l] = Directions.STOP;
else if (v[j] == f)    pointers[l] = Directions.DIAGONAL;
else if (v[j] == g[j]) pointers[l] = Directions.UP;
else                   pointers[l] = Directions.LEFT;
```

Two consequences:

1. **Precedence is fixed:** STOP > DIAGONAL > UP > LEFT. When diagonal and a
   gap move tie, diagonal wins. The port must match this exactly or reported
   alignments will differ while scores agree — the classic false alarm.
2. **It compares floats with `==`.** It works here because `v[j]` is assigned
   *from* one of those values, so the bit patterns are identical rather than
   merely close. Any port that recomputes the comparands instead of comparing
   the assigned value risks a different branch.

### Recommendation

Reproduce the precedence order explicitly, as an enum, and port the structure
(assign, then compare the assigned value) rather than the appearance. Add a
test with a deliberate diagonal/up tie. No Product Owner decision needed, but
an ADR should record the order so it is not "fixed" later by someone who finds
float equality alarming.

---

## Q-07 — Gap sizes are `short`; the matrices are `m x n` and indexed by `int`

**Ruled 2026-12-20: Option 2. Realistic workload 160 residues; maximum 5,000 residues per sequence. See ADR 0012 (Accepted).**

Three arrays of size `m x n` are allocated per alignment:

```java
byte[]  pointers             = new byte[m * n];
short[] sizesOfVerticalGaps  = new short[m * n];
short[] sizesOfHorizontalGaps = new short[m * n];
```

Three hard limits follow, none documented:

| limit | threshold | failure mode |
|---|---|---|
| `short` gap size | gap length > 32,767 | silent wraparound to negative |
| `int` index `m * n` | both sequences ~46,341 | integer overflow, negative array size |
| Heap, at 5 bytes/cell | see below | `OutOfMemoryError` |

### Evidence

| sequences | heap | result |
|---|---|---|
| 5,000 × 5,000 | `-Xmx1g` | `SCORE=623.5` — fine |
| 20,000 × 20,000 | `-Xmx1g` | `OutOfMemoryError: Java heap space` |

20,000² cells × 5 bytes ≈ 2 GB, which matches the failure.

### Options

1. Reproduce the limits, including the overflow, for exact equivalence.
2. Raise a clear exception above a documented maximum length.
3. Port to a linear-space traceback (Hirschberg), removing the limit entirely.

### Recommendation

**Option 2 now, Option 3 never without a separate story.** Option 3 changes the
algorithm and would break golden-master equivalence — it is a *different
project* and should not be smuggled into a port. An explicit, documented length
cap is honest, cheap, and testable.

**Product Owner input wanted:** what is the longest sequence pair this tool
realistically sees? If antibody variable domains (~120 residues) are the ceiling,
the limit is academic and Option 2 is trivial.

---

## Q-08 — The core imports from the UI package

`jaligner.matrix.MatrixLoader` imports
`jaligner.ui.filechooser.NamedInputStream`. A core data-loading class therefore
depends on a user-interface package.

Observed consequence: compiling the non-UI classes alone fails with
`package jaligner.ui.filechooser does not exist`. The core cannot be built
without dragging in UI code.

### Recommendation

No Product Owner decision needed. Note it as the concrete justification for the
"pure core, thin shell" principle in `CLAUDE.md`, and make sure the port's
`core/` imports nothing from `io/` or `cli.py`. Worth one slide in the
walkthrough — it is a tidy illustration of why the rewrite is worth doing at
all, rather than just a translation exercise.

---

## Q-09 — The jar will not compile on a modern JDK

`ClipboardHandlerJNLP` and `FileChooserJNLP` import `javax.jnlp`, the Java Web
Start API, which was removed from the JDK. A clean build on a current JDK fails
with `package javax.jnlp does not exist`.

Workaround used to produce the evidence in this document: compile only the
non-UI classes plus `NamedInputStream` (see Q-08), and drive
`SmithWatermanGotoh.align()` from a small harness class.

### Recommendation

Record the exact build recipe in `harness/README.md` so the golden master is
reproducible. Do not attempt to repair the JNLP code — it is UI plumbing the
port does not need, and the demo's point is that it should not exist.

This is also the single most quotable fact in the whole exercise: **the legacy
tool cannot be built on a current JDK at all.** That is what "out of warranty"
means in practice, and it will land with an audience of engineers better than
any slide about technical debt.

---

## Q-10 — EMBOSS `water` misreports the score of length-1 alignments

**Severity: medium. The witness is wrong, not the original, but one of its two
symptoms is a plausible-looking number.**

Raised by the EMBOSS cross-check (`./harness/crosscheck_sweep.sh`,
`docs/cross-check-report.md`). On `corpus/single-residue` (`a` = `M`, `b` = 60
residues containing `M`), JAligner reports `SCORE=5.0` (BLOSUM62, all three gap
settings) and `7.0` (BLOSUM50), alignment `M`/`M`. Those are the `M:M` entries in
`legacy/src/jaligner/matrix/matrices/BLOSUM62` and `BLOSUM50`, and they are the
correct Smith-Waterman optimum. EMBOSS water 6.6.0.0 prints the same alignment
but scores it:

```
# Score: -340282346638528859811704183484516925440.0     (= -FLT_MAX)
```

Twelve probes (full table and reproduce script in ADR 0009) put the boundary on
the **length of the reported alignment**, not the length of the input:

- either input of length 1 → −FLT_MAX, whatever the residue or orientation
- `MC` against the 60-residue `b` → EMBOSS prints `M`/`M` but scores it
  **4.0**, against JAligner's 5.0. This is a finite, plausible, wrong number. At
  extend 1.0 the delta equals the extend penalty and looks like the gap-convention
  signature (Q-01).
- `CM`, `MV`, `TMV`, `MVC` → agree.

This is **not** a deviation of the port from the original. The port reproduces
JAligner and JAligner is right.

### Options

1. Treat JAligner as correct. `compare.py` classifies matching rows as a
   documented witness defect.
2. Exclude inputs below some length from the EMBOSS cross-check. This does not
   work: the 4.0 case uses 2- and 60-residue inputs.
3. Option 1, plus a substitute witness for those rows (Biopython, already a
   test-only witness under ADR 0005, or the matrix-row oracle). This is still
   unverified, because Biopython is not installed here.
4. Leave the rows as a permanent `IMPLEMENTATIONS_DIVERGE`.

### Recommendation

**Option 3**, keyed on alignment length 1, so that no cross-check row rests on
jar-versus-port agreement alone. See **ADR 0009 (Accepted, Option 3)**. Separately, ask
the bioinformaticians whether length-1 optima ever occur in real inputs, since
the 4.0 symptom would affect anyone who uses `water` directly.

---

## Q-11 — `U` is whitelisted by the original but undefined in BLOSUM62/BLOSUM50

**Ruled 2026-12-20: Option 2 (score `U` as 0.0, as the original does). See ADR 0010 (Accepted).**

**Severity: high for the golden master. Raised by the `dev` agent while porting
JA-05/JA-06; both stories are held (not committed) until it is ruled on.**

The stories and ADRs contradict each other, and the port cannot satisfy both:

- **JA-06** (outline) says `U` is "accepted, scored from the matrix", and **JA-05**
  says `corpus/nonstandard-residues` scores 132.0 with no error.
- **ADR 0004** says a residue pair the matrix does not define raises
  `UndefinedResiduePairError`; **ADR 0007** says a residue is accepted only when
  the matrix defines a row and column for it; ADR 0009 / README list only two
  declared deviations (`empty-a`, `gapped-input`).
- **The facts.** `BLOSUM62` and `BLOSUM50` have no `U` row or column
  (header `A R N D C Q E G H I L K M F P S T W Y V B Z X *`). Of all bundled
  matrices only `EDNAFULL` defines `U`. The original's `SequenceParser`
  whitelist admits `U`, and `float[127][127]` scores `U` against anything as
  `0.0`. The captured 132.0 for `nonstandard-residues` (`MXBZUAWNYTT...`
  against itself) therefore contains `U:U = 0.0`, an accident of array
  initialisation, which is exactly the defect class ADR 0004 and 0008 remove
  for `-`.

Measured on the port built to ADRs 0004/0007: all 52 other captured cases
(scores, identity, gaps, length, both aligned strings) match the jar exactly;
the four `nonstandard-residues` captures (BLOSUM62 x3, BLOSUM50) raise
`UndefinedResiduePairError ('A', 'U')`.

### Options

1. **Follow the ADRs.** `U` raises under BLOSUM62/50. `nonstandard-residues`
   becomes a **third declared deviation** (ADR 0008 says a third should prompt
   a conversation about whether this is still a port). JA-05/JA-06 Gherkin and
   the corpus `meta.json` must be amended (QA-owned).
2. **Follow the original for `U`.** Amend ADR 0004/0007: a residue in the
   legacy whitelist but absent from the matrix scores `0.0`. Keeps the golden
   master and the Gherkin, but re-creates the silent-zero defect for `U`
   (a `U` scores neutrally against every residue) while `-` and `J`/`O` raise.
3. **Something else the Product Owner prefers** (for example: accept `U` only
   as `U:U` self-match, or reject it with an error that names the matrix).

The `dev` agent has not chosen. The code currently implements Option 1's
behaviour only because it is the literal reading of ADR 0004; no test asserts it.

---

## Summary for the Product Owner

| ID | Needs your ruling | Blocks |
|---|---|---|
| Q-01 | **Yes — before any scoring code** | all of it |
| Q-02 | **Yes** | error model |
| Q-03 | **Yes — product question** | parser |
| Q-04 | **Yes** | parser |
| Q-05 | No, but confirm with the bioinformaticians | parser |
| Q-06 | No — ADR only | traceback |
| Q-07 | **Yes** — ADR 0012 (Accepted: 5,000 cap, 160 workload) | JA-08 |
| Q-08 | No — ADR only | — |
| Q-09 | No — build recipe only | harness |
| Q-10 | **Yes** — ADR 0009 (Accepted) | EMBOSS cross-check verdicts, not the port |
| Q-11 | **Yes** — ADR 0010 (Accepted, Option 2) | JA-05, JA-06 |

Four rulings. Roughly an hour of your time, and Q-01 is the one that matters.
Q-10 (raised 2026-12-20) adds a fifth, about the cross-check rather than the port.
