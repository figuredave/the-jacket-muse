#!/usr/bin/env python3
"""GUARDRAILS — one shared guard layer for David's whole system
(built 2026-12-25 on his order: "guard rails for everything").

Any program can import this module and run a rail before it acts.
The rails WRAP the existing citizens — the gatekeeper's registry
(gate.json), the never-twice bank records (gate posted lists), and
the platform vaults (vaults.json). They replace nothing.

Every rail returns a verdict dict:
  {"rail": name, "subject": what was checked,
   "status": "PASS" | "HOLD" | "NOT-RUN", "reading": the actual
   reading that decided it}
A rail that cannot read its source returns NOT-RUN, never PASS —
no verdict is ever a guessed boolean. Every rail call logs itself
to guardrails-log.jsonl (append-only, never trimmed).

Usage:
  guardrails.py post <video_id> <venue> <YYYY-MM-DD>
  guardrails.py twice <content_key> <venue>
  guardrails.py claim <text...>
  guardrails.py ai <video_id> <venue>
Exit codes: 0 = PASS, 1 = HOLD, 2 = NOT-RUN / usage.
"""
import json, os, re, sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_STATE = os.path.join(HERE, "gate.json")
VAULT_STATE = os.path.join(HERE, "vaults.json")
RAIL_LOG = os.path.join(HERE, "guardrails-log.jsonl")
REAL_ONLY_VENUES = {"reddit"}
SUPERLATIVE_PATTERNS = [
    ("first ever", r"first[\s-]+ever"),
    ("world's first", r"world'?s first"),
    ("the first", r"\bthe first\b"),
    ("best", r"\bbest\b"),
    ("greatest", r"\bgreatest\b"),
    ("biggest", r"\bbiggest\b"),
    ("the only", r"\bthe only\b"),
    ("only one", r"\bonly one\b"),
    ("#1", r"#1\b"),
    ("number one", r"\bnumber one\b"),
    ("guaranteed", r"\bguaranteed\b"),
    ("never before", r"\bnever before\b"),
]
COUNT_PATTERN = r"\b\d[\d,]*\+?\s+(videos|shorts|uploads|subscribers|followers|views)\b"
SOURCE_MARKERS = ["http://", "https://", "source:", "according to",
                  "per gate.json", "gate registry", "verified at"]


def rail_log(event):
    """Append one event to the rail log. Append-only; never trims."""
    entry = {"timestamp": datetime.now().isoformat(timespec="seconds"),
             "rail": event.get("rail"), "subject": event.get("subject"),
             "verdict": event.get("status"), "reading": event.get("reading")}
    with open(RAIL_LOG, "a") as log_file:
        log_file.write(json.dumps(entry, separators=(",", ":")) + "\n")


def finish(rail_name, subject, status, reading):
    """Build a verdict, log it, and return it. Every rail ends here."""
    verdict = {"rail": rail_name, "subject": subject,
               "status": status, "reading": reading}
    rail_log(verdict)
    return verdict


def load_json_file(path):
    """Read a JSON store; return None when it cannot be read."""
    try:
        with open(path) as store_file:
            return json.load(store_file)
    except Exception:
        return None


def video_status(record):
    """The gatekeeper's own status rule, from its recorded readings."""
    if record.get("studio_ai") == "Yes" or record.get("desc_check") == "ai_marked":
        return "ai_out"
    if record.get("studio_ai") == "blank":
        return "held_blank_ai"
    if record.get("studio_ai") == "No" and record.get("desc_check") == "clean":
        return "verified_real"
    return "provisional"


def missing_readings(record):
    """Name each gate reading the record does not hold yet."""
    missing = []
    if record.get("desc_check") is None:
        missing.append("desc_check not read")
    if record.get("studio_ai") is None:
        missing.append("studio_ai not read at YouTube (original source)")
    return missing


