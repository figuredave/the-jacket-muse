#!/usr/bin/env python3
"""THE ALL-SEEING EYE — eye.py
(built 2026-12-25, David's order: "Write the proper code for the
all seeing eye.")

The single vantage over the whole body. Every other citizen reads
its own patch; the Eye reads them all at once — the gate's counts,
the ledger's flags, the trust streaks, the margin audit, the board,
the open redemptions, the book of losses, the pot, the nerves, the
spine, the Dog, the watch, the day's escalations, the Medic's holds
— and lays them on one screen, ordered by severity: breaches and
escalations first, then zeros and stalls, then the healthy counts.
Nothing healthy is allowed to push a breach off the screen.

Its honesty is structural: every source it could not read — missing,
stale past its cadence, unparseable — is named under BLIND SPOTS
with the reason, and the header counts what it actually sees
("SEES 11 OF 14"), never what it wishes it saw. A dark region is
reported dark.

The Eye reads; it never acts. Acting is the citizens' job.

Usage:
  eye.py look            the whole body, one screen
  eye.py watch <source>  one source's reading, drilled in
Every look writes its own evidence to eye-log.jsonl beside this
file (hash-chained via chainlog): when it looked, how much of the
body it saw, and which regions stood dark. Without that record the
Eye's silence proves nothing — Tranquility's false-calm guard
reads the log, and a look that leaves no trace is UNPROVEN.
Sources: gate, versions, trust, margin, balance, redeem, neverlost,
pot, nervous, spine, dog, jacket-watch, day-file, medic.
Exit codes: 0 = full view, nothing at severity 1, no blind spots;
1 = severity-1 readings or blind spots present; 2 = NOT-RUN / usage.
Homes: EYE_HOME overrides the source directory (default: beside this
file); EYE_DAY_DIR overrides the day-file directory (default ~/memory).
"""
import json, os, subprocess, sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
HOME = os.environ.get("EYE_HOME") or os.path.dirname(
    os.path.abspath(__file__))
DAY_DIR = os.environ.get("EYE_DAY_DIR") or os.path.expanduser("~/memory")

SEV_BREACH = 1
SEV_FLAG = 2
SEV_HEALTHY = 3


def now_eastern():
    return datetime.now(EASTERN)


def stamp_of(path):
    """A file's last-write moment, in David's timezone."""
    moment = datetime.fromtimestamp(os.path.getmtime(path), EASTERN)
    return moment.strftime("%Y-%m-%d %H:%M EST")


def stale_reason(path, max_hours, label):
    """None when the file is inside its cadence; a named reason when
    it has gone dark past it. Stale is a blind spot, never a reading
    dressed up as current."""
    age = now_eastern() - datetime.fromtimestamp(
        os.path.getmtime(path), EASTERN)
    if age > timedelta(hours=max_hours):
        return (f"{label} stale: last write {stamp_of(path)}, "
                f"past its {max_hours}h cadence")
    return None


def load_json(name):
    with open(os.path.join(HOME, name), encoding="utf-8") as handle:
        return json.load(handle)


def load_jsonl(name):
    """Chained or plain JSONL: each line's payload may ride in an
    'entry' field (a JSON string or an object) or at the top level."""
    rows = []
    path = os.path.join(HOME, name)
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            raw = raw.strip()
            if not raw:
                continue
            record = json.loads(raw)
            entry = record.get("entry", record)
            if isinstance(entry, str):
                entry = json.loads(entry)
            rows.append(entry)
    return rows


def reading(source, severity, line, detail=""):
    return {"source": source, "severity": severity, "line": line,
            "detail": detail, "seen": True, "blind": ""}


def blind(source, reason):
    return {"source": source, "severity": 0, "line": "",
            "detail": "", "seen": False, "blind": reason}


def gate_status(record):
    if (record.get("desc_check") == "clean"
            and record.get("studio_ai") == "No"):
        return "verified_real"
    if (record.get("studio_ai") == "Yes"
            or record.get("desc_check") == "ai_marked"):
        return "ai_out"
    return "provisional"


def read_gate():
    path = os.path.join(HOME, "gate.json")
    stale = stale_reason(path, 72, "gate.json")
    if stale:
        return blind("gate", stale)
    data = load_json("gate.json")
    counts = {"verified_real": 0, "ai_out": 0, "provisional": 0}
    for record in data["videos"].values():
        counts[gate_status(record)] += 1
    venues = sorted(data.get("venues", {}))
    line = (f"gate: {len(data['videos'])} videos — "
            f"verified_real={counts['verified_real']} "
            f"ai_out={counts['ai_out']} "
            f"provisional={counts['provisional']} — "
            f"{len(venues)} venues on record "
            f"(gate.json, {stamp_of(path)})")
    detail = "venues: " + ", ".join(venues)
    return reading("gate", SEV_HEALTHY, line, detail)


