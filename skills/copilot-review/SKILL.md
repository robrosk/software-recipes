---
name: copilot-review
description: Copilot CLI only. Review a pull request with a fleet of the best available model from each of five labs, each sweeping for bugs blind; findings most seats agree on go straight to a repro, the rest get a blind re-review by the whole fleet, and every bug is confirmed by a repro with concrete expected and actual output for whoever fixes it.
disable-model-invocation: true
license: MIT
metadata:
  display-name: Copilot Review
  short-description: Five-lab blind sweep, re-review, repro-confirmed bugs
---

# Copilot review

Find the bugs in one pull request and prove each one. Five reviewers, each the best available model from a different lab (OpenAI, Anthropic, Google, xAI and Microsoft), sweep the PR alone. Their findings are matched into clusters. A cluster most seats found goes straight to a repro; one only one or two seats found gets a blind re-review by the whole fleet first. A bug counts as confirmed only when a repro fails on the PR head for the claimed reason, and the report gives the implementer the command, the expected outcome and the actual one.

Agreement routes; the repro decides. Models from different labs still share many blind spots, so votes never confirm a bug on their own. Read [references/evidence.md](references/evidence.md) when the user asks why, or wants to change a threshold.

This skill reports bugs. It never edits the PR, pushes to its branch, or approves or merges it.

## Before you start

This skill needs GitHub Copilot CLI: custom agents with their own `model:` and `/fleet` to run them in parallel. In any other harness, stop and tell the user it is Copilot-only; for one yes or no call across models there, Call the Skill tool with "panel-verdict". To hunt for bugs in a running app instead of a PR, the user can run `/break-it`.

Keep the run in `.copilot-review/<pr>/` at the repo root, and add `.copilot-review/` to `.git/info/exclude` so nothing there is committed.

## Steps

1. **Pin the PR.** Get the PR number, its full head SHA, and the base: the merge base of the head and the target branch. Add two worktrees, `git worktree add .copilot-review/<pr>/head <head>` and `git worktree add .copilot-review/<pr>/base <base>`. Write `diff.patch` (`git diff <base> <head>`) and `pr.md` (title, description, both SHAs, linked issues). Done when both worktrees are at their SHAs and `pr.md` and `diff.patch` exist.
2. **Seat the fleet.** Pick the best available model from each lab on the live `/model` list and write one custom agent per lab from the template, as [references/fleet-setup.md](references/fleet-setup.md) says. A lab with no model on the list is a missing seat; stop and tell the user when fewer than three seats remain. Done when `/agent` lists every seated `copilot-review-<lab>` agent, each file's `model:` names a model on the current list, no two seats share a lab, and `run.json` records each lab's model or that it is missing.
3. **Sweep blind.** Run every seat once in parallel with the `/fleet` prompt in [references/fleet-setup.md](references/fleet-setup.md). Save each seat's reply as `seat-<lab>.json` and run `python3 scripts/check_findings.py seat seat-<lab>.json` on it. Re-run a seat whose output fails once, with the script's problems in its task; a second failure marks the seat failed. The shape is in [references/finding-schema.md](references/finding-schema.md). Done when every seat has a file that prints OK or is marked failed in `run.json`, and `git status` in `head/` shows no changes.
4. **Match.** Merge findings that share a root cause into clusters with the two passes in [references/matching-rules.md](references/matching-rules.md), and save `clusters.json`. Done when `python3 scripts/check_findings.py clusters clusters.json seat-*.json` prints OK, which means every finding is in exactly one cluster and each seat counts once per cluster.
5. **Route by agreement.** A cluster found by more than half the seats that ran (3 or more of 5) goes to the repro queue with route `agreement`. Every other cluster goes to re-review. Nothing is dropped here. Done when every cluster is in exactly one of the two queues.
6. **Re-review blind.** Put each re-review cluster to the whole fleet as [references/rereview-protocol.md](references/rereview-protocol.md) says: a frozen packet with no finder named, one blind vote, the finders' votes recorded but not counted, and one more anonymized, shuffled round only on a split. Real and split go to the repro queue with route `rereview`; not real goes to Rejected with its votes. Done when every re-review cluster has a `votes.json` whose verdict follows the protocol's tally.
7. **Reproduce on head and base.** For each queued cluster, write the smallest repro that drives its trigger and prints expected and actual, run it in `head/` and then in `base/`, and set its status from the table in [references/repro.md](references/repro.md): confirmed, preexisting, disputed or rejected. Ask the user before the first repro when the PR comes from a fork or an author they have not vouched for. Done when every queued cluster has a `repro.json` and a status, and no cluster is confirmed without a head failure that shows its claimed actual outcome.
8. **Report.** Write `report.md` and `report.json` from [references/report-template.md](references/report-template.md), with every cluster in exactly one section, then remove both worktrees with `git worktree remove`. Show the user the report. Post it on the PR as a comment only when the user asked for that or their standing instructions say to. Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` prints OK and the user has the report.

## Checklist

Copy this into the run and tick it as you go:

```
- [ ] 1 PR pinned: head and base worktrees, pr.md, diff.patch
- [ ] 2 Fleet seated: one agent per lab, models from /model, run.json
- [ ] 3 Sweep: every seat-<lab>.json OK or seat marked failed; head/ clean
- [ ] 4 clusters.json OK
- [ ] 5 Every cluster routed: repro queue or re-review
- [ ] 6 Every re-review cluster has votes.json
- [ ] 7 Every queued cluster has repro.json and a status
- [ ] 8 report.json OK; worktrees removed; report shown
```

## Output

The lead report from step 8, in the shape [references/report-template.md](references/report-template.md) gives. Its first section lists each confirmed bug with where it is, how many seats found it, the trigger, the repro command, the expected outcome, the actual outcome and a fix hint.
