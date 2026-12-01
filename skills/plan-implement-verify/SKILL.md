---
name: plan-implement-verify
description: Carry one code change from an approved plan to green checks and a clean review with separate roles. A planner writes the plan with plan-the-change, an implementer subagent builds it, a verifier that did not write the code runs the checks and surgical-diff-review, and its findings go back to the implementer until the change is clean, a round cap is hit, or the same check fails twice. Use when the user asks to build a change with a plan, implement and verify loop, or with a separate agent checking the work. Use when another skill hands over an approved plan or work order to build and verify. Use when the user wants a change carried to passing checks and a clean review without stepping in between rounds.
license: MIT
metadata:
  display-name: Plan Implement Verify
  short-description: Plan, build, verify, loop until clean or capped
---

# Plan, implement, verify

Build one change as a loop of three roles that never grade their own work. The planner fixes what done means, the implementer writes the code, and the verifier checks it with fresh eyes. Findings go back to the implementer word for word. The loop ends in one of four ways, and each is a normal outcome: **clean**, **capped**, **stalled** or **plan gap**.

The loop pays for itself on a change that spans several files or has a check that can fail in non-obvious ways. For a one-file change with an obvious check, a single agent is faster and as good: make the change, Call the Skill tool with "surgical-diff-review", and tell the user why you skipped the loop. Run the loop anyway when the user or a calling skill asked for it.

Keep the run's files in `.piv/<change>/`: the frozen plan, one brief per round, and the round log. Add `.piv/` to `.git/info/exclude` so nothing there is committed.

## Steps

1. **Ground.** Read `AGENTS.md`, `CLAUDE.md` and the lint and test config when they exist. Find the base branch and the one command that checks the project (tests plus lint), then run it on the base. Done when you know the base branch and the check command, and the check passes on the base or the user has accepted a named failing baseline.
2. **Freeze the plan.** When the user or a calling skill hands over an approved plan, from plan-the-change or a work order, use it as given. Otherwise Call the Skill tool with "plan-the-change" and wait for the user to approve its plan. Save the approved plan to `.piv/<change>/plan.md` and change it only with the user's yes. Done when the saved plan has a goal check, and every slice ends on a verify check.
3. **Set the budget.** Write the round cap and the stall rule at the top of `.piv/<change>/log.md`. The cap is 3 rounds unless the user or the calling skill names another number. The cap counts the first build as round 1, so a cap of N allows N-1 fix rounds. The stall rule: the loop ends as **stalled** when a round leaves the same check failing on the same first failing line as the round before, the verifier repeats a finding from the round before (same file, same complaint), or the implementer's new diff is empty. Done when the log names the cap and the stall rule.
4. **Brief and run the implementer.** Write the implementer brief from [references/briefs.md](references/briefs.md): the plan pasted in full, the files in scope, the check command, the conventions the work needs, what never to do, and the report to return. From round 2 on, add the verifier's findings word for word, never a summary. Run one implementer subagent with the brief as its whole prompt, on the change's branch. The roles run one after another, so the implementer and the verifier can share one working copy; a separate copy per role is optional, and a caller building several changes at once gives each change its own. Done when the implementer has returned its report, or its timeout and last action are in the log.
5. **Verify with fresh eyes.** Run a verifier that did not write the code, with the verifier brief from [references/briefs.md](references/briefs.md). It gets the plan, the branch and the check command, and never the implementer's report. It runs the check command, each slice's verify check and the goal check, then Call the Skill tool with "surgical-diff-review" with the frozen plan as the approved plan. Done when every check has a result (pass, fail, or not run with the reason) and the review has a verdict.
6. **Decide the round.** Pick one outcome and log it with the round number, the failing checks and their first failing lines.
   - **Clean:** every check passed and the review verdict is clean. Go to step 7.
   - **Plan gap:** a finding says the plan itself is wrong or silent (a slice cannot pass as written, the goal check contradicts a slice, or the fix needs a module or pattern the plan does not list). Stop and take it to the user, or to the calling skill, because only they change the plan.
   - **Stalled:** the stall rule from step 3 holds. Stop.
   - **Capped:** this was the last round under the cap. Stop.
   - **Next round:** none of the above. Go back to step 4 with the findings.

   Done when the round's outcome is in the log.
7. **Report.** Write the report below from the log. The implementer may commit on the change's branch; never merge, never force-push, and push or open a pull request only when the user or the calling skill asked for it. For a stalled, capped or plan gap ending, name the last failing check, its first failing line, and what you think would settle it. Done when the report is written and its outcome matches the last line of the log.

## When another skill calls this one

A calling skill hands over the inputs for steps 1 to 3 and gets the report back. It passes: the approved plan or work order, the base branch, the change's branch, the check command, and optionally a round cap and extra checks for step 5 (for example, a file-ownership check). orchestrate-prs, for one, passes a cap of 3 to match its gate's two fix rounds. Steps 1 and 2 then skip what was handed over. When the plan is a work order, its done criteria and named tests are the slice verify checks, and its "never" and off-limits lists are the plan's cut.

## When the harness has no subagents

Play the roles yourself, in order, and say so in the report: the independence that makes the verifier useful is weaker when one context wrote the code. Start each verifier pass by reading only the plan, the diff and the check output, not your notes from implementing. When the harness lets you pick a model per subagent, put the verifier on a different model from the implementer. Read [references/evidence.md](references/evidence.md) when the user asks why the loop is built this way or wants to change the cap or the stall rule.

## Output

```
# Plan-implement-verify: <change>

Outcome: clean | capped | stalled | plan gap   Rounds: <n> of <cap>
Plan: .piv/<change>/plan.md   Branch: <branch>   Base: <base>
Roles: separate subagents | one context (no subagents)

## Rounds
| Round | Failing checks | First failing line | Review verdict | Outcome |

## Checks on the last round
- <check>: pass | fail | not run (<reason>)

## Review
<the last surgical-diff-review verdict and any drift it named>

## Open
- <what is left, and what would settle it>, or "none"
```