def venue_platform(venue):
    """The platform a venue belongs to: any r/... venue is reddit."""
    lowered = venue.strip().lower()
    if lowered.startswith("r/"):
        return "reddit"
    return lowered


def is_real_only(venue):
    """Reddit-class venues take real work only — no AI, ever."""
    return venue_platform(venue) in REAL_ONLY_VENUES


def gate_unreadable(rail_name, subject):
    """The shared NOT-RUN verdict when gate.json cannot be read."""
    return finish(rail_name, subject, "NOT-RUN",
                  "gate.json could not be read — no reading, no verdict")


def same_day_post(record, day):
    """Name a same-day prior post (spacing rule), or return None."""
    for posted_entry in record.get("posted", []):
        if posted_entry.get("date") == day:
            venue_name = posted_entry.get("venue")
            return f"already posted {day} ({venue_name}) — never same-day twice"
    return None


def post_rail(video_id, venue, day):
    """Real-only post guard, mirroring gate.py canpost at the source:
    PASS only when the registry shows verified_real AND the venue's
    rules are on record AND the video has not already posted that day."""
    gate = load_json_file(GATE_STATE)
    subject = f"{video_id} -> {venue} on {day}"
    if gate is None:
        return gate_unreadable("post", subject)
    record = gate.get("videos", {}).get(video_id)
    if record is None:
        return finish("post", subject, "HOLD",
            f"{video_id} is not in the gate registry — no readings on record")
    status = video_status(record)
    readings = (f"desc_check={record.get('desc_check')}, "
                f"studio_ai={record.get('studio_ai')} -> status {status}")
    problems = []
    if status != "verified_real":
        problems.append("not verified_real; missing: "
            + (", ".join(missing_readings(record)) or "n/a"))
    venue_record = gate.get("venues", {}).get(venue)
    if venue_record is None:
        problems.append(f"venue rules not on record for {venue}")
    spacing_problem = same_day_post(record, day)
    if spacing_problem:
        problems.append(spacing_problem)
    if problems:
        return finish("post", subject, "HOLD",
            readings + "; " + "; ".join(problems))
    return finish("post", subject, "PASS",
                  readings + f"; venue rules_read {venue_record.get('rules_read')}")


def posted_match(record, video_id, content_key, venue):
    """One prior-post match for the key at this venue, or None."""
    platform = venue_platform(venue)
    for posted_entry in record.get("posted", []):
        key_hits = video_id == content_key or content_key in posted_entry.get("url", "")
        venue_hits = venue_platform(posted_entry.get("venue", "")) == platform
        if key_hits and venue_hits:
            return (f"gate posted record: {video_id} already posted to "
            f"{posted_entry.get('venue')} on {posted_entry.get('date')} "
            f"({posted_entry.get('url')})")
    return None


def vault_match(vaults, content_key, venue):
    """One vault entry naming the key on this venue's platform, or None."""
    platform = venue_platform(venue)
    for vault in vaults.get("vaults", []):
        if vault.get("platform") != platform:
            continue
        for entry in vault.get("seed", []):
            if content_key in entry:
                return f"vault ({platform}) already holds it: {entry[:120]}"
    return None


def twice_rail(content_key, venue):
    """Never-twice guard: HOLD when the gate posted records or the
    platform vault already hold this content for this venue."""
    gate = load_json_file(GATE_STATE)
    vaults = load_json_file(VAULT_STATE)
    subject = f"{content_key} -> {venue}"
    if gate is None and vaults is None:
        return finish("twice", subject, "NOT-RUN",
            "gate.json and vaults.json both unreadable — no reading, no verdict")
    if gate is not None:
        for video_id, record in gate.get("videos", {}).items():
            found = posted_match(record, video_id, content_key, venue)
            if found:
                return finish("twice", subject, "HOLD", found)
    if vaults is not None:
        found = vault_match(vaults, content_key, venue)
        if found:
            return finish("twice", subject, "HOLD", found)
    searched = []
    if gate is not None:
        total_posted = sum(len(record.get("posted", []))
            for record in gate.get("videos", {}).values())
        searched.append(f"{total_posted} gate posted records")
    if vaults is not None:
        total_entries = sum(len(vault.get("seed", []))
            for vault in vaults.get("vaults", []))
        searched.append(f"{total_entries} vault entries")
    return finish("twice", subject, "PASS",
                  f"no prior post of this content to {venue} in "
                  + " or ".join(searched))


