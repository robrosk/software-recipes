# Protocol

Read this in step 3 to write `.eval/<name>/protocol.md`. The protocol is frozen before the first run, so the numbers cannot be shaped by choices made after seeing some of them.

## Rules

- **Equal budget, not equal steps.** Every arm gets the same dollars or tokens per task. A single agent that may spend the candidate's budget on retries is the fair baseline; one capped at a single try is a straw man.
- **Same prompt, same tools.** Each task's prompt is written once and given to every arm. The baseline has every tool the candidate's agents have.
- **Fresh state per run.** Each run starts from a clean working copy at the task's start commit, with no memory of earlier runs.
- **Interleave.** Run the arms in an alternating order, so a model update or an outage partway through affects them alike.
- **Failures and errors are different.** A wrong answer, a failing check or a run out of budget is a fail. A rate limit, a crashed harness or a lost connection is an infrastructure error: rerun it once, log it, and leave it out of `results.csv` if it fails again.
- **No judge where a check exists.** Pass or fail comes from the task's check command. When a task truly has no automatic check, a model judge may score it only after its labels agree with a human's on a sample of runs, and the report says which tasks were judged.

## Template

```
# Protocol: <name>
Frozen: <date>, before the first run.

Decision: <one line>
Budget: <amount> <dollars | tokens> per task, per arm
Runs per task: <k>
Order: <e.g. candidate, baseline, retry, repeated k times per task>

## Arms
| Arm | Workflow | Model | Retries allowed |

## Tasks
| Task | Start commit | Prompt file | Check command | Source |

## Recorded per run
arm, task, run, passed (0 or 1), cost, wall time, stop reason
(passed, budget, failed check, infra error)

## Infra errors
Rerun once. A second failure is logged in runs/<arm>-<task>-<run>.log
and left out of results.csv.
```
