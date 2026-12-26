#!/usr/bin/env python3
"""TRANQUILITY — the calm of the body, as a measured state
(built 2026-12-25, David's order: "Tranquility, coded").

Tranquility is not a feeling and never a default. It is the absence
of UNRESOLVED ALARM — not the absence of work. Work is constant and
welcome; what breaks tranquility is anything breached, infected,
fallen, skipped, or festering unnamed.

THE SURFACES (each read at its source, each line referenced):
  - margin state        — breaches and on-the-line practice
                          (margin.py's own verdicts on margin.json)
  - virus infections    — open infections from virus.py's scan
  - titans down         — the muster verdict (titans.py)
  - beats skipped       — Can't Skip a Beat's count (beat.py)
  - escalations stuck   — nervous.jsonl signals fired but never
                          delivered or routed
  - medic holds         — streams the Medic is holding (fail closed)
  - redemption cases    — open cases are KNOWN WEIGHT while their
                          terms progress; a case whose terms are NOT
                          progressing is alarm
  - the David list      — items waiting on David (the Version
                          Ledger's flags) are known weight by design:
                          they wait on him, not on the system

THE FALSE-CALM GUARD (the heart of it): tranquility requires every
WATCHER proven alive — its evidence fresh within its own cadence
(the Dog's patrol log, jacket-watch's last sweep, the beat book,
the Eye's last look). A surface silent because its watcher stopped
is NOT calm — it is a BLIND SPOT, and blind spots break tranquility
first and loudest. Silence is evidence only from a living
instrument.

THE VERDICTS (recomputed from sources at every call, never cached):
  TRANQUIL  — every surface resolved AND every watcher alive
  WEIGHT    — no alarms; known open weight listed (redemptions in
              progress, the David list, held-prepared work): the
              body is working, calmly
  DISTURBED — alarms stand, named worst first
  BLIND     — a watcher is unproven; reported BEFORE all other
              states, because a blind body cannot honestly claim
              any other verdict

Usage:
  tranquility.py state
Exit codes: 0 = TRANQUIL or WEIGHT, 1 = DISTURBED, 2 = BLIND,
3 = NOT-RUN (this program's own home unreadable).
Home can be overridden for tests: TRANQ_HOME.
"""
import importlib.util
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta

ALARM = "alarm"
WEIGHT = "weight"
CLEAR = "clear"
BLIND_SPOT = "blind"

DEFAULT_CADENCE_HOURS = {"dog": 6.0, "jacket-watch": 6.0}
EYE_EVIDENCE_FILES = ("eye-log.jsonl", "eye-state.json", "eye-look.json")
SUBPROCESS_TIMEOUT = 1200


def home_dir():
    """The body's home: TRANQ_HOME, else this file's folder."""
    return os.environ.get("TRANQ_HOME") or os.path.dirname(
        os.path.abspath(__file__))


def surface(name, state, lines):
    return {"name": name, "state": state, "lines": lines}


def run_tool(home, program, arguments, timeout=SUBPROCESS_TIMEOUT):
    """Run a sibling citizen at its source; None when it cannot run."""
    path = os.path.join(home, program)
    if not os.path.isfile(path):
        return None
    try:
        proc = subprocess.run(
            [sys.executable, path] + arguments, capture_output=True,
            text=True, timeout=timeout, cwd=home)
    except (OSError, subprocess.SubprocessError):
        return None
    return proc.stdout or ""


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


def load_json(home, filename):
    text = read_text(os.path.join(home, filename))
    try:
        return json.loads(text) if text is not None else None
    except ValueError:
        return None


def unwrap_signal(row):
    """nervous.jsonl rows are chain-wrapped: the entry rides inside."""
    entry = row.get("entry")
    if isinstance(entry, str):
        try:
            inner = json.loads(entry)
        except ValueError:
            return row
        if isinstance(inner, dict):
            return inner
    return row


def parse_signal_line(line):
    line = line.strip()
    if not line:
        return None
    return unwrap_signal(json.loads(line))


def load_signals(home):
    text = read_text(os.path.join(home, "nervous.jsonl"))
    if text is None:
        return None
    try:
        parsed = [parse_signal_line(line) for line in text.splitlines()]
    except ValueError:
        return None
    return [row for row in parsed if row is not None]


# --- the surfaces ---------------------------------------------------


