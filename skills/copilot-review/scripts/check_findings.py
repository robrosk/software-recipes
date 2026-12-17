"""Check copilot-review files against the standard shapes. Standard library only.

One check per hand-off in the run:

    python3 scripts/check_findings.py seat seat-openai.json --diff diff.patch --worktree seat-openai
    python3 scripts/check_findings.py clusters clusters.json seat-*.json
    python3 scripts/check_findings.py vote vote-openai.json
    python3 scripts/check_findings.py votes votes.json --clusters clusters.json
    python3 scripts/check_findings.py report report.json --clusters clusters.json
    python3 scripts/check_findings.py clean .copilot-review/<pr> [--final]

Prints one line per problem and exits 1 when there is any, so a step can
loop "fix, re-run, proceed only when it prints OK". The shapes are
documented in references/finding-schema.md, references/verify.md,
references/rereview-protocol.md and references/report-template.md; this file
is the one place they and the run's hard limits are enforced, so change them
together.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Iterable, Iterator
from pathlib import Path

LABS = ("openai", "anthropic", "google", "xai", "microsoft")
CATEGORIES = (
    "correctness", "concurrency", "security", "data_loss",
    "performance", "api_contract", "error_handling", "resource_leak",
)
SEVERITIES = ("blocker", "high", "medium", "low")
RUN_RESULTS = ("fails", "passes", "error")
TRIAL_FIX_RESULTS = ("clears_all", "some_remain", "breaks_tests", "not_run")
SEAT_STATUSES = ("ran", "failed", "missing", "edited_code")
VOTES = ("real", "not_real", "unsure")
SECTIONS = ("confirmed", "preexisting")
DROP_REASONS = ("not_reproduced", "not_intent", "symptom_only", "voted_not_real")
NOT_PURSUED_REASONS = ("cap", "budget")

# The run's hard limits (SKILL.md, Hard rules). Change them there too.
MAX_FINDINGS_PER_SEAT = 5
MAX_PURSUED = 8

FINDING_TEXT_KEYS = (
    "id", "agent", "model", "head_sha", "title", "root_cause", "chain",
    "breaks_intent", "fix_at_cause",
)
BUG_TEXT_KEYS = ("cluster", "title", "root_cause", "chain", "breaks_intent", "fix_at_cause")
SYMPTOM_TEXT_KEYS = ("command", "output", "expected")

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


def _symptoms(obj: dict, where: str) -> Problems:
    """A root cause is proven by one or more commands, each with what it printed and what the intent requires."""
    symptoms = obj.get("symptoms")
    if not (isinstance(symptoms, list) and symptoms):
        yield f"{where}: 'symptoms' must list at least one command that proves the root cause"
        return
    for n, symptom in enumerate(symptoms):
        here = f"{where}.symptoms[{n}]"
        if not isinstance(symptom, dict):
            yield f"{here}: must be an object with command, output and expected"
            continue
        for key in SYMPTOM_TEXT_KEYS:
            yield from _text(symptom, key, here)
        output, expected = symptom.get("output"), symptom.get("expected")
        if isinstance(output, str) and isinstance(expected, str) and output.strip() == expected.strip():
            yield f"{here}: 'output' and 'expected' are the same; the command does not show a failure"


# ---- seat output ----------------------------------------------------------

def changed_files(diff_text: str) -> set[str]:
    """Paths a unified diff touches, on either side, without the a/ or b/ prefix."""
    files = set()
    for line in diff_text.splitlines():
        match = re.match(r"^(?:\+\+\+|---) [ab]/(.+?)\s*$", line)
        if match:
            files.add(match.group(1))
    return files


def _porcelain(path: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(path), "status", "--porcelain", "--untracked-files=all"],
                         capture_output=True, text=True, check=True).stdout
    return sorted(line for line in out.splitlines() if line.strip())


def worktree_changes(path: Path) -> tuple[list[str], set[str]]:
    """(tracked files the seat changed, untracked files it added) in its worktree."""
    tracked, added = [], set()
    for line in _porcelain(path):
        (added.add(line[3:]) if line.startswith("?? ") else tracked.append(line))
    return tracked, added


def _repro_files(finding: dict, where: str, added: set[str] | None) -> Problems:
    files = finding.get("repro_files")
    if not (isinstance(files, list) and all(isinstance(f, str) and f.strip() for f in files)):
        yield f"{where}: 'repro_files' must be a list of paths (empty when the commands need none)"
        return
    for name in files:
        if name.startswith("/") or ".." in Path(name).parts:
            yield f"{where}: repro file '{name}' must be a relative path inside the worktree"
        elif added is not None and name not in added:
            yield f"{where}: repro file '{name}' is not a new untracked file in the seat's worktree"


def check_finding(finding: object, seat: dict, where: str,
                  diff_files: set[str] | None = None, added: set[str] | None = None) -> Problems:
    if not isinstance(finding, dict):
        yield f"{where}: must be an object"
        return
    if finding.get("severity") == "low":
        yield f"{where}: 'low' findings are not reported"
    loc = finding.get("location")
    if diff_files is not None and isinstance(loc, dict) and loc.get("file") not in diff_files:
        yield f"{where}: location.file '{loc.get('file')}' is not a file the diff changes"
    for key in FINDING_TEXT_KEYS:
        yield from _text(finding, key, where)
    yield from _location(loc, where)
    yield from _enum(finding, "category", CATEGORIES, where)
    yield from _enum(finding, "severity", SEVERITIES, where)
    yield from _symptoms(finding, where)
    yield from _repro_files(finding, where, added)
    for key in ("agent", "model", "head_sha"):
        if finding.get(key) != seat.get(key):
            yield f"{where}: '{key}' does not match the seat's '{key}'"
    if isinstance(finding.get("id"), str) and not finding["id"].startswith(f"{seat.get('lab')}-"):
        yield f"{where}: 'id' must start with '{seat.get('lab')}-'"


def check_seat(seat: object, where: str = "seat", diff_files: set[str] | None = None,
               worktree: Path | None = None) -> Problems:
    added = None
    if worktree is not None:
        tracked, added = worktree_changes(worktree)
        for line in tracked:
            yield f"{where}: the seat changed a tracked file ({line}); mark it edited_code and drop its findings"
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
    if len(findings) > MAX_FINDINGS_PER_SEAT:
        yield f"{where}: {len(findings)} findings; a seat reports at most {MAX_FINDINGS_PER_SEAT}"
    ids = [f.get("id") for f in findings if isinstance(f, dict)]
    for dup in sorted({i for i in ids if ids.count(i) > 1 and isinstance(i, str)}):
        yield f"{where}: finding id '{dup}' is used twice"
    for n, finding in enumerate(findings):
        yield from check_finding(finding, seat, f"{where}.findings[{n}]", diff_files, added)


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
    pursued = 0
    for n, cluster in enumerate(doc["clusters"]):
        here = f"{where}[{n}]"
        if not isinstance(cluster, dict):
            yield f"{here}: must be an object"
            continue
        yield from _text(cluster, "id", here)
        members = cluster.get("finding_ids")
        if not (isinstance(members, list) and members):
            yield f"{here}: 'finding_ids' must be a non-empty list"
            continue
        want = "single" if len(members) == 1 else "merged"
        if cluster.get("match") != want:
            yield f"{here}: 'match' must be '{want}' for {len(members)} finding(s)"
        if not isinstance(cluster.get("pursued"), bool):
            yield f"{here}: 'pursued' must be true or false"
        pursued += cluster.get("pursued") is True
        for fid in members:
            if fid not in owner:
                yield f"{here}: finding '{fid}' is not in any seat file"
            elif fid in seen:
                yield f"{here}: finding '{fid}' is also in cluster '{seen[fid]}'"
            seen.setdefault(fid, cluster.get("id", here))
        agents = sorted({owner[f] for f in members if f in owner})
        if sorted(cluster.get("found_by", [])) != agents:
            yield f"{here}: 'found_by' must list each finding agent once: {agents}"
    if pursued > MAX_PURSUED:
        yield f"{where}: {pursued} clusters pursued; a run pursues at most {MAX_PURSUED}"
    for fid in sorted(set(owner) - set(seen)):
        yield f"{where}: finding '{fid}' is in no cluster"


# ---- the vote -------------------------------------------------------------

def _lab(agent: object) -> str:
    return agent.rsplit("-", 1)[-1] if isinstance(agent, str) else ""


def _vote_list(votes: object, where: str, key: str) -> Problems:
    if not (isinstance(votes, list) and votes):
        yield f"{where}: 'votes' must be a non-empty list"
        return
    for n, vote in enumerate(votes):
        here = f"{where}.votes[{n}]"
        if not isinstance(vote, dict):
            yield f"{here}: must be an object"
            continue
        extra = sorted(set(vote) - {key, "vote", "reason"})
        if extra:
            yield f"{here}: unexpected keys {extra}"
        yield from _enum(vote, "vote", VOTES, here)
        yield from _text(vote, "reason", here)
        yield from _text(vote, key, here)


def check_vote_reply(reply: object, where: str = "vote") -> Problems:
    """One voter's reply: exactly agent, round and votes; never a finding."""
    if not isinstance(reply, dict):
        yield f"{where}: must be a JSON object"
        return
    extra = sorted(set(reply) - {"agent", "round", "votes"})
    if extra:
        yield f"{where}: unexpected keys {extra}; a vote reply has only agent, round and votes"
    yield from _text(reply, "agent", where)
    if reply.get("round") != 1:
        yield f"{where}: 'round' must be 1; there is one vote round"
    yield from _vote_list(reply.get("votes"), where, "cluster")


