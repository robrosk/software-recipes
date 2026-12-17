# Lead report

Read this in step 7. One report per run, as markdown for people and JSON for tools, both in the run folder. Every cluster appears in exactly one of Confirmed, Preexisting, Dropped or Not pursued. Report each section as the verification left it: do not rerank across sections or soften a dropped finding into a confirmed one.

## Markdown

````
# copilot-review: PR #<n>
Head <sha> | Base <sha> | Run <date>
Seats: <lab>: <model> | ... | <missing, failed or edited_code seats, or "all five ran">

## Intent
<intent.md, as checked against>

## Confirmed bugs (<count>)
### 1. <title> [<severity>]
- Root cause: <file>:<first>-<last> (<symbol>): <the wrong decision>
- Chain: <defect, then bad state, then failure>
- Breaks: "<intent line>"
- Found by: <k> of <seated> (<labs>)<, vote real/not/unsure when there was one>
- Proof, failing on head and passing on base:
  1. `<command>` printed `<output>`; the intent requires `<expected>`
- Fix at the cause makes every command pass in a trial copy; trial diff, not applied:
  ```diff
  <verify/<cluster>.diff>
  ```

## Preexisting (<count>)
<same fields as Confirmed, with "failing on head and on base">

## Dropped (<count>)
| Finding | Found by | Why: not_reproduced, not_intent, symptom_only or voted_not_real |

Per seat: <lab> found <n>, <d> dropped (<reasons>); ...

## Not pursued (<count>)
| Finding | Severity | Found by | Reason: cap or budget |

## Not checked
<paths a seat skipped, with why; seats that failed, were missing or edited code>

<one line: Confirmed <c> | Preexisting <p> | Dropped <d> | Not pursued <n> | Worst: <title, or "none">>
````

Only Confirmed is a list to fix, each at its root cause. Order it by severity, then by how many seats found it. Write every value concretely: a reader should be able to run each command, see its output and know the expected one without opening a seat's reply. The repro files and trial diffs stay in the run folder; the run never applies either to the repo.

## JSON

`report.json`:

```json
{
  "pr": "42",
  "head_sha": "<full sha>",
  "base_sha": "<full sha>",
  "run_date": "2026-12-17",
  "intent": "A withdrawal never takes the balance below zero.",
  "seats": [{"lab": "openai", "agent": "copilot-review-openai", "model": "<as /model lists it>", "status": "ran"}],
  "confirmed": [],
  "preexisting": [],
  "dropped": [],
  "not_pursued": [],
  "summary": {"confirmed": 0, "preexisting": 0, "dropped": 0, "not_pursued": 0},
  "budget_hit": [],
  "not_checked": ["src/gen/: generated code, skipped by every seat"]
}
```

Each Confirmed or Preexisting entry is one cluster:

```json
{
  "cluster": "C1",
  "finding_ids": ["anthropic-1", "openai-2"],
  "title": "Withdraw allows a negative balance on concurrent calls",
  "severity": "high",
  "category": "concurrency",
  "locations": [{"file": "src/ledger.py", "lines": [88, 94], "symbol": "Ledger.withdraw"}],
  "root_cause": "withdraw checks the balance and writes it as two steps without the account lock",
  "chain": "unlocked check then write; two calls both read balance 100; balance ends at -20",
  "breaks_intent": "A withdrawal never takes the balance below zero.",
  "symptoms": [{"command": "python -m pytest repro/test_withdraw_race.py -q",
                "output": "AssertionError: assert -20 == 40", "expected": "1 passed; balance 40"}],
  "fix_at_cause": "hold the account lock across the check and the write in Ledger.withdraw",
  "found_by": ["copilot-review-anthropic", "copilot-review-openai"],
  "route": "agreement",
  "votes": null,
  "verify": {"head": "fails", "base": "passes", "trial_fix": "clears_all", "trial_diff": "verify/C1.diff"}
}
```

- `route` is `agreement` (found by at least half the seats that ran) or `vote`; a voted cluster carries its `votes.json` entry as `votes`, whose verdict is never `not_real`.
- `locations[0]` is the root cause. A confirmed bug has `head` fails, `base` passes and `trial_fix` clears_all; a preexisting one has `head` and `base` both fails.
- A Dropped entry is `cluster`, `title`, `found_by` and `reason`. A Not pursued entry is `cluster`, `title`, `severity`, `found_by` and `reason` (`cap` or `budget`).
- `seats[].status` is `ran`, `failed`, `missing` or `edited_code`.
- At most 8 clusters are in Confirmed, Preexisting and Dropped together.

Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` prints OK.