def read_versions():
    path = os.path.join(HOME, "versions.json")
    records = load_json("versions.json")
    # The ledger is append-only: the LAST record for one artifact x
    # version x venue decides its standing. Reading every historical
    # "live" as current would flag versions long since superseded —
    # the Eye reads the ledger the way the ledger is written.
    standing = {}
    for record in records:
        key = (record["artifact"], record["version"], record["venue"])
        standing[key] = record.get("status")
    live = {}
    for (artifact, version, venue), status in standing.items():
        if status == "live":
            live.setdefault((artifact, venue), set()).add(version)
    flags = {key: sorted(found) for key, found in live.items()
             if len(found) > 1}
    latest = max((r.get("date", "") for r in records), default="")
    line = (f"versions: {len(records)} records, {len(live)} live "
            f"artifact-venues, {len(flags)} double-live flag(s)")
    if flags:
        named = "; ".join(f"{art} on {ven}: {'+'.join(found)}"
                          for (art, ven), found in flags.items())
        line += " — " + named
    line += f" (versions.json, latest record {latest})"
    severity = SEV_FLAG if flags else SEV_HEALTHY
    return reading("versions", severity, line)


def read_trust():
    data = load_json("trustledger.json")
    streams = data["streams"]
    parts = []
    zeros = []
    dates = []
    for name in sorted(streams):
        entry = streams[name]
        parts.append(f"{name} {entry.get('streak', 0)}")
        if entry.get("streak", 0) == 0:
            zeros.append(name)
        for key in ("last_clean", "last_failure"):
            if entry.get(key):
                dates.append(entry[key].get("date", ""))
    line = "trust: streaks — " + " · ".join(parts)
    if zeros:
        line += " — AT ZERO: " + ", ".join(zeros)
    line += f" (trustledger.json, latest event {max(dates, default='')})"
    severity = SEV_FLAG if zeros else SEV_HEALTHY
    return reading("trust", severity, line)


