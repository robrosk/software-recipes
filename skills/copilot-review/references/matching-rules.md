# Matching findings into clusters

Read this in step 4. Five seats often report one bug five ways, and one root cause often shows as several symptoms. Matching groups findings by root cause, never by symptom, so each bug is counted, voted on and reproduced once, and so the count of seats behind it means something.

## Two passes

1. **Candidate match (mechanical).** Two findings are candidates when their root-cause `location`s name the same file and either the same `symbol` or line ranges within 5 lines of each other, or when one's `location` appears in the other's `chain` or `evidence`.
2. **Same root cause (judged).** For each candidate pair, ask one seat that found neither finding: "Would the smallest fix at A's root cause remove B's actual outcomes? Answer yes or no with one reason." Paste both findings with the `agent`, `model` and `id` fields removed. Yes merges them. When every seat found one of the two, the lead judges and records that it did. The run allows 10 judge calls: send the candidate pairs in order of severity, and when the 10 are spent, the lead judges the remaining pairs itself in one pass and records `judge: lead`.

Findings that are not candidates are never merged, however alike their titles read. A cluster whose findings came from a judged yes is marked `judged`; a cluster that needed no judge because it holds one finding is `single`; `mechanical` is for exact duplicates (same file, same lines, same `violated`) merged without asking.

## Rules

- **One seat counts once.** When one seat reports the same bug twice, both findings join the cluster, and the seat is listed once in `found_by`.
- **One cause, many symptoms.** A merged cluster keeps the earlier cause in the chain as its root cause and joins every symptom list.
- **One symptom, different causes.** Two findings that blame the same symptom on different causes stay in different clusters; list each in the other's `competing` field and let the repro decide.
- **Same line, different bugs.** Two findings on the same line that break different properties stay in different clusters.
- **Every finding in exactly one cluster.** None dropped, none in two.

## clusters.json

```json
{
  "clusters": [
    {
      "id": "C1",
      "finding_ids": ["anthropic-1", "openai-2", "google-1"],
      "found_by": ["copilot-review-anthropic", "copilot-review-google", "copilot-review-openai"],
      "match": "judged",
      "judge": "copilot-review-xai",
      "competing": []
    }
  ]
}
```

Done when `python3 scripts/check_findings.py clusters clusters.json seat-*.json` prints OK.
