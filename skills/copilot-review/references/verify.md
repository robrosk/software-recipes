# Merge, cap and verify

Read this in steps 4 and 5. The seats proved their findings in their own worktrees; here the lead groups them by root cause and checks every proof against clean code.

## Merge by root cause (step 4)

Two findings are one cluster when they name the same root cause, never only because they share a symptom. Treat them as candidates when their `location`s overlap in one file, or one's location appears in the other's `chain`; then ask: would the smallest fix at A's root cause make B's commands pass? When yes, merge and keep the earlier cause in the chain. When two findings share a symptom but name different causes, keep them apart; the trial fix in step 5 tells them apart.

Write `clusters.json`:

```json
{"clusters": [
  {"id": "C1", "finding_ids": ["anthropic-1", "openai-2"], "found_by": ["copilot-review-anthropic", "copilot-review-openai"],
   "match": "merged", "pursued": true}
]}
```

`match` is `single` for a cluster of one finding, `merged` otherwise. Rank clusters by how many seats found them, then by severity, and set `pursued` true on the first 8; the rest go to the report as Not pursued with the reason `cap`.

## Verify (step 5)

For each pursued cluster, in rank order, within 15 minutes per cluster and 60 in all:

1. `git worktree add --detach .copilot-review/<pr>/scratch-<cluster> <head>`, then copy in the `repro_files` of the cluster's findings from their seats' worktrees.
2. **Head.** Run every symptom command. Record what it printed.
3. **Base.** `git -C scratch-<cluster> checkout --detach <base>` (the copied files stay, untracked) and run the commands again.
4. **Fix at the cause.** Check out the head again, apply `fix_at_cause` by hand, and rerun. Save `git -C scratch-<cluster> diff` as `verify/<cluster>.diff`.
5. `git worktree remove --force scratch-<cluster>`.

Then decide, in this order:

| Head | Breaks a line of `intent.md` | Base | Trial fix | Result |
| --- | --- | --- | --- | --- |
| does not fail as claimed | any | any | any | dropped, `not_reproduced` |
| fails | no | any | any | dropped, `not_intent` |
| fails | yes | any | some commands still fail, or other tests break | dropped, `symptom_only`: the cause is elsewhere |
| fails | yes | passes | every command passes | kept: a candidate bug |
| fails | yes | fails | every command passes | kept: preexisting |

When the budget runs out, the clusters not yet verified go to Not pursued with the reason `budget`. Write `verify/<cluster>.json`:

```json
{"cluster": "C1", "head": "fails", "base": "passes", "trial_fix": "clears_all",
 "output": "AssertionError: assert -20 == 40", "trial_diff": "verify/C1.diff",
 "result": "kept", "reason": ""}
```

`head` and `base` are `fails`, `passes` or `error`; `trial_fix` is `clears_all`, `some_remain`, `breaks_tests` or `not_run`; `result` is `kept`, `preexisting` or `dropped`, with `reason` from the table when dropped. The scratch copy is the only place the lead ever applies a fix, and it is gone before the step ends.
