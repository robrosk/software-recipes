# Finding record

Read this in steps 3 and 4. Every seat returns this shape, and [../scripts/check_findings.py](../scripts/check_findings.py) is the one place it is enforced. The seat brief in [../fleet/reviewer.agent.md](../fleet/reviewer.agent.md) carries a filled example; when this shape changes, change the script, this file and that example together.

## Words used in this skill

- **Finding**: one seat's claim of one bug, as one record below.
- **Cluster**: the findings that matching says share one root cause. One cluster may hold one finding.
- **Bug**: a cluster whose repro fails on the PR head for the claimed reason.

## Seat output

One JSON object per seat, saved as `seat-<lab>.json`:

| Key | Type | Meaning |
| --- | --- | --- |
| `lab` | enum | `openai`, `anthropic`, `google`, `xai`, `microsoft` |
| `agent` | string | the custom agent's name, `copilot-review-<lab>` |
| `model` | string | the model exactly as `/model` lists it |
| `head_sha` | string | the head SHA the seat reviewed |
| `findings` | list | finding records, `[]` when none |
| `not_checked` | list of strings | files or paths the seat could not review, each with why |

## Finding

| Key | Type | Rule |
| --- | --- | --- |
| `id` | string | `<lab>-<n>`, unique in the seat |
| `agent`, `model`, `head_sha` | string | the same as the seat's |
| `location` | object | `file`, `lines` as `[first, last]`, `symbol` (`""` when none) |
| `title` | string | one line naming the wrong outcome |
| `category` | enum | `correctness`, `concurrency`, `security`, `data_loss`, `performance`, `api_contract`, `error_handling`, `resource_leak` |
| `severity` | enum | `blocker`, `high`, `medium`, `low` |
| `claim` | string | what goes wrong, in one or two sentences |
| `violated` | string | the property the code breaks, stated as what should hold |
| `trigger` | string | the input or sequence that causes it |
| `evidence` | string | the code lines, verbatim, with path and line numbers |
| `expected` | string | the concrete outcome the code should give for the trigger |
| `actual` | string | the concrete outcome it gives instead |
| `proposed_repro` | string | the test or command the seat would use to show it |
| `fix_hint` | string | one line on where the fix belongs |
| `confidence` | enum | `certain`, `likely`, `possible` |

`expected` and `actual` are values, return codes, exceptions or states, never "works" or "fails"; the script rejects a pair that is the same text. The seat proposes a repro; only the lead fills in the repro result, in step 7.

## Severity

- **blocker**: data loss, a security hole, or a crash on a main path; the PR should not merge with it.
- **high**: a wrong result or crash a real user will hit.
- **medium**: wrong behavior on an edge case or an error path.
- **low**: a real bug with a small effect.

`confidence` never changes routing or votes. It tells the lead how hard to look in step 7.

## Validate

Run `python3 scripts/check_findings.py seat seat-<lab>.json` on each seat file. A seat whose output fails is re-run once with the script's problems pasted into its task; a second failure records that seat as **failed** in `run.json` and its files in the report's Not checked list.
