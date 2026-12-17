# Lead report

Read this in step 8. The lead writes one report per run, as markdown for people and JSON for tools, both in the run folder. Every cluster appears in exactly one section.

## Markdown

````
# copilot-review: PR #<n>
Head <sha> | Base <sha> | Run <date>
Seats: <lab>: <model> | ... | <missing or failed seats, or "all five ran">
Pursued <p> | Confirmed <c> | Confirmed/pursued <c/p> | Not pursued <n> | Budget hit: <what, or "none">

## Confirmed bugs (<count>)
### 1. <title> [<severity>]
- Root cause: <file>:<first>-<last> (<symbol>): <the wrong assumption or decision>
- Chain: <defect, then bad state, then failure>
- Found by: <k> of <seated> (<labs>), <agreement | re-review, votes real/not/unsure>
- Symptoms, each failing on head and passing on base with `<command>`:
  1. <trigger>: expected <concrete outcome>, actual <concrete outcome>
- Fix at the cause removes all <n> symptoms in a trial copy; trial diff, not applied:
  ```diff
  <fix.diff>
  ```
- Repro test, kept in the run folder:
  ```
  <the repro test, as written>
  ```

## Preexisting (<count>)
<same fields as Confirmed, with "fails on head and on base">

## Disputed (<count>)
| Bug | Found by | Votes real/not/unsure | Repro and trial fix | Why unresolved |

## Rejected (<count>)
| Finding | Found by | Reason (votes, or the repro passed on head) |

## Not pursued (<count>)
| Finding | Severity | Found by | Reason: cap, split or budget |

## Not checked
<files or paths a seat skipped, with why; seats that failed or were missing>
````

Only Confirmed is a list to fix, and each entry is fixed at its root cause, not at its symptoms. Order it by severity, then by how many seats found them. Keep every other section to its short table or list, so nobody fixes a disputed or unpursued claim by default. The repro test and the trial diff live in the run folder and are shown here as text; the run never applies either to the repo, and whether to use them is the call of whoever owns the code. Write every value concretely: a reader should be able to run the repro command, see each actual outcome, and know the expected one, without reading the seats' replies.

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
  "not_pursued": [],
  "summary": {"pursued": 0, "confirmed": 0, "not_pursued": 0},
  "budget_hit": [],
  "not_checked": ["src/gen/: generated code, skipped by every seat"]
}
```

Each entry in Confirmed, Preexisting, Disputed and Rejected is one pursued cluster:

```json
{
  "cluster": "C1",
  "finding_ids": ["anthropic-1", "openai-2", "google-1"],
  "title": "Withdraw allows a negative balance on concurrent calls",
  "severity": "high",
  "category": "concurrency",
  "locations": [{"file": "src/ledger.py", "lines": [88, 94], "symbol": "Ledger.withdraw"}],
  "root_cause": "withdraw checks the balance and writes it as two steps without the account lock",
  "chain": "unlocked check then write; two calls both read balance 100; balance ends at -20",
  "violated": "balance >= 0 after any withdrawal",
  "symptoms": [{"trigger": "two withdraw(60) calls on a balance of 100 at the same time",
                "expected": "one call succeeds, one raises InsufficientFunds; balance 40",
                "actual": "both succeed; balance -20"}],
  "fix_at_cause": "hold the account lock across the check and the write in Ledger.withdraw; removes symptom 1",
  "found_by": ["copilot-review-anthropic", "copilot-review-google", "copilot-review-openai"],
  "route": "agreement",
  "votes": null,
  "repro": {"command": "...", "test_path": "...", "head": "fails", "base": "passes", "output": "...",
            "trial_fix": {"diff": "repro/C1/fix.diff", "result": "clears_all"}},
  "reason": ""
}
```

- `route` is `agreement` (found by a majority of seats) or `rereview`; a re-reviewed cluster carries its entry from `votes.json` as `votes`.
- `locations[0]` is the root cause. `reason` is required in Disputed and Rejected. A cluster rejected by votes has no `repro`. A confirmed bug's `trial_fix.result` is `clears_all`.
- `seats[].status` is `ran`, `failed` or `missing`.
- A Not pursued entry is short: `cluster`, `title`, `severity`, `found_by` and `reason` (`cap`, `split` or `budget`), plus `votes` for a split.
- `summary` counts the clusters in each part: pursued is the four sections together, at most 8. `budget_hit` lists each limit that cut the run short, as `run.json` recorded it.

Done when `python3 scripts/check_findings.py report report.json --clusters clusters.json` prints OK.
