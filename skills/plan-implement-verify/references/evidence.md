# Why the loop is built this way

Read this when the user asks why the loop works the way it does, or wants to change the round cap or the stall rule. Numbers are as reported by each source; check the source before quoting one.

| Choice | Why | Source |
| --- | --- | --- |
| A single agent for small changes | Production guides treat one agent with good tools as the default. Extra agents pay off on wide, parallel work and cost many times the tokens. | Anthropic, "Building effective agents" (2024); Anthropic, "How we built our multi-agent research system" (2025); Cognition, "Don't Build Multi-Agents" (2025) |
| Tests and checks as the evaluator | Evaluator-optimizer loops work when the evaluation is objective. Running the code and feeding results back raised pass rates over generation alone. | Anthropic, "Building effective agents"; Hong et al., MetaGPT, arXiv:2308.00352 |
| A verifier that did not write the code | Missing or wrong verification is a large share of multi-agent failures, and models favour their own output when they grade it. | Cemri et al., "Why Do Multi-Agent LLM Systems Fail?" (MAST), arXiv:2503.13657; Panickssery, Bowman, Feng, arXiv:2404.13076 |
| Verify at two levels | The checks can pass while the goal is missed. MAST found that adding a verifier is "not a silver bullet", so the goal check runs beside the unit checks. | MAST |
| A hard round cap in the skill, not in the prompt | Step repetition and not knowing when to stop are the two largest single failure modes. Frameworks that work set the cap in the harness. | MAST; Li et al., CAMEL, arXiv:2303.17760; Qian et al., ChatDev, arXiv:2307.07924 |
| The stall rule | A manager that counts rounds without progress and stops or replans recovered much of what open-ended loops lost. | Fourney et al., Magentic-One, arXiv:2411.04468 |
| Findings forwarded word for word | A supervisor that paraphrases sub-agent output loses accuracy; forwarding it directly did better. | LangChain, "Benchmarking Multi-Agent Architectures" (2025) |
| Full briefs, short reports | Delegates do well with the objective, output format, tools and boundaries spelled out, and return condensed results to keep the orchestrator's context small. | Anthropic multi-agent research system; Anthropic, "Effective context engineering for AI agents" (2025) |
| The verifier on another model when possible | Errors correlate within a model family. Different models catch more, though they still share many errors. | Kim et al., arXiv:2506.07962; Goel et al., arXiv:2502.04313 |

## Tuning

- **Cap.** Three rounds fits most changes. Raise it only when each round has been fixing real findings; when the same finding comes back, raising the cap only spends more.
- **Stall rule.** Matching on the first failing line catches a fix that moved nothing. Matching a repeated finding catches a review loop that keeps raising the same point while every check passes, a round before the cap would. When a check's output changes on every run (timestamps, random seeds), match on the test name instead and say so in the log.
