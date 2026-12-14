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

[../fleet/reviewer.agent.md](../fleet/reviewer.agent.md) is the one template for all five seats, so their briefs cannot drift apart. For each seated lab, copy it to `~/.copilot/agents/copilot-review-<lab>.agent.md` and replace:

- `<lab>` with the lab's short name: `openai`, `anthropic`, `google`, `xai` or `microsoft`.
- `<Lab>` with the lab's display name.
- the whole `model:` value with the model you picked for that lab.

User-level agents in `~/.copilot/agents/` keep the files out of the repo under review. When Copilot does not list them (check with `/agent`), write them to `.github/agents/` in the repo instead and add each file to `.git/info/exclude` so none is committed. Rewrite the files on every run: the best model per lab changes, and a stale `model:` line quietly seats an old model.

Done when `/agent` lists every seated `copilot-review-<lab>` agent and each file's `model:` line names a model on the current `/model` list.

## The /fleet prompt

Send one `/fleet` prompt that runs every seated agent once, in parallel, with the same task. Fleet subagents default to a low-cost model when no model is named, so name the custom agent for each task rather than describing the work:

```
/fleet Run each of these custom agents once, in parallel, on the same task.
Agents: copilot-review-openai, copilot-review-anthropic, copilot-review-google,
copilot-review-xai, copilot-review-microsoft.
Task: review the pull request in the run folder <absolute path to .copilot-review/<pr>>.
Lab, agent name and model for each: <lab>: <model>, one line per seat.
Head SHA: <sha>.
Give each agent only its own task. Do not share any agent's reply with another.
Return each agent's final reply unchanged.
```

`/tasks` shows progress. When a seat's reply comes back, save the JSON block verbatim to `seat-<lab>.json` in the run folder before you read any other seat's reply. Reading them one by one is fine; what matters is that no seat ever sees another's findings.

## Re-review rounds

The re-review in [rereview-protocol.md](rereview-protocol.md) uses the same five agents with a different task: send a `/fleet` prompt per round that hands every seat the packet path and asks for the vote format in that file. The agent's own output section asks for findings, so say in the task that this round wants a vote, not a sweep, and that the vote format replaces the findings format.