def claim_rail(text):
    """Outgoing-text guard: HOLD on unverified superlatives and on
    counts stated as fact, each flag named, when the text carries no
    source marker. A plain factual caption PASSes."""
    flags = []
    for label, pattern in SUPERLATIVE_PATTERNS:
        if re.search(pattern, text, re.I):
            flags.append(f"superlative '{label}'")
    for count_match in re.finditer(COUNT_PATTERN, text, re.I):
        flags.append(f"count stated as fact: '{count_match.group(0)}'")
    subject = text[:80]
    if not flags:
        return finish("claim", subject, "PASS",
            "no superlatives and no stated counts in the text")
    marker_found = None
    for marker in SOURCE_MARKERS:
        if marker in text.lower():
            marker_found = marker
    if marker_found:
        return finish("claim", subject, "PASS",
            f"flags noted ({'; '.join(flags)}) but the text carries "
            f"a source marker: '{marker_found}'")
    return finish("claim", subject, "HOLD",
                  "unverified claims with no source marker: " + "; ".join(flags))


def ai_rail(video_id, venue):
    """AI separation guard: AI-marked content HOLDs for real-only
    (reddit-class) venues and PASSes for AI-allowed venues. A video
    with no studio_ai reading on record is NOT-RUN, never guessed."""
    gate = load_json_file(GATE_STATE)
    subject = f"{video_id} -> {venue}"
    if gate is None:
        return gate_unreadable("ai", subject)
    record = gate.get("videos", {}).get(video_id)
    if record is None:
        return finish("ai", subject, "NOT-RUN",
            f"{video_id} is not in the gate registry — no AI reading exists")
    studio_reading = record.get("studio_ai")
    desc_reading = record.get("desc_check")
    readings = f"studio_ai={studio_reading}, desc_check={desc_reading}"
    ai_marked = studio_reading == "Yes" or desc_reading == "ai_marked"
    if ai_marked and is_real_only(venue):
        return finish("ai", subject, "HOLD",
            readings + f" — AI-marked at the source; {venue} is real-only")
    if ai_marked:
        return finish("ai", subject, "PASS",
            readings + f" — AI-marked at the source; {venue} allows AI "
            "on David's explicit per-item order, labeled")
    if studio_reading == "No":
        return finish("ai", subject, "PASS",
            readings + " — read No at YouTube: real work")
    return finish("ai", subject, "NOT-RUN",
                  readings + " — studio_ai is not a reading yet; nothing guessed")


def describe(verdict):
    """One plain-words line for a verdict."""
    return (f"{verdict['rail'].upper()} RAIL — {verdict['status']}: "
            f"{verdict['subject']} — {verdict['reading']}")


def main():
    arguments = sys.argv[1:]
    if not arguments:
        print(__doc__)
        return 2
    command = arguments[0]
    if command == "post" and len(arguments) == 4:
        verdict = post_rail(arguments[1], arguments[2], arguments[3])
    elif command == "twice" and len(arguments) == 3:
        verdict = twice_rail(arguments[1], arguments[2])
    elif command == "claim" and len(arguments) >= 2:
        verdict = claim_rail(" ".join(arguments[1:]))
    elif command == "ai" and len(arguments) == 3:
        verdict = ai_rail(arguments[1], arguments[2])
    else:
        print(__doc__)
        return 2
    print(describe(verdict))
    return {"PASS": 0, "HOLD": 1, "NOT-RUN": 2}[verdict["status"]]


if __name__ == "__main__":
    sys.exit(main())
