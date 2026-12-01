# Trace triage

Read this in step 1, for each agent run that failed, stalled or was capped. The aim is a lesson that points at the right home: most multi-agent failures come from how the work was specified or checked, not from the model, so the fix usually lands in a brief, a step or a done line.

## The row

For each failed run, fill one row:

| Field | How to fill it |
| --- | --- |
| **Run** | Which run: the skill, the slice or task, and the subagent. |
| **Category** | One of the three below. |
| **Mode** | The one mode from that category that fits best. |
| **Agent** | The agent whose action first made failure likely. Read the whole trace once, end to end, before naming it. |
| **Step** | The first step where it went wrong. Walk the trace step by step from the start; the first wrong step is often well before the step that crashed. |
| **Confidence** | High when the trace shows the wrong step plainly (a skipped check, an ignored instruction in the brief). Medium when it takes a reading of intent. Low when the trace is long, the agent never said why, or two agents share the blame. |
| **Human check** | Yes on every low-confidence row. Automated attribution of the step is unreliable, so a person confirms the agent and step before any edit is routed from that row. |

## Where the trace is

A parent agent usually sees only a subagent's final report, which is the subagent's own story of the run. Read the steps from the trace instead. Look in this order:

1. **A skill's own log.** plan-implement-verify writes `.piv/<change>/log.md`: the cap, the stall rule, and one block per round with the commit, the failing check, its first failing line, the review verdict and the outcome. For a capped or stalled loop, that log is the trace; read it top to bottom, then open the round where the outcome first went wrong.
2. **The harness's transcript.** Each harness keeps a session on disk. Paths are from each vendor's docs as of December 2026; only the Claude Code entry has been tried here.
   - **Claude Code:** the session's transcript is `~/.claude/projects/<project>/<session-id>.jsonl`, and each subagent's is `<session-id>/subagents/agent-<agent-id>.jsonl` beside it.
   - **Codex (not yet tested):** rollouts are `~/.codex/sessions/<YYYY>/<MM>/<DD>/rollout-<timestamp>-<id>.jsonl`.
   - **GitHub Copilot CLI (not yet tested):** each session's full record is under `~/.copilot/session-state/` (or `$COPILOT_HOME/session-state/`), with log files under `~/.copilot/logs/`.
3. **Only the report.** When neither exists, triage from the final report, set Confidence to low and Human check to yes, and say in the Run field that no trace was available. A report can name what failed; it rarely shows the first step that went wrong.

## Categories and modes

From the MAST taxonomy of multi-agent failures (Cemri et al., "Why Do Multi-Agent LLM Systems Fail?", arXiv:2503.13657). The usual home is where step 4 starts looking; routing.md has the exact file.

| Category | Modes | Usual home |
| --- | --- | --- |
| **Specification** | Disobeyed the task or its constraints; disobeyed its role; repeated a step; lost the conversation history; did not know when to stop | The brief or work order template, or the step that writes it |
| **Misalignment between agents** | Reset or restarted the conversation; did not ask for clarification; drifted off the task; withheld information; ignored another agent's input; reasoning and action did not match | The handoff: what one agent passes the next, and the "stop and ask" rules |
| **Verification** | Stopped too early; verified nothing or too little; verified wrongly | The done line of the step, the gate, or the verifier's brief |

When a failure fits none of these (a tool outage, a harness limit), write **Infrastructure** as the category. Such a row is usually a note, or nothing, rather than a skill edit.

## Why the human check

On a benchmark of failed multi-agent logs, the best automated method named the responsible agent about half the time and the decisive step far less often, and accuracy fell on long logs (Zhang et al., "Which Agent Causes Task Failures and When?", arXiv:2505.00212). Reading the whole trace once suits naming the agent; walking it step by step suits finding the step. Neither is good enough to edit a skill on a low-confidence call without a person looking.