def read_margin(home):
    """Breaches and on-the-line practice, by margin.py's own verdicts."""
    margin_path = os.path.join(home, "margin.py")
    registry = load_json(home, "margin.json")
    if not os.path.isfile(margin_path) or registry is None:
        return surface("margin", BLIND_SPOT,
                       ["margin: margin.py or margin.json unreadable — "
                        "the inner perimeter cannot be verified"])
    spec = importlib.util.spec_from_file_location("margin_tool",
                                                  margin_path)
    margin_tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(margin_tool)
    alarms = []
    for entry in registry.get("limits", []):
        practice = entry.get("practice") or {}
        value = practice.get("value")
        if value is None:
            continue
        verdict = margin_tool.verdict_for(entry, value)
        if verdict in ("BREACH", "ON THE LINE"):
            alarms.append(
                f"margin {verdict}: {entry.get('name')} practice "
                f"{value} {entry.get('unit', '')} — {entry.get('source')}")
    if alarms:
        return surface("margin", ALARM, alarms)
    return surface("margin", CLEAR,
                   ["margin: every measured practice inside its inner "
                    "line (margin.json, read by margin.py)"])


def read_virus(home):
    """Open infections, from virus.py's own scan."""
    if not os.path.isfile(os.path.join(home, "virus.py")):
        return surface("virus", BLIND_SPOT,
                       ["virus: virus.py has not landed — infections "
                        "cannot be counted, so none can be ruled out"])
    output = run_tool(home, "virus.py", ["scan"])
    if output is None or "NOT-RUN" in output:
        return surface("virus", BLIND_SPOT,
                       ["virus: virus.py scan did not run — infection "
                        "state unknown"])
    infections = [line.strip() for line in output.splitlines()
                  if line.strip().upper().startswith("INFECTION")]
    if infections:
        return surface("virus", ALARM,
                       ["virus: open infection — " + line
                        for line in infections])
    return surface("virus", CLEAR,
                   ["virus: scan clean, no open infections (virus.py)"])


def read_titans(home):
    """Titans down, from the muster's own verdict."""
    output = run_tool(home, "titans.py", ["muster"])
    if output is None:
        return surface("titans", BLIND_SPOT,
                       ["titans: titans.py muster did not run — the "
                        "giants' standing is unknown"])
    down = [line.strip() for line in output.splitlines()
            if "DOWN" in line and "RISEN" not in line]
    if down:
        return surface("titans", ALARM,
                       ["titans DOWN: " + line for line in down])
    return surface("titans", CLEAR,
                   ["titans: every titan on the roll stands "
                    "(titans.py muster)"])


def count_missed_beats(output):
    """Skipped + never-landed counts from beat.py's summary line."""
    missed = 0
    for line in output.splitlines():
        text = line.strip()
        if not text.startswith("BEAT BOOK"):
            continue
        words = text.replace("—", " ").replace(",", " ").split()
        for index, word in enumerate(words):
            if word in ("skipped", "never") and index:
                missed += int(words[index - 1])
    return missed


def read_beats(home):
    """Skipped beats, from Can't Skip a Beat's own check."""
    output = run_tool(home, "beat.py", ["check"])
    if output is None:
        return surface("beats", BLIND_SPOT,
                       ["beats: beat.py check did not run — skipped "
                        "beats cannot be counted"])
    detail = ["beats: " + line.strip() for line in output.splitlines()
              if "SKIPPED" in line or "NEVER LANDED" in line]
    total = count_missed_beats(output)
    if total:
        return surface("beats", ALARM,
                       [f"beats: {total} beat(s) never landed "
                        "(beat.py check)"] + detail[:5])
    return surface("beats", CLEAR,
                   ["beats: no skipped beats on the book (beat.py)"])


def read_nervous(home):
    """Escalations fired but never delivered or routed."""
    rows = load_signals(home)
    if rows is None:
        return surface("nervous", BLIND_SPOT,
                       ["nervous: nervous.jsonl unreadable — stuck "
                        "escalations cannot be counted"])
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
    stuck = sorted(set(fired) - delivered - unrouted)
    alarms = [f"nervous: signal {signal_id} ({fired[signal_id]}) fired "
              f"and never delivered (nervous.jsonl)"
              for signal_id in stuck]
    alarms += [f"nervous: signal {signal_id} unrouted (nervous.jsonl)"
               for signal_id in sorted(unrouted)]
    if alarms:
        return surface("nervous", ALARM, alarms)
    return surface("nervous", CLEAR,
                   [f"nervous: {len(fired)} signal(s) fired, all "
                    "delivered or routed (nervous.jsonl)"])


