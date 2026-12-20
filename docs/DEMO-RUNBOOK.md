# Runbook — JAligner Uplift (Pro plan, recorded walkthrough)

You are the Product Owner. You answer questions, rule on trade-offs, accept or
reject. You do not write code. Read `docs/BUDGET.md` first — on Pro the
constraint is prompts, not cash.

**Because this is recorded, nothing has to work first time on camera.** That is
a real advantage: you record the good takes, and the artefacts in `docs/` carry
the argument. Don't build a live dashboard; invest in the evidence instead.

---

## Day 0 — setup (zero prompts, all shell)

```bash
npm install -g @anthropic-ai/claude-code
claude --version

mkdir -p ~/jaligner-demo && cd ~/jaligner-demo
unzip ~/Downloads/jaligner-uplift-scaffold.zip
mv jaligner-uplift/* jaligner-uplift/.claude* . && rmdir jaligner-uplift
git init && git add -A && git commit -m "scaffold"

sudo apt-get install emboss default-jdk      # or: brew install emboss
mkdir legacy && git clone https://github.com/ahmedmoustafa/JAligner legacy/
```

Then, yourself, not via an agent:

```bash
# 1. Build the legacy core (a plain build FAILS -- see the script's header)
./harness/build_legacy.sh legacy
#    The CLI is already confirmed: <seq1> <seq2> <matrix> <open> <extend>.
#    Do NOT run `java -jar jaligner.jar` with no arguments -- it opens a Swing
#    window rather than printing usage.

# 2. Generate the corpus (free, deterministic, 15 cases)
python3 harness/make_corpus.py

# 3. Smoke-test the harness on ONE case before any agent runs
./harness/run_emboss_water.sh corpus/identical EBLOSUM62 10.0 0.5 /tmp/t.water
./harness/run_jaligner.sh     corpus/identical BLOSUM62  10.0 0.5 /tmp/t.jal
python3 harness/compare.py --case identical --jaligner /tmp/t.jal --emboss /tmp/t.water
```

If the harness is broken, every downstream prompt buys worthless evidence. Fix
it here, for free.

---

## Sprint 1 — ALREADY COMPLETE

Sprint 1's outputs are in the repo before you start:

| artefact | what it is |
|---|---|
| `docs/questions/alignment-core-questions.md` | 9 findings, each with reproducible evidence |
| `docs/adr/0001`–`0008` | 8 ADRs, **all Accepted** |
| `docs/stories/alignment-core.md` | 8 stories, Gherkin criteria citing captured values |
| `corpus/` + `corpus/PROVENANCE.md` | 16 cases, 64 captured legacy outputs |

**Decide consciously what this means for the demo.** Two honest options:

1. **Present it as done.** "Here is what the BA agent found, here are my
   rulings." Truthful, and the rulings genuinely are yours. Loses the
   live-discovery moment.
2. **Point sprint 1 at a fresh module** — the `NeedlemanWunschGotoh` classes
   next door in the same source tree — and let the agent find something you
   have not already seen. Keeps the discovery, costs about 15 prompts, and the
   existing register becomes your fallback if the agent underwhelms.

Option 2 is the better recording. Option 1 is the better use of a Pro plan.
Either way, do not pretend the register was produced during the recording.

## Sprint 2 — evidence first, then code (~25 prompts, 2–3 sessions)

Fresh session. Capture the golden master **before** the developer starts:

```
Act as qa-goldenmaster. The corpus and the golden master are already captured
(see corpus/PROVENANCE.md). Rebuild the legacy core with
harness/build_legacy.sh, re-run the capture, and confirm every value matches
what is already in corpus/*/expected/. Report any that do not -- a mismatch
means the build or the commit differs, and nothing downstream can be trusted
until it is explained. Then add the EMBOSS column.
```

Verification, not generation: one prompt. And if it disagrees, you have found
a reproducibility problem before writing any code, which is the cheapest
possible moment to find one.

Then, separate session:

```
Act as dev. Implement src/jaligner_py/ against the accepted ADRs and the
captured expectations in corpus/*/expected/. If an ADR you need does not
exist, stop and ask rather than deciding.
```

**Expect the finding here.** If the cross-check shows `IMPLEMENTATIONS_DIVERGE`
with a delta equal to the extend penalty on the `single-gap-*` cases, that is
your headline: two production bioinformatics tools disagree about affine gap
semantics, the agents found it, escalated it, and you ruled on it. Make sure it
lands as an ADR.

---

## Sprint 3 — close it out (~10 prompts, one session)

```
Act as reviewer. Review every story against its acceptance criteria, its ADRs
and the cross-check evidence. You have read-only tools; report, do not fix.
```

Then free:

```bash
./harness/standup.sh "14 days ago"     # sprint report from git, costs nothing
```

---

## Recording the walkthrough

Record in this order. Each segment stands alone, so a bad take costs only that
segment.

1. **The scorecard** (slide). Numbers first, see below.
2. **The ambiguity register** — scroll `docs/questions/`. "These are the
   questions it asked me."
3. **Your rulings** — one ADR, read aloud, especially the gap-convention one.
4. **The cross-check table** — `docs/cross-check-report.md`. Explain why
   three-way agreement matters and two-way does not.
5. **A rejected review** — `docs/reviews/`. Nothing persuades senior developers
   faster than evidence the reviewer blocked work.
6. **The diff** — 30 seconds of the Java beside the Python. Brief, or you lose
   the room.
7. **What went wrong.** Keep one failure in. A walkthrough that admits its
   rough edges is believed; one that does not is not.

Skip the live finale — it belongs to a live demo. If you want the equivalent,
record one short story delivered end to end and timestamp it.

## Scorecard

| metric | value |
|---|---|
| My hours as Product Owner | |
| Wall-clock elapsed | |
| **Prompts used** (from `/usage`) | |
| Plan cost for the fortnight | ~£16 (one month of Pro) |
| Stories delivered / attempted | |
| Times I had to step in | |
| Reviews rejected before approval | |
| Divergences found and escalated | |
| Golden-master cases passing / total | |
| Lines of Python I wrote myself | |

That prompt count and that plan cost, side by side, are the single most
persuasive pair of numbers you will put in front of IT leadership.
