---
name: agent-eval-baseline
description: Before adopting a multi-agent workflow, run it beside a single-agent baseline at the same budget on a small set of real tasks, five or more runs each, and report pass^1, pass^k and cost with confidence intervals, so the extra agents earn their place in numbers.
disable-model-invocation: true
license: MIT
metadata:
  display-name: Agent Eval Baseline
  short-description: Multi-agent vs single agent at equal budget
---

# Agent eval baseline

A multi-agent workflow costs many times the tokens of one agent, and published gains often vanish once a single agent gets the same budget and the same retries. This skill measures that before the workflow is adopted: the candidate and a single-agent baseline run the same real tasks at the same budget, several times each, and the report shows accuracy, consistency and cost side by side.

The answer is one of three: **adopt** the candidate, **keep the baseline**, or **inconclusive** with how many more tasks would settle it. Keeping the single agent is a normal, good answer.

Keep the run's files in `.eval/<name>/`: the protocol, the task set, one log per run and `results.csv`. Add `.eval/` to `.git/info/exclude`. The report goes to `docs/evals/<name>.md` only when the user wants it kept.

## Steps

1. **Name the decision.** Write the one decision this eval informs ("use plan-implement-verify for bug fixes in this repo", "keep three seats in panel-verdict") and the arms: the **candidate** workflow; the **baseline**, a single agent on the candidate's strongest model with the same tools, allowed to retry until the budget runs out; and, when the user wants it, a **retry** arm that reruns a cheaper single agent and escalates to a stronger model on failure. Pick one budget unit (dollars or tokens) and one budget per task, the same for every arm. Done when each arm is one line, the budget unit and amount are written, and the user has agreed to both.
2. **Build the task set.** Pick 5 to 20 real tasks from this repo's history: a closed issue, a bug break-it confirmed, or a merged change reverted to its parent commit. Each task gets a start commit, a prompt written once and used by every arm, and a check command that decides pass or fail with no judgment. Leave out any task used to tune the candidate's prompts. Run each check on the start commit and on the known solution. Done when every task's check fails on its start commit and passes on its solution, and none was used for tuning.
3. **Freeze the protocol.** Write `.eval/<name>/protocol.md` from [references/protocol.md](references/protocol.md): arms, budget, tasks, runs per task (5 unless the user names more), the order runs go in, what is recorded, and how infrastructure errors are told apart from failures. Change nothing in it after the first run. Done when the protocol is saved and the user has seen it.
4. **Run every arm.** Run each task in each arm the agreed number of times, each run in a fresh working copy at the task's start commit, interleaving arms so a model or service change mid-eval hits them alike. A run that hits the budget stops and counts as a fail. A run lost to an infrastructure error (rate limit, crashed harness) is rerun once and logged as such. Append one row per run to `results.csv` with columns `arm,task,run,passed,cost`. Done when every task and arm has its full count of scored runs, or the missing ones are logged with their cause.
5. **Score.** Run [scripts/score.py](scripts/score.py) on `results.csv` with `--k` set to the runs per task and `--baseline` set to the baseline arm. It prints pass^1, pass^k (all k runs of a task pass), cost per task and cost per pass for each arm, and the paired difference against the baseline, each with a 95% bootstrap interval over tasks. Read [references/scoring.md](references/scoring.md) when a number looks wrong or the user asks what one means. Done when both tables are in the report.
6. **Decide.** **Adopt** when the candidate beats the baseline on pass^1 or pass^k with an interval that excludes zero, at a cost ratio the user accepts. **Keep the baseline** when the baseline is as good within the interval, or better. **Inconclusive** when the interval spans zero by a margin that more tasks could close; say roughly how many. Done when the report names one answer and the numbers behind it.

## Output

```
# Eval: <name>

Decision: <the one decision this informs>
Answer: adopt | keep the baseline | inconclusive (<what would settle it>)
Budget: <amount and unit per task>   Tasks: <n>   Runs per task: <k>

## Arms
| Arm | Workflow | Model |

## Results
<the two tables from score.py>

## Failures worth reading
- <task>, <arm>: <why it failed, from the run log>

## Caveats
- <tasks dropped, infra reruns, anything that weakens the comparison>
```
