# Why the run works this way

Read this when the user asks why agreement does not confirm a bug, why the finders' votes are not counted, or wants to change a threshold. Summarized from research notes gathered in December 2026; sources at the end.

## Agreement routes, repro decides

- Independent versions of a program fail together far more often than independence predicts (Knight and Leveson 1986). Coding agents show the same: coincident failures about 3.7 times what independence predicts, though a three-version majority vote still cut failures by about two thirds (Ron, Baudry and Monperrus 2026).
- When two language models are both wrong, they pick the same wrong answer about 60% of the time, and the correlation grows with model size and holds across providers (Kim et al. 2025). Five frontier models agreeing is weaker evidence than five independent votes.
- A ten-model vulnerability ensemble gained 7 to 12 points of precision at 60 to 70% consensus, and lost recall: one real bug found by two of ten models was voted away (arXiv 2512.12536). So a finding seen by one or two seats is re-reviewed, never dropped.
- Filtering fixes by reproducing tests doubled precision on SWT-Bench, but agents produced a working repro for only 9 to 20% of issues. So a missing repro makes a finding disputed, not rejected.

## The re-review round

- Voting delivers most of the gain of multi-agent debate; debate itself mostly moves agents toward each other ("Debate or Vote", 2025). Round 1 is a plain blind vote.
- When peers are named, models defer to them; anonymizing and shuffling peers' reasons cut dropped correct answers by 64% (arXiv 2510.07517). Round 2 shows reasons only without names and in shuffled order.
- A panel of diverse judges beats one large judge and shows less self-family bias (Verga et al. 2024). The finder is left out of the count because it has already voted once by finding the bug.

## The report

- Google's Tricorder kept effective false positives at or under 10% and required every finding to carry fix guidance. The report gives the repro, the expected and actual outcome, and a fix hint, and the repro test doubles as the regression test.
- Matching follows the idea behind code-scanning fingerprints: a mechanical candidate match first, then a judged same-root-cause check.

## Later, with a history of runs

Fleiss' kappa over many PRs shows how much the seats really agree. With a log of confirmed and rejected bugs, a Dawid-Skene model can weight each seat by its track record. Neither is part of a run today.

## Sources

- Knight and Leveson 1986: https://ntrs.nasa.gov/api/citations/19870002808/downloads/19870002808.pdf
- Ron, Baudry, Monperrus 2026: https://arxiv.org/pdf/2606.20158
- Kim et al. 2025: https://arxiv.org/abs/2506.07962v1
- Diverse LLMs vs. vulnerabilities: https://arxiv.org/html/2512.12536
- Debate or Vote: https://arxiv.org/abs/2508.17536v1
- Anonymization study: https://arxiv.org/html/2510.07517v4
- Verga et al. 2024: https://arxiv.org/abs/2404.18796v2
- SWT-Bench: https://arxiv.org/html/2406.12952v3
- Tricorder: https://6826.csail.mit.edu/2020/papers/google-analysis-cacm.pdf
- GitHub custom agents: https://docs.github.com/en/copilot/reference/custom-agents-configuration
- GitHub /fleet: https://blog.github.com/ai-and-ml/github-copilot/run-multiple-agents-at-once-with-fleet-in-copilot-cli/
