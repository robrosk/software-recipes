# Scoring

Read this when a number from `scripts/score.py` looks wrong, or the user asks what one means or why the eval is built this way.

## The numbers

- **pass^1:** the share of runs that pass, averaged over tasks. How often the workflow gets a task right on one try.
- **pass^k:** for each task with `c` passes in `n` runs, the chance that `k` runs drawn from those `n` all pass, `C(c, k) / C(n, k)`, averaged over tasks. With `k = n` it is the share of tasks the workflow got right every time. It falls fast when a workflow is right only some of the time, which is what a user relying on it feels.
- **Cost per task:** the mean cost of a run, averaged over tasks.
- **Cost per pass:** total cost divided by expected passes. A cheap arm that fails often can cost more per pass than an expensive one.
- **Intervals:** 95% bootstrap intervals, resampling tasks with replacement. Tasks, not runs, are resampled because runs of one task are not independent of each other.
- **Paired difference:** for each task, the candidate's score minus the baseline's, then the mean and its interval. Pairing removes the spread that comes from some tasks being harder than others.

## Reading the result

- An interval for the difference that excludes zero is a real difference at this task count.
- An interval that spans zero is not evidence that the arms are equal. It means this many tasks cannot tell; more tasks narrow the interval roughly with the square root of the count.
- Report cost beside accuracy every time. A gain in pass^1 at 15 times the cost is a trade the user makes, not a win the eval declares.

## Why the eval is built this way

| Choice | Source |
| --- | --- |
| A single-agent baseline at equal budget, and simple retry or escalation baselines | Kapoor et al., "AI Agents That Matter", arXiv:2407.01502 (simple baselines matched complex agents at a fraction of the cost); Tran and Kiela 2026, arXiv:2604.02460 (abstract) |
| Report cost with accuracy | Kapoor et al.; Anthropic, "How we built our multi-agent research system" (multi-agent runs used about 15 times the tokens of chat) |
| pass^k from several runs per task | Yao et al., "tau-bench", arXiv:2406.12045 (pass rates fell sharply from pass^1 to pass^8) |
| Real tasks, a small set first | Anthropic, "How we built our multi-agent research system" (about 20 real cases showed early large effects) |
| Calibrate any model judge against human labels | Cemri et al., MAST, arXiv:2503.13657 (judge agreement rose with few-shot calibration) |
| Held-out tasks | Kapoor et al. (overfitting to the benchmark inflates agent results) |
