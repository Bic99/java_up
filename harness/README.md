# Harness

Evidence-production tooling. Owned by the `qa-goldenmaster` agent.

## Prerequisites

```bash
sudo apt-get install emboss default-jre   # water, java
```

Place the legacy jar at `legacy/jaligner.jar` (or set `JALIGNER_JAR`).
`legacy/` is read-only and the deny rules in `.claude/settings.json` stop
agents editing it.

## Scripts

| script | purpose |
|---|---|
| `run_jaligner.sh` | Run the legacy jar on one case. **Verify its CLI first.** |
| `run_emboss_water.sh` | Run EMBOSS `water` on one case |
| `compare.py` | Three-way verdict for one case (`--case-dir` enables the ADR 0009 matrix-row oracle) |
| `crosscheck_sweep.sh` | Whole corpus × gap-penalty grid → `docs/cross-check-report.md` |

## Verdicts

`AGREE`, `PORT_DIVERGES`, `IMPLEMENTATIONS_DIVERGE`,
`WITNESS_DEFECT_DOCUMENTED` (ADR 0009), `INCOMPLETE`, and:

`DECLARED_DEVIATION` -- the case's `meta.json` has a machine-readable
`"declared_deviation": {"adr": "0006", "expected_error": "EmptySequenceError"}`
and the port's `--json` output is exactly `{"error": "EmptySequenceError", ...}`.
Jar and EMBOSS are not compared on such a row. Any other outcome on a declared
case is not this verdict: a different error or a successful score is
`PORT_DIVERGES`; missing/unparseable port output (a crash) is `INCOMPLETE`.
Exit code 0. Declared today: `empty-a` (ADR 0006), `gapped-input` (ADR 0008).
`tests/golden` asserts the same declared exception from the Python API.

A case with `"no_legacy_reference"` in `meta.json` (`residue-j-o`, ADR 0007) is
refused by the original, so it has no `expected/` directory and no sweep row;
the sweep lists it under "Cases with no legacy reference".

The sweep sets `PYTHONPATH=src` and `PYTHONUTF8=1` itself.

## Why EMBOSS

JAligner and EMBOSS `water` implement the same published algorithm
independently. If the Python port agrees with the Java original but both
disagree with EMBOSS, the port has faithfully reproduced a defect — which is
exactly what a golden-master-only approach cannot tell you.

## Matrix naming

EMBOSS prefixes its matrices with `E` (`EBLOSUM62`), JAligner does not
(`BLOSUM62`). `crosscheck_sweep.sh` translates. Confirm the two files really
hold the same values before trusting any comparison — a mismatched matrix will
produce a confident, wrong `IMPLEMENTATIONS_DIVERGE`.

## Expected first finding

On gap-containing cases, a score delta between JAligner and EMBOSS exactly
equal to the **extend** penalty almost always means the two disagree about
whether a length-1 gap costs `open` or `open + extend`. That is a Product Owner
decision, recorded as an ADR — not something to patch away.

## Building the legacy jar

A plain build fails on a modern JDK. Use `./harness/build_legacy.sh`, whose
header explains why (removed `javax.jnlp`, plus a core class importing from
the UI package). It also builds a `Drive` class that prints parseable
`KEY=value` lines instead of the jar's formatted report.

`java -jar jaligner.jar` with **no arguments opens a Swing window**; it does not
print usage. The CLI is five positional arguments:
`<seq1> <seq2> <matrix> <open> <extend>`, per
`src/jaligner/ui/AlignCommandLine.java`.

## Known: the gap convention is already settled

JAligner charges `open + (L-1) x extend` for a gap of length L — the code, not
the Javadoc, which is wrong. See `docs/questions/alignment-core-questions.md`
Q-01 for the evidence. Biopython agrees; EMBOSS still needs checking.

## Independent witnesses

| script | implementation | install |
|---|---|---|
| `bio_align.py` | Biopython `PairwiseAligner` (pure Python) | `pip install biopython` |
| `para_align.py` | parasail (C/SIMD, different author) | `pip install parasail` |
| `run_emboss_water.sh` | EMBOSS `water` (C) | `apt-get install emboss` |

Both pip-installable witnesses already agree with JAligner on the gap
convention — see ADR 0002. parasail takes **integer** penalties only, so match
the extend penalty when comparing or you will see spurious deltas.

## Windows notes

The scripts run in **Git Bash** (installed with Git for Windows), which Claude
Code uses for its Bash tool on native Windows. Two platform differences are
handled automatically:

- **Classpath separator.** Java on Windows needs `;` between classpath entries,
  not `:` — even inside Git Bash, because the JVM is a native Windows binary and
  `:` collides with drive letters. `build_legacy.sh` detects the platform via
  `uname -s` and writes the right separator to
  `build/classpath-separator.txt`, which `run_jaligner.sh` reads.
- **`python` vs `python3`.** Git Bash with a Windows Python install usually has
  only `python`. `crosscheck_sweep.sh` detects whichever exists.

If Claude Code cannot find Git Bash, set it in `.claude/settings.json`:

```json
{ "env": { "CLAUDE_CODE_GIT_BASH_PATH": "C:\\Program Files\\Git\\bin\\bash.exe" } }
```

Without Git for Windows, Claude Code falls back to PowerShell and these scripts
will not run.
