# Why the handoff works this way

Read this when the user asks why the handoff uses a file instead of the transcript, or wants to change the size limit. Numbers are as reported by each source; check the source before quoting one.

| Choice | Why | Source |
| --- | --- | --- |
| Notes outside the context window | Structured notes kept outside the window survive resets and compaction, and let an agent resume long work. | Anthropic, "Effective context engineering for AI agents" (2025) |
| Compaction keeps decisions, drops tool output | Good compaction keeps decisions, open bugs and recent files, and drops redundant tool output first. | Anthropic, "Effective context engineering for AI agents" |
| A plan and progress record the next agent reads | Long runs save the plan to memory so a fresh agent can continue when the context fills, instead of starting over. | Anthropic, "How we built our multi-agent research system" (2025) |
| Pass finished results, not the whole chat | Passing only the settled results between phases kept later phases focused. | Qian et al., ChatDev, arXiv:2307.07924 |
| A ledger of facts and plan | A manager that kept a task ledger (facts, guesses, plan) and a progress ledger did markedly better than one without them. | Fourney et al., Magentic-One, arXiv:2411.04468 |
| Ruled-out approaches written down | Agents that cannot see earlier decisions make conflicting ones. Writing down what was decided and ruled out keeps the next agent from redoing or undoing it. | Cognition, "Don't Build Multi-Agents" (2025) |
| A read-back before work starts | Losing context and ignoring earlier decisions are common multi-agent failures. A read-back catches a gap in the file before it costs work. | Cemri et al., "Why Do Multi-Agent LLM Systems Fail?" (MAST), arXiv:2503.13657 |
| Load files just in time | Pointing at files and letting the reader open them keeps the context small and current. | Anthropic, "Effective context engineering for AI agents" |

## Tuning

- **Size limit.** 100 lines is a screenful or two, small enough for a fresh agent to read whole before it starts. A run that keeps passing it has too much in Decided: move lasting decisions to their home (step 5) early.
