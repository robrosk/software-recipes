# Blind re-review

Read this in step 6. A pursued cluster that only one or two seats found is not dropped: a real bug that most models miss is the kind this skill exists to catch. It is not trusted either. The voter agents vote on it, blind, and the vote decides whether it is worth a repro.

Every vote round is **one** `/fleet` prompt that covers every cluster in it. Never send a prompt per cluster. There are at most two rounds, and no vote round ever adds a finding.

## Round 1: one blind vote on every re-review cluster

1. **Freeze one packet**, `rereview/packet.md`, with a section per `rereview` cluster from `queue.json`: its id, the `root_cause`, `chain`, `violated`, every symptom and the code at the cause pasted verbatim with paths and line numbers, plus the diff hunk around it. Leave out which seat found it, how many did, any `confidence`, and any other seat's view. When a cluster holds several findings, merge their wording into one neutral root cause and one list of their symptoms. Record the packet's SHA-256 in `votes.json`; once recorded, it does not change.
2. **Send it to every voter**, the finders' labs included, with the vote prompt in [fleet-setup.md](fleet-setup.md). Each voter answers alone in the format from [../fleet/voter.agent.md](../fleet/voter.agent.md): one vote per cluster. Check each reply with `python3 scripts/check_findings.py vote <reply.json>`.
3. **Read only the votes.** Keep `agent` and each `{cluster, vote, reason}`. Anything else in a reply, above all a new finding, is logged under `ignored` in `run.json` and goes no further: it does not join a cluster, a queue or the report. A voter that misses a cluster or the format is not re-asked; its vote on that cluster counts as `unsure`.
4. **Tally without the finders.** The votes of the finders' labs are recorded but not counted: a finder has already said yes once, and counting it again would let its own view break a tie. The counted votes are the other labs'.
   - More than half the counted votes are `real`: **real**.
   - More than half are `not_real`: **not real**.
   - Anything else (a tie, or too many `unsure`): **split**.

## Round 2: one prompt, only for severe splits

When a `blocker` or `high` cluster split, freeze `rereview/packet-r2.md` with just those clusters and, under each, the round 1 reasons with seat names removed and their order shuffled. Send it to every voter in one vote prompt and tally the same way, finders still not counted. Do not show the tally or who found it. There is no round 3: a split after round 2 stays split.

Debate rounds mostly move models toward each other, and named peers make them defer, so round 2 runs only when round 1 could not decide, and always anonymized.

## What each verdict does

- **real**: goes to the repro in step 7, route `rereview`.
- **split**, `blocker` or `high` after round 2: goes to the repro too, route `rereview`. Repro decides what votes could not.
- **split**, `medium`: Not pursued, with its votes and the reason `split`. A second round and a repro cost more than a medium bug most of the fleet doubts is worth.
- **not real**: goes to the report's Rejected section with the votes and the counted seats' reasons. It is never deleted.

## votes.json

One file for the run, one entry per `rereview` cluster, each round's votes as given:

```json
{
  "packet_sha256": "<hash of packet.md>",
  "clusters": [
    {
      "cluster": "C4",
      "severity": "high",
      "finders": ["copilot-review-google"],
      "rounds": [
        {"real": 2, "not_real": 1, "unsure": 1,
         "votes": [{"agent": "copilot-review-vote-openai", "vote": "real", "reason": "..."}]}
      ],
      "verdict": "real"
    }
  ]
}
```

The finders' votes stay in `votes` and are left out of the counts. A cluster has a second round only when its first round split and it is `blocker` or `high`. Done when `python3 scripts/check_findings.py votes votes.json --clusters clusters.json` prints OK.
