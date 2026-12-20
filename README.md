# JAligner Uplift — agentic delivery scaffold (budget edition)

A Claude Code scaffold for porting **JAligner** (Java, 2003, Smith-Waterman
with Gotoh affine gaps) to modern typed Python, delivered by four agents with
one human acting only as Product Owner.

Tuned for a **Pro plan**: agent teams off, models tiered, and every
deterministic job done by a script instead of a prompt.

## Start here

1. `docs/BUDGET.md` — the prompt budget and why the configuration looks like this
2. `docs/DEMO-RUNBOOK.md` — day-by-day plan and recording order
3. `CLAUDE.md` — what every agent loads

## The squad

| agent | model / effort | role |
|---|---|---|
| `ba-architect` | opus / high | Stories, ambiguity register, ADRs |
| `dev` | sonnet / medium | The port |
| `qa-goldenmaster` | sonnet / medium | Corpus, golden master, EMBOSS cross-check |
| `reviewer` | opus / high | Adversarial review — **read-only by design** |

The seven-agent version with agent teams is kept in
`.claude/agents-full-team/` for if you move to Max.

## Scripts that replace prompts

```bash
python3 harness/make_corpus.py      # 15 corpus cases, deterministic
./harness/crosscheck_sweep.sh       # 60 jar/water runs -> cross-check report
./harness/standup.sh                # sprint board from git (replaces scrum-master agent)
```

## The design idea

**Golden master.** The port must reproduce the legacy jar's scores on a
captured corpus. Not "it looks right" — the same numbers.

**An independent witness.** EMBOSS `water` is the same algorithm implemented by
a different team. Port-matches-original only proves the port inherited whatever
the original did, bugs included. Three-way agreement is evidence; two-way is a
shared assumption.

The harness is built to make the **disagreements** visible, because the finding
is more interesting than the port. The `single-gap-1/2/3` cases exist
specifically to expose whether JAligner and EMBOSS agree on affine gap
semantics — and `tests/golden/` fails if they are missing from the corpus.

## State as of 2026-12-20

Sprint 1 is **complete** and its outputs are in the repo:

| artefact | contents |
|---|---|
| `docs/questions/alignment-core-questions.md` | 9 findings with reproducible evidence |
| `docs/adr/` | 8 ADRs, all **Accepted** |
| `docs/stories/alignment-core.md` | 8 stories, Gherkin citing captured values |
| `corpus/` | 16 cases, 64 captured legacy outputs, with provenance |

Sprint 2 is implementation against accepted decisions. See
`docs/DEMO-RUNBOOK.md` — and read its Sprint 1 section before recording, as it
flags a choice you should make deliberately.
