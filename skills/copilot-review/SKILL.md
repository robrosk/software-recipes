---
name: copilot-review
description: Copilot CLI only. The best available model from each of five labs tries to break a pull request, each in its own worktree, and keeps only findings it proved with a run; the lead reruns every proof, merges findings that share a root cause, checks that a trial fix at the cause clears them, and puts findings few seats found to one blind fleet vote. Reports only, never edits the repo; fixed caps on findings, prompts and time keep every run bounded.
disable-model-invocation: true
license: MIT
metadata:
  display-name: Copilot Review
  short-description: Five labs try to break a PR; only proven bugs survive
---

# Copilot review

Five adversaries, each the best available model from a different lab (OpenAI, Anthropic, Google, xAI and Microsoft), try to break one pull request. A finding survives only when a run proves it: an exact command, the output it printed, and the output the PR's intent requires. The lead reruns every proof, traces each failure to its root cause, and reports. Fixing is left to whoever owns the code.

A run decides whether the code fails; the intent decides whether the failure is a bug. Agreement between seats only decides what gets a second look. Read [references/evidence.md](references/evidence.md) when the user asks why, or wants to change a limit.

## Hard rules

- **Report only, checked.** A seat writes only new, untracked files inside its own worktree. The lead writes only inside the run folder, apart from the agent files in step 2. Nobody edits a tracked file, fixes a bug, patches a symptom, commits, pushes, or approves or merges the PR. Every step from 2 on ends with `python3 scripts/check_findings.py clean .copilot-review/<pr>`; when it prints anything but OK, stop the run, show the user every change it lists, and change nothing back without their word.
- **One pass.** Steps run once, in order. The run never re-runs itself after a change or feeds its findings to an agent that implements them. A new run is the user's call.
- **Fixed budget.** Write these into `run.json` in step 1 and check them before every model call:

| Limit | Value |
| --- | --- |
| Findings per seat | 5, each proven by a run |
| Clusters pursued | 8; the rest are Not pursued |
| `/fleet` prompts | 3: the sweep, one re-ask for seats whose output failed the check, one vote |
| Lead verification | 15 minutes per cluster, 60 in all |

When a limit is reached, stop that stage, list what is left as Not pursued with the reason `budget`, record it under `budget_hit` in `run.json`, and go on to the report. Never raise a limit inside a run.

## Before you start

This skill needs GitHub Copilot CLI: custom agents with their own `model:`, and `/fleet` to run them in parallel. In any other harness, stop and tell the user it is Copilot-only; for one yes or no call across models there, Call the Skill tool with "panel-verdict". To hunt for bugs in a running app instead of a PR, the user can run `/break-it`.

Keep the run in `.copilot-review/<pr>/` at the repo root, and add `.copilot-review/` to `.git/info/exclude` so nothing there is committed.

## Steps

1. **Pin the PR and its intent.** Save `git status --porcelain` as `status-before.txt` in the run folder. Resolve the head SHA and the base, the merge base with the target branch, and stop now if either fails to resolve or the diff is empty. Write `diff.patch`, `pr.md` (title, description, both SHAs, linked issues, commit list) and `run.json` with the budget. Write `intent.md`: in your own words, what the PR should do, from its description, linked issues and commits, as short lines a run can be checked against. Ask the user when the intent is unclear, and before step 3 when the PR comes from a fork or an author they have not vouched for, since seats run its code. Done when the four files and `intent.md` exist and the user has answered any question.
2. **Seat the fleet.** Pick the best available model per lab on the live `/model` list, write a seat agent and a voter agent per lab, and add one worktree per seat at the head SHA, as [references/fleet-setup.md](references/fleet-setup.md) says. A lab with no model on the list is a missing seat; stop when fewer than three remain. Done when `/agent` lists every seated agent, each `model:` names a model on the current list, and every seat has `seat-<lab>/` at the head SHA.
3. **Break it, once.** Send the sweep prompt from [references/fleet-setup.md](references/fleet-setup.md). Each seat gets the diff, `intent.md` and its worktree, and returns at most 5 findings, each a root cause with the commands that prove it. Save each reply as `seat-<lab>.json` and run `python3 scripts/check_findings.py seat seat-<lab>.json --diff diff.patch --worktree seat-<lab>`. Put every seat whose output fails the format into one re-ask. A seat that changed a tracked file is marked `edited_code` and its findings are dropped. The shape is in [references/finding-schema.md](references/finding-schema.md). Done when every seat's file prints OK or the seat is marked failed or edited_code in `run.json`.
4. **Merge and cap.** Merge findings that share a root cause into clusters, rank them by how many seats found them and then by severity, and pursue the first 8, as [references/verify.md](references/verify.md) says. Done when `python3 scripts/check_findings.py clusters clusters.json seat-*.json` prints OK and at most 8 are pursued.
5. **Verify each proof yourself.** For each pursued cluster, rerun its commands in a scratch worktree at head, then at base, then at head with `fix_at_cause` applied, and remove the copy, as [references/verify.md](references/verify.md) says. Keep a cluster when the output shows the failure and the failure breaks a line of `intent.md`; drop the rest with a reason. Done when every pursued cluster has `verify/<cluster>.json` and no scratch worktree is left.
6. **One vote on what few seats found.** Put every kept cluster that fewer than half the seats found to the voters in one blind prompt, as [references/rereview-protocol.md](references/rereview-protocol.md) says. A majority `not_real` among the other labs drops it. Done when `python3 scripts/check_findings.py votes votes.json --clusters clusters.json` prints OK, or no cluster needed a vote.
7. **Report and clean up.** Remove every seat worktree and delete any agent file step 2 wrote inside the repo. Write `report.md` and `report.json` from [references/report-template.md](references/report-template.md). Show the user the report; post it on the PR only when they asked for that or their standing instructions say to. Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` and `python3 scripts/check_findings.py clean .copilot-review/<pr> --final` both print OK, and the user has the report.

## Checklist

```
- [ ] 1 status-before.txt, pr.md, diff.patch, run.json, intent.md; questions answered
- [ ] 2 seat and voter agent per lab; one worktree per seat at head
- [ ] 3 every seat-<lab>.json OK with --diff and --worktree, or seat marked failed or edited_code
- [ ] 4 clusters.json OK; at most 8 pursued
- [ ] 5 verify/<cluster>.json for each pursued cluster; scratch worktrees removed
- [ ] 6 votes.json OK, or no cluster needed a vote
- [ ] 7 report.json OK; clean --final OK; report shown
- [ ] budget held: at most 3 /fleet prompts, 60 verification minutes
```

## Output

The report from step 7: the intent; Confirmed bugs, each with its root cause, the chain to failure, the seats that found it, every command with its output and the output the intent requires, and the trial diff at the cause shown as text, never applied; Preexisting; Dropped, with a count per seat and why; Not pursued; and a one-line summary with the count per section and the worst confirmed bug.
