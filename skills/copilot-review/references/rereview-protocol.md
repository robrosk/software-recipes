# One blind vote

Read this in step 6. A kept cluster that most seats found goes straight to the report. One that fewer than half the seats found is not dropped: a real bug most models miss is what this skill exists to catch. It is not trusted on one seat's word either, so the other labs vote on it once.

There is one vote round, in one `/fleet` prompt that covers every such cluster. Never send a prompt per cluster, never a second round, and no vote ever adds a finding.

1. **Freeze one packet**, `rereview/packet.md`, with a section per cluster: its id, the `root_cause`, `chain` and `breaks_intent`, the code at the cause pasted verbatim with path and line numbers, and each command with the output the lead saw on head and the expected output. Leave out which seat found it and how many did. Record the packet's SHA-256 in `votes.json`.
2. **Send it to every voter** with the vote prompt in [fleet-setup.md](fleet-setup.md). Check each reply with `python3 scripts/check_findings.py vote <reply.json>`. A reply that misses a cluster or the format is not re-asked; its vote there counts as `unsure`. Anything else in a reply, above all a new finding, is logged under `ignored` in `run.json` and goes no further.
3. **Tally without the finders.** The finders' labs have voted once by finding the bug, so their votes are recorded but not counted. More than half the counted votes `real`: **real**. More than half `not_real`: **not real**. Anything else: **split**.

**real** and **split** stay kept, with their votes shown in the report, since the lead has already seen the commands fail. **not real** is dropped with the reason `voted_not_real`.

## votes.json

```json
{
  "packet_sha256": "<hash of packet.md>",
  "clusters": [
    {"cluster": "C4", "severity": "high", "finders": ["copilot-review-google"],
     "votes": [{"agent": "copilot-review-vote-openai", "vote": "real", "reason": "..."}],
     "real": 2, "not_real": 1, "unsure": 1, "verdict": "real"}
  ]
}
```

Done when `python3 scripts/check_findings.py votes votes.json --clusters clusters.json` prints OK.
