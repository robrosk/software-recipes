"""Check copilot-review files against the standard shapes. Standard library only.

One check per hand-off in the run:

    python3 scripts/check_findings.py seat seat-openai.json --diff diff.patch
    python3 scripts/check_findings.py clusters clusters.json seat-*.json
    python3 scripts/check_findings.py vote vote-openai-r1.json
    python3 scripts/check_findings.py votes votes.json --clusters clusters.json
    python3 scripts/check_findings.py report report.json --clusters clusters.json
    python3 scripts/check_findings.py clean .copilot-review/<pr>

Prints one line per problem and exits 1 when there is any, so a step can
loop "fix, re-run, proceed only when it prints OK". The shapes are
documented in references/finding-schema.md, references/rereview-protocol.md
and references/report-template.md; this file is the one place they and the
run's hard limits are enforced, so change them together.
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
CONFIDENCES = ("certain", "likely", "possible")
REPRO_RESULTS = ("fails", "passes", "error", "not_run")
TRIAL_FIX_RESULTS = ("clears_all", "some_remain", "breaks_tests", "not_run")
SEAT_STATUSES = ("ran", "failed", "missing")
VOTES = ("real", "not_real", "unsure")
SECTIONS = ("confirmed", "disputed", "preexisting", "rejected")
NOT_PURSUED_REASONS = ("cap", "split", "budget")

# The run's hard limits (SKILL.md, Hard rules). Change them there too.
MAX_FINDINGS_PER_SEAT = 5
MAX_PURSUED = 8
MAX_VOTE_ROUNDS = 2
SEVERE = ("blocker", "high")

FINDING_TEXT_KEYS = (
    "id", "agent", "model", "head_sha", "title", "root_cause", "chain", "violated",
    "evidence", "proposed_repro", "fix_at_cause",
)
BUG_TEXT_KEYS = ("cluster", "title", "root_cause", "chain", "violated", "fix_at_cause")
SYMPTOM_TEXT_KEYS = ("trigger", "expected", "actual")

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


def _symptoms(obj: dict, where: str) -> Problems:
    """A root cause explains one or more symptoms, each a trigger with two concrete outcomes."""
    symptoms = obj.get("symptoms")
    if not (isinstance(symptoms, list) and symptoms):
        yield f"{where}: 'symptoms' must list at least one symptom the root cause explains"
        return
    for n, symptom in enumerate(symptoms):
        here = f"{where}.symptoms[{n}]"
        if not isinstance(symptom, dict):
            yield f"{here}: must be an object with trigger, expected and actual"
            continue
        for key in SYMPTOM_TEXT_KEYS:
            yield from _text(symptom, key, here)
        yield from _concrete_outcome(symptom, here)


# ---- seat output ----------------------------------------------------------

def changed_files(diff_text: str) -> set[str]:
    """Paths a unified diff touches, on either side, without the a/ or b/ prefix."""
    files = set()
    for line in diff_text.splitlines():
        match = re.match(r"^(?:\+\+\+|---) [ab]/(.+?)\s*$", line)
        if match:
            files.add(match.group(1))
    return files


def _floor(finding: dict, where: str, diff_files: set[str] | None) -> Problems:
    """The seat brief's floor: no low findings, possible only on severe ones, only diff files."""
    if finding.get("severity") == "low":
        yield f"{where}: 'low' findings are not reported"
    if finding.get("confidence") == "possible" and finding.get("severity") not in SEVERE:
        yield f"{where}: a 'possible' finding must be blocker or high; drop it"
    loc = finding.get("location")
    if diff_files is not None and isinstance(loc, dict) and loc.get("file") not in diff_files:
        yield f"{where}: location.file '{loc.get('file')}' is not a file the diff changes"


def check_finding(finding: object, seat: dict, where: str, diff_files: set[str] | None = None) -> Problems:
    if not isinstance(finding, dict):
        yield f"{where}: must be an object"
        return
    yield from _floor(finding, where, diff_files)
    for key in FINDING_TEXT_KEYS:
        yield from _text(finding, key, where)
    yield from _location(finding.get("location"), where)
    yield from _enum(finding, "category", CATEGORIES, where)
    yield from _enum(finding, "severity", SEVERITIES, where)
    yield from _enum(finding, "confidence", CONFIDENCES, where)
    yield from _symptoms(finding, where)
    for key in ("agent", "model", "head_sha"):
        if finding.get(key) != seat.get(key):
            yield f"{where}: '{key}' does not match the seat's '{key}'"
    if isinstance(finding.get("id"), str) and not finding["id"].startswith(f"{seat.get('lab')}-"):
        yield f"{where}: 'id' must start with '{seat.get('lab')}-'"


