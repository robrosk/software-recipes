# Confirming a bug

Read this in step 7. Votes route findings; only a repro confirms one. A bug is reported as confirmed only when its symptoms fail on the PR head for the reason the finding claims, and a trial fix at the root cause, in a throwaway copy, makes every one of them pass. A symptom that fails with no working fix at the cause is a real symptom with a disputed cause, and patching that symptom is exactly what this skill must not hand anyone.

## Before running anything

A repro runs the PR's code. When the PR comes from a fork or an author the user has not vouched for, ask the user before the first repro and run nothing until they say yes. Run every repro against the `head/` and `base/` worktrees in the run folder, never against production, real accounts or services with side effects.

## Build the repro

1. Start from the cluster's `proposed_repro` and its symptoms. Write **one** test file, about 40 lines at most, with one test per symptom that drives its trigger and checks `violated`. Use the project's own test framework and nothing new: no new dependencies, fixtures or helpers.
2. **Keep it out of the repo.** The file lives only in `repro/<cluster>/` in the run folder. Run it against a worktree by path (for example `pytest <run>/repro/C1/test_c1.py` with `head/` as the working directory or on the import path); never copy it into `head/`, `base/` or the user's checkout. When the framework cannot run a test from outside the tree, the cluster is disputed with that reason.
3. Make the failure show both outcomes: the assertion message or output must print the expected value and the actual one.
4. Hold the budget: three attempts or 15 minutes per cluster, 60 minutes for all repros. When the run's 60 minutes are spent, the clusters left are Not pursued with the reason `budget`.

## Try the fix at the cause, in a scratch copy

When the symptoms fail on head, check that the root cause is the cause:

1. `git worktree add <run>/scratch-<cluster> <head>`: a disposable copy inside the run folder.
2. Make the smallest change `fix_at_cause` describes, at the cluster's root-cause `location` and nowhere else. Save it with `git -C <run>/scratch-<cluster> diff > <run>/repro/<cluster>/fix.diff`.
3. Run the repro against the scratch copy, then the existing tests for the files the fix touched.
4. Remove the copy with `git worktree remove --force <run>/scratch-<cluster>` in the same step.

| Symptoms on the scratch copy | Existing tests | `trial_fix.result` |
| --- | --- | --- |
| all pass | pass | `clears_all` |
| some still fail | any | `some_remain`: the cause is disputed |
| all pass | some fail | `breaks_tests`: the cause is plausible, the fix is not safe |

The trial fix shares the repro's attempts and minutes. It is never applied to the user's checkout, the PR branch, `head/` or `base/`; the report shows `fix.diff` as text, labelled as a trial, for whoever owns the code to decide on.

## Run it on head, then on base

Run the same repro in `head/`, then in `base/`. Record each as `fails`, `passes`, `error` (it could not run: a setup crash, a missing dependency) or `not_run`.

| Head | Base | Status |
| --- | --- | --- |
| fails, for the claimed reason, and the trial fix is `clears_all` | passes | **confirmed** |
| fails, for the claimed reason | fails the same way | **preexisting**: real, but not this PR's doing; reported apart and not a blocker |
| passes, on the finding's own trigger | any | **rejected**: the code gives the expected outcome |
| error, fails for another reason, the trial fix is not `clears_all`, or no working repro in the budget | any | **disputed**: show the attempt |

"For the claimed reason" means each symptom's test shows that symptom's `actual` outcome on its `trigger`. A failing test that crashes in setup, times out, or fails an unrelated assertion does not confirm anything; it is disputed. When the code needs the PR's new API to run at all, the base run is `error` and the head result alone decides, with that noted.

A disputed cluster is not rejected. It goes in the report with the command, what happened and why it is unresolved, so a person can judge it.

## Record

Save `repro/<cluster>/repro.json`:

```json
{"command": "cd head && pytest ../repro/C1/test_concurrent_withdraw.py",
 "test_path": "repro/C1/test_concurrent_withdraw.py",
 "head": "fails", "base": "passes",
 "output": "AssertionError: expected balance 40 and one InsufficientFunds, got balance -20 and no error",
 "trial_fix": {"diff": "repro/C1/fix.diff", "result": "clears_all"}}
```

Keep `output` to the lines that show expected and actual. Done when every routed cluster has a `repro.json` and a status from the table.

Done also means `python3 scripts/check_findings.py clean <run>` prints OK: `head/` and `base/` are untouched and no scratch copy is left. If it does not, something wrote into a tree: stop, delete what the run added, and treat any repro that relied on it as disputed.

## Over time

The report gives confirmed over pursued for each run. When that stays under one half across runs, or implementers mark confirmed bugs as wrong more than about one time in ten, tighten the seat brief's floor, its root-cause tracing or "for the claimed reason" for that kind of finding rather than adding more votes or rounds.
