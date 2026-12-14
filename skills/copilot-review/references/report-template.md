# Lead report

Read this in step 8. The lead writes one report per run, as markdown for people and JSON for tools, both in the run folder. Every cluster appears in exactly one section.

## Markdown

```
# copilot-review: PR #<n>
Head <sha> | Base <sha> | Run <date>
Seats: <lab>: <model> | ... | <missing or failed seats, or "all five ran">

## Confirmed bugs (<count>)
### 1. <title> [<severity>]
- Where: <file>:<first>-<last> (<symbol>); one line per location
- Found by: <k> of <seated> (<labs>), <agreement | re-review, votes real/not/unsure>
- Trigger: <input or sequence>
- Repro: `<command>` fails on head, passes on base
- Expected: <concrete outcome>
- Actual: <concrete outcome>
- Fix hint: <one line>
- Regression test: <test_path>, keep it with the fix

## Preexisting (<count>)
<same fields as Confirmed, with "fails on head and on base">

## Disputed (<count>)
| Bug | Found by | Votes real/not/unsure | Repro | Why unresolved |

## Rejected (<count>)
| Finding | Found by | Reason (votes, or the repro passed on head) |

## Not checked
<files or paths a seat skipped, with why; seats that failed or were missing>
```

Order confirmed bugs by severity, then by how many seats found them. Write every value concretely: an implementer should be able to run the repro command, see the actual outcome, and know the expected one they are fixing toward, without reading the seats' replies.

## JSON

`report.json`:

```json
{
  "pr": "42",
  "head_sha": "<full sha>",
  "base_sha": "<full sha>",
  "run_date": "2026-12-14",
  "seats": [{"lab": "openai", "agent": "copilot-review-openai", "model": "<as /model lists it>", "status": "ran"}],
  "confirmed": [],
  "preexisting": [],
  "disputed": [],
  "rejected": [],
  "not_checked": ["src/gen/: generated code, skipped by every seat"]
}
```

Each entry in the four sections is one cluster:

```json
{
  "cluster": "C1",
  "finding_ids": ["anthropic-1", "openai-2", "google-1"],
  "title": "Withdraw allows a negative balance on concurrent calls",
  "severity": "high",
  "category": "concurrency",
  "locations": [{"file": "src/ledger.py", "lines": [88, 94], "symbol": "Ledger.withdraw"}],
  "violated": "balance >= 0 after any withdrawal",
  "trigger": "two withdraw(60) calls on a balance of 100 at the same time",
  "expected": "one call succeeds, one raises InsufficientFunds; balance 40",
  "actual": "both succeed; balance -20",
  "fix_hint": "hold the account lock across the check and the write",
  "found_by": ["copilot-review-anthropic", "copilot-review-google", "copilot-review-openai"],
  "route": "agreement",
  "votes": null,
  "repro": {"command": "...", "test_path": "...", "head": "fails", "base": "passes", "output": "..."},
  "reason": ""
}
```

- `route` is `agreement` (found by a majority of seats) or `rereview`; a re-reviewed cluster carries its `votes.json` as `votes`.
- `reason` is required in Disputed and Rejected. A cluster rejected by votes has no `repro`.
- `seats[].status` is `ran`, `failed` or `missing`.

Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` prints OK.