def check_seat(seat: object, where: str = "seat", diff_files: set[str] | None = None) -> Problems:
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
        yield from check_finding(finding, seat, f"{where}.findings[{n}]", diff_files)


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


# ---- re-review votes ------------------------------------------------------

def _lab(agent: object) -> str:
    return agent.rsplit("-", 1)[-1] if isinstance(agent, str) else ""


def check_vote_reply(reply: object, where: str = "vote") -> Problems:
    """One voter's reply: exactly agent, round and votes; never a finding."""
    if not isinstance(reply, dict):
        yield f"{where}: must be a JSON object"
        return
    extra = sorted(set(reply) - {"agent", "round", "votes"})
    if extra:
        yield f"{where}: unexpected keys {extra}; a vote reply has only agent, round and votes"
    yield from _text(reply, "agent", where)
    if reply.get("round") not in range(1, MAX_VOTE_ROUNDS + 1):
        yield f"{where}: 'round' must be 1 or 2"
    yield from _vote_list(reply.get("votes"), where, extra_ok=False)


def _vote_list(votes: object, where: str, extra_ok: bool) -> Problems:
    if not (isinstance(votes, list) and votes):
        yield f"{where}: 'votes' must be a non-empty list"
        return
    allowed = {"agent", "vote", "reason"} if extra_ok else {"cluster", "vote", "reason"}
    for n, vote in enumerate(votes):
        here = f"{where}.votes[{n}]"
        if not isinstance(vote, dict):
            yield f"{here}: must be an object"
            continue
        extra = sorted(set(vote) - allowed)
        if extra:
            yield f"{here}: unexpected keys {extra}"
        yield from _enum(vote, "vote", VOTES, here)
        yield from _text(vote, "reason", here)
        yield from _text(vote, "agent" if extra_ok else "cluster", here)


def _tally(round_: dict, finders: list) -> tuple[dict, str]:
    finder_labs = {_lab(f) for f in finders}
    counted = [v.get("vote") for v in round_.get("votes", [])
               if isinstance(v, dict) and _lab(v.get("agent")) not in finder_labs]
    counts = {k: counted.count(k) for k in VOTES}
    half = len(counted) / 2
    verdict = "real" if counts["real"] > half else "not_real" if counts["not_real"] > half else "split"
    return counts, verdict


def check_votes(doc: object, clusters: dict | None, where: str = "votes") -> Problems:
    """votes.json: batched rounds, finders not counted, verdict follows the tally."""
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
        if "findings" in entry:
            yield f"{here}: a vote entry never carries findings"
        if clusters is not None and entry.get("cluster") not in known:
            yield f"{here}: cluster '{entry.get('cluster')}' is not in clusters.json"
        yield from _enum(entry, "severity", SEVERITIES, here)
        finders = entry.get("finders")
        if not (isinstance(finders, list) and finders):
            yield f"{here}: 'finders' must be a non-empty list"
            finders = []
        rounds = entry.get("rounds")
        if not (isinstance(rounds, list) and 1 <= len(rounds) <= MAX_VOTE_ROUNDS):
            yield f"{here}: 'rounds' must hold 1 or {MAX_VOTE_ROUNDS} rounds"
            continue
        verdict = None
        for r, round_ in enumerate(rounds):
            rhere = f"{here}.rounds[{r}]"
            if not isinstance(round_, dict):
                yield f"{rhere}: must be an object"
                break
            if r == 1 and (verdict != "split" or entry.get("severity") not in SEVERE):
                yield f"{rhere}: round 2 runs only on a blocker or high cluster that split"
            yield from _vote_list(round_.get("votes"), rhere, extra_ok=True)
            counts, verdict = _tally(round_, finders)
            if any(round_.get(k) != counts[k] for k in VOTES):
                yield f"{rhere}: counts must leave out the finders' votes: {counts}"
        if verdict is not None and entry.get("verdict") != verdict:
            yield f"{here}: 'verdict' must be '{verdict}' from the last round's tally"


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
    trial = repro.get("trial_fix")
    if not isinstance(trial, dict):
        yield f"{where}.repro: 'trial_fix' must be an object with result and diff"
        return
    yield from _enum(trial, "result", TRIAL_FIX_RESULTS, where + ".repro.trial_fix")
    if trial.get("result") != "not_run":
        yield from _text(trial, "diff", where + ".repro.trial_fix")
    if section == "confirmed" and trial.get("result") != "clears_all":
        yield f"{where}: a confirmed bug needs a trial fix at the root cause that clears every symptom"


