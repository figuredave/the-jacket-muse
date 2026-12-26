#!/usr/bin/env python3
"""CONSOLIDATE — THE PROPOSER (Words Hunt item 10, David, 2026-12-26).

Nightly sleep-time consolidation, proposer half. The research line
(patterns.md, MAKING MUSE A BRAIN annex, item 3): Letta sleep-time
compute runs consolidation OFF the live path, and Generative Agents
fire REFLECTION when the SUM of importance scores of recent
observations crosses a threshold — reflection is a summed-importance
event, not a per-item reflex.

THRESHOLD RULE (this program's law, stated once, here):
  * Every observation in the day file is scored importance 1-5, with
    the reason recorded (stated level + kind modifier, see score()).
  * A run is a reflection event: it reports the SUM of the day's
    importance scores, so a quiet day of trivia visibly stays quiet.
  * An observation becomes a PROPOSAL only when its own importance
    is >= PROPOSAL_THRESHOLD (4). Below-threshold observations are
    COUNTED in the run summary and never proposed — counted, not
    dropped silently, and never promoted by volume.

SEPARATION IS THE DESIGN: this program PROPOSES and nothing more.
It writes only to its staging file (consolidation-proposals.jsonl).
It has NO write path to any memory file: day files, patterns.md and
MEMORY.md are opened read-only, and consolidate_test.py proves a run
leaves MEMORY.md byte-identical. Approval lives in approve.py, a
different program; applying an approved edit is a reviewed act done
by Muse in session, never by either program.

Run: python3 consolidate.py [YYYY-MM-DD]
     python3 consolidate.py --day PATH --staging PATH
Output: one summary line + one line per proposal staged.
"""
import hashlib, json, os, re, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STAGING = os.path.join(HERE, "consolidation-proposals.jsonl")
PROPOSAL_THRESHOLD = 4
LEVEL_BASE = {"high": 4, "medium": 2, "low": 1}
KIND_BONUS = {"correction": 1, "ruling": 1, "rule": 1}
MARKER = re.compile(r"^- \[([a-z]+)\|(high|medium|low)\]\s+(.*)$")
TOPIC = re.compile(r"memory/topics/([A-Za-z0-9_.-]+\.md)")


def score(kind, level):
    """Importance 1-5 plus the reason, from stated level and kind.
    A correction or ruling outranks a plain fact at the same level:
    David's correct-by-catching law makes corrections permanent
    system upgrades, so they score one higher."""
    base = LEVEL_BASE[level]
    bonus = KIND_BONUS.get(kind, 0)
    total = min(5, base + bonus)
    reason = f"level {level} = {base}"
    if bonus:
        reason += f", kind {kind} +{bonus} (correction/ruling weight)"
    if total == 5 and base + bonus > 5:
        reason += ", capped at 5"
    return total, reason


def read_observations(day_path):
    """Parse the day file's marked observations. Each marker line
    starts an observation; following indented lines (claim, quote,
    supersedes, sources) belong to it."""
    observations = []
    current = None
    with open(day_path, encoding="utf-8") as handle:
        lines = handle.read().splitlines()
    for number, line in enumerate(lines, 1):
        match = MARKER.match(line)
        if match:
            current = {"kind": match.group(1), "level": match.group(2),
                       "text": match.group(3).strip(), "line": number,
                       "supersedes": None}
            observations.append(current)
        elif current is not None:
            body = line.strip().lstrip("- ")
            if body.startswith("supersedes:"):
                current["supersedes"] = body[len("supersedes:"):].strip()
        elif line and not line.startswith((" ", "-")):
            current = None
    return observations


def target_for(observation):
    found = TOPIC.search(observation["text"])
    if found:
        return f"~/memory/topics/{found.group(1)}"
    return "MEMORY.md"


def proposal_id(day_name, line_number):
    material = f"{day_name}:{line_number}"
    return "P-" + hashlib.sha256(material.encode("utf-8")).hexdigest()[:10]


def already_staged(staging_path):
    if not os.path.exists(staging_path):
        return set()
    with open(staging_path, encoding="utf-8") as handle:
        return {json.loads(line)["id"] for line in handle if line.strip()}


def propose(day_path, staging_path):
    """Stage this day's above-threshold proposals. Returns a summary
    dict; writes ONLY to staging_path."""
    day_name = os.path.basename(day_path)
    observations = read_observations(day_path)
    staged = already_staged(staging_path)
    summary = {"day": day_name, "observed": len(observations),
               "summed_importance": 0, "proposed": 0,
               "below_threshold": 0, "already_staged": 0,
               "proposals": []}
    fresh = []
    for observation in observations:
        importance, reason = score(observation["kind"],
                                   observation["level"])
        summary["summed_importance"] += importance
        if importance < PROPOSAL_THRESHOLD:
            summary["below_threshold"] += 1
            continue
        ident = proposal_id(day_name, observation["line"])
        if ident in staged:
            summary["already_staged"] += 1
            continue
        kind = "SUPERSEDE" if observation["supersedes"] else "ADD"
        text = observation["text"]
        if observation["supersedes"]:
            text += f" (supersedes: {observation['supersedes']})"
        fresh.append({"id": ident, "kind": kind,
                      "target": target_for(observation), "text": text,
                      "evidence": f"{day_name}:L{observation['line']}",
                      "importance": importance, "reason": reason,
                      "status": "PENDING"})
    if fresh:
        with open(staging_path, "a", encoding="utf-8") as handle:
            for proposal in fresh:
                handle.write(json.dumps(proposal) + "\n")
    summary["proposed"] = len(fresh)
    summary["proposals"] = fresh
    return summary


def main(argv):
    day_path = None
    staging_path = DEFAULT_STAGING
    args = list(argv)
    while args:
        flag = args.pop(0)
        if flag == "--day":
            day_path = args.pop(0)
        elif flag == "--staging":
            staging_path = args.pop(0)
        elif not flag.startswith("--"):
            day_path = os.path.expanduser(f"~/memory/{flag}.md")
        else:
            print(f"ERROR: unknown flag {flag}")
            return 2
    if day_path is None:
        today = datetime.date.today().isoformat()
        day_path = os.path.expanduser(f"~/memory/{today}.md")
    if not os.path.exists(day_path):
        print(f"NOT-RUN: no day file at {day_path} — nothing to propose")
        return 1
    # patterns.md is read as registry context only (its mtime is the
    # registry's last movement); it is never written by this program.
    patterns = os.path.expanduser(os.path.join(HERE, "patterns.md"))
    if os.path.exists(patterns):
        moved = datetime.datetime.fromtimestamp(
            os.path.getmtime(patterns)).isoformat(timespec="seconds")
        print(f"registry context: patterns.md last moved {moved}")
    summary = propose(day_path, staging_path)
    print(f"consolidate {summary['day']}: {summary['observed']} observed, "
          f"summed importance {summary['summed_importance']}, "
          f"{summary['proposed']} proposed, "
          f"{summary['below_threshold']} below threshold (counted only), "
          f"{summary['already_staged']} already staged")
    for proposal in summary["proposals"]:
        print(f"  {proposal['id']} [{proposal['kind']}] "
              f"importance {proposal['importance']} -> {proposal['target']} "
              f"({proposal['evidence']})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
