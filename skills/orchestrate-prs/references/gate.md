# Gate

Read this in step 10 to name the extra checks, in step 12 for each PR, and in step 14 after each wave merges. In single-branch mode, gate each slice branch with the shared feature branch as `<target>`, and read "base branch" in step 14 as the feature branch.

## The PR gate (step 12)

Run these in order and stop at the first failure; later checks are wasted on a PR that fails an earlier one.

1. **Ownership.** `git diff --name-only <target>...<branch>` lists only files the work order owns. Any other file fails the gate, whatever the change is.
2. **Report matches.** The plan-implement-verify report says clean, lists every test from the order as passing, and names no open item. A clean report that lists a stop or an open item is treated as stopped.
3. **Tests exist and fail without the change.** Each test in the order's table is in the diff. For at least the tests covering `NEVER` and `INV` items, check out the target branch with only the test files applied and confirm they fail.
4. **Check passes.** Run the project's check command on the branch, in a clean working copy. Do not trust the subagent's own run.
5. **Surgical review.** Call the Skill tool with "surgical-diff-review". Give it the work order as the approved plan: the order's Goal and done line as the goal and its check, the "Tests that define done" table as the slices, and the "Never" section, "Off limits" files and any pattern not in "Design rules" as the cut. A pattern or abstraction the order did not name is drift. Keep review subagents read-only over the diff and named context files; instruct them to skip builds and test execution because step 4 already ran the project check in a clean working copy.
6. **Contract spot check.** For each contract line the order implements, read the code path that makes it true and confirm the test exercises that path, not a mock of it.

A PR passes when all six hold. Record the verdict and the fix rounds.

## Fix rounds

The fix rounds run inside plan-implement-verify, which step 10 calls with a cap of 3: the first build plus two fix rounds. Its verifier runs checks 1, 3, 4, 5 and 6 each round (1, 3 and 6 as the extra checks step 10 names), and its findings go back to the implementer word for word. Its outcome tells you whether the code or the work order is wrong:

- **Plan gap** (the order was wrong or silent, or the subagent made a reasonable guess the order allowed): fix the order, lint it, and call plan-implement-verify again on the same branch with the fixed order and the last findings. That call gets a fresh cap of 3, because the order it builds is new; a second plan gap on the same PR goes to the user instead of a third call. Log it under "Work order fixes" in the report.
- **Capped or stalled** (the order was clear and two rounds did not get the code there, or a round fixed nothing): stop, flag the PR to the user with the verifier's last findings, and leave it open.

At most two fix rounds per call, and at most two calls per PR. Never fix a subagent's PR by hand in a way the order would not have allowed; that hides the gap from the next run.

## After a wave merges (step 14)

1. Fetch and check out the base branch as merged.
2. Run the project's check, then every test written for a contract item in this and earlier waves. A test that passed in its PR and fails here is an integration bug; it becomes a new slice in the next wave, with its own work order.
3. Diff each seam as it now exists in the code against the seam pasted in the remaining work orders. Any difference, even a renamed parameter, means each order that pastes it is updated and linted again (checks 3, 4 and 16).
4. Read every "Needs from others" and "Surprises" line in this wave's reports. Route each to the order it affects: a manifest entry to wiring, a seam change to seams and its callers, a repo fact to the conventions of every remaining order.
5. When the next wave is wiring, write its order now, against the merged entry points.

Done when the check and every contract test pass on the merged base, and every remaining order has been updated and passes the lint.