def check_bug(bug: object, section: str, where: str) -> Problems:
    if not isinstance(bug, dict):
        yield f"{where}: must be an object"
        return
    for key in BUG_TEXT_KEYS:
        yield from _text(bug, key, where)
    yield from _enum(bug, "severity", SEVERITIES, where)
    yield from _enum(bug, "category", CATEGORIES, where)
    yield from _enum(bug, "route", ("agreement", "rereview"), where)
    yield from _symptoms(bug, where)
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
    pursued = len(placed)
    skipped = report.get("not_pursued")
    if not isinstance(skipped, list):
        yield f"{where}: 'not_pursued' must be a list (empty when every cluster was pursued)"
        skipped = []
    for n, entry in enumerate(skipped):
        here = f"{where}.not_pursued[{n}]"
        if not isinstance(entry, dict):
            yield f"{here}: must be an object"
            continue
        for key in ("cluster", "title"):
            yield from _text(entry, key, here)
        yield from _enum(entry, "severity", SEVERITIES, here)
        yield from _enum(entry, "reason", NOT_PURSUED_REASONS, here)
        placed.append(entry.get("cluster"))
    if pursued > MAX_PURSUED:
        yield f"{where}: {pursued} clusters pursued; a run pursues at most {MAX_PURSUED}"
    summary = report.get("summary")
    want = {"pursued": pursued, "confirmed": len(report.get("confirmed") or []), "not_pursued": len(skipped)}
    if not isinstance(summary, dict) or any(summary.get(k) != v for k, v in want.items()):
        yield f"{where}: 'summary' must be {want}"
    if not isinstance(report.get("budget_hit"), list):
        yield f"{where}: 'budget_hit' must be a list (empty when no limit was reached)"
    if not isinstance(report.get("not_checked"), list):
        yield f"{where}: 'not_checked' must be a list (empty when nothing was skipped)"
    for dup in sorted({c for c in placed if placed.count(c) > 1 and isinstance(c, str)}):
        yield f"{where}: cluster '{dup}' is in more than one section"
    if clusters is not None:
        expected = {c.get("id") for c in clusters.get("clusters", []) if isinstance(c, dict)}
        for missing in sorted(expected - set(placed)):
            yield f"{where}: cluster '{missing}' is in no section"


# ---- the repo under review is never changed -------------------------------

def _porcelain(path: Path) -> list[str]:
    out = subprocess.run(["git", "-C", str(path), "status", "--porcelain"],
                         capture_output=True, text=True, check=True).stdout
    return sorted(line for line in out.splitlines() if line.strip())


def check_clean(run: Path, repo: Path) -> Problems:
    """The checkout matches status-before.txt; head/ and base/ are untouched; no scratch copy is left."""
    before = sorted(l for l in (run / "status-before.txt").read_text(encoding="utf-8").splitlines() if l.strip())
    now = _porcelain(repo)
    for line in sorted(set(now) - set(before)):
        yield f"checkout changed: {line}"
    for tree in ("head", "base"):
        if (run / tree).is_dir():
            for line in _porcelain(run / tree):
                yield f"{tree}/ changed: {line}"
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
    sub.add_parser("vote").add_argument("file")
    clean = sub.add_parser("clean")
    clean.add_argument("run", help="the run folder, .copilot-review/<pr>")
    clean.add_argument("--repo", default=".", help="the checkout under review (default: .)")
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
            "seat": lambda: check_seat(_load(args.file), args.file, _diff_files(args.diff)),
            "vote": lambda: check_vote_reply(_load(args.file), args.file),
            "clean": lambda: check_clean(Path(args.run), Path(args.repo)),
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