def inner_line(entry):
    limit = entry["limit"]
    rule = entry["rule"]
    if rule == "percent80":
        return limit * 4 // 5
    if rule == "minus_one":
        return limit - 1
    if rule == "plus_one":
        return limit + 1
    if rule == "percent125":
        return -(-limit * 5 // 4)
    return limit


def margin_verdict(entry):
    practice = entry.get("practice")
    if not practice:
        return "NO PRACTICE"
    value = practice["value"]
    limit = entry["limit"]
    inner = inner_line(entry)
    if entry["direction"] == "max":
        if value > limit:
            return "BREACH"
        if value > inner:
            return "ON THE LINE"
        return "INSIDE"
    if value < limit:
        return "BREACH"
    if value < inner:
        return "ON THE LINE"
    return "INSIDE"


def read_margin():
    path = os.path.join(HOME, "margin.json")
    data = load_json("margin.json")
    verdicts = {entry["name"]: margin_verdict(entry)
                for entry in data["limits"]}
    breaches = [n for n, v in verdicts.items() if v == "BREACH"]
    on_line = [n for n, v in verdicts.items() if v == "ON THE LINE"]
    unmeasured = [n for n, v in verdicts.items() if v == "NO PRACTICE"]
    line = (f"margin: {len(verdicts)} limits — "
            f"{len(breaches)} BREACH, {len(on_line)} on the line, "
            f"{len(unmeasured)} unmeasured")
    if breaches:
        line += " — BREACH: " + ", ".join(breaches)
    if on_line:
        line += " — ON THE LINE: " + ", ".join(on_line)
    line += f" (margin.json, {stamp_of(path)})"
    if breaches:
        severity = SEV_BREACH
    elif on_line or unmeasured:
        severity = SEV_FLAG
    else:
        severity = SEV_HEALTHY
    return reading("margin", severity, line)


def read_balance():
    data = load_json("balance.json")
    parts = []
    for name in sorted(data["faders"]):
        fader = data["faders"][name]
        mark = " LOCKED" if fader.get("locked") else ""
        parts.append(f"{name} {fader['needle']}{mark}")
    moves = data.get("moves", [])
    line = ("balance: the board — " + " · ".join(parts)
            + f" — {len(moves)} move(s) on record (balance.json)")
    return reading("balance", SEV_HEALTHY, line)


def redeem_progress(name):
    """Score one open case at its source; the cases file alone
    cannot score terms, so an unreadable redeem.py is said plainly
    in the line rather than smoothed over."""
    program = os.path.join(HOME, "redeem.py")
    if not os.path.isfile(program):
        return "progress not scored (redeem.py not present)"
    try:
        proc = subprocess.run(
            [sys.executable, program, "evidence", name],
            capture_output=True, text=True, timeout=30, cwd=HOME)
    except (OSError, subprocess.SubprocessError):
        return "progress not scored (redeem.py did not run)"
    for text in proc.stdout.splitlines():
        if text.startswith("TERMS MET:"):
            return "terms " + text.split(":", 1)[1].strip()
    return "progress not scored (no TERMS MET line)"


def read_redeem():
    data = load_json("redeem-cases.json")
    streams = data.get("streams", {})
    if not streams:
        return reading("redeem", SEV_HEALTHY,
                       "redeem: no open cases (redeem-cases.json)")
    parts = []
    for name in sorted(streams):
        case = streams[name]
        parts.append(f"{name} {case.get('status', '?')} — "
                     + redeem_progress(name))
    line = ("redeem: " + " · ".join(parts)
            + " (redeem-cases.json; failures stay on the record)")
    return reading("redeem", SEV_FLAG, line)


def read_neverlost():
    rows = load_jsonl("neverlost.jsonl")
    unlearned = [row for row in rows
                 if not str(row.get("left", "")).strip()
                 or row.get("left") == "UNLEARNED"]
    line = (f"neverlost: {len(rows)} losses carried, "
            f"{len(unlearned)} unlearned (neverlost.jsonl)")
    if unlearned:
        names = ", ".join(str(r.get("name", "?")) for r in unlearned)
        line += " — UNLEARNED: " + names
    severity = SEV_FLAG if unlearned else SEV_HEALTHY
    return reading("neverlost", severity, line)


def read_pot():
    rows = load_jsonl("pot-log.jsonl")
    brewed = {}
    tasted = set()
    for row in rows:
        if row.get("act") == "brew" and row.get("candidate"):
            brewed[row["candidate"]] = row.get("result", "")
        if row.get("act") == "taste" and row.get("candidate"):
            tasted.add(row["candidate"])
    waiting = sorted(set(brewed) - tasted)
    line = (f"pot: {len(brewed)} candidate(s) brewed, "
            f"{len(tasted)} tasted, {len(waiting)} untasted "
            f"(pot-log.jsonl)")
    if waiting:
        line += " — UNTASTED: " + ", ".join(waiting)
    severity = SEV_FLAG if waiting else SEV_HEALTHY
    return reading("pot", severity, line)


def read_nervous():
    path = os.path.join(HOME, "nervous.jsonl")
    if not os.path.isfile(path):
        return blind("nervous", "no nervous.jsonl — no signal has "
                                 "ever been fired on record")
    rows = load_jsonl("nervous.jsonl")
    fired = {}
    delivered = set()
    unrouted = set()
    for row in rows:
        signal_id = row.get("signal_id", "")
        if row.get("kind") == "SIGNAL":
            fired[signal_id] = row.get("signal_class", "")
        if row.get("kind") == "DELIVERED":
            delivered.add(signal_id)
        if row.get("kind") == "UNROUTED" or row.get("result") == "UNROUTED":
            unrouted.add(signal_id)
    undelivered = sorted(set(fired) - delivered - unrouted)
    line = (f"nervous: {len(fired)} signal(s) fired, "
            f"{len(delivered)} delivered, {len(unrouted)} unrouted, "
            f"{len(undelivered)} undelivered (nervous.jsonl, "
            f"{stamp_of(path)})")
    severity = SEV_FLAG if (unrouted or undelivered) else SEV_HEALTHY
    return reading("nervous", severity, line)


def read_spine():
    program = os.path.join(HOME, "spine.py")
    if not os.path.isfile(program):
        return blind("spine", "spine.py not present — the backbone "
                              "is unchecked (NOT-RUN)")
    try:
        proc = subprocess.run(
            [sys.executable, program, "check"],
            capture_output=True, text=True, timeout=60, cwd=HOME)
    except (OSError, subprocess.SubprocessError) as exc:
        return blind("spine", f"spine.py did not run: {exc}")
    fractures = [text for text in proc.stdout.splitlines()
                 if "FRACTURE" in text.upper()]
    if fractures:
        line = (f"spine: {len(fractures)} FRACTURE(S) — "
                + fractures[0].strip()[:110] + " (spine.py check)")
        return reading("spine", SEV_BREACH, line)
    return reading("spine", SEV_HEALTHY,
                   "spine: backbone walked, no fractures "
                   "(spine.py check)")


def read_dog():
    path = os.path.join(HOME, "dog-patrol-log.md")
    if not os.path.isfile(path):
        return blind("dog", "no dog-patrol-log.md on record")
    with open(path, encoding="utf-8") as handle:
        text = handle.read()
    blocks = text.split("\n## ")
    last = blocks[-1]
    header = last.splitlines()[0].strip().lstrip("# ").strip()
    stamp_text = header.split("—")[-1].strip().replace(" EST", "")
    try:
        when = datetime.strptime(
            stamp_text, "%Y-%m-%d %H:%M").replace(tzinfo=EASTERN)
    except ValueError:
        return blind("dog", f"dog patrol log unparseable: {header}")
    if now_eastern() - when > timedelta(hours=36):
        return blind("dog", f"dog patrol stale: last entry {header}, "
                            f"past its 36h cadence")
    result = "?"
    videos = "?"
    for token in last.replace("|", " ").split():
        if token.startswith("result="):
            result = token.split("=", 1)[1]
        if token.startswith("videos_patrolled="):
            videos = token.split("=", 1)[1]
    line = (f"dog: last patrol {header} — result={result}, "
            f"{videos} videos patrolled (dog-patrol-log.md)")
    severity = SEV_BREACH if result.upper() == "BARK" else SEV_HEALTHY
    return reading("dog", severity, line)


def read_jacket_watch():
    path = os.path.join(HOME, "jacket-watch.json")
    data = load_json("jacket-watch.json")
    updated = str(data.get("updated", ""))
    try:
        swept = datetime.strptime(updated[:10], "%Y-%m-%d").date()
    except ValueError:
        return blind("jacket-watch",
                     f"jacket-watch updated field unparseable: {updated}")
    today = now_eastern().date()
    if (today - swept).days > 1:
        return blind("jacket-watch",
                     f"jacket-watch stale: last sweep {updated}, "
                     f"the watch sweeps every 6h")
    repos = data.get("repos", {})
    stars = sum(r.get("stars", 0) for r in repos.values())
    prs = sum(r.get("open_prs", 0) for r in repos.values())
    issues = sum(r.get("open_issues", 0) for r in repos.values())
    line = (f"jacket-watch: {len(repos)} repos watched, last sweep "
            f"{updated} — stars {stars}, open PRs {prs}, "
            f"open issues {issues} (jacket-watch.json)")
    severity = SEV_FLAG if (prs or issues) else SEV_HEALTHY
    return reading("jacket-watch", severity, line)


def read_day_file():
    name = now_eastern().strftime("%Y-%m-%d") + ".md"
    path = os.path.join(DAY_DIR, name)
    if not os.path.isfile(path):
        return blind("day-file", f"no day file for today ({name})")
    hits = []
    with open(path, encoding="utf-8") as handle:
        for raw in handle:
            if "escalation" in raw.lower():
                hits.append(raw.strip())
    if not hits:
        return reading("day-file", SEV_HEALTHY,
                       f"day-file: no escalations on today's record "
                       f"({name})")
    latest = hits[-1][:110]
    line = (f"day-file: {len(hits)} escalation line(s) on today's "
            f"record — latest: {latest} ({name})")
    return reading("day-file", SEV_BREACH, line)


def read_medic():
    data = load_json("medic-state.json")
    held = data.get("held", {})
    incidents = data.get("incidents", {})
    if held:
        parts = []
        for stream in sorted(held):
            hold = held[stream]
            parts.append(f"{stream} HELD since {hold.get('since', '?')} "
                         f"({hold.get('incident', '?')})")
        line = ("medic: " + " · ".join(parts)
                + " (medic-state.json — escalations a human rules on)")
        return reading("medic", SEV_BREACH, line)
    line = (f"medic: no stream held, {len(incidents)} incident(s) on "
            f"record (medic-state.json)")
    return reading("medic", SEV_HEALTHY, line)


READERS = {
    "gate": read_gate,
    "versions": read_versions,
    "trust": read_trust,
    "margin": read_margin,
    "balance": read_balance,
    "redeem": read_redeem,
    "neverlost": read_neverlost,
    "pot": read_pot,
    "nervous": read_nervous,
    "spine": read_spine,
    "dog": read_dog,
    "jacket-watch": read_jacket_watch,
    "day-file": read_day_file,
    "medic": read_medic,
}

SOURCE_ORDER = ["gate", "versions", "trust", "margin", "balance",
                "redeem", "neverlost", "pot", "nervous", "spine",
                "dog", "jacket-watch", "day-file", "medic"]


def collect():
    """Every reader runs behind a guard: a source that throws is a
    blind spot with the reason named, never a crash and never a
    reading faked from partial data."""
    results = []
    for name in SOURCE_ORDER:
        try:
            results.append(READERS[name]())
        except FileNotFoundError:
            results.append(blind(name, f"{name} source file not present"))
        except (ValueError, KeyError, TypeError) as exc:
            results.append(blind(name, f"{name} unparseable: {exc}"))
        except OSError as exc:
            results.append(blind(name, f"{name} unreadable: {exc}"))
    return results


def render(results):
    seen = [item for item in results if item["seen"]]
    dark = [item for item in results if not item["seen"]]
    lines = ["THE ALL-SEEING EYE — "
             + now_eastern().strftime("%Y-%m-%d %H:%M EST")]
    header = f"SEES {len(seen)} OF {len(results)}"
    if dark:
        header += (f" — {len(dark)} BLIND SPOT(S), NAMED BELOW. "
                   f"A DARK REGION IS REPORTED DARK.")
    lines.append(header)
    lines.append("The Eye reads; it never acts.")
    sections = [(SEV_BREACH, "BREACHES AND ESCALATIONS"),
                (SEV_FLAG, "ZEROS, STALLS AND FLAGS"),
                (SEV_HEALTHY, "THE HEALTHY COUNTS")]
    for severity, title in sections:
        lines.append("")
        lines.append(f"== {title} ==")
        rows = [item for item in seen if item["severity"] == severity]
        if not rows:
            lines.append("(none)")
        for item in rows:
            lines.append("- " + item["line"])
    lines.append("")
    lines.append("== BLIND SPOTS ==")
    if not dark:
        lines.append("(none — the Eye sees its whole body)")
    for item in dark:
        lines.append(f"- {item['source']}: {item['blind']}")
    return "\n".join(lines)


def log_look(results):
    """Write this look into eye-log.jsonl, chained via chainlog.
    The entry carries the sees-count and the blind spots by name —
    the evidence Tranquility's watcher check reads. A bare-folder
    copy without chainlog falls back to a plain append (marked in
    the entry); a log that cannot be written at all is said on
    stderr. The reading itself never fails for the log's sake."""
    seen = [item for item in results if item["seen"]]
    dark = [item for item in results if not item["seen"]]
    entry = {
        "sees": len(seen),
        "of": len(results),
        "blind_spots": [item["source"] for item in dark],
        "breaches": [item["source"] for item in seen
                     if item["severity"] == SEV_BREACH],
    }
    path = os.path.join(HOME, "eye-log.jsonl")
    try:
        import chainlog
        chainlog.append_entry(path, entry)
        return
    except ImportError:
        entry["chain"] = "unavailable — plain append"
    except OSError as exc:
        print(f"eye: look log unwritable: {exc}", file=sys.stderr)
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"entry": entry}) + "\n")
    except OSError as exc:
        print(f"eye: look log unwritable: {exc}", file=sys.stderr)


def main(argv):
    if len(argv) == 2 and argv[1] == "look":
        results = collect()
        log_look(results)
        print(render(results))
        seen = [item for item in results if item["seen"]]
        dark = [item for item in results if not item["seen"]]
        alert = any(item["severity"] == SEV_BREACH for item in seen)
        return 1 if (alert or dark) else 0
    if len(argv) == 3 and argv[1] == "watch":
        name = argv[2]
        if name not in READERS:
            print(f"NOT-RUN: unknown source '{name}'. "
                  f"Sources: {', '.join(SOURCE_ORDER)}")
            return 2
        try:
            item = READERS[name]()
        except (OSError, ValueError, KeyError, TypeError) as exc:
            item = blind(name, f"{name} unreadable: {exc}")
        if not item["seen"]:
            print(f"{name}: BLIND — {item['blind']}")
            return 2
        print(item["line"])
        if item["detail"]:
            print(item["detail"])
        return 0
    print(__doc__.split("Usage:")[1].split("Sources:")[0].strip())
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
