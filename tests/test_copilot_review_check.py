"""Tests for skills/copilot-review/scripts/check_findings.py.

The seat and voter briefs' example outputs must pass the checker, so the
briefs and the enforced shapes cannot drift apart.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "skills" / "copilot-review"
_spec = importlib.util.spec_from_file_location("check_findings", SKILL / "scripts" / "check_findings.py")
check = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(check)


def _example(name: str) -> dict:
    text = (SKILL / "fleet" / name).read_text(encoding="utf-8")
    return json.loads(re.search(r"```json\n(.*?)\n```", text, re.DOTALL).group(1))


def brief_example() -> dict:
    return _example("reviewer.agent.md")


def voter_example() -> dict:
    return _example("voter.agent.md")


def bug(seat: dict, head: str = "fails", base: str = "passes", trial: str = "clears_all") -> dict:
    finding = seat["findings"][0]
    return {
        "cluster": "C1", "finding_ids": [finding["id"]], "title": finding["title"],
        "severity": finding["severity"], "category": finding["category"],
        "locations": [finding["location"]], "root_cause": finding["root_cause"],
        "chain": finding["chain"], "breaks_intent": finding["breaks_intent"],
        "symptoms": finding["symptoms"], "fix_at_cause": finding["fix_at_cause"],
        "found_by": [finding["agent"]], "route": "agreement", "votes": None,
        "verify": {"head": head, "base": base, "trial_fix": trial, "trial_diff": "verify/C1.diff"},
    }


def report(seat: dict, confirmed: list, **extra) -> dict:
    doc = {
        "pr": "42", "head_sha": "abc1234", "base_sha": "def5678", "run_date": "2026-12-17",
        "intent": "A withdrawal never takes the balance below zero.",
        "seats": [{"lab": "anthropic", "status": "ran"}],
        "confirmed": confirmed, "preexisting": [], "dropped": [], "not_pursued": [],
        "summary": {"confirmed": len(confirmed), "preexisting": 0, "dropped": 0, "not_pursued": 0},
        "budget_hit": [], "not_checked": [],
    }
    doc.update(extra)
    return doc


def many(seat: dict, n: int) -> dict:
    seat = copy.deepcopy(seat)
    first = seat["findings"][0]
    seat["findings"] = [dict(first, id=f"anthropic-{i + 1}") for i in range(n)]
    return seat


def git(cwd: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(cwd), *args], check=True, capture_output=True)


def temp_repo(root: Path) -> Path:
    repo = root / "repo"
    repo.mkdir()
    git(repo, "init", "-q")
    git(repo, "config", "user.email", "test@example.com")
    git(repo, "config", "user.name", "test")
    (repo / "src").mkdir()
    (repo / "src" / "ledger.py").write_text("balance = 100\n")
    git(repo, "add", ".")
    git(repo, "commit", "-qm", "init")
    return repo


class SeatTests(unittest.TestCase):
    def test_brief_example_passes(self):
        self.assertEqual(list(check.check_seat(brief_example())), [])

    def test_output_must_differ_from_expected(self):
        seat = brief_example()
        symptom = seat["findings"][0]["symptoms"][0]
        symptom["output"] = symptom["expected"]
        self.assertTrue(any("does not show a failure" in p for p in check.check_seat(seat)))

    def test_a_finding_needs_a_command(self):
        seat = brief_example()
        del seat["findings"][0]["symptoms"][0]["command"]
        self.assertTrue(any("'command'" in p for p in check.check_seat(seat)))

    def test_a_finding_needs_a_root_cause_and_the_intent_it_breaks(self):
        seat = brief_example()
        del seat["findings"][0]["root_cause"]
        del seat["findings"][0]["breaks_intent"]
        problems = list(check.check_seat(seat))
        self.assertTrue(any("'root_cause'" in p for p in problems))
        self.assertTrue(any("'breaks_intent'" in p for p in problems))

    def test_cap_of_five_findings(self):
        self.assertEqual(list(check.check_seat(many(brief_example(), 5))), [])
        self.assertTrue(any("at most 5" in p for p in check.check_seat(many(brief_example(), 6))))

    def test_low_is_never_reported(self):
        seat = brief_example()
        seat["findings"][0]["severity"] = "low"
        self.assertTrue(any("'low'" in p for p in check.check_seat(seat)))

    def test_root_cause_must_be_in_the_diff(self):
        seat = brief_example()
        diff = "--- a/src/other.py\n+++ b/src/other.py\n"
        self.assertTrue(any("not a file the diff changes" in p for p in check.check_seat(seat, diff_files=check.changed_files(diff))))
        diff = "--- a/src/ledger.py\n+++ b/src/ledger.py\n"
        self.assertEqual(list(check.check_seat(seat, diff_files=check.changed_files(diff))), [])

    def test_repro_files_stay_inside_the_worktree(self):
        seat = brief_example()
        seat["findings"][0]["repro_files"] = ["../escape.py"]
        self.assertTrue(any("relative path inside" in p for p in check.check_seat(seat)))


class WorktreeTests(unittest.TestCase):
    def test_added_repro_files_pass_and_tracked_edits_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = temp_repo(Path(tmp))
            seat = brief_example()
            self.assertTrue(any("not a new untracked file" in p for p in check.check_seat(seat, worktree=repo)))
            (repo / "repro").mkdir()
            (repo / "repro" / "test_withdraw_race.py").write_text("assert False\n")
            self.assertEqual(list(check.check_seat(seat, worktree=repo)), [])
            (repo / "src" / "ledger.py").write_text("balance = 40\n")
            self.assertTrue(any("edited_code" in p for p in check.check_seat(seat, worktree=repo)))


class ClusterTests(unittest.TestCase):
    def test_every_finding_in_one_cluster_and_at_most_eight_pursued(self):
        seat = brief_example()
        ok = {"clusters": [{"id": "C1", "finding_ids": ["anthropic-1"], "found_by": ["copilot-review-anthropic"],
                            "match": "single", "pursued": True}]}
        self.assertEqual(list(check.check_clusters(ok, [seat])), [])
        self.assertTrue(any("in no cluster" in p for p in check.check_clusters({"clusters": []}, [seat])))
        nine = many(seat, 9)
        doc = {"clusters": [{"id": f"C{i}", "finding_ids": [f"anthropic-{i}"], "found_by": ["copilot-review-anthropic"],
                             "match": "single", "pursued": True} for i in range(1, 10)]}
        self.assertTrue(any("at most 8" in p for p in check.check_clusters(doc, [nine])))


class VoteTests(unittest.TestCase):
    def test_voter_example_passes(self):
        self.assertEqual(list(check.check_vote_reply(voter_example())), [])

    def test_a_vote_reply_carries_no_findings_and_one_round(self):
        reply = voter_example()
        reply["findings"] = []
        reply["round"] = 2
        problems = list(check.check_vote_reply(reply))
        self.assertTrue(any("unexpected keys" in p for p in problems))
        self.assertTrue(any("one vote round" in p for p in problems))

    def test_tally_leaves_out_the_finders(self):
        votes = [
            {"agent": "copilot-review-vote-google", "vote": "real", "reason": "x"},
            {"agent": "copilot-review-vote-openai", "vote": "not_real", "reason": "x"},
            {"agent": "copilot-review-vote-xai", "vote": "not_real", "reason": "x"},
            {"agent": "copilot-review-vote-anthropic", "vote": "real", "reason": "x"},
        ]
        counts, verdict = check.tally(votes, ["copilot-review-google"])
        self.assertEqual((counts["real"], counts["not_real"], verdict), (1, 2, "not_real"))
        entry = {"cluster": "C1", "severity": "high", "finders": ["copilot-review-google"], "votes": votes,
                 "real": 1, "not_real": 2, "unsure": 0, "verdict": "not_real"}
        doc = {"packet_sha256": "abc", "clusters": [entry]}
        self.assertEqual(list(check.check_votes(doc, None)), [])
        entry["verdict"] = "real"
        self.assertTrue(any("'verdict'" in p for p in check.check_votes(doc, None)))


class ReportTests(unittest.TestCase):
    def test_confirmed_needs_head_fails_base_passes_and_a_fix_at_the_cause(self):
        seat = brief_example()
        self.assertEqual(list(check.check_report(report(seat, [bug(seat)]), None)), [])
        self.assertTrue(any("trial fix" in p for p in check.check_report(report(seat, [bug(seat, trial="some_remain")]), None)))
        self.assertTrue(any("base=passes" in p for p in check.check_report(report(seat, [bug(seat, base="fails")]), None)))

    def test_a_voted_bug_carries_votes_that_are_not_not_real(self):
        seat = brief_example()
        voted = dict(bug(seat), route="vote", votes={"verdict": "not_real"})
        self.assertTrue(any("dropped" in p for p in check.check_report(report(seat, [voted]), None)))

    def test_dropped_needs_a_known_reason_and_summary_counts(self):
        seat = brief_example()
        doc = report(seat, [], dropped=[{"cluster": "C2", "title": "x", "reason": "unsure"}])
        problems = list(check.check_report(doc, None))
        self.assertTrue(any("'reason'" in p for p in problems))
        self.assertTrue(any("'summary'" in p for p in problems))

    def test_at_most_eight_pursued_and_every_cluster_placed(self):
        seat = brief_example()
        dropped = [{"cluster": f"C{i}", "title": "x", "reason": "not_reproduced"} for i in range(9)]
        doc = report(seat, [], dropped=dropped,
                     summary={"confirmed": 0, "preexisting": 0, "dropped": 9, "not_pursued": 0})
        self.assertTrue(any("at most 8" in p for p in check.check_report(doc, None)))
        clusters = {"clusters": [{"id": "C1"}, {"id": "C9"}]}
        self.assertTrue(any("'C9' is in no section" in p for p in check.check_report(report(seat, [bug(seat)]), clusters)))


class CleanTests(unittest.TestCase):
    def test_checkout_seat_worktrees_and_scratch_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = temp_repo(Path(tmp))
            run = Path(tmp) / "run"
            run.mkdir()
            (run / "status-before.txt").write_text("")
            self.assertEqual(list(check.check_clean(run, repo)), [])
            git(repo, "worktree", "add", "-q", "--detach", str(run / "seat-openai"), "HEAD")
            (run / "seat-openai" / "repro.py").write_text("x\n")
            self.assertEqual(list(check.check_clean(run, repo)), [])
            self.assertTrue(any("seat worktree left behind" in p for p in check.check_clean(run, repo, final=True)))
            (run / "seat-openai" / "src" / "ledger.py").write_text("balance = 0\n")
            self.assertTrue(any("changed a tracked file" in p for p in check.check_clean(run, repo)))
            (run / "scratch-C1").mkdir()
            self.assertTrue(any("scratch copy left behind" in p for p in check.check_clean(run, repo)))
            (repo / "src" / "ledger.py").write_text("balance = 1\n")
            self.assertTrue(any("checkout changed" in p for p in check.check_clean(run, repo)))

    def test_missing_run_folder_is_a_readable_error(self):
        self.assertEqual(check.main(["clean", "/nonexistent/run"]), 1)


if __name__ == "__main__":
    unittest.main()