def tally(votes: list, finders: list) -> tuple[dict, str]:
    """Counts and verdict, leaving out the finders' labs."""
    finder_labs = {_lab(f) for f in finders}
    counted = [v.get("vote") for v in votes
               if isinstance(v, dict) and _lab(v.get("agent")) not in finder_labs]
    counts = {k: counted.count(k) for k in VOTES}
    half = len(counted) / 2
    verdict = "real" if counts["real"] > half else "not_real" if counts["not_real"] > half else "split"
    return counts, verdict


def check_votes(doc: object, clusters: dict | None, where: str = "votes") -> Problems:
    """votes.json: one batched round, finders not counted, verdict follows the tally."""
    if not (isinstance(doc, dict) and isinstance(doc.get("clusters"), list)):
        yield f"{where}: must be an object with a 'clusters' list"
        return
    yield from _text(doc, "packet_sha256", where)
    known = {c.get("id") for c in (clusters or {}).get("clusters", []) if isinstance(c, dict)}
    for n, entry in enumerate(doc["clusters"]):
        here = f"{where}.clusters[{n}]"
        if not isinstance(entry, dict):
            yield f"{here}: must be an object"
            continue
        if "findings" in entry or "rounds" in entry:
            yield f"{here}: a vote entry has one round and never carries findings"
        if clusters is not None and entry.get("cluster") not in known:
            yield f"{here}: cluster '{entry.get('cluster')}' is not in clusters.json"
        yield from _enum(entry, "severity", SEVERITIES, here)
        finders = entry.get("finders")
        if not (isinstance(finders, list) and finders):
            yield f"{here}: 'finders' must be a non-empty list"
            finders = []
        votes = entry.get("votes")
        yield from _vote_list(votes, here, "agent")
        counts, verdict = tally(votes if isinstance(votes, list) else [], finders)
        if any(entry.get(k) != counts[k] for k in VOTES):
            yield f"{here}: counts must leave out the finders' votes: {counts}"
        if entry.get("verdict") != verdict:
            yield f"{here}: 'verdict' must be '{verdict}' from the tally"


