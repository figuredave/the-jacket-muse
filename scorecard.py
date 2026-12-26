#!/usr/bin/env python3
"""THE MEASUREMENT STACK (David's ruling, 2026-12-26 — Words Hunt
item 1, banked at patterns.md:64 from the agent-fields research):
a frozen personal eval (FEB-50) + pass^3 on recurring jobs + a
monthly 6-number scorecard. Three instruments, one program.

1. FEB-50 (feb50.json, beside this file): a FROZEN battery of
   exactly 50 checkable questions about this system's real
   recurring jobs — patrols, crons, sweeps, summaries — each item
   naming the job, the registry that answers it, and its pass
   condition. FROZEN MECHANISM: the battery carries a sha256 stamp
   over its canonical item list plus a version. The runner
   recomputes the hash before scoring; a mismatch means the items
   changed without a recorded bump and the runner REFUSES to score
   (exit 2, BATTERY TAMPERED). A legitimate change must, in one
   edit: bump `version`, append the superseded {version, sha256}
   pair to `amendments`, and set `sha256` to the new items hash.
   Amendments must record versions strictly below the current one.
   FEB-50 tests RECURRING JOBS; the Acceptance Exam (exam/) tests
   a replacement mind — sibling patterns, never merged.
   Scoring: PASS / FAIL / NOT-RUN. An unreadable or unparseable
   source registry is NOT-RUN, never PASS.

2. pass^3 VERDICTS (trustledger.json): a recurring job is
   RELIABLE only at >= k consecutive clean runs (pass^k,
   generalised; --k flag, default 3 — tau-bench: one green run
   proves nothing). Verdicts: RELIABLE (streak >= k), IN-REDEMPTION
   (streak 0 with a recorded failure), NOT-YET (everything else).

3. THE MONTHLY SCORECARD: exactly 6 numbers, each pulled live from
   its registry and printed with its source. A source that cannot
   be read prints NOT-RUN in place of the number — never a guess.
   The six: verified_real videos (gate.json), titans standing
   (titans.json), trust streams RELIABLE (trustledger.json),
   codify coverage % (codify.json), FEB-50 items PASS (feb50.json
   scored live), venues with rules on record (gate.json venues).

Usage:
  scorecard.py feb50 [--battery PATH] [--sandbox DIR]
  scorecard.py passk [--k N] [--ledger PATH]
  scorecard.py monthly [--month YYYY-MM] [--sandbox DIR] [--k N]
  scorecard.py all (default)
Exit: 0 = ran, 1 = a verdict the caller should see (FEB failures
or non-RELIABLE streams), 2 = NOT-RUN / battery refused.
"""
import hashlib, json, os, sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT-RUN"


def load_json(path):
    """(data, True) or (None, False) — unreadable is a reading."""
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle), True
    except (OSError, ValueError):
        return None, False


