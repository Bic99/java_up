# Running this on a Pro plan

## What you're working with

Pro meters usage two ways: a session limit that resets every five hours, and a
weekly limit across all models that resets at a fixed time assigned to your
account. In Claude Code terms that is roughly **10–40 prompts per five-hour
session**, and it is shared with everything you do in the Claude app. More
compute-intensive models exhaust it sooner.

So the budget is not really money — it is **prompts**. Plan the fortnight as a
prompt budget and the rest follows.

## Why agent teams are off

An agent team is several independent Claude Code instances, each with its own
context window, each loading CLAUDE.md, each sending its own requests against
that same limit. Seven teammates on Pro would plausibly exhaust a five-hour
session in a single sprint.

`.claude/settings.json` therefore ships with teams **disabled** and four agents
instead of seven. The original seven-agent set is preserved in
`.claude/agents-full-team/` — drop them back into `agents/` and set
`CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` if you ever move to Max.

## The four agents and why each model

| agent | model | effort | rationale |
|---|---|---|---|
| `ba-architect` | opus | high | Judgement work. This agent's questions *are* the demo. |
| `dev` | sonnet | medium | Porting a documented algorithm against captured values is mechanical. |
| `qa-goldenmaster` | sonnet | medium | Mostly orchestrating scripts, not reasoning. |
| `reviewer` | opus | high | Must be sharp enough to actually block work. |

`CLAUDE_CODE_SUBAGENT_MODEL: "sonnet"` in settings catches any subagent Claude
spawns on its own initiative.

## What never costs a prompt

The single biggest saving. These are deterministic, so a script does them once
and you re-run it for free:

| task | script |
|---|---|
| Generate 15 corpus cases | `harness/make_corpus.py` |
| Capture golden master + cross-check (15 × 4 = 60 runs) | `harness/crosscheck_sweep.sh` |
| Stand-up and sprint board | `harness/standup.sh` |

That last one replaces the scrum-master agent entirely. Git already knows what
was committed and `docs/reviews/` already knows what was approved; paying a
model to read them back is waste, and a script's version is harder to fudge.

**Before you ask an agent for anything, ask whether a shell loop would do it.**

## Session habits

- **`/clear` between sprints.** It costs nothing, and it means the next task
  stops paying for the previous one's history. Sprint 1's exploration of the
  Java has no business riding along through sprint 3.
- **Work in bursts.** The prompt cache lasts about an hour on a subscription,
  and subagents get five minutes unless changed. Three concentrated hours cost
  far less than the same work dribbled across a day.
- **`/usage`** breaks your usage down by skill, subagent, plugin and MCP
  server, and flags long context or frequent cache misses once one passes 10%.
  Read it after sprint 1 and re-tier before sprint 2.
- **`/context`** shows what is actually in the window right now.
- **`Esc` early.** Watch the first minute. After two failed corrections,
  `/clear` and write a better prompt rather than attempting a third.
- **Disable plugins and MCP servers you aren't using.** Their tool definitions
  ride along in every request.

## Prompt budget for the fortnight

A rough plan, assuming you want to finish inside the weekly limit with room to
spare:

| sprint | prompts | what |
|---|---|---|
| Day 0 setup | 0 | All shell. Do it yourself. |
| Sprint 1 — BA + design | ~15 | One session. The expensive, valuable one. |
| *You answer the questions* | 0 | Offline. Takes you an hour with coffee. |
| Sprint 2 — implement | ~25 | Two or three sessions across separate days |
| Sprint 3 — review | ~10 | One session, reviewer only |
| Recording | 0 | Shell + screen capture |

Roughly 50 prompts of real work. If a sprint overruns, stop and `/clear` rather
than pushing on — a fresh session with a better prompt beats a bloated one.

## If you hit the limit anyway

Pro can enable **usage credits** to keep working past the included limits, and
Pro accounts have a **limit reset** that restores the five-hour or weekly limit
to full. Keep the reset in reserve for the day you are recording.

## The honest line for the recording

Put the real numbers on the scorecard, prompt count included. An audience of
engineers will trust "this took about 50 prompts on a £16/month plan" far more
than a figure you decline to give. It is also the most persuasive argument for
the 2027 budget you will actually be asking for.