# ---- lead report ----------------------------------------------------------

def _verify(bug: dict, section: str, where: str) -> Problems:
    verify = bug.get("verify")
    if not isinstance(verify, dict):
        yield f"{where}: 'verify' must be an object with head, base, trial_fix and trial_diff"
        return
    yield from _enum(verify, "head", RUN_RESULTS, where + ".verify")
    yield from _enum(verify, "base", RUN_RESULTS, where + ".verify")
    yield from _enum(verify, "trial_fix", TRIAL_FIX_RESULTS, where + ".verify")
    yield from _text(verify, "trial_diff", where + ".verify")
    want = {"confirmed": ("fails", "passes"), "preexisting": ("fails", "fails")}[section]
    if (verify.get("head"), verify.get("base")) != want:
        yield f"{where}: a {section} bug needs head={want[0]} and base={want[1]}"
    if verify.get("trial_fix") != "clears_all":
        yield f"{where}: a {section} bug needs a trial fix at the root cause that makes every command pass"


def check_bug(bug: object, section: str, where: str) -> Problems:
    if not isinstance(bug, dict):
        yield f"{where}: must be an object"
        return
    for key in BUG_TEXT_KEYS:
        yield from _text(bug, key, where)
    yield from _enum(bug, "severity", SEVERITIES, where)
    yield from _enum(bug, "category", CATEGORIES, where)
    yield from _enum(bug, "route", ("agreement", "vote"), where)
    yield from _symptoms(bug, where)
    locations = bug.get("locations")
    if not (isinstance(locations, list) and locations):
        yield f"{where}: 'locations' must be a non-empty list"
    else:
        for n, loc in enumerate(locations):
            yield from _location(loc, f"{where}.locations[{n}]")
    if not (isinstance(bug.get("found_by"), list) and bug["found_by"]):
        yield f"{where}: 'found_by' must be a non-empty list"
    if bug.get("route") == "vote":
        votes = bug.get("votes")
        if not isinstance(votes, dict):
            yield f"{where}: a voted bug must carry its 'votes'"
        elif votes.get("verdict") == "not_real":
            yield f"{where}: a bug voted not_real is dropped, not reported"
    yield from _verify(bug, section, where)


