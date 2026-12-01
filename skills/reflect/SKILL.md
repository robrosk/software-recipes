---
name: reflect
description: End a session by turning each lesson, including why any agent run failed, into a proposed edit to the skill it improves, a lint rule or script, or a note, applied only once you accept it.
disable-model-invocation: true
license: MIT
metadata:
  display-name: Reflect
  short-description: Turn session lessons into skill edits
---

# Reflect

Close the learning loop. Each lesson from this session becomes a small, reviewable edit in the place that will change future behaviour, so the skills get sharper from how the user actually works.

Route each lesson to the first home that fits, in this order:

1. **The skill it improves.** A step, a completion criterion, or a reference file in the skill that was running when the lesson happened.
2. **A lint rule or script.** A check in `tools/recipes/rules.py`, a test, or a script, when a machine can catch the mistake every time.
3. **A note.** A line in `AGENTS.md`, `GLOSSARY.md`, or a new ADR in `docs/adr/`, when the lesson is project context rather than a procedure.

Propose every edit and apply only the ones the user accepts.

## Steps

1. **Triage failed agent runs.** When the session ran subagents or a multi-agent skill and a run failed, stalled or was capped (a build and verify loop that hit its round cap, a PR the orchestrate-prs gate flagged, a subagent that went off its brief), triage each one with [references/trace-triage.md](references/trace-triage.md): its failure category, the agent and the step where it first went wrong, a confidence, and a human-check flag on low confidence. Read the run's own trace, not the summary it handed back: the section "Where the trace is" in trace-triage.md says where each harness keeps one, and a plan-implement-verify run that capped or stalled has its round log at `.piv/<change>/log.md`. When only the run's final report survives, set confidence to low, which flags the row for a human check, and fill Agent and Step only as far as the report itself shows. Each row becomes a lesson for step 2, with the trace as its evidence. Done when every failed run has a row naming the trace or report it was read from, or you have noted that no run failed.
2. **Collect lessons.** Scan the session for user corrections, retries and failed attempts, surprises, and approaches the user confirmed worked. Add each row from step 1. Write each as one line with its evidence: a quoted correction, the event that showed it, or the trace triage row. Done when every lesson has evidence, or you have told the user the session held none and stopped.
3. **Keep the ones that recur.** Keep a lesson when it would change what an agent does next time on a similar task. Rewrite each kept lesson as "Next time, <behaviour>." Done when every kept lesson is a "Next time" line and each dropped one has a one-word reason (one-off, already covered, unclear).
4. **Route each lesson.** Pick the first home from the list above that fits. Read [references/routing.md](references/routing.md) to find the exact file and section; a trace triage row's category points at its usual home. Route no row flagged for a human check until the user has confirmed its agent and step. A lesson about a workflow no skill covers yet becomes a skill draft in `drafts/<name>/`. Done when every lesson names one target file and the reason that home beats the one above it, except rows still waiting on the user's check, which are listed as waiting.
5. **Draft the smallest edit.** Write each edit as a diff against the current file. Follow `AGENTS.md`: positive phrasing, steps that end on a completion criterion, no em dashes, `SKILL.md` kept to steps every run needs. Done when every routed lesson has a diff that applies cleanly.
6. **Propose.** Show the user the table below and ask them to accept, change or reject each row. Done when every row has the user's decision.
7. **Apply and verify.** Apply the accepted edits only. Run `make check` in this repo, or the project's own check elsewhere. Then Call the Skill tool with "surgical-diff-review" on the applied edits, with the accepted rows as the ask. Done when the check passes, the review verdict is clean, and you have listed what changed.

## Output

```
## Trace triage
| Run | Category | Mode | Agent | Step | Confidence | Human check |

## Lessons
| # | Next time | Evidence | Home | Target |

## Proposed edits
### 1. <target file>
<diff>

## Dropped
- <lesson>: <reason>
```