def read_medic_holds(home):
    """Streams the Medic is holding, fail closed."""
    state = load_json(home, "medic-state.json")
    if state is None:
        return surface("medic", BLIND_SPOT,
                       ["medic: medic-state.json unreadable — held "
                        "streams cannot be counted"])
    held = state.get("held", {})
    if held:
        lines = [f"medic: stream '{name}' HELD since "
                 f"{info.get('since', '?')} — {info.get('reason', '')} "
                 "(medic-state.json)"
                 for name, info in sorted(held.items())]
        return surface("medic", ALARM, lines)
    return surface("medic", CLEAR,
                   ["medic: no stream held (medic-state.json)"])


def first_number(text):
    for word in text.replace("/", " ").split():
        if word.isdigit():
            return int(word)
    return 0


def case_progress(home, stream):
    """One redemption case's progress, scored by redeem.py itself."""
    output = run_tool(home, "redeem.py", ["evidence", stream],
                      timeout=120)
    if output is None:
        return None
    met = 0
    total = 0
    streak_now = 0
    for line in output.splitlines():
        text = line.strip()
        if text.startswith("TERMS MET:"):
            met_text, _, total_text = text.split(":", 1)[1].partition("/")
            met = int(met_text.strip())
            total = int(total_text.strip())
        if "verified-clean streak" in text:
            streak_now = first_number(text)
    return met, total, streak_now


def read_redeem(home):
    """Open cases: progressing = known weight; stalled = alarm."""
    cases = load_json(home, "redeem-cases.json")
    if cases is None:
        return surface("redeem", BLIND_SPOT,
                       ["redeem: redeem-cases.json unreadable — open "
                        "cases cannot be counted"])
    streams = cases.get("streams", {})
    if not streams:
        return surface("redeem", CLEAR,
                       ["redeem: no open cases (redeem-cases.json)"])
    alarms = []
    weights = []
    for name in sorted(streams):
        case = streams[name]
        if case.get("status") == "redeemed":
            continue
        progress = case_progress(home, name)
        if progress is None:
            return surface("redeem", BLIND_SPOT,
                           [f"redeem: case '{name}' progress could not "
                            "be scored — redeem.py evidence did not run"])
        met, total, streak_now = progress
        line = (f"redeem: case '{name}' open — terms {met}/{total} met, "
                f"streak {streak_now} (redeem-cases.json, redeem.py)")
        if met > 0 or streak_now > 0:
            weights.append(line + " — progressing")
        else:
            alarms.append(line + " — NOT PROGRESSING")
    if alarms:
        return surface("redeem", ALARM, alarms + weights)
    if weights:
        return surface("redeem", WEIGHT, weights)
    return surface("redeem", CLEAR,
                   ["redeem: no open cases standing "
                    "(redeem-cases.json)"])


def read_david_list(home):
    """Items waiting on David: the Version Ledger's flags."""
    output = run_tool(home, "versions.py", ["check"], timeout=120)
    if output is None:
        return surface("david-list", BLIND_SPOT,
                       ["david-list: versions.py check did not run — "
                        "the David list cannot be counted"])
    flags = [line.strip() for line in output.splitlines()
             if line.strip().startswith("FLAG")]
    if flags:
        return surface("david-list", WEIGHT,
                       ["david-list: " + line + " (versions.py check)"
                        for line in flags])
    return surface("david-list", CLEAR,
                   ["david-list: nothing waiting on David "
                    "(versions.py check)"])


SURFACE_READERS = (read_margin, read_virus, read_titans, read_beats,
                   read_nervous, read_medic_holds, read_redeem,
                   read_david_list)


# --- the watchers (the false-calm guard) ----------------------------


def find_beat(book, needle):
    if not book:
        return None
    matches = [beat for beat in book.get("beats", [])
               if needle in beat.get("name", "")
               and beat.get("cadence_hours")]
    return matches[0] if matches else None


def cadence_hours(home, needle):
    """A watcher's cadence from the beat book, else the default."""
    beat = find_beat(load_json(home, "beat.json"), needle)
    if beat:
        return float(beat["cadence_hours"])
    return DEFAULT_CADENCE_HOURS.get(needle, 6.0)


def fresh_enough(path, hours, now):
    try:
        stamp = datetime.fromtimestamp(os.path.getmtime(path))
    except OSError:
        return False, "no evidence file on record"
    age = now - stamp
    if age <= timedelta(hours=hours):
        return True, (f"evidence {stamp:%Y-%m-%d %H:%M}, "
                      f"{age.total_seconds() / 3600:.1f}h old, inside "
                      f"its {hours:g}h cadence")
    return False, (f"evidence {stamp:%Y-%m-%d %H:%M} is "
                   f"{age.total_seconds() / 3600:.1f}h old — past its "
                   f"{hours:g}h cadence")


