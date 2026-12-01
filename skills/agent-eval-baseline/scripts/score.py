"""Score an agent eval: pass^1, pass^k and cost per arm, with bootstrap CIs.

Input: a CSV with columns arm,task,run,passed,cost (passed is 0 or 1;
cost in dollars or tokens, one unit for every row). Infra errors are
left out of the file, not scored as fails. Standard library only.

    python3 scripts/score.py results.csv --k 5 --baseline single
"""

from __future__ import annotations

import argparse
import csv
import random
from collections import defaultdict
from math import comb
from statistics import mean


def pass_hat_k(successes: int, runs: int, k: int) -> float:
    """Chance that k runs drawn from this task's n runs all pass."""
    return comb(successes, k) / comb(runs, k) if runs >= k else float("nan")


def load(path: str) -> dict[str, dict[str, list[tuple[int, float]]]]:
    data: dict[str, dict[str, list[tuple[int, float]]]] = defaultdict(lambda: defaultdict(list))
    with open(path, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            data[row["arm"]][row["task"]].append((int(row["passed"]), float(row["cost"])))
    return data


def task_scores(runs: list[tuple[int, float]], k: int) -> tuple[float, float, float]:
    passed = [p for p, _ in runs]
    return mean(passed), pass_hat_k(sum(passed), len(passed), k), mean(c for _, c in runs)


def bootstrap(values: list[float], draws: int = 5000, seed: int = 0) -> tuple[float, float]:
    """95% interval for the mean, resampling tasks."""
    rng = random.Random(seed)
    means = sorted(mean(rng.choices(values, k=len(values))) for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("csv")
    parser.add_argument("--k", type=int, default=5)
    parser.add_argument("--baseline", default="single")
    args = parser.parse_args()

    data = load(args.csv)
    tasks = sorted(set.intersection(*(set(arm) for arm in data.values())))
    per_arm = {arm: {t: task_scores(data[arm][t], args.k) for t in tasks} for arm in data}

    print(f"Tasks scored in every arm: {len(tasks)}")
    print(f"| Arm | pass^1 (95% CI) | pass^{args.k} (95% CI) | Cost per task | Cost per pass |")
    print("| --- | --- | --- | --- | --- |")
    for arm, scores in sorted(per_arm.items()):
        p1 = [s[0] for s in scores.values()]
        pk = [s[1] for s in scores.values()]
        cost = [s[2] for s in scores.values()]
        lo1, hi1 = bootstrap(p1)
        lok, hik = bootstrap(pk)
        per_pass = sum(cost) / sum(p1) if sum(p1) else float("inf")
        print(f"| {arm} | {mean(p1):.2f} ({lo1:.2f} to {hi1:.2f}) | {mean(pk):.2f} ({lok:.2f} to {hik:.2f})"
              f" | {mean(cost):.2f} | {per_pass:.2f} |")

    base = per_arm.get(args.baseline)
    if base is None:
        return
    print(f"\nPaired difference against {args.baseline}, resampling tasks:")
    print(f"| Arm | pass^1 diff (95% CI) | pass^{args.k} diff (95% CI) | Cost ratio |")
    print("| --- | --- | --- | --- |")
    for arm, scores in sorted(per_arm.items()):
        if arm == args.baseline:
            continue
        d1 = [scores[t][0] - base[t][0] for t in tasks]
        dk = [scores[t][1] - base[t][1] for t in tasks]
        lo1, hi1 = bootstrap(d1)
        lok, hik = bootstrap(dk)
        ratio = mean(s[2] for s in scores.values()) / mean(s[2] for s in base.values())
        print(f"| {arm} | {mean(d1):+.2f} ({lo1:+.2f} to {hi1:+.2f}) | {mean(dk):+.2f} ({lok:+.2f} to {hik:+.2f})"
              f" | {ratio:.1f}x |")


if __name__ == "__main__":
    main()
