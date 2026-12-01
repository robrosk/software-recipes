---
name: panel-verdict
description: Settle a yes or no engineering call with a panel of reviewers on different models, each voting alone on the same frozen evidence packet, with the majority deciding and every dissent kept on the record. No reviewer sees another's vote and nobody discusses before voting. Use when a yes or no call (is this a bug, is this finding real, should this merge, does this change break the contract) needs independent judgments rather than one agent's opinion. Use when another skill hands over a question and evidence for a panel vote. Use when the user asks for a vote or second opinions from several models on a decision.
license: MIT
metadata:
  display-name: Panel Verdict
  short-description: Independent votes on a frozen packet, majority decides
---

# Panel verdict

Get one yes or no answer from several reviewers who cannot see each other. Each reviewer, a **seat**, reads the same frozen packet and votes alone. The majority decides, and the minority's reasons stay on the record. Independent votes are the point: discussion before a vote mostly talks correct lone dissenters out of being right.

A panel costs one review per seat, so use it where a wrong call is expensive and no check can settle it. When a test, a type check or a reproduction can answer the question, run that instead and skip the panel.

Keep the run's files in `.panel/<id>/`: the packet, one brief per seat, the votes and the record. Add `.panel/` to `.git/info/exclude` so nothing there is committed.

## Steps

1. **Frame the question.** Write the call as one question a seat can answer yes or no, and a decision rule that says what evidence makes it yes. "Is this report a bug?" becomes "Does the code break NEVER-2 on the path in the repro? Yes when the repro shows a second invoice for one order." Done when the question is one line, the rule names what counts as yes, and no wording leans toward either answer.
2. **Freeze the packet.** Write `.panel/<id>/packet.md` from the template in [references/packet.md](references/packet.md): the question, the rule, and the evidence pasted verbatim with paths and line numbers (code, diff, contract lines, repro output). Leave out who raised the question, who wrote the code, any earlier verdict, and any opinion on the answer. Record the packet's SHA-256 in the record. Done when the packet is saved, its hash is recorded, and it names no author, finder or prior vote.
3. **Seat the panel.** Seat an odd number of reviewers, 3 unless the user or the calling skill names another number, each on a different model, from different labs where the harness offers them. Seat no reviewer on the model that wrote the thing being judged. Read the section for your harness in [references/seats.md](references/seats.md). When the harness offers too few models, seat what it has and mark the panel **correlated** in the record. Done when every seat has a model, no two seats share one, and none matches the author's model, or the shortfall is recorded.
4. **Vote alone.** Launch every seat in parallel with the seat brief in [references/packet.md](references/packet.md) and the packet as its only evidence. Seats are read-only: they may open the files the packet cites, and change nothing. A seat that returns no vote, or a vote outside the brief's format, is re-run once on the same packet; a second failure is recorded as **missing**. Done when every seat has a valid vote or is recorded as missing, and the packet's hash still matches.
5. **Tally.** The verdict is the answer that a majority of all seated reviewers gave, counting missing votes as seated. When no answer reaches that majority (missing votes left too few), the verdict is **unresolved**, and the calling skill or the user decides. Never weight votes by stated confidence and never re-run a seat because of how it voted. Done when the record shows each vote and the verdict follows this rule.
6. **Keep the dissent.** Copy every minority vote's reason into the record word for word. When a dissent cites evidence in the packet that no majority reason addresses, mark it **unanswered** so the caller sees it; the verdict still stands. Nobody argues a seat out of its vote after the tally. Done when every dissent is in the record and each is marked answered or unanswered.

## When another skill calls this one

A calling skill hands over the question, the decision rule, the evidence, the model that wrote the thing being judged, and optionally a seat count. It gets the record back and acts on the verdict. An **unresolved** verdict, or an unanswered dissent on a call that changes code or the contract, goes to the user before the caller acts.

A verdict on merging a PR, or on changing the signed contract, is advice for the user to act on, never the agent. A yes is input to the user's decision, not leave to merge or to change the contract, whoever called the panel.

Read [references/evidence.md](references/evidence.md) when the user asks why the panel votes instead of debating, or wants to change the seat count or the tally rule.

## Output

```
# Panel verdict: <id>

Question: <one line>
Rule: <what counts as yes>
Packet: .panel/<id>/packet.md   SHA-256: <hash>
Seats: <n>   Panel: independent | correlated (<why>)

## Votes
| Seat | Model | Vote | Reason |

## Verdict: yes | no | unresolved
<majority count, e.g. 2 of 3 seated>

## Dissent
- Seat <n> (<model>): <reason, word for word>. Answered | Unanswered
or: none
```