def check_watchers(home, now, beats_ran):
    """Every watcher proven alive by fresh evidence, or named blind."""
    watchers = []
    dog_hours = cadence_hours(home, "dog")
    alive, why = fresh_enough(os.path.join(home, "dog-patrol-log.md"),
                              dog_hours, now)
    watchers.append(("the Dog (watchdog patrol)", alive,
                     f"dog-patrol-log.md — {why}"))
    watch_hours = cadence_hours(home, "jacket-watch")
    alive, why = fresh_enough(os.path.join(home, "jacket-watch.json"),
                              watch_hours, now)
    watchers.append(("jacket-watch", alive,
                     f"jacket-watch.json — {why}"))
    watchers.append(("the beat book (Can't Skip a Beat)", beats_ran,
                     "beat.py check ran at this call"
                     if beats_ran else
                     "beat.py check did not run at this call"))
    eye_path = None
    for filename in EYE_EVIDENCE_FILES:
        candidate = os.path.join(home, filename)
        if os.path.isfile(candidate):
            eye_path = candidate
            break
    if eye_path is None:
        watchers.append(("the All-Seeing Eye", False,
                         "no look record on file — eye.py leaves no "
                         "evidence of its last look, so its silence "
                         "proves nothing"))
    else:
        alive, why = fresh_enough(eye_path, 24.0, now)
        watchers.append(("the All-Seeing Eye", alive,
                         f"{os.path.basename(eye_path)} — {why}"))
    return watchers


# --- the verdict ------------------------------------------------------


def compute_state(home, now=None):
    now = now or datetime.now()
    surfaces = [reader(home) for reader in SURFACE_READERS]
    beats_ran = any(item["name"] == "beats" and item["state"] != BLIND_SPOT
                    for item in surfaces)
    watchers = check_watchers(home, now, beats_ran)
    blind_names = [name for name, alive, _ in watchers if not alive]
    blind_names += [item["name"] for item in surfaces
                    if item["state"] == BLIND_SPOT]
    alarms = [item for item in surfaces if item["state"] == ALARM]
    weights = [item for item in surfaces if item["state"] == WEIGHT]
    if blind_names:
        verdict = "BLIND"
    elif alarms:
        verdict = "DISTURBED"
    elif weights:
        verdict = "WEIGHT"
    else:
        verdict = "TRANQUIL"
    return {"verdict": verdict, "surfaces": surfaces,
            "watchers": watchers, "blind": blind_names,
            "alarms": alarms, "weights": weights}


def all_lines(surfaces, prefix=""):
    return [prefix + line for item in surfaces for line in item["lines"]]


def print_section(title, lines):
    if lines:
        print(title)
        for line in lines:
            print("  " + line)


def print_state(result):
    print(f"TRANQUILITY: {result['verdict']}")
    unproven = [f"WATCHER UNPROVEN: {name} — {why}"
                for name, alive, why in result["watchers"] if not alive]
    dark = [item for item in result["surfaces"]
            if item["state"] == BLIND_SPOT]
    if result["blind"]:
        print_section("BLIND SPOTS — reported first, loudest:",
                      unproven + all_lines(dark, "SURFACE DARK: "))
    print_section("ALARMS (worst first):", all_lines(result["alarms"]))
    print_section("KNOWN WEIGHT (the system working, calmly):",
                  all_lines(result["weights"]))
    print("WATCHERS:")
    for name, alive, why in result["watchers"]:
        print(f"  {'ALIVE' if alive else 'UNPROVEN'}: {name} — {why}")
    print("SURFACES:")
    for item in result["surfaces"]:
        print(f"  {item['name']}: {item['state']}")
        clear_lines = item["lines"] if item["state"] == CLEAR else []
        for line in clear_lines:
            print("    " + line)


def main(arguments):
    if arguments != ["state"]:
        print("NOT-RUN: usage — tranquility.py state")
        return 3
    home = home_dir()
    if not os.path.isdir(home):
        print(f"NOT-RUN: home {home} unreadable")
        return 3
    result = compute_state(home)
    print_state(result)
    return {"TRANQUIL": 0, "WEIGHT": 0, "DISTURBED": 1,
            "BLIND": 2}[result["verdict"]]


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