def check_report(report: object, clusters: dict | None, where: str = "report") -> Problems:
    if not isinstance(report, dict):
        yield f"{where}: must be a JSON object"
        return
    for key in ("pr", "head_sha", "base_sha", "run_date", "intent"):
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
    short = {"dropped": (DROP_REASONS, ()), "not_pursued": (NOT_PURSUED_REASONS, ("severity",))}
    counts = {}
    for key, (reasons, also) in short.items():
        entries = report.get(key)
        if not isinstance(entries, list):
            yield f"{where}: '{key}' must be a list (empty when there are none)"
            entries = []
        counts[key] = len(entries)
        for n, entry in enumerate(entries):
            here = f"{where}.{key}[{n}]"
            if not isinstance(entry, dict):
                yield f"{here}: must be an object"
                continue
            for k in ("cluster", "title"):
                yield from _text(entry, k, here)
            if "severity" in also:
                yield from _enum(entry, "severity", SEVERITIES, here)
            yield from _enum(entry, "reason", reasons, here)
            placed.append(entry.get("cluster"))
    pursued = len(report.get("confirmed") or []) + len(report.get("preexisting") or []) + counts["dropped"]
    if pursued > MAX_PURSUED:
        yield f"{where}: {pursued} clusters pursued; a run pursues at most {MAX_PURSUED}"
    want = {"confirmed": len(report.get("confirmed") or []), "preexisting": len(report.get("preexisting") or []),
            **counts}
    summary = report.get("summary")
    if not isinstance(summary, dict) or any(summary.get(k) != v for k, v in want.items()):
        yield f"{where}: 'summary' must be {want}"
    for key in ("budget_hit", "not_checked"):
        if not isinstance(report.get(key), list):
            yield f"{where}: '{key}' must be a list (empty when there is nothing to list)"
    for dup in sorted({c for c in placed if placed.count(c) > 1 and isinstance(c, str)}):
        yield f"{where}: cluster '{dup}' is in more than one section"
    if clusters is not None:
        expected = {c.get("id") for c in clusters.get("clusters", []) if isinstance(c, dict)}
        for missing in sorted(expected - set(placed)):
            yield f"{where}: cluster '{missing}' is in no section"


