# Fleet setup on Copilot CLI

Read this in steps 2 and 3. It comes from GitHub's Copilot docs as of December 2026 and is not yet tested, like the other Copilot sections in this repo. When Copilot behaves differently, trust what it does and tell the user this file is stale.

## Why custom agents

A skill cannot choose a model: Copilot reads only `name`, `description`, `license` and `allowed-tools` from a skill's frontmatter. A custom agent can, through `model:` in its own frontmatter. So each seat is a custom agent, and `/fleet` runs them. `/fleet` gives each subagent its own context and its own model, and subagents cannot talk to each other, so the sweep is blind without extra work. Do not use Copilot Fusion for this: it picks the models itself, and the point is one seat per lab.

## Pick the models

The skill names no model. At run time:

1. Run `/model` and read the live list. What it shows depends on the user's plan and their organization's policy.
2. For each lab (OpenAI, Anthropic, Google, xAI, Microsoft), pick the best model that lab offers on the list: its newest flagship over a smaller, faster or older one. When the user names a model for a lab, use theirs.
3. Write the exact name `/model` shows. Record it, per lab, in `run.json` in the run folder.

When a lab has no model on the list, that seat is **missing**: record it and run with the rest. Never fill a missing seat with a second model from another lab, because two seats from one lab mostly vote twice for one view.

## Write the agent files

Two templates serve all five labs, so the briefs cannot drift apart: [../fleet/reviewer.agent.md](../fleet/reviewer.agent.md) for the sweep and [../fleet/voter.agent.md](../fleet/voter.agent.md) for the vote. The seat may read, search, run commands and add files, because it must prove each finding with a run. The voter may only read and search and has no findings format at all, so a vote cannot turn into a sweep. For each seated lab, copy them to `~/.copilot/agents/copilot-review-<lab>.agent.md` and `~/.copilot/agents/copilot-review-vote-<lab>.agent.md` and replace in both:

- `<lab>` with the lab's short name: `openai`, `anthropic`, `google`, `xai` or `microsoft`.
- `<Lab>` with the lab's display name.
- the whole `model:` value with the model you picked for that lab; a lab's seat and voter use the same model.

User-level agents in `~/.copilot/agents/` keep the files out of the repo under review, so use them first. Only when Copilot does not list them (check with `/agent`), write them to `.github/agents/` in the repo instead, add each file to `.git/info/exclude` so none is committed, and delete them in step 7. Record every path you wrote in `run.json`. Rewrite the files on every run: the best model per lab changes, and a stale `model:` line quietly seats an old model.

## One worktree per seat

Each seat proves its findings in its own copy of the head, so no seat sees another's repro files and nothing runs in the user's checkout:

```
git worktree add --detach .copilot-review/<pr>/seat-<lab> <head sha>
```

`.copilot-review/` is in `.git/info/exclude`, so these never show in the checkout's status. The `seat` and `clean` checks read each worktree's status: a seat may add untracked files, never change a tracked one. Step 7 removes every seat worktree with `git worktree remove --force`.

Done when `/agent` lists every seated `copilot-review-<lab>` and `copilot-review-vote-<lab>` agent, each file's `model:` line names a model on the current `/model` list, and every seat has its worktree at the head SHA.

## The /fleet prompts

`/fleet` is built to split a task into work items, run them in waves, check the results and keep going. Left to that, a review becomes many work items, a second wave, and fixes. So every prompt here pins the work items to exactly one per named agent, forbids any other work, and ends the fleet after one wave. Name the custom agent for each item: fleet subagents default to a low-cost model when no agent is named.

A run sends at most three prompts: the sweep, one re-ask for seats whose sweep output failed the script, and the vote. Send none of them twice. A vote reply that misses the format is not re-asked; its votes count as `unsure`.

### Sweep

```
/fleet Create exactly one work item per agent below and no other work items.
Agents: copilot-review-openai, copilot-review-anthropic, copilot-review-google,
copilot-review-xai, copilot-review-microsoft.
Each item: break the pull request in the run folder
<absolute path to .copilot-review/<pr>>, working only in that agent's own
worktree <run folder>/seat-<lab>.
Lab, agent name, model and worktree for each, one line per seat.
Head SHA: <sha>.
Run one wave only. Do not verify, merge, fix or follow up on any result.
No agent edits a tracked file; each adds files only under repro/ in its own
worktree. Give each agent only its own task and never share one agent's
reply with another.
Return each agent's final reply unchanged, then stop.
```

`/tasks` shows progress. When a seat's reply comes back, save the JSON block verbatim to `seat-<lab>.json` in the run folder before you read any other seat's reply. Reading them one by one is fine; what matters is that no seat ever sees another's findings.

A format re-ask uses the same prompt, lists only the seats that failed, and adds each one's problems from the script to its item.

### Vote

The vote in [rereview-protocol.md](rereview-protocol.md) uses the voter agents, in one prompt that covers every cluster in it:

```
/fleet Create exactly one work item per agent below and no other work items.
Agents: copilot-review-vote-<lab> for every seated lab.
Each item: a vote, round 1, on every cluster in the packet
<absolute path to rereview/packet.md>.
Run folder: <absolute path to .copilot-review/<pr>>.
Run one wave only. Do not verify, merge, fix or follow up on any result, and
do not create, edit or delete any file.
Return each agent's final reply unchanged, then stop.
```

When the fleet runs anything beyond the listed items, such as a second wave, a fix or a file change, stop the run and discard that work's output. Run `python3 scripts/check_findings.py clean <run folder>`, show the user every change it lists, and change nothing back in their checkout without their word. Record it under `budget_hit` in `run.json`.
