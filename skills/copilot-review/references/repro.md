# Confirming a bug

Read this in step 7. Votes route findings; only a repro confirms one. A bug is reported as confirmed only when a test or command fails on the PR head for the reason the finding claims.

## Before running anything

A repro runs the PR's code. When the PR comes from a fork or an author the user has not vouched for, ask the user before the first repro and run nothing until they say yes. Run every repro in the `head/` and `base/` worktrees in the run folder, never against production, real accounts or services with side effects.

## Build the repro

1. Start from the cluster's `proposed_repro` and `trigger`. Write the smallest test or command that drives the trigger and checks `violated`. Prefer a test in the project's own framework, written in `repro/<cluster>/` and run from the worktree, because the implementer can keep it as a regression test.
2. Make the failure show both outcomes: the assertion message or output must print the expected value and the actual one.
3. Give each cluster a fixed budget, about 15 minutes or three attempts, so one hard repro cannot stall the run.

## Run it on head, then on base

Run the same repro in `head/`, then in `base/`. Record each as `fails`, `passes`, `error` (it could not run: a setup crash, a missing dependency) or `not_run`.

| Head | Base | Status |
| --- | --- | --- |
| fails, for the claimed reason | passes | **confirmed** |
| fails, for the claimed reason | fails the same way | **preexisting**: real, but not this PR's doing; reported apart and not a blocker |
| passes, on the finding's own trigger | any | **rejected**: the code gives the expected outcome |
| error, or fails for another reason, or no working repro in the budget | any | **disputed**: show the attempt |

"For the claimed reason" means the failure shows the finding's `actual` outcome on the finding's `trigger`. A failing test that crashes in setup, times out, or fails an unrelated assertion does not confirm anything; it is disputed. When the code needs the PR's new API to run at all, the base run is `error` and the head result alone decides, with that noted.

A disputed cluster is not rejected. It goes in the report with the command, what happened and why it is unresolved, so a person can judge it.

## Record

Save `repro/<cluster>/repro.json`:

```json
{"command": "pytest tests/test_ledger.py::test_concurrent_withdraw",
 "test_path": "repro/C1/test_concurrent_withdraw.py",
 "head": "fails", "base": "passes",
 "output": "AssertionError: expected balance 40 and one InsufficientFunds, got balance -20 and no error"}
```

Keep `output` to the lines that show expected and actual. Done when every routed cluster has a `repro.json` and a status from the table.

## Over time

When implementers mark confirmed bugs as wrong more than about one time in ten, tighten "for the claimed reason" for that kind of finding rather than adding more votes.