def battery_hash(items):
    canonical = json.dumps(items, sort_keys=True,
                           separators=(",", ":"),
                           ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(canonical).hexdigest()


def validate_battery(battery):
    """None when the frozen stamp holds, else the refusal reason."""
    if not isinstance(battery, dict):
        return "battery file is not a JSON object"
    items = battery.get("items")
    if not isinstance(items, list) or len(items) != 50:
        return "battery does not hold exactly 50 items"
    if battery.get("item_count") != 50:
        return "battery item_count stamp is not 50"
    if battery_hash(items) != battery.get("sha256"):
        return ("items hash does not match the frozen sha256 stamp "
                "— changed without a recorded version bump")
    version = str(battery.get("version") or "")
    seen = []
    for entry in battery.get("amendments") or []:
        seen.append(str(entry.get("version") or ""))
    if any(not past or past >= version for past in seen):
        return "amendments must record versions below the current one"
    return None


def get_path(data, dotted):
    """Walk a dotted path; (found, value)."""
    node = data
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False, None
        node = node[part]
    return True, node


def measure(value):
    """A path value as a countable number, or None."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return value
    if isinstance(value, (list, dict)):
        return len(value)
    return None


def find_beat(data, name):
    for beat in (data or {}).get("beats") or []:
        if beat.get("name") == name:
            return beat
    return None


def count_verified_real(data):
    videos = (data or {}).get("videos") or {}
    total = 0
    for video in videos.values():
        if video.get("desc_check") == "clean":
            if video.get("studio_ai") == "No":
                total += 1
    return total


def check_path_kinds(item, data):
    """The JSON-path family of item kinds -> PASS/FAIL."""
    kind = item.get("kind")
    if kind == "json_path":
        found, value = get_path(data, item.get("path", ""))
        return PASS if found and value else FAIL
    if kind == "json_at_least":
        found, value = get_path(data, item.get("path", ""))
        number = measure(value) if found else None
        holds = number is not None and number >= item.get("expected", 0)
        return PASS if holds else FAIL
    if kind == "streak_at_least":
        found, value = get_path(data, "streams." + item.get("stream", ""))
        streak = value.get("streak") if isinstance(value, dict) else None
        holds = found and streak is not None
        return PASS if holds and streak >= item.get("expected", 0) else FAIL
    return None


def check_named_kinds(item, data):
    """Beat-book, gate and census kinds -> PASS/FAIL."""
    kind = item.get("kind")
    if kind in ("beat_present", "beat_cadence"):
        beat = find_beat(data, item.get("name", ""))
        if beat is None:
            return FAIL
        if kind == "beat_present":
            return PASS
        return PASS if beat.get("cadence_hours") == item.get(
            "expected") else FAIL
    if kind == "gate_verified_at_least":
        return PASS if count_verified_real(data) >= item.get(
            "expected", 0) else FAIL
    if kind == "gate_venue":
        found, value = get_path(data, "venues." + item.get("venue", ""))
        holds = found and isinstance(value, dict)
        return PASS if holds and value.get("rules_read") else FAIL
    if kind == "codify_status_at_least":
        entries = (data or {}).get("entries") or []
        hits = [entry for entry in entries
                if entry.get("status") == item.get("status")]
        return PASS if len(hits) >= item.get("expected", 0) else FAIL
    if kind == "list_at_least":
        holds = isinstance(data, list) and len(data) >= item.get(
            "expected", 0)
        return PASS if holds else FAIL
    if kind == "list_contains":
        entries = data if isinstance(data, list) else []
        hits = [entry for entry in entries
                if entry.get(item.get("field", "")) == item.get("value")]
        return PASS if hits else FAIL
    return None


def evaluate_item(item, base_dir):
    """One battery item -> PASS / FAIL / NOT-RUN."""
    registry = item.get("registry", "")
    target = os.path.join(base_dir, registry)
    if item.get("kind") == "exists":
        try:
            return PASS if os.path.getsize(target) > 0 else FAIL
        except OSError:
            return FAIL
    data, loaded = load_json(target)
    if not loaded:
        return NOT_RUN
    verdict = check_path_kinds(item, data)
    if verdict is None:
        verdict = check_named_kinds(item, data)
    return verdict if verdict is not None else NOT_RUN


def run_battery(battery_path, base_dir):
    """Score one run. Returns (status, lines, counts): status is
    'SCORED' or 'REFUSED' (with the reason as the only line)."""
    battery, loaded = load_json(battery_path)
    if not loaded:
        return "REFUSED", [f"BATTERY NOT-RUN: cannot read "
                           f"{battery_path}"], {}
    problem = validate_battery(battery)
    if problem is not None:
        return "REFUSED", [f"BATTERY TAMPERED — REFUSED TO SCORE: "
                           f"{problem}"], {}
    counts = {PASS: 0, FAIL: 0, NOT_RUN: 0}
    lines = [f"FEB-50 v{battery.get('version')} — frozen "
             f"{battery.get('frozen')}, sha256 "
             f"{str(battery.get('sha256'))[:12]}… verified"]
    for entry in battery["items"]:
        verdict = evaluate_item(entry, base_dir)
        counts[verdict] += 1
        lines.append(f"{entry.get('id')} {verdict:7} "
                     f"{entry.get('job')} — {entry.get('question')}")
    lines.append(f"FEB-50: {counts[PASS]} PASS, {counts[FAIL]} FAIL, "
                 f"{counts[NOT_RUN]} NOT-RUN of 50")
    return "SCORED", lines, counts


def trust_verdicts(data, threshold):
    """[(name, streak, verdict)] from a trust ledger, name-sorted."""
    streams = (data or {}).get("streams") or {}
    rows = []
    for name in sorted(streams):
        record = streams[name] or {}
        streak = record.get("streak") or 0
        if streak >= threshold:
            verdict = "RELIABLE"
        elif streak == 0 and record.get("last_failure"):
            verdict = "IN-REDEMPTION"
        else:
            verdict = "NOT-YET"
        rows.append((name, streak, verdict))
    return rows


def passk_lines(ledger_path, threshold):
    data, loaded = load_json(ledger_path)
    if not loaded:
        return "NOT-RUN", [f"PASS^{threshold} NOT-RUN: cannot read "
                           f"{ledger_path}"]
    lines = [f"PASS^{threshold} — a job is RELIABLE only at "
             f"{threshold} consecutive clean runs"]
    for name, streak, verdict in trust_verdicts(data, threshold):
        lines.append(f"{name}: streak={streak} {verdict}")
    return "DONE", lines


def gate_numbers(base_dir):
    """(verified_real, venues_with_rules) or (None, None)."""
    data, loaded = load_json(os.path.join(base_dir, "gate.json"))
    if not loaded:
        return None, None
    venues = data.get("venues") or {}
    ruled = [name for name, venue in venues.items()
             if isinstance(venue, dict) and venue.get("rules_read")]
    return count_verified_real(data), len(ruled)


def codify_coverage(base_dir):
    data, loaded = load_json(os.path.join(base_dir, "codify.json"))
    if not loaded or not data.get("entries"):
        return None
    entries = data["entries"]
    coded = [entry for entry in entries
             if entry.get("status") == "coded"]
    return round(100.0 * len(coded) / len(entries), 1)


def monthly_numbers(base_dir, battery_path, threshold):
    """The six numbers: [(name, value, source)] — value is a number
    or the string NOT-RUN when its source cannot be read."""
    verified, ruled = gate_numbers(base_dir)
    titans, titans_ok = load_json(os.path.join(base_dir,
                                               "titans.json"))
    ledger, ledger_ok = load_json(os.path.join(base_dir,
                                               "trustledger.json"))
    reliable = None
    if ledger_ok:
        rows = trust_verdicts(ledger, threshold)
        reliable = len([row for row in rows if row[2] == "RELIABLE"])
    status, _lines, counts = run_battery(battery_path, base_dir)
    feb_pass = counts.get(PASS) if status == "SCORED" else None
    numbers = [
        ("verified_real videos", verified, "gate.json"),
        ("titans standing", len(titans) if titans_ok and isinstance(
            titans, list) else None, "titans.json"),
        ("trust streams RELIABLE", reliable, "trustledger.json"),
        ("codify coverage %", codify_coverage(base_dir),
         "codify.json"),
        ("FEB-50 items PASS", feb_pass, "feb50.json scored live"),
        ("venues with rules on record", ruled, "gate.json venues"),
    ]
    return [(name, value if value is not None else NOT_RUN, source)
            for name, value, source in numbers]


def monthly_lines(base_dir, battery_path, threshold, month):
    lines = [f"MONTHLY SCORECARD — {month} (live readings, "
             f"pass^{threshold})"]
    numbers = monthly_numbers(base_dir, battery_path, threshold)
    for index, (name, value, source) in enumerate(numbers, 1):
        lines.append(f"{index}. {name}: {value} (source: {source})")
    return lines


def option(args, flag, fallback):
    if flag in args:
        spot = args.index(flag)
        if spot + 1 < len(args):
            return args[spot + 1]
    return fallback


def main():
    args = sys.argv[1:]
    mode = args[0] if args and not args[0].startswith("--") else "all"
    base_dir = option(args, "--sandbox", HERE)
    battery_path = option(args, "--battery",
                          os.path.join(base_dir, "feb50.json"))
    ledger_path = option(args, "--ledger",
                         os.path.join(base_dir, "trustledger.json"))
    threshold = int(option(args, "--k", "3"))
    month = option(args, "--month",
                   datetime.now().strftime("%Y-%m"))
    worst = 0
    if mode in ("feb50", "all"):
        status, lines, counts = run_battery(battery_path, base_dir)
        for line in lines:
            print(line)
        if status != "SCORED":
            return 2
        if counts.get(FAIL) or counts.get(NOT_RUN):
            worst = 1
    if mode in ("passk", "all"):
        status, lines = passk_lines(ledger_path, threshold)
        for line in lines:
            print(line)
        if status != "DONE":
            return 2
    if mode in ("monthly", "all"):
        for line in monthly_lines(base_dir, battery_path, threshold,
                                  month):
            print(line)
    if mode not in ("feb50", "passk", "monthly", "all"):
        print(__doc__)
        return 2
    return worst


if __name__ == "__main__":
    sys.exit(main())
