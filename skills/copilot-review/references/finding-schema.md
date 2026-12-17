# Finding record

Read this in step 3. Every seat returns this shape, and [../scripts/check_findings.py](../scripts/check_findings.py) is the one place it is enforced. The seat brief in [../fleet/reviewer.agent.md](../fleet/reviewer.agent.md) carries a filled example; when this shape changes, change the script, this file and that example together.

## Words used in this skill

- **Intent**: what the PR should do, as the lines of `intent.md`. A failure is a bug only when it breaks one.
- **Root cause**: the first place the code does something it should not do, or fails to handle a state it should handle.
- **Symptom**: one command that shows the root cause: what it printed and what the intent requires instead.
- **Finding**: one seat's claim of one root cause, with every symptom it explains.
- **Cluster**: the findings that share one root cause. One cluster may hold one finding.
- **Bug**: a cluster whose commands fail on head when the lead reruns them, break a line of the intent, and pass once the fix at the cause is applied.

## Seat output

One JSON object per seat, saved as `seat-<lab>.json`:

| Key | Type | Meaning |
| --- | --- | --- |
| `lab` | enum | `openai`, `anthropic`, `google`, `xai`, `microsoft` |
| `agent` | string | `copilot-review-<lab>` |
| `model` | string | the model exactly as `/model` lists it |
| `head_sha` | string | the head SHA the seat broke |
| `findings` | list | at most 5 finding records, most severe first; `[]` when none |
| `not_checked` | list of strings | files or paths the seat could not review, each with why |

## Finding

| Key | Type | Rule |
| --- | --- | --- |
| `id` | string | `<lab>-<n>`, unique in the seat |
| `agent`, `model`, `head_sha` | string | the same as the seat's |
| `location` | object | the root cause: `file` (a file the diff changes), `lines` as `[first, last]`, `symbol` (`""` when none) |
| `title` | string | one line naming the wrong outcome |
| `category` | enum | `correctness`, `concurrency`, `security`, `data_loss`, `performance`, `api_contract`, `error_handling`, `resource_leak` |
| `severity` | enum | `blocker`, `high`, `medium`; `low` is never reported |
| `root_cause` | string | the wrong decision at `location`, in one or two sentences |
| `chain` | string | defect, then bad state, then failure, in one line |
| `breaks_intent` | string | the line of `intent.md` the failure breaks, quoted |
| `symptoms` | list | at least one `{command, output, expected}`: the exact command, run from the worktree root; what it printed; what the intent requires instead |
| `repro_files` | list of strings | every file the seat added, relative to its worktree; `[]` when the commands need none |
| `fix_at_cause` | string | the smallest change at `location`, as text; never a guard that hides a state that should not exist |

`output` and `expected` must differ; the script rejects a pair that is the same text. A finding with no command is not a finding.

## Validate

Run `python3 scripts/check_findings.py seat seat-<lab>.json --diff diff.patch --worktree seat-<lab>` on each seat file. It enforces the cap of 5, no `low`, that each `location.file` is in the diff, that every symptom has a command with two different outcomes, that every `repro_files` entry is a new untracked file in the worktree, and that the seat changed no tracked file.

A seat whose output fails the format is re-asked once, together with any others in one prompt, with the script's problems pasted into its task; a second failure marks it **failed**. A seat that changed a tracked file is marked **edited_code** and is not re-asked: its findings are dropped, because a run against edited code proves nothing about the PR.
