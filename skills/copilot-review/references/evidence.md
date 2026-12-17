# Why the run works this way

Read this when the user asks why agreement does not confirm a bug, why the finders' votes are not counted, why every finding needs a run, why the run has hard limits, or wants to change a threshold or a limit. Summarized from research notes gathered in December 2026; sources at the end.

## The shape

The run follows two published review skills, adapted to Copilot's `/fleet`:

- Lauren Tan's `interrogate` skill in pstack: adversaries from several models each try to break the change in their own worktree, a finding survives only when a run proves it (the command, what it printed, what the intent requires), the lead reruns every proof, merges findings that share a root cause, and reports Intent, Findings and Dropped without applying a fix. Its root-cause principle gives the seat brief's test: the root cause is the first place the system went wrong, and a guard is a fix only when the state it handles is legitimate.
- Matt Pocock's `code-review` skill: pin the base and fail on a bad ref or an empty diff before fanning out, find the PR's spec or intent before reviewing, give each subagent a fresh context and everything it needs in its own brief, report each part as it came back without reranking across parts, and end on a one-line summary.

What this skill adds: one seat per lab, a cap on every stage, a trial fix at the cause, and one blind vote for bugs few seats found.

## A run decides, agreement routes

- Independent versions of a program fail together far more often than independence predicts (Knight and Leveson 1986). Coding agents show the same: coincident failures about 3.7 times what independence predicts, though a three-version majority vote still cut failures by about two thirds (Ron, Baudry and Monperrus 2026).
- When two language models are both wrong, they pick the same wrong answer about 60% of the time, and the correlation grows with model size and holds across providers (Kim et al. 2025). Five frontier models agreeing is weaker evidence than five independent votes.
- A ten-model vulnerability ensemble gained 7 to 12 points of precision at 60 to 70% consensus, and lost recall: one real bug found by two of ten models was voted away (arXiv 2512.12536). So a proven finding seen by one or two seats gets a vote, not a drop.
- Filtering fixes by reproducing tests doubled precision on SWT-Bench, but agents produced a working repro for only 9 to 20% of issues. Requiring a run therefore costs some real bugs that no seat could make fail. The skill accepts that: an unproven claim costs the reader more than a missed one, and every bug that survives is one the reader can watch fail.

## Why every run is capped

The first version kept every unsure finding, re-reviewed each low-agreement cluster in its own round and reproduced everything, with no budget. On a real PR that produced an endless stream of claimed bugs, review rounds without end, and new files in the repo. The evidence says to expect exactly that from uncapped LLM review:

- LLM reviewers are low precision. On SWR-Bench the best PR review system reached 16.65% precision, four tools were under 10%, and one averaged 7.6 false positives per PR; sampling several reviews raised F1 mostly through recall, not precision.
- Models lean toward calling code buggy. On PrimeVul's paired test, GPT-4 called both the vulnerable and the patched version vulnerable in 71.6% of pairs (Ding et al. 2024), and Ullah et al. (2024) found high false positive rates in every model, with answers changing across runs even at temperature 0.
- Too many false reports kill a tool: Coverity found more than 30% "easily cause problems" and targets under 20% (Bessey et al. 2010); Tricorder held 10% (Sadowski et al. 2018). Atlassian's RovoDev filters every comment and posts about 2.1 per PR (2026). An industrial review bot that did not filter drew complaints about out-of-scope suggestions and slowed PR closure from 5h52m to 8h20m (Cihan et al. 2024).
- Filtering costs some recall, and the field accepts that: LLM plus static triage at Tencent removed 94 to 98% of false alarms and kept 75 to 88% of true bugs (2026).
- Each kept guess is one more hypothesis tested, so false discoveries grow with the number of guesses. Statistics controls that by ranking and capping, not by testing everything harder. Hence 5 findings per seat, each with a run behind it and none `low`, 8 pursued clusters, and a Not pursued list instead of silent drops.
- More rounds pay off little. Voting carries most of debate's gain, more debate rounds or agents gave inconsistent gains at rising cost (Smit et al.), and Adaptive-Consistency stops sampling once answers agree with under 0.1% accuracy loss (Aggarwal et al. 2023). Hence one batched vote round and never a second.

