"""Tests for skills/copilot-review/scripts/check_findings.py.

The seat brief's example output must pass the checker, so the brief and the
enforced shape cannot drift apart.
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


def brief_example() -> dict:
    text = (SKILL / "fleet" / "reviewer.agent.md").read_text(encoding="utf-8")
    block = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    return json.loads(block.group(1))


def voter_example() -> dict:
    text = (SKILL / "fleet" / "voter.agent.md").read_text(encoding="utf-8")
    block = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    return json.loads(block.group(1))


def bug(seat: dict, section_repro: tuple[str, str], trial: str = "clears_all") -> dict:
    finding = seat["findings"][0]
    return {
        "cluster": "C1", "finding_ids": [finding["id"]], "title": finding["title"],
        "severity": finding["severity"], "category": finding["category"],
        "locations": [finding["location"]], "root_cause": finding["root_cause"],
        "chain": finding["chain"], "violated": finding["violated"], "symptoms": finding["symptoms"],
        "fix_at_cause": finding["fix_at_cause"], "found_by": [finding["agent"]], "route": "agreement",
        "votes": None, "reason": "",
        "repro": {"command": "pytest -k withdraw", "head": section_repro[0], "base": section_repro[1],
                  "output": "expected balance 40, got -20",
                  "trial_fix": {"diff": "repro/C1/fix.diff", "result": trial}},
    }


def many(seat: dict, n: int) -> dict:
    seat = copy.deepcopy(seat)
    first = seat["findings"][0]
    seat["findings"] = [dict(first, id=f"anthropic-{i + 1}") for i in range(n)]
    return seat


class SeatTests(unittest.TestCase):
    def test_brief_example_passes(self):
        self.assertEqual(list(check.check_seat(brief_example())), [])

    def test_vague_outcome_is_rejected(self):
        seat = brief_example()
        symptom = seat["findings"][0]["symptoms"][0]
        symptom["actual"] = symptom["expected"]
        self.assertTrue(any("not concrete" in p for p in check.check_seat(seat)))

    def test_a_finding_needs_a_root_cause_and_symptoms(self):
        seat = brief_example()
        del seat["findings"][0]["root_cause"]
        seat["findings"][0]["symptoms"] = []
        problems = list(check.check_seat(seat))
        self.assertTrue(any("'root_cause'" in p for p in problems))
        self.assertTrue(any("'symptoms'" in p for p in problems))

    def test_cap_of_five_findings(self):
        self.assertEqual(list(check.check_seat(many(brief_example(), 5))), [])
        self.assertTrue(any("at most 5" in p for p in check.check_seat(many(brief_example(), 6))))

    def test_floor_drops_low_and_unsure_medium(self):
        seat = brief_example()
        seat["findings"][0]["severity"] = "low"
        self.assertTrue(any("'low'" in p for p in check.check_seat(seat)))
        seat["findings"][0].update(severity="medium", confidence="possible")
        self.assertTrue(any("'possible'" in p for p in check.check_seat(seat)))

    def test_root_cause_must_be_in_the_diff(self):
        diff = "--- a/src/ledger.py\n+++ b/src/ledger.py\n@@ -1 +1 @@\n"
        files = check.changed_files(diff)
        self.assertEqual(list(check.check_seat(brief_example(), "seat", files)), [])
        self.assertTrue(any("not a file the diff changes" in p
                            for p in check.check_seat(brief_example(), "seat", {"src/other.py"})))

    def test_bad_enum_and_foreign_id(self):
        seat = brief_example()
        seat["findings"][0]["severity"] = "critical"
        seat["findings"][0]["id"] = "openai-1"
        problems = list(check.check_seat(seat))
        self.assertTrue(any("'severity'" in p for p in problems))
        self.assertTrue(any("must start with 'anthropic-'" in p for p in problems))


class ClusterTests(unittest.TestCase):
    def test_every_finding_in_exactly_one_cluster(self):
        seat = brief_example()
        good = {"clusters": [{"id": "C1", "finding_ids": ["anthropic-1"],
                              "found_by": ["copilot-review-anthropic"], "match": "single"}]}
        self.assertEqual(list(check.check_clusters(good, [seat])), [])
        self.assertTrue(any("in no cluster" in p for p in check.check_clusters({"clusters": []}, [seat])))


class VoteTests(unittest.TestCase):
    def test_voter_example_passes(self):
        self.assertEqual(list(check.check_vote_reply(voter_example())), [])

    def test_a_finding_in_a_vote_reply_is_rejected(self):
        reply = voter_example()
        reply["findings"] = brief_example()["findings"]
        self.assertTrue(any("unexpected keys ['findings']" in p for p in check.check_vote_reply(reply)))

    def votes(self, severity: str, rounds: list[list[str]], verdict: str) -> dict:
        labs = ["openai", "anthropic", "xai", "microsoft"]
        made = []
        for ballots in rounds:
            votes = [{"agent": f"copilot-review-vote-{lab}", "vote": v, "reason": "r"} for lab, v in zip(labs, ballots)]
            votes.append({"agent": "copilot-review-vote-google", "vote": "real", "reason": "finder"})
            made.append({**{k: ballots.count(k) for k in check.VOTES}, "votes": votes})
        return {"packet_sha256": "f00", "clusters": [{"cluster": "C4", "severity": severity,
                "finders": ["copilot-review-google"], "rounds": made, "verdict": verdict}]}

    def test_tally_leaves_out_the_finder(self):
        clusters = {"clusters": [{"id": "C4"}]}
        doc = self.votes("high", [["real", "real", "real", "not_real"]], "real")
        self.assertEqual(list(check.check_votes(doc, clusters)), [])
        doc = self.votes("high", [["real", "real", "not_real", "not_real"]], "real")
        self.assertTrue(any("'verdict' must be 'split'" in p for p in check.check_votes(doc, clusters)))

    def test_round_two_only_for_a_severe_split(self):
        split, decided = ["real", "real", "not_real", "not_real"], ["real", "real", "real", "unsure"]
        self.assertEqual(list(check.check_votes(self.votes("high", [split, decided], "real"), None)), [])
        problems = list(check.check_votes(self.votes("medium", [split, decided], "real"), None))
        self.assertTrue(any("round 2 runs only" in p for p in problems))


class ReportTests(unittest.TestCase):
    def report(self, section: str, repro: tuple[str, str], trial: str = "clears_all") -> dict:
        seat = brief_example()
        doc = {"pr": "1", "head_sha": "abc1234", "base_sha": "def5678", "run_date": "2026-12-14",
               "seats": [{"lab": "anthropic", "agent": seat["agent"], "model": seat["model"], "status": "ran"}],
               "confirmed": [], "preexisting": [], "disputed": [], "rejected": [], "not_pursued": [],
               "summary": {"pursued": 1, "confirmed": int(section == "confirmed"), "not_pursued": 0},
               "budget_hit": [], "not_checked": []}
        doc[section].append(bug(seat, repro, trial))
        return doc

    def test_confirmed_needs_a_trial_fix_that_clears_every_symptom(self):
        problems = list(check.check_report(self.report("confirmed", ("fails", "passes"), "some_remain"), None))
        self.assertTrue(any("trial fix at the root cause" in p for p in problems))

    def test_not_pursued_and_summary(self):
        doc = self.report("confirmed", ("fails", "passes"))
        doc["not_pursued"].append({"cluster": "C2", "title": "t", "severity": "medium",
                                   "found_by": ["copilot-review-openai"], "reason": "cap"})
        clusters = {"clusters": [{"id": "C1"}, {"id": "C2"}]}
        self.assertTrue(any("'summary' must be" in p for p in check.check_report(doc, clusters)))
        doc["summary"]["not_pursued"] = 1
        self.assertEqual(list(check.check_report(doc, clusters)), [])

    def test_at_most_eight_pursued(self):
        doc = self.report("confirmed", ("fails", "passes"))
        doc["confirmed"] = [dict(doc["confirmed"][0], cluster=f"C{i}") for i in range(9)]
        doc["summary"].update(pursued=9, confirmed=9)
        self.assertTrue(any("at most 8" in p for p in check.check_report(doc, None)))

    def test_confirmed_needs_head_fail_and_base_pass(self):
        clusters = {"clusters": [{"id": "C1"}]}
        self.assertEqual(list(check.check_report(self.report("confirmed", ("fails", "passes")), clusters)), [])
        problems = list(check.check_report(self.report("confirmed", ("fails", "fails")), clusters))
        self.assertTrue(any("needs repro head=fails and base=passes" in p for p in problems))

    def test_unplaced_cluster_is_caught(self):
        clusters = {"clusters": [{"id": "C1"}, {"id": "C2"}]}
        problems = list(check.check_report(self.report("confirmed", ("fails", "passes")), clusters))
        self.assertTrue(any("'C2' is in no section" in p for p in problems))

    def test_disputed_needs_a_reason(self):
        doc = self.report("disputed", ("error", "error"))
        problems = list(check.check_report(copy.deepcopy(doc), None))
        self.assertTrue(any("'reason'" in p for p in problems))


class CleanTests(unittest.TestCase):
    def test_a_change_to_the_checkout_is_caught(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            subprocess.run(["git", "init", "-q", str(repo)], check=True)
            run = repo / ".copilot-review" / "1"
            run.mkdir(parents=True)
            (repo / ".git" / "info" / "exclude").write_text(".copilot-review/\n")
            (run / "status-before.txt").write_text("")
            self.assertEqual(list(check.check_clean(run, repo)), [])
            (repo / "patched.py").write_text("x = 1\n")
            (run / "scratch-C1").mkdir()
            problems = list(check.check_clean(run, repo))
            self.assertTrue(any("checkout changed" in p and "patched.py" in p for p in problems))
            self.assertTrue(any("scratch copy left behind" in p for p in problems))


if __name__ == "__main__":
    unittest.main()
