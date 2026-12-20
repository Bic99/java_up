# 0001. Package layout and public API surface

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted** (amended by [0011](0011-core-dependencies-and-align-matrix-loading.md))
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-08

## Context

The legacy package structure has a concrete layering defect, not merely an
untidy one. `jaligner.matrix.MatrixLoader` — a core data-loading class —
imports `jaligner.ui.filechooser.NamedInputStream`, from the user-interface
package.

This is demonstrable, not theoretical: compiling the non-UI classes alone fails
with `package jaligner.ui.filechooser does not exist`. The core cannot be built
without dragging in UI code. `harness/build_legacy.sh` works around it by
compiling that one UI file alongside the core.

Two further structural facts shape the target layout:

- `SmithWatermanGotoh.align()` is a static method taking `Sequence`, `Matrix`
  and two floats, and returning an `Alignment`. The algorithm itself is already
  free of I/O — the coupling is entirely in the loading layer.
- `AlignCommandLine` mixes argument parsing, file loading, alignment and output
  formatting in one class, and falls back to opening a Swing window when given
  no arguments.

## Decision

```
src/jaligner_py/
    __init__.py        public API: align(), align_files(), Alignment
    core/
        __init__.py
        matrix.py      DP matrix construction  (ADR 0003, 0005)
        traceback.py   traceback and direction (ADR 0003)
        alignment.py   frozen Alignment dataclass
    io/
        __init__.py
        sequence.py    FASTA and plain-sequence parsing (ADR 0006, 0007, 0008)
        matrices.py    scoring matrix loading          (ADR 0004)
        report.py      alignment output formatting
    matrices/          bundled matrix data, copied verbatim from the original
    cli.py             argument parsing only
    errors.py          the exception hierarchy
```

**The dependency rule, enforced:** `core/` imports from the standard library
and from `core/` only. It must not import `io/`, `cli`, or anything that
touches a filesystem. `io/` may import `core/`. `cli` may import both. Nothing
imports `cli`.

This is the direct, enforceable answer to Q-08: the defect that made the legacy
core unbuildable in isolation is made structurally impossible.

**Public API surface** — three names, deliberately small:

| name | purpose |
|---|---|
| `align(seq_a, seq_b, *, matrix, gap_open, gap_extend)` | pure; takes strings, returns `Alignment` |
| `align_files(path_a, path_b, *, matrix, gap_open, gap_extend)` | convenience wrapper; parses then calls `align` |
| `Alignment` | frozen dataclass: `score`, `identity`, `similarity`, `gaps`, `length`, `aligned_a`, `aligned_b` |

Everything else is internal. `align()` is the one the golden-master tests drive,
and it touches no filesystem, which is what makes the harness possible at all.

**Errors** live in one module and share a base class, so a caller can catch
`JAlignerError` without importing six names:

```
JAlignerError
├── SequenceError
│   ├── EmptySequenceError          (ADR 0006)
│   ├── UnknownResidueError         (ADR 0007)
│   └── GapCharacterInInputError    (ADR 0008)
└── MatrixError
    └── UndefinedResiduePairError   (ADR 0004)
```

**No GUI, in any form.** The original's Swing fallback is not ported, is not
replaced, and is not reimplemented as a web page. If a UI is ever wanted it is
a separate project consuming this library.

## Options considered

**A single module.** At roughly 800 lines the port would fit in one file, and a
flat module is easier to compare against a single Java class. Rejected: the
`core`/`io` boundary is the thing Q-08 exists to fix, and a dependency rule you
cannot state is a dependency rule you cannot enforce.

**Mirroring the Java package names exactly** (`jaligner_py.matrix.MatrixLoader`).
Rejected: it would reproduce the layering defect in the name of fidelity.
Fidelity is owed to the *numbers*, not to the folder structure.

## Consequences

**Makes easy:** `core/` is unit-testable with no fixtures and no filesystem. The
reviewer agent can check the dependency rule mechanically — a grep for
`from jaligner_py.io` inside `core/` either returns nothing or the review fails.

**Makes hard:** `align_files` must duplicate a little of `align`'s signature.
Acceptable; the alternative is a core that opens files.

**Agent ownership:** `dev` owns all of it. The seven-agent configuration in
`.claude/agents-full-team/` splits `core/` and `io/` between two agents, and
this layout is drawn so that split works without either touching the other's
files.

**Guard:** add a test that imports `jaligner_py.core` with `sys.modules`
patched so `jaligner_py.io` raises on import. If `core/` ever reaches for I/O,
that test fails rather than a reviewer having to notice.

## Numerical impact

**None.** Structure only.
