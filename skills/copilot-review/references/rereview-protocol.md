# Blind re-review

Read this in step 6. A cluster that only one or two seats found is not dropped: a real bug that most models miss is the kind this skill exists to catch. It is not trusted either. The whole fleet reviews it again, blind, and the vote decides whether it is worth a repro.

## Round 1: blind vote

1. **Freeze a packet** per cluster in `rereview/<cluster>/packet.md`: the claim, `violated`, `trigger`, `expected`, `actual` and the cited code pasted verbatim with paths and line numbers, plus the diff hunk around it. Leave out which seat found it, how many did, any `confidence`, and any other seat's view. When the cluster holds several findings, merge their wording into one neutral claim. Record the packet's SHA-256; once recorded, it does not change.
2. **Send it to every seat**, the finders included, in one `/fleet` round (see [fleet-setup.md](fleet-setup.md)). Each seat answers alone:

```json
{"cluster": "C4", "agent": "copilot-review-google", "vote": "real", "reason": "one line citing the packet"}
```

`vote` is `real`, `not_real` or `unsure`. A reply outside this format is re-asked once; a second miss counts as `unsure`.

3. **Tally without the finders.** The seats that found the cluster vote and their votes are recorded, but they are not counted: a finder has already said yes once, and counting it again would let its own view break a tie. The counted seats are the rest of the fleet.
   - More than half the counted seats vote `real`: **real**.
   - More than half vote `not_real`: **not real**.
   - Anything else (a tie, or too many `unsure`): **split**.

## Round 2: only on a split

Show every seat the round 1 reasons, with seat names removed and their order shuffled, and ask each to vote again with the same format. Do not show the tally or who found it. Tally the same way, finders still not counted. There is no round 3: a split after round 2 stays split.

Debate rounds mostly move models toward each other, and named peers make them defer, so round 2 runs only when round 1 could not decide, and always anonymized.

## What each verdict does

- **real**: goes to the repro in step 7, route `rereview`.
- **split**: goes to the repro too, route `rereview`. Repro decides what votes could not.
- **not real**: goes to the report's Rejected section with the votes and the counted seats' reasons. It is never deleted.

Record every vote, round by round, in `rereview/<cluster>/votes.json`:

```json
{"cluster": "C4", "packet_sha256": "<hash>", "finders": ["copilot-review-google"],
 "rounds": [{"real": 2, "not_real": 1, "unsure": 1, "votes": [{"agent": "...", "vote": "real", "reason": "..."}]}],
 "verdict": "real"}
```

The finders' votes stay in `votes` and are left out of the counts. Done when every routed cluster has a `votes.json` whose verdict follows the tally above.
