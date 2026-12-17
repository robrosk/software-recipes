---
name: copilot-review
description: Copilot CLI only. Review a pull request with a fleet of the best available model from each of five labs, each sweeping blind for the root causes of bugs; findings most seats agree on go straight to a repro, the rest get one batched blind re-review by the whole fleet, and every bug is confirmed by a repro of its symptoms and a trial fix at its cause in a scratch copy. Reports only, never edits the repo; fixed caps on findings, rounds and repros keep every run bounded.
disable-model-invocation: true
license: MIT
metadata:
  display-name: Copilot Review
  short-description: Five-lab blind sweep, re-review, repro-confirmed bugs
---

# Copilot review

Find the bugs in one pull request, trace each to its root cause, and prove it. Five reviewers, each the best available model from a different lab (OpenAI, Anthropic, Google, xAI and Microsoft), sweep the PR alone and report root causes with the symptoms they explain. Findings that share a root cause become one cluster. A cluster most seats found goes straight to a repro; the rest get one blind re-review by the whole fleet first. A bug is confirmed only when its symptoms fail on the PR head and a trial fix at the cause, in a scratch copy, clears them all. Fixing is left to whoever owns the code.

Agreement routes; the repro decides. Models from different labs still share many blind spots, so votes never confirm a bug on their own. Read [references/evidence.md](references/evidence.md) when the user asks why, or wants to change a threshold or a limit.

## Hard rules

- **Report only, checked.** The run never edits, creates or deletes a file outside its run folder, apart from the agent files in step 2, and never changes `head/` or `base/`. It never fixes a bug or patches a symptom in the repo, writes a test into the repo, commits, pushes, or approves or merges the PR. The only code it changes is the scratch copy for a trial fix in step 7, which that step removes. Every step from 2 on ends with `python3 scripts/check_findings.py clean .copilot-review/<pr>`; when it prints anything but OK, stop the run, show the user every change it lists, and change nothing back without their word.
- **One pass.** Steps run once, in order; no step goes back to an earlier one. The run sweeps the PR once and ends with the report. It never re-runs itself after a change or feeds its findings to an agent that implements them. A new run is the user's call.
- **Fixed budget.** Write these limits into `run.json` in step 1 and check them before every model call:

| Limit | Value |
| --- | --- |
| Findings per seat | 5 (the floor is in the seat brief) |
| Clusters pursued (voted on or reproduced) | 8; the rest are listed as Not pursued |
| `/fleet` prompts | 4: the sweep, one re-ask for seats whose output failed, vote round 1, vote round 2 |
| Matching judge calls | 10; the lead judges any further pairs itself |
| Repros | one per pursued cluster, 3 attempts or 15 minutes each, 60 minutes in all |

When a limit is reached, stop that stage, list what is left as Not pursued with the reason `budget`, record it under `budget_hit` in `run.json`, and go on to the report. Never raise a limit inside a run.

## Before you start

This skill needs GitHub Copilot CLI: custom agents with their own `model:` and `/fleet` to run them in parallel. In any other harness, stop and tell the user it is Copilot-only; for one yes or no call across models there, Call the Skill tool with "panel-verdict". To hunt for bugs in a running app instead of a PR, the user can run `/break-it`.

Keep the run in `.copilot-review/<pr>/` at the repo root, and add `.copilot-review/` to `.git/info/exclude` so nothing there is committed.

## Steps

