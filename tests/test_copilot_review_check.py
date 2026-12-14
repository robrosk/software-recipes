"""Tests for skills/copilot-review/scripts/check_findings.py.

The seat brief's example output must pass the checker, so the brief and the
enforced shape cannot drift apart.
"""

from __future__ import annotations

import copy
import importlib.util
import json
import re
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


def bug(seat: dict, section_repro: tuple[str, str]) -> dict:
    finding = seat["findings"][0]
    return {
        "cluster": "C1", "finding_ids": [finding["id"]], "title": finding["title"],
        "severity": finding["severity"], "category": finding["category"],
        "locations": [finding["location"]], "violated": finding["violated"],
        "trigger": finding["trigger"], "expected": finding["expected"], "actual": finding["actual"],
        "fix_hint": finding["fix_hint"], "found_by": [finding["agent"]], "route": "agreement",
        "votes": None, "reason": "",
        "repro": {"command": "pytest -k withdraw", "head": section_repro[0], "base": section_repro[1],
                  "output": "expected balance 40, got -20"},
    }


class SeatTests(unittest.TestCase):
    def test_brief_example_passes(self):
        self.assertEqual(list(check.check_seat(brief_example())), [])

    def test_vague_outcome_is_rejected(self):
        seat = brief_example()
        seat["findings"][0]["actual"] = seat["findings"][0]["expected"]
        self.assertTrue(any("not concrete" in p for p in check.check_seat(seat)))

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


class ReportTests(unittest.TestCase):
    def report(self, section: str, repro: tuple[str, str]) -> dict:
        seat = brief_example()
        doc = {"pr": "1", "head_sha": "abc1234", "base_sha": "def5678", "run_date": "2026-12-14",
               "seats": [{"lab": "anthropic", "agent": seat["agent"], "model": seat["model"], "status": "ran"}],
               "confirmed": [], "preexisting": [], "disputed": [], "rejected": [], "not_checked": []}
        doc[section].append(bug(seat, repro))
        return doc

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


if __name__ == "__main__":
    unittest.main()
