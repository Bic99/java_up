# JAligner Uplift — Project Context

## Mission

Uplift **JAligner** (Java, ~2003, Smith-Waterman local pairwise alignment with
Gotoh's affine gap improvement) to modern, idiomatic, typed Python — without
changing its numerical behaviour.

This is a **demonstration of agentic delivery**. The human in the loop acts only
as Product Owner: they answer questions, make trade-off rulings, and accept or
reject work. They do not write code.

## Non-negotiables

1. **Numerical equivalence is the acceptance criterion.** The Python port must
   reproduce JAligner's alignment scores and traceback on the golden-master
   corpus. "It looks right" is not acceptance.
2. **Independent cross-check.** Every scoring claim is also checked against
   EMBOSS `water`, which is a separate implementation by a separate team.
   Agreement with the old jar alone is not enough — the old jar may be wrong.
3. **No silent behaviour changes.** If the port must differ from the original
   (a genuine bug, an ambiguity in the paper, a platform difference), it is
   written up as a decision record and escalated to the Product Owner. It is
   never fixed quietly.
4. **No invented biology.** Scoring matrices, gap conventions and residue
   alphabets come from the original source or published references, never from
   an agent's recollection.

## Repository layout

```
legacy/            Read-only. Unpacked JAligner source + jar. NEVER edited.
src/jaligner_py/   The Python port.
tests/             pytest suite, incl. golden-master tests.
harness/           Golden-master capture + EMBOSS cross-check tooling.
corpus/            Input sequences and captured expected outputs.
docs/adr/          Architecture Decision Records.
docs/stories/      User stories and Gherkin acceptance criteria.
docs/questions/    Open questions for the Product Owner.
```

## Ground rules for all agents

- `legacy/` is **read-only**. Treat it as evidence, not as a workspace.
- Python 3.12+, fully type-annotated, `ruff` + `mypy --strict` clean.
- No dependency is added without an ADR. NumPy needs justifying; the point is a
  faithful port, and premature vectorisation hides scoring bugs.
- Every public function has a docstring citing the source it came from — the
  Java class and method, or the paper and equation.
- Commit messages reference the story ID. One logical change per commit.
- If you are blocked for more than two attempts, write to
  `docs/questions/` and tell the Scrum Master. Do not guess and carry on.

## The gap-penalty trap (read this before writing any scoring code)

JAligner and EMBOSS `water` do not necessarily charge affine gaps the same way.
The classic divergence: whether opening a gap of length 1 costs `open` or
`open + extend`. Scores can differ by exactly the extend penalty on every
gap-containing alignment.

**Do not paper over this.** Characterise it empirically with single-gap test
cases, write it up as an ADR, and let the Product Owner decide which convention
the port adopts. This is the most interesting finding in the whole project and
it must surface, not be smoothed away.

## Budget discipline (Pro plan)

Before asking a model for anything, ask whether a shell script would do it.
`harness/make_corpus.py`, `harness/crosscheck_sweep.sh` and
`harness/standup.sh` already cover corpus generation, evidence capture and the
sprint board. Re-running them is free; re-deriving them is not.

Keep tool output out of the main conversation where you can: a wide search or a
full test run that rides along for the rest of the session is paid for on every
subsequent turn.

## Definition of Done

- [ ] Story has Gherkin acceptance criteria in `docs/stories/`
- [ ] Implementation is typed, `ruff` clean, `mypy --strict` clean
- [ ] Unit tests cover the stated behaviour
- [ ] Golden-master tests pass against the captured JAligner corpus
- [ ] EMBOSS cross-check run and its result recorded (agreement, or an ADR
      explaining the divergence)
- [ ] Reviewed by the Reviewer agent and the review is resolved
- [ ] Any deviation from the original has an ADR