1. **Pin the PR.** Save `git status --porcelain` of the checkout as `status-before.txt` in the run folder. Get the PR number, its full head SHA, and the base: the merge base of the head and the target branch. Add two worktrees, `git worktree add .copilot-review/<pr>/head <head>` and `git worktree add .copilot-review/<pr>/base <base>`. Write `diff.patch` (`git diff <base> <head>`), `pr.md` (title, description, both SHAs, linked issues) and `run.json` with the budget above. Done when both worktrees are at their SHAs and the four files exist.
2. **Seat the fleet.** Pick the best available model from each lab on the live `/model` list and write a seat agent and a voter agent per lab from the two templates, as [references/fleet-setup.md](references/fleet-setup.md) says. A lab with no model on the list is a missing seat; stop and tell the user when fewer than three seats remain. Done when `/agent` lists every seated `copilot-review-<lab>` and `copilot-review-vote-<lab>` agent, each file's `model:` names a model on the current list, no two seats share a lab, and `run.json` records each lab's model or that it is missing, and every agent file path you wrote.
3. **Sweep blind, once.** Send the sweep `/fleet` prompt in [references/fleet-setup.md](references/fleet-setup.md). Each finding is one root cause with the symptoms it explains. Save each seat's reply as `seat-<lab>.json` and run `python3 scripts/check_findings.py seat seat-<lab>.json --diff diff.patch`. Put every seat whose output fails into one re-ask prompt with the script's problems in its task; a second failure marks the seat failed. The shape is in [references/finding-schema.md](references/finding-schema.md). Done when every seat has a file that prints OK or is marked failed in `run.json`.
4. **Match.** Merge findings that share a root cause, never only a symptom, into clusters with the two passes in [references/matching-rules.md](references/matching-rules.md), and save `clusters.json`. Done when `python3 scripts/check_findings.py clusters clusters.json seat-*.json` prints OK.
5. **Rank and cap.** Sort clusters by how many seats found them, then by severity. Take the first 8; the rest are Not pursued with the reason `cap`. Of the 8, a cluster found by more than half the seats that ran (3 or more of 5) is routed `agreement`; any other is routed `rereview`. Record each cluster's route or `not_pursued` in `queue.json`. Done when every cluster has exactly one entry and at most 8 are pursued.
6. **Re-review blind, batched.** Put every `rereview` cluster to the voter agents in one prompt, and only the `blocker` or `high` clusters that split in one more, as [references/rereview-protocol.md](references/rereview-protocol.md) says. Real and split go to the repro queue; not real goes to Rejected; a lower-severity split is Not pursued. A finding in a vote reply is never clustered: log it under `ignored` in `run.json`. Done when `python3 scripts/check_findings.py votes votes.json --clusters clusters.json` prints OK.
7. **Reproduce on head and base, then try the fix at the cause.** For each queued cluster, write one small test file in `repro/<cluster>/` with a test per symptom that prints expected and actual, and run it against `head/` and then `base/` by path. When the symptoms fail on head, apply `fix_at_cause` to a scratch worktree in the run folder, rerun, save the diff and remove the copy, as [references/repro.md](references/repro.md) says. Set the status from its table: confirmed, preexisting, disputed or rejected. Ask the user before the first repro when the PR comes from a fork or an author they have not vouched for. Done when every queued cluster has a `repro.json` and a status, and no cluster is confirmed unless its symptoms fail on head for the claimed reason and its trial fix clears them all.
8. **Report and clean up.** Write `report.md` and `report.json` from [references/report-template.md](references/report-template.md), with every cluster in exactly one section. Remove both worktrees with `git worktree remove`, and delete any agent file that step 2 wrote inside the repo. Show the user the report. Post it on the PR as a comment only when the user asked for that or their standing instructions say to. Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` and the `clean` check both print OK, and the user has the report.

## Checklist

Copy this into the run and tick it as you go:

```
- [ ] 1 PR pinned: status-before.txt, worktrees, pr.md, diff.patch, run.json with the budget
- [ ] 2 Fleet seated: seat and voter agent per lab, models from /model
- [ ] 3 Sweep: every seat-<lab>.json OK with --diff (root causes, with symptoms), or seat marked failed
- [ ] 4 clusters.json OK
- [ ] 5 queue.json: at most 8 pursued, the rest Not pursued
- [ ] 6 votes.json OK; vote findings logged as ignored
- [ ] 7 Every queued cluster has repro.json, a trial fix result and a status; scratch copies removed
- [ ] 8 report.json OK; worktrees and repo agent files removed; checkout matches status-before.txt; report shown
- [ ] Budget held: at most 4 /fleet prompts, 10 judge calls, 60 repro minutes
- [ ] `check_findings.py clean` printed OK after every step from 2 on
```

## Output

The lead report from step 8, in the shape [references/report-template.md](references/report-template.md) gives. Its first section lists each confirmed bug by its root cause, with the chain to failure, how many seats found it, each symptom's expected and actual outcome, the repro command, and the trial diff at the cause, shown as text and never applied.
