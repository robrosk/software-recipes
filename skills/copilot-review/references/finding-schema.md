# Finding record

Read this in steps 3 and 4. Every seat returns this shape, and [../scripts/check_findings.py](../scripts/check_findings.py) is the one place it is enforced. The seat brief in [../fleet/reviewer.agent.md](../fleet/reviewer.agent.md) carries a filled example; when this shape changes, change the script, this file and that example together.

## Words used in this skill

- **Root cause**: the earliest line or decision whose correction removes the failure.
- **Symptom**: one place the root cause shows: a trigger with its expected and actual outcome.
- **Finding**: one seat's claim of one root cause, with every symptom it explains, as one record below.
- **Cluster**: the findings that matching says share one root cause. One cluster may hold one finding.
- **Bug**: a cluster whose symptoms fail on the PR head and whose trial fix at the cause clears them all.

## Seat output

One JSON object per seat, saved as `seat-<lab>.json`:

| Key | Type | Meaning |
| --- | --- | --- |
| `lab` | enum | `openai`, `anthropic`, `google`, `xai`, `microsoft` |
| `agent` | string | the custom agent's name, `copilot-review-<lab>` |
| `model` | string | the model exactly as `/model` lists it |
| `head_sha` | string | the head SHA the seat reviewed |
| `findings` | list | at most 5 finding records, one per root cause, most severe first; `[]` when none |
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
| `root_cause` | string | the wrong assumption or decision at `location`, in one or two sentences |
| `chain` | string | defect, then bad state, then failure, in one line |
| `violated` | string | the property the code breaks, stated as what should hold |
| `evidence` | string | the code lines at the cause, verbatim, with path and line numbers |
| `symptoms` | list | at least one `{trigger, expected, actual}`: the input or sequence, the concrete outcome the code should give, and the one it gives instead |
| `proposed_repro` | string | the test or command the seat would use to show the symptoms |
| `fix_at_cause` | string | the smallest change at `location` and which symptoms it removes; never a guard, special case or caught error at a symptom site |
| `confidence` | enum | `certain`, `likely`, `possible`; `possible` only on `blocker` or `high` |

`expected` and `actual` are values, return codes, exceptions or states, never "works" or "fails"; the script rejects a pair that is the same text. Several symptoms of one cause are one finding and count once toward the cap. The seat proposes a repro and a fix at the cause; it changes no code, and only the lead fills in the repro result, in step 7.

## Severity

- **blocker**: data loss, a security hole, or a crash on a main path; the PR should not merge with it.
- **high**: a wrong result or crash a real user will hit.
- **medium**: wrong behavior on an edge case or an error path.
- **low**: a real bug with a small effect. Seats do not report these: a low finding costs more to vote on and reproduce than it is worth, and most are noise.

Beyond the floor, `confidence` never changes routing or votes. It tells the lead how hard to look in step 7.

## Validate

Run `python3 scripts/check_findings.py seat seat-<lab>.json --diff diff.patch` on each seat file. It enforces the cap of 5, the severity and confidence floor, that each root cause's `location.file` is in the diff, and that every finding lists at least one concrete symptom. Seats whose output fails are re-asked once, together in one prompt, with the script's problems pasted into each one's task; a second failure records that seat as **failed** in `run.json` and its files in the report's Not checked list.