The numbers (5, 8, 3 prompts, 60 verification minutes) are starting values from that evidence, not measured on this skill. Tune them with the confirmed over pursued line in each report: under one half across runs means tighten the floor, not add votes. A first version also had a second vote round and judge calls for matching; proof by run made both unnecessary.

## Root cause, not symptom

The first version also let seats report where a bug showed instead of what caused it, and the run then patched those symptoms, which bred new symptoms for the next pass.

- A cause is the difference whose correction makes the failure go away; the chain runs defect, bad state, failure (Zeller 2002). Hence `root_cause`, `chain` and `fix_at_cause`, and the rule that a seat with no small fix at the cause has not found it.
- Models with read and search tools trace a failure to its cause well: AutoFL beat spectrum-based localization at top-1 by 19.7% on Defects4J, and agreement across runs predicted being right (Kang et al. 2024). Agentless narrowed file, then function, then line, and its reproduction tests were its biggest gain (Xia et al. 2024).
- Patches aimed at symptoms overfit: repairs that passed their tests passed only about 75% of held-out tests (Smith et al. 2015). Hence a trial fix at the cause that must clear every symptom, and a report that never hands over a symptom patch.
- Crash reports group well by call path, not by crash line (Dang et al. 2012, ReBucket). Hence matching on root cause and merging symptom lists.

## The vote

- Voting delivers most of the gain of multi-agent debate; debate itself mostly moves agents toward each other ("Debate or Vote", 2025). The one round is a plain blind vote.
- When peers are named, models defer to them (arXiv 2510.07517). The packet never says who found a claim or how many seats did.
- A panel of diverse judges beats one large judge and shows less self-family bias (Verga et al. 2024). The finder is left out of the count because it has already voted once by finding the bug.

## The report

- Google's Tricorder kept effective false positives at or under 10% and required every finding to carry fix guidance. The report gives the root cause, each command with its output and the expected output, and the trial diff at the cause.
- Matching follows the idea behind code-scanning fingerprints: a candidate match by location first, then a same-root-cause check that the trial fix settles.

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
- SWR-Bench (2025): https://arxiv.org/pdf/2509.01494
- Ding et al. 2024, PrimeVul: https://arxiv.org/html/2403.18624v2
- Ullah et al. 2024: https://arxiv.org/html/2312.12575v3
- Bessey et al. 2010, Coverity: https://cacm.acm.org/research/a-few-billion-lines-of-code-later
- RovoDev, Atlassian (2026): https://arxiv.org/html/2601.01129v1
- Cihan et al. 2024: https://arxiv.org/html/2412.18531v2
- LLM false positive triage at Tencent (2026): https://arxiv.org/html/2601.18844v1
- Aggarwal et al. 2023, Adaptive-Consistency: https://arxiv.org/abs/2305.11860v1
- Smit et al., Should we be going MAD?: https://arxiv.org/html/2311.17371v3
- Zeller 2002, Isolating cause-effect chains: https://www.st.cs.uni-saarland.de/papers/fse2002/p201-zeller.pdf
- Kang et al. 2024, AutoFL: https://arxiv.org/html/2308.05487v3
- Xia et al. 2024, Agentless: https://arxiv.org/html/2407.01489v2
- Smith et al. 2015, Is the cure worse than the disease?: https://www.cs.washington.edu/homes/brun/pubs/pubs/Smith15fse.pdf
- Dang et al. 2012, ReBucket: https://www.microsoft.com/en-us/research/?p=260382
- pstack interrogate and principle-fix-root-causes: https://github.com/cursor/plugins/tree/main/pstack
- Matt Pocock's code-review: https://github.com/mattpocock/skills
- GitHub custom agents: https://docs.github.com/en/copilot/reference/custom-agents-configuration
- GitHub /fleet: https://blog.github.com/ai-and-ml/github-copilot/run-multiple-agents-at-once-with-fleet-in-copilot-cli/
