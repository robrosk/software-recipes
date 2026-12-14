"""Check copilot-review files against the standard shapes. Standard library only.

Three checks, one per hand-off in the run:

    python3 scripts/check_findings.py seat seat-openai.json
    python3 scripts/check_findings.py clusters clusters.json seat-*.json
    python3 scripts/check_findings.py report report.json --clusters clusters.json

Prints one line per problem and exits 1 when there is any, so a step can
loop "fix, re-run, proceed only when it prints OK". The shapes are
documented in references/finding-schema.md and references/report-template.md;
this file is the one place they are enforced, so change both together.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

LABS = ("openai", "anthropic", "google", "xai", "microsoft")
CATEGORIES = (
    "correctness", "concurrency", "security", "data_loss",
    "performance", "api_contract", "error_handling", "resource_leak",
)
SEVERITIES = ("blocker", "high", "medium", "low")
CONFIDENCES = ("certain", "likely", "possible")
REPRO_RESULTS = ("fails", "passes", "error", "not_run")
SEAT_STATUSES = ("ran", "failed", "missing")
SECTIONS = ("confirmed", "disputed", "preexisting", "rejected")

FINDING_TEXT_KEYS = (
    "id", "agent", "model", "head_sha", "title", "claim", "violated",
    "trigger", "evidence", "expected", "actual", "proposed_repro", "fix_hint",
)
BUG_TEXT_KEYS = ("cluster", "title", "violated", "trigger", "expected", "actual", "fix_hint")

Problems = Iterator[str]


# ---- small field checks, shared by every shape ----------------------------

def _text(obj: dict, key: str, where: str) -> Problems:
    value = obj.get(key)
    if not isinstance(value, str) or not value.strip():
        yield f"{where}: '{key}' must be a non-empty string"


def _enum(obj: dict, key: str, allowed: Iterable[str], where: str) -> Problems:
    if obj.get(key) not in allowed:
        yield f"{where}: '{key}' must be one of {', '.join(allowed)}"


def _location(loc: object, where: str) -> Problems:
    if not isinstance(loc, dict):
        yield f"{where}: location must be an object"
        return
    yield from _text(loc, "file", where + ".location")
    lines = loc.get("lines")
    if not (isinstance(lines, list) and len(lines) == 2 and all(isinstance(n, int) for n in lines)
            and 0 < lines[0] <= lines[1]):
        yield f"{where}.location: 'lines' must be [first, last] with 0 < first <= last"
    if not isinstance(loc.get("symbol"), str):
        yield f"{where}.location: 'symbol' must be a string (empty when there is none)"


def _concrete_outcome(obj: dict, where: str) -> Problems:
    """Expected and actual must be two different concrete values."""
    expected, actual = obj.get("expected"), obj.get("actual")
    if isinstance(expected, str) and isinstance(actual, str) and expected.strip() == actual.strip():
        yield f"{where}: 'expected' and 'actual' are the same; one of them is not concrete"


# ---- seat output ----------------------------------------------------------

def check_finding(finding: object, seat: dict, where: str) -> Problems:
    if not isinstance(finding, dict):
        yield f"{where}: must be an object"
        return
    for key in FINDING_TEXT_KEYS:
        yield from _text(finding, key, where)
    yield from _location(finding.get("location"), where)
    yield from _enum(finding, "category", CATEGORIES, where)
    yield from _enum(finding, "severity", SEVERITIES, where)
    yield from _enum(finding, "confidence", CONFIDENCES, where)
    yield from _concrete_outcome(finding, where)
    for key in ("agent", "model", "head_sha"):
        if finding.get(key) != seat.get(key):
            yield f"{where}: '{key}' does not match the seat's '{key}'"
    if isinstance(finding.get("id"), str) and not finding["id"].startswith(f"{seat.get('lab')}-"):
        yield f"{where}: 'id' must start with '{seat.get('lab')}-'"


def check_seat(seat: object, where: str = "seat") -> Problems:
    if not isinstance(seat, dict):
        yield f"{where}: must be a JSON object"
        return
    for key in ("agent", "model", "head_sha"):
        yield from _text(seat, key, where)
    yield from _enum(seat, "lab", LABS, where)
    findings, skipped = seat.get("findings"), seat.get("not_checked")
    if not isinstance(findings, list):
        yield f"{where}: 'findings' must be a list (empty when the seat found nothing)"
        findings = []
    if not (isinstance(skipped, list) and all(isinstance(s, str) for s in skipped)):
        yield f"{where}: 'not_checked' must be a list of strings (empty when nothing was skipped)"
    ids = [f.get("id") for f in findings if isinstance(f, dict)]
    for dup in sorted({i for i in ids if ids.count(i) > 1 and isinstance(i, str)}):
        yield f"{where}: finding id '{dup}' is used twice"
    for n, finding in enumerate(findings):
        yield from check_finding(finding, seat, f"{where}.findings[{n}]")


# ---- clusters -------------------------------------------------------------

def check_clusters(doc: object, seats: list[dict], where: str = "clusters") -> Problems:
    if not (isinstance(doc, dict) and isinstance(doc.get("clusters"), list)):
        yield f"{where}: must be an object with a 'clusters' list"
        return
    owner = {
        f["id"]: f.get("agent", "")
        for s in seats if isinstance(s, dict)
        for f in s.get("findings", []) if isinstance(f, dict) and isinstance(f.get("id"), str)
    }
    seen: dict[str, str] = {}
    for n, cluster in enumerate(doc["clusters"]):
        here = f"{where}[{n}]"
        if not isinstance(cluster, dict):
            yield f"{here}: must be an object"
            continue
        yield from _text(cluster, "id", here)
        yield from _enum(cluster, "match", ("single", "mechanical", "judged"), here)
        members = cluster.get("finding_ids")
        if not (isinstance(members, list) and members):
            yield f"{here}: 'finding_ids' must be a non-empty list"
            continue
        for fid in members:
            if fid not in owner:
                yield f"{here}: finding '{fid}' is not in any seat file"
            elif fid in seen:
                yield f"{here}: finding '{fid}' is also in cluster '{seen[fid]}'"
            seen.setdefault(fid, cluster.get("id", here))
        agents = sorted({owner[f] for f in members if f in owner})
        if sorted(cluster.get("found_by", [])) != agents:
            yield f"{here}: 'found_by' must list each finding agent once: {agents}"
    for fid in sorted(set(owner) - set(seen)):
        yield f"{where}: finding '{fid}' is in no cluster"


# ---- lead report ----------------------------------------------------------

def _repro(bug: dict, section: str, where: str) -> Problems:
    repro = bug.get("repro")
    if not isinstance(repro, dict):
        yield f"{where}: 'repro' must be an object with command, head, base and output"
        return
    yield from _enum(repro, "head", REPRO_RESULTS, where + ".repro")
    yield from _enum(repro, "base", REPRO_RESULTS, where + ".repro")
    if repro.get("head") != "not_run":
        yield from _text(repro, "command", where + ".repro")
        yield from _text(repro, "output", where + ".repro")
    rule = {"confirmed": ("fails", "passes"), "preexisting": ("fails", "fails")}.get(section)
    if rule and (repro.get("head"), repro.get("base")) != rule:
        yield f"{where}: a {section} bug needs repro head={rule[0]} and base={rule[1]}"


def check_bug(bug: object, section: str, where: str) -> Problems:
    if not isinstance(bug, dict):
        yield f"{where}: must be an object"
        return
    for key in BUG_TEXT_KEYS:
        yield from _text(bug, key, where)
    yield from _enum(bug, "severity", SEVERITIES, where)
    yield from _enum(bug, "category", CATEGORIES, where)
    yield from _enum(bug, "route", ("agreement", "rereview"), where)
    yield from _concrete_outcome(bug, where)
    locations = bug.get("locations")
    if not (isinstance(locations, list) and locations):
        yield f"{where}: 'locations' must be a non-empty list"
    else:
        for n, loc in enumerate(locations):
            yield from _location(loc, f"{where}.locations[{n}]")
    if not (isinstance(bug.get("found_by"), list) and bug["found_by"]):
        yield f"{where}: 'found_by' must be a non-empty list"
    if bug.get("route") == "rereview" and not isinstance(bug.get("votes"), dict):
        yield f"{where}: a re-reviewed bug must carry its 'votes'"
    if section in ("disputed", "rejected"):
        yield from _text(bug, "reason", where)
    if section != "rejected" or isinstance(bug.get("repro"), dict):
        yield from _repro(bug, section, where)


def check_report(report: object, clusters: dict | None, where: str = "report") -> Problems:
    if not isinstance(report, dict):
        yield f"{where}: must be a JSON object"
        return
    for key in ("pr", "head_sha", "base_sha", "run_date"):
        yield from _text(report, key, where)
    seats = report.get("seats")
    if not (isinstance(seats, list) and seats):
        yield f"{where}: 'seats' must list every lab's seat"
        seats = []
    for n, seat in enumerate(seats):
        if isinstance(seat, dict):
            yield from _enum(seat, "lab", LABS, f"{where}.seats[{n}]")
            yield from _enum(seat, "status", SEAT_STATUSES, f"{where}.seats[{n}]")
        else:
            yield f"{where}.seats[{n}]: must be an object"
    placed: list[str] = []
    for section in SECTIONS:
        bugs = report.get(section)
        if not isinstance(bugs, list):
            yield f"{where}: '{section}' must be a list (empty when there are none)"
            continue
        for n, bug in enumerate(bugs):
            yield from check_bug(bug, section, f"{where}.{section}[{n}]")
            if isinstance(bug, dict):
                placed.append(bug.get("cluster"))
    if not isinstance(report.get("not_checked"), list):
        yield f"{where}: 'not_checked' must be a list (empty when nothing was skipped)"
    for dup in sorted({c for c in placed if placed.count(c) > 1 and isinstance(c, str)}):
        yield f"{where}: cluster '{dup}' is in more than one section"
    if clusters is not None:
        expected = {c.get("id") for c in clusters.get("clusters", []) if isinstance(c, dict)}
        for missing in sorted(expected - set(placed)):
            yield f"{where}: cluster '{missing}' is in no section"


# ---- command line ---------------------------------------------------------

def _load(path: str) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _run(problems: Iterable[str]) -> int:
    found = list(problems)
    print("\n".join(found) if found else "OK")
    return 1 if found else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    sub.add_parser("seat").add_argument("file")
    clusters = sub.add_parser("clusters")
    clusters.add_argument("file")
    clusters.add_argument("seats", nargs="+")
    report = sub.add_parser("report")
    report.add_argument("file")
    report.add_argument("--clusters")
    args = parser.parse_args(argv)

    try:
        modes: dict[str, Callable[[], Iterable[str]]] = {
            "seat": lambda: check_seat(_load(args.file), args.file),
            "clusters": lambda: check_clusters(_load(args.file), [_load(s) for s in args.seats], args.file),
            "report": lambda: check_report(
                _load(args.file), _load(args.clusters) if args.clusters else None, args.file),
        }
        return _run(modes[args.mode]())
    except (OSError, json.JSONDecodeError) as exc:
        return _run([f"cannot read input: {exc}"])


if __name__ == "__main__":
    sys.exit(main())
