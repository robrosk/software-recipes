# Why the panel works this way

Read this when the user asks why the panel votes instead of debating, or wants to change the seat count or the tally rule. Numbers are as reported by each source; check the source before quoting one.

| Choice | Why | Source |
| --- | --- | --- |
| Vote, do not debate | Most of the measured gain from multi-agent debate comes from the vote taken before any discussion. Discussion mostly flipped correct answers to wrong ones, and voting beat consensus on reasoning tasks. | Choi, Zhu, Li, "Debate or Vote", arXiv:2508.17536; Wynn, Satija, Hadfield, "Talk Isn't Always Cheap", arXiv:2509.05396; Kaesberg et al., "Voting or Consensus?", arXiv:2502.19130 |
| Independent answers first | Models conform to a visible majority, so a lone correct seat gives way once it sees the others. | Zhu et al., "Conformity in LLMs", arXiv:2410.12428 |
| Majority of independent samples | Sampling several answers and taking the majority beats a single answer on checkable tasks. | Wang et al., "Self-Consistency", arXiv:2203.11171; Li et al., "More Agents Is All You Need", arXiv:2402.05120 |
| Different models, not the author's | A model rates its own output higher. Same-provider models share the most errors, and across providers two wrong models still often agree. | Panickssery, Bowman, Feng, arXiv:2404.13076; Kim et al., "Correlated Errors", arXiv:2506.07962; Goel et al., "Great Models Think Alike", arXiv:2502.04313 |
| Seats of similar strength | Mixing a weaker model into an ensemble lowered quality compared with repeating the strongest one. | Li et al., "Self-MoA", arXiv:2502.00674 |
| A frozen packet with no authors or verdicts | Judges shift with position, length and authorship. One fixed packet with authors removed takes those cues away. | Zheng et al., "Judging LLM-as-a-Judge", arXiv:2306.05685; Panickssery et al. |
| Plain majority, no confidence weights | A confidence-weighted vote gained about two points on a small set, and stated confidence is poorly calibrated. A plain majority is simpler to audit. | Chen, Saha, Bansal, "ReConcile", arXiv:2309.13007 |
| Dissent kept word for word | Discussion that silently overturns a dissent is the main way debate goes wrong, so the dissent stays visible to whoever acts on the verdict. | Wynn et al.; Kaesberg et al. |

## Tuning

- **Seat count.** Three seats catch most single-seat errors at the lowest cost. Five help only when the harness offers five strong, different models; extra seats on similar models add cost and little independence.
- **Tally rule.** The rule counts missing votes as seated, so a panel with seats failing cannot quietly decide on one vote. A caller that wants a stricter rule for one kind of call (for example, unanimous yes before a merge) passes it as the decision rule and says so in the record.