# ---- the repo under review is never changed -------------------------------

def check_clean(run: Path, repo: Path, final: bool = False) -> Problems:
    """The checkout matches status-before.txt, no seat changed a tracked file,
    no scratch copy is left, and after the report no seat worktree is left."""
    before = {l for l in (run / "status-before.txt").read_text(encoding="utf-8").splitlines() if l.strip()}
    now = subprocess.run(["git", "-C", str(repo), "status", "--porcelain"],
                         capture_output=True, text=True, check=True).stdout
    for line in sorted({l for l in now.splitlines() if l.strip()} - before):
        yield f"checkout changed: {line}"
    for seat in sorted(run.glob("seat-*")):
        if not seat.is_dir():
            continue
        if final:
            yield f"seat worktree left behind: {seat.name}"
        else:
            for line in worktree_changes(seat)[0]:
                yield f"{seat.name}/ changed a tracked file: {line}"
    for left in sorted(run.glob("scratch-*")):
        yield f"scratch copy left behind: {left.name}"


# ---- command line ---------------------------------------------------------

def _load(path: str) -> object:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _diff_files(path: str | None) -> set[str] | None:
    return changed_files(Path(path).read_text(encoding="utf-8")) if path else None


def _run(problems: Iterable[str]) -> int:
    found = list(problems)
    print("\n".join(found) if found else "OK")
    return 1 if found else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="mode", required=True)
    seat = sub.add_parser("seat")
    seat.add_argument("file")
    seat.add_argument("--diff", help="diff.patch; every finding must sit in a file it changes")
    seat.add_argument("--worktree", help="the seat's worktree; it may only add untracked files")
    sub.add_parser("vote").add_argument("file")
    clean = sub.add_parser("clean")
    clean.add_argument("run", help="the run folder, .copilot-review/<pr>")
    clean.add_argument("--repo", default=".", help="the checkout under review (default: .)")
    clean.add_argument("--final", action="store_true", help="after the report: no seat worktree may be left")
    votes = sub.add_parser("votes")
    votes.add_argument("file")
    votes.add_argument("--clusters")
    clusters = sub.add_parser("clusters")
    clusters.add_argument("file")
    clusters.add_argument("seats", nargs="+")
    report = sub.add_parser("report")
    report.add_argument("file")
    report.add_argument("--clusters")
    args = parser.parse_args(argv)

    try:
        modes: dict[str, Callable[[], Iterable[str]]] = {
            "seat": lambda: check_seat(_load(args.file), args.file, _diff_files(args.diff),
                                       Path(args.worktree) if args.worktree else None),
            "vote": lambda: check_vote_reply(_load(args.file), args.file),
            "clean": lambda: check_clean(Path(args.run), Path(args.repo), args.final),
            "votes": lambda: check_votes(
                _load(args.file), _load(args.clusters) if args.clusters else None, args.file),
            "clusters": lambda: check_clusters(_load(args.file), [_load(s) for s in args.seats], args.file),
            "report": lambda: check_report(
                _load(args.file), _load(args.clusters) if args.clusters else None, args.file),
        }
        return _run(modes[args.mode]())
    except (OSError, json.JSONDecodeError, subprocess.CalledProcessError) as exc:
        return _run([f"cannot read input: {exc}"])


if __name__ == "__main__":
    sys.exit(main())
