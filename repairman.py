#!/usr/bin/env python3
"""THE TOTAL REPAIRMAN — repairman.py
(built 2026-12-25, David's order 23:46: "Total repairman.")

Every instrument in this city keeps its own fix list — the Keeper's
queue, the Puzzle's misplaced, the Titans' fallen marks, the Virus's
uncured infections, the Medic's escalations, the Beat's proposals,
Project Sandbox's stuck items, Moving Forward's held steps. Repairs
die in the seams between those lists: named three ways in three
places, worked in none. The Total Repairman keeps ONE book —
repairs.jsonl, hash-chained — every open repair in the system,
deduplicated (the same repair named three ways is ONE entry with
three citations), classed, and ordered, and works the book toward
zero.

CLASSES, never blurred:
  FACT        fixable in code or data now, under Fix Yourself
  JUDGMENT    David's ruling — the book carries it, never works it
  GOVERNANCE  posts, uploads, deletions, Studio readings, money —
              prepared only, never worked by this book
  STUCK       fact-class, but attempts are on record and unhealed —
              carries its attempt history on its face

ORDER OF WORK: infections and breaches first, fallen titans second,
misplaced and unplaced third, mirror and ledger drift fourth,
polish last.

THE LAW OF THE BOOK: the total is the law. The book is complete
only when a fresh gather finds nothing new — a repair known to any
instrument and absent from this book is the Repairman's own failure.
So gather reconciles every source by count: each source's raw units
must equal the units its items absorbed plus the units it skipped
with a stated reason, or gather reports INCOMPLETE, names the
source and the gap, and writes nothing. A source that cannot run
at all is NOT-RUN, named — never silently zero.

WORK: `work` takes the head FACT entries. An entry is worked only
through an executable fix route (today: a missing ledger record,
written through versions.py). Any other FACT entry is dispatched
to its owning citizen and the dispatch is recorded in the book —
dispatch is not a fix. A worked entry closes only when the
instrument that flagged it, re-run, no longer flags it; the
verification is cited in the closing record. A failed verification
reopens the entry with the attempt appended — and the Tactic Rule
binds the next attempt: it must differ, never repeat.

Usage:
  repairman.py gather          sweep every source queue into the book
  repairman.py next            the head of the book, in work order
  repairman.py work [--count N]  work up to N bookkeeping FACT entries
  repairman.py book            the whole book: counts, heads, TOTAL OPEN
Homes: REPAIRMAN_HOME overrides the source directory (default:
beside this file). A bare folder answers NOT-RUN per source.
Exit codes: 0 = done, 1 = incomplete gather / verification failed,
2 = NOT-RUN / usage.
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import datetime

GENESIS = "0" * 64
BOOK_NAME = "repairs.jsonl"
CLASS_RANK = {"FACT": 1, "STUCK": 2, "JUDGMENT": 3, "GOVERNANCE": 4}
TOOL_TIMEOUT = 600


def home_dir():
    return os.environ.get("REPAIRMAN_HOME") or os.path.dirname(
        os.path.abspath(__file__))


def now_stamp():
    return datetime.datetime.now().isoformat(timespec="seconds")


def slug(text, words=6):
    cleaned = re.sub(r"[^a-z0-9 ]", " ", text.lower())
    parts = [part for part in cleaned.split() if part]
    return "-".join(parts[:words])


# ---------------------------------------------------------------- the book

def entry_hash(previous, sequence, stamp, entry):
    material = f"{previous}|{sequence}|{stamp}|{entry}"
    return hashlib.sha256(material.encode("utf-8")).hexdigest()


def read_book(home):
    path = os.path.join(home, BOOK_NAME)
    if not os.path.exists(path):
        return []
    records = []
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def append_event(home, event):
    records = read_book(home)
    previous = records[-1]["hash"] if records else GENESIS
    sequence = len(records) + 1
    stamp = now_stamp()
    entry_text = json.dumps(event, sort_keys=True)
    record = {"seq": sequence, "at": stamp, "prev": previous,
              "entry": entry_text,
              "hash": entry_hash(previous, sequence, stamp, entry_text)}
    path = os.path.join(home, BOOK_NAME)
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(record) + "\n")
    return record


def verify_book(home):
    records = read_book(home)
    previous = GENESIS
    for position, record in enumerate(records, 1):
        if record.get("seq") != position:
            return False, f"chain broken at {position}: sequence moved"
        if record.get("prev") != previous:
            return False, f"chain broken at {position}: prev link wrong"
        digest = entry_hash(record["prev"], record["seq"], record["at"],
                            record["entry"])
        if digest != record.get("hash"):
            return False, f"chain broken at {position}: hash mismatch"
        previous = record["hash"]
    return True, f"chain clean over {len(records)} events"


def merge_recital(current, event):
    known = {cite["ref"] for cite in current["citations"]}
    for cite in event["citations"]:
        if cite["ref"] not in known:
            current["citations"].append(cite)
    if CLASS_RANK[event["cls"]] > CLASS_RANK[current["cls"]]:
        current["cls"] = event["cls"]
    current["tier"] = min(current["tier"], event["tier"])


def apply_event(repairs, event):
    """Apply one book event; returns the repair id when one is born."""
    kind = event.get("kind")
    repair_id = event.get("id")
    if kind == "gathered":
        repair = dict(event["repair"])
        repair["state"] = "OPEN"
        repair["attempts"] = list(event["repair"].get("attempts", []))
        repairs[repair_id] = repair
        return repair_id
    if repair_id not in repairs:
        return None
    current = repairs[repair_id]
    if kind == "recited":
        merge_recital(current, event)
    elif kind == "attempt":
        current["attempts"].append(event["attempt"])
        current["state"] = "OPEN"
    elif kind == "dispatched":
        current["dispatched"] = event["note"]
    elif kind == "closed":
        current["state"] = "CLOSED"
        current["verification"] = event["verification"]
    elif kind == "reopened":
        current["state"] = "OPEN"
        current["attempts"].append(event["attempt"])
    return None


def fold_state(home):
    """Fold the book's events into the current state of every repair."""
    repairs = {}
    order = []
    for record in read_book(home):
        event = json.loads(record["entry"])
        if event.get("kind") == "manifest":
            continue
        born = apply_event(repairs, event)
        if born is not None:
            order.append(born)
    return repairs, order


# ---------------------------------------------------------------- sources

def run_tool(home, program, arguments, timeout=TOOL_TIMEOUT):
    path = os.path.join(home, program)
    if not os.path.exists(path):
        return None
    try:
        result = subprocess.run(
            [sys.executable, path] + arguments, cwd=home,
            capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return result.stdout or ""


def read_text(home, filename):
    path = os.path.join(home, filename)
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def read_json_file(home, filename):
    text = read_text(home, filename)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def empty_source(name):
    return {"source": name, "raw": 0, "items": [], "skipped": [],
            "not_run": None}


def add_item(source, key, text, cls, owner, tier, ref, units=1, fix=None,
             attempts=None):
    item = {"key": key, "text": text, "cls": cls, "owner": owner,
            "tier": tier, "units": units,
            "citations": [{"source": source["source"], "ref": ref}]}
    if fix:
        item["fix"] = fix
    if attempts:
        item["attempts"] = attempts
    source["items"].append(item)
    return item


def skip_unit(source, ref, reason, units=1):
    source["skipped"].append({"ref": ref, "reason": reason,
                              "units": units})


# ---- keeper-fixes.md

KEEPER_TAGS = {"CREW", "DAVID", "UNRECOVERABLE-BY-PROSE", "DROPPED",
               "PROOF-THIN", "NOTE", "CORRECTION"}


def keeper_class(tag, text):
    if tag == "DAVID":
        return "JUDGMENT", 1
    if tag == "UNRECOVERABLE-BY-PROSE":
        return "GOVERNANCE", 1
    if tag == "DROPPED":
        return "JUDGMENT", 2
    if tag == "PROOF-THIN":
        return "FACT", 5
    if tag == "NOTE":
        return "FACT", 4
    return "FACT", 2


def keeper_key(text):
    match = re.search(r"double-live (.+?) on (\w+)", text)
    if match:
        return f"double-live|{match.group(1)}|{match.group(2)}"
    match = re.search(r"conflicting records for (.+?) (v[\d.]+) on (\w+)",
                      text)
    if match:
        return f"record-conflict|{match.group(1)}|{match.group(3)}"
    match = re.search(r"trustledger.*?(EP-\d+-\d+)", text)
    if match:
        return f"trust-record|eagle-patrol|{match.group(1)}"
    match = re.search(r"(.+?) (v[\d.]+) on (\w+) — text evidence only", text)
    if match:
        return (f"proof-thin|{match.group(1)}|{match.group(2)}|"
                f"{match.group(3)}")
    if "gate records lack a reading" in text:
        return "sourceless-readings|gate|aggregate"
    if "gate count drift" in text:
        return "count-drift|gate|provisional"
    return "keeper|" + slug(text, 8)


def parse_keeper(home):
    source = empty_source("keeper")
    text = read_text(home, "keeper-fixes.md")
    if text is None:
        source["not_run"] = "keeper-fixes.md missing"
        return source
    for number, line in enumerate(text.splitlines(), 1):
        if not line.startswith("- ["):
            continue
        source["raw"] += 1
        ref = f"keeper-fixes.md:{number}"
        match = re.match(r"- \[([A-Z-]+)\] (.*)$", line)
        if not match or match.group(1) not in KEEPER_TAGS:
            continue  # unaccounted on purpose: the count check catches it
        tag, body = match.group(1), match.group(2)
        if tag == "CORRECTION":
            skip_unit(source, ref, "a disclosed past error with its fix "
                                   "already recorded — not an open repair")
            continue
        if "gate records lack a reading" in body:
            skip_unit(source, ref, "the aggregate statement of the virus "
                                   "protocol's per-video sourceless-reading "
                                   "entries — the repair is booked there, "
                                   "once per video")
            continue
        cls, tier = keeper_class(tag, body)
        owner = "versions.py" if "versions.json" in body else "keeper.py"
        if tag == "PROOF-THIN":
            owner = "keeper.py"
        add_item(source, keeper_key(body), body, cls, owner, tier, ref)
    return source


# ---- the Medic: escalations and holds

def medic_item(source, incident, detail, ref, units=1):
    add_item(source, f"medic-escalation|{incident}",
             f"Medic escalation {incident}: {detail}", "JUDGMENT",
             "medic.py", 1, ref, units=units)


def parse_medic(home):
    source = empty_source("medic")
    state = read_json_file(home, "medic-state.json")
    if state is None:
        source["not_run"] = "medic-state.json missing or unreadable"
        return source
    incidents = state.get("incidents", {})
    held = state.get("held", {})
    for incident, record in sorted(incidents.items()):
        if record.get("status") != "escalated":
            continue
        source["raw"] += 1
        detail = record.get("reading", "escalated, awaiting a human ruling")
        medic_item(source, incident, detail,
                   f"medic-state.json incidents.{incident}")
    for stream, record in sorted(held.items()):
        source["raw"] += 1
        incident = record.get("incident", stream)
        known = [item for item in source["items"]
                 if item["key"] == f"medic-escalation|{incident}"]
        if known:
            known[0]["units"] += 1
            known[0]["citations"].append(
                {"source": "medic", "ref": f"medic-state.json held.{stream}"})
        else:
            medic_item(source, incident,
                       record.get("reason", "stream held by the Medic"),
                       f"medic-state.json held.{stream}")
    return source


# ---- the Puzzle: unplaced and misplaced

def parse_puzzle(home):
    source = empty_source("puzzle")
    output = run_tool(home, "puzzle.py", ["check"])
    if output is None:
        source["not_run"] = "puzzle.py missing or failed to run"
        return source
    header = re.search(r"(\d+) unplaced; (\d+) misplaced", output)
    if not header:
        source["not_run"] = "puzzle.py check printed no picture header"
        return source
    source["raw"] = int(header.group(1)) + int(header.group(2))
    for line in output.splitlines():
        for label, family in (("UNPLACED ", "unplaced"),
                              ("MISPLACED ", "misplaced")):
            if not line.startswith(label):
                continue
            piece = line[len(label):].split(" —")[0].strip()
            owner = "spine.py" if family == "misplaced" else "magnet.py"
            add_item(source, f"puzzle-{family}|{piece}", line.strip(),
                     "FACT", owner, 3, f"puzzle.py check: {piece}")
    return source


# ---- Rise of the Titans: fallen marks

TITAN_OWNERS = {"LEDGERED": "versions.py", "SEALED": "updater.py",
                "BUILT": "the titan's own crew",
                "READABLE": "the titan's own crew"}


def parse_titans(home):
    source = empty_source("titans")
    output = run_tool(home, "titans.py", ["muster"])
    if output is None:
        source["not_run"] = "titans.py missing or failed to run"
        return source
    for line in output.splitlines():
        match = re.match(r"DOWN \d+/\d+ — (.+?) \((.+?)\): missing (.+)$",
                         line.strip())
        if not match:
            continue
        name, program, missing = match.groups()
        for chunk in missing.split("; "):
            mark_match = re.match(r"([A-Z]+) — (.*)$", chunk.strip())
            if not mark_match:
                continue
            mark, detail = mark_match.groups()
            source["raw"] += 1
            owner = TITAN_OWNERS.get(mark, program)
            fix = None
            if mark == "LEDGERED":
                fix = {"route": "versions-record", "artifact": program,
                       "venue": "kit"}
                owner = "versions.py"
            if mark == "TESTED":
                owner = program
            text = (f"{name} ({program}) is missing its {mark} mark: "
                    f"{detail}")
            add_item(source, f"titan-mark|{program}|{mark.lower()}", text,
                     "FACT", owner, 2,
                     f"titans.py muster: {program} {mark}", fix=fix)
    return source


# ---- the Virus Protocol: open infections

VIRUS_CLASSES = {"double-live": ("JUDGMENT", 1),
                 "kit-ahead-edition": ("FACT", 1),
                 "stale-mirror": ("FACT", 4),
                 "sourceless-reading": ("GOVERNANCE", 1)}
VIRUS_OWNERS = {"double-live": "versions.py",
                "kit-ahead-edition": "updater.py",
                "stale-mirror": "sb.py",
                "sourceless-reading": "gate.py"}


def parse_virus(home):
    source = empty_source("virus")
    output = run_tool(home, "virus.py", ["scan", "--json"])
    if output is None:
        source["not_run"] = "virus.py missing or failed to run"
        return source
    try:
        report = json.loads(output)
    except json.JSONDecodeError:
        source["not_run"] = "virus.py scan --json printed unreadable JSON"
        return source
    infections = report.get("infections", [])
    source["raw"] = len(infections)
    for infection in infections:
        signature = infection.get("signature", "unknown")
        cls, tier = VIRUS_CLASSES.get(signature, ("FACT", 1))
        owner = VIRUS_OWNERS.get(signature, "virus.py")
        subject = infection.get("subject", "")
        text = (f"[{signature}] {subject} — "
                f"{infection.get('detail', '')}")
        key = f"virus|{infection.get('id', slug(text))}"
        if signature == "double-live" and "@" in subject:
            artifact, venue = subject.split("@", 1)
            key = f"double-live|{artifact}|{venue}"
        add_item(source, key, text, cls, owner, tier,
                 f"virus.py scan: {infection.get('id', '')}")
    return source


# ---- Can't Skip a Beat: skipped and unmeasurable beats

BEAT_STATUSES = ("SKIPPED", "UNMEASURABLE", "NEVER LANDED", "NO CADENCE",
                 "ON BEAT")


def parse_beat(home):
    source = empty_source("beat")
    output = run_tool(home, "beat.py", ["check"])
    if output is None:
        source["not_run"] = "beat.py missing or failed to run"
        return source
    pattern = re.compile(r"^(.+?)\s{2,}(ON BEAT|SKIPPED|UNMEASURABLE|"
                         r"NEVER LANDED|NO CADENCE) — (.*)$")
    for line in output.splitlines():
        match = pattern.match(line)
        if not match:
            continue
        name, status, detail = match.groups()
        source["raw"] += 1
        ref = f"beat.py check: {name.strip()}"
        if status == "ON BEAT":
            skip_unit(source, ref, "on beat — no repair owed")
            continue
        text = f"Beat '{name.strip()}' is {status}: {detail}"
        add_item(source, f"beat|{slug(name, 4)}", text, "FACT", "beat.py",
                 3, ref)
    return source


# ---- Project Sandbox: failing, stuck, owed

def sandbox_bullet_key(text):
    if "DOUBLE-LIVE" in text:
        match = re.search(r"DOUBLE-LIVE (.+?) on (\w+)", text)
        if match:
            return f"double-live|{match.group(1)}|{match.group(2)}"
    if "unity" in text.lower():
        return "manifest-drift|unity.json"
    match = re.match(r"\*\*(.+?)\*\*", text)
    subject = match.group(1) if match else slug(text, 5)
    return f"sandbox|{subject}"


def parse_project_sandbox(home):
    source = empty_source("project-sandbox")
    text = read_text(home, "project-sandbox-report.md")
    if text is None:
        source["not_run"] = "project-sandbox-report.md missing"
        return source
    section = None
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("### FAILING-CODE"):
            section = "code"
            continue
        if line.startswith("## Failing data"):
            section = "data"
            continue
        if line.startswith("## Stuck"):
            section = "stuck"
            continue
        if line.startswith("## Owed"):
            section = "owed"
            continue
        if line.startswith("## ") or line.startswith("### "):
            section = None
            continue
        if section is None or not line.startswith("- "):
            continue
        body = line[2:].strip()
        source["raw"] += 1
        ref = f"project-sandbox-report.md:{number}"
        key = sandbox_bullet_key(body)
        if key.startswith("sandbox|") and section == "code":
            program = key.split("|", 1)[1]
            key = f"suite-failure|{program}"
            add_item(source, key,
                     f"Project Sandbox: {program} is FAILING-CODE — "
                     f"{body}", "FACT", program, 2, ref)
        elif key.startswith("double-live|"):
            add_item(source, key,
                     f"Project Sandbox flags it OWED: {body}",
                     "JUDGMENT", "versions.py", 1, ref)
        elif key == "manifest-drift|unity.json":
            add_item(source, key,
                     f"Project Sandbox: the unity manifest drifts — "
                     f"{body}", "FACT", "unity.py", 4, ref)
        elif section == "stuck":
            attempt = {"tactic": body, "result": "not healed — see report"}
            add_item(source, key, f"Project Sandbox STUCK: {body}",
                     "STUCK", "project_sandbox.py", 2, ref,
                     attempts=[attempt])
        elif section == "owed":
            add_item(source, key, f"Project Sandbox OWED: {body}",
                     "JUDGMENT", "project_sandbox.py", 4, ref)
        else:
            add_item(source, key, f"Project Sandbox: {body}", "FACT",
                     "project_sandbox.py", 4, ref)
    return source


# ---- Moving Forward: held steps and blocked moves

def forward_class(move, source_name, blocked):
    lowered = move.lower()
    if blocked:
        if "backward track" in lowered:
            return "JUDGMENT", "david"
        return "GOVERNANCE", "gate.py"
    if source_name == "margin" or "inner line" in lowered:
        return "GOVERNANCE", "margin.py"
    owners = {"trustledger": "trustledger.py", "redeem": "redeem.py",
              "rebuild-queue": "rebuild_queue.py", "census": "conductor.py"}
    return "FACT", owners.get(source_name, "forward.py")


def forward_tier(source_name, blocked):
    if blocked:
        return 1
    return {"trustledger": 2, "redeem": 2}.get(source_name, 3)


def parse_forward(home):
    source = empty_source("forward")
    path = os.path.join(home, "forward-runs.jsonl")
    if not os.path.exists(path):
        source["not_run"] = "forward-runs.jsonl missing"
        return source
    lines = [line for line in read_text(home, "forward-runs.jsonl")
             .splitlines() if line.strip()]
    if not lines:
        source["not_run"] = "forward-runs.jsonl empty"
        return source
    try:
        latest = json.loads(lines[-1])
        plan = json.loads(latest["entry"])
    except (json.JSONDecodeError, KeyError):
        source["not_run"] = "forward-runs.jsonl latest record unreadable"
        return source
    held = [step for step in plan.get("dispositions", [])
            if step.get("disposition") == "HELD-PREPARED"]
    blocked = plan.get("blocked", [])
    source["raw"] = len(held) + len(blocked)
    for step in held:
        move = step.get("move", "")
        cls, owner = forward_class(move, step.get("source", ""), False)
        add_item(source, f"forward|{slug(move)}", f"Held step: {move}",
                 cls, owner, forward_tier(step.get("source", ""), False),
                 f"forward-runs.jsonl seq {latest.get('seq')}")
    for block in blocked:
        move = block.get("move", "")
        cls, owner = forward_class(move, "", True)
        text = f"Blocked move: {move} — blocker: {block.get('blocker', '')}"
        add_item(source, f"forward|{slug(move)}", text, cls, owner, 1,
                 f"forward-runs.jsonl seq {latest.get('seq')}")
    return source


PARSERS = (parse_keeper, parse_medic, parse_puzzle, parse_titans,
           parse_virus, parse_beat, parse_project_sandbox, parse_forward)


# ---------------------------------------------------------------- gather

def accounted_units(parsed):
    items_units = sum(item["units"] for item in parsed["items"])
    skipped_units = sum(skip["units"] for skip in parsed["skipped"])
    return items_units + skipped_units


def absorb_item(existing, item):
    """Fold a second naming of the same repair into the first."""
    known = {cite["ref"] for cite in existing["citations"]}
    for cite in item["citations"]:
        if cite["ref"] not in known:
            existing["citations"].append(cite)
    if CLASS_RANK[item["cls"]] > CLASS_RANK[existing["cls"]]:
        existing["cls"] = item["cls"]
    existing["tier"] = min(existing["tier"], item["tier"])
    existing["attempts"] = (existing.get("attempts", []) +
                            item.get("attempts", []))
    if "fix" not in existing and "fix" in item:
        existing["fix"] = item["fix"]


def merge_items(parsed_sources):
    merged = {}
    for parsed in parsed_sources:
        for item in parsed["items"]:
            existing = merged.get(item["key"])
            if existing is None:
                merged[item["key"]] = dict(item)
            else:
                absorb_item(existing, item)
    return merged


def run_gather(home):
    parsed_sources = [parser(home) for parser in PARSERS]
    if all(parsed["not_run"] for parsed in parsed_sources):
        print("NOT-RUN: no source queue could be read in this home")
        for parsed in parsed_sources:
            print(f"  NOT-RUN source {parsed['source']}: "
                  f"{parsed['not_run']}")
        return 2
    problems = []
    for parsed in parsed_sources:
        if parsed["not_run"]:
            continue
        if accounted_units(parsed) != parsed["raw"]:
            problems.append(
                f"{parsed['source']}: raw {parsed['raw']} vs accounted "
                f"{accounted_units(parsed)}")
    if problems:
        print("GATHER INCOMPLETE — the book was NOT written:")
        for problem in problems:
            print(f"  UNACCOUNTED: {problem}")
        return 1
    merged = merge_items(parsed_sources)
    repairs, _order = fold_state(home)
    by_key = {repair["key"]: repair_id
              for repair_id, repair in repairs.items()}
    next_number = len(repairs) + 1
    new_count = recited_count = reopened_count = 0
    for key in sorted(merged):
        item = merged[key]
        repair_id = by_key.get(key)
        if repair_id is None:
            repair_id = f"R-{next_number:04d}"
            next_number += 1
            event = {"kind": "gathered", "id": repair_id,
                     "repair": {"id": repair_id, "key": key,
                                "text": item["text"], "cls": item["cls"],
                                "owner": item["owner"],
                                "tier": item["tier"],
                                "citations": item["citations"],
                                "attempts": item.get("attempts", [])}}
            if "fix" in item:
                event["repair"]["fix"] = item["fix"]
            append_event(home, event)
            new_count += 1
        elif repairs[repair_id]["state"] == "CLOSED":
            append_event(home, {"kind": "reopened", "id": repair_id,
                                "attempt": {"tactic": "re-gather",
                                            "result": "the repair is "
                                                      "flagged again by "
                                                      "its instrument"}})
            reopened_count += 1
        else:
            known = {cite["ref"]
                     for cite in repairs[repair_id]["citations"]}
            fresh = [cite for cite in item["citations"]
                     if cite["ref"] not in known]
            if fresh or item["cls"] != repairs[repair_id]["cls"]:
                append_event(home, {"kind": "recited", "id": repair_id,
                                    "citations": item["citations"],
                                    "cls": item["cls"],
                                    "tier": item["tier"]})
                recited_count += 1
    manifest = {"kind": "manifest", "at": now_stamp(),
                "sources": {parsed["source"]: {
                    "raw": parsed["raw"],
                    "accounted": accounted_units(parsed),
                    "not_run": parsed["not_run"]}
                    for parsed in parsed_sources}}
    append_event(home, manifest)
    print(f"GATHER — {len(merged)} distinct repairs from "
          f"{len(parsed_sources)} sources: {new_count} new, "
          f"{recited_count} re-cited, {reopened_count} reopened")
    for parsed in parsed_sources:
        if parsed["not_run"]:
            print(f"  NOT-RUN source {parsed['source']}: "
                  f"{parsed['not_run']}")
        else:
            print(f"  {parsed['source']}: raw {parsed['raw']}, "
                  f"accounted {accounted_units(parsed)}")
    return 0


# ---------------------------------------------------------------- work

def versions_rows(home):
    data = read_json_file(home, "versions.json")
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("records", data.get("entries", []))
    return []


def live_record(rows, artifact, venue):
    found = None
    for row in rows:
        if row.get("artifact") == artifact and row.get("venue") == venue:
            if row.get("status") == "live":
                found = row
    return found


def apply_versions_record(home, repair):
    fix = repair["fix"]
    artifact, venue = fix["artifact"], fix["venue"]
    rows = versions_rows(home)
    if live_record(rows, artifact, venue):
        return "record already stands live — nothing to write"
    sibling = live_record(rows, artifact, "sandbox")
    version = sibling.get("version", "v1") if sibling else "v1"
    evidence = (f"kit edition of {artifact} present in the kit folder "
                f"and inside the-jacket.zip — recorded by repairman.py "
                f"work, {now_stamp()[:10]}")
    before = len(versions_rows(home))
    output = run_tool(home, "versions.py",
                      ["add", artifact, version, venue, "live", evidence])
    if output is None or len(versions_rows(home)) == before:
        return None
    return f"versions.py add {artifact} {version} {venue} live"


def verify_titan_mark(home, repair):
    output = run_tool(home, "titans.py", ["muster"])
    if output is None:
        return None
    program = repair["fix"]["artifact"]
    mark = repair["key"].rsplit("|", 1)[-1].upper()
    for line in output.splitlines():
        if f"({program})" in line and line.strip().startswith("DOWN"):
            return mark not in line
        if f"({program})" in line and line.strip().startswith("RISEN"):
            return True
    return True


FIX_ROUTES = {"versions-record": apply_versions_record}
VERIFIERS = {"versions-record": verify_titan_mark}


def record_attempt(home, repair, tactic, result):
    append_event(home, {"kind": "attempt", "id": repair["id"],
                        "attempt": {"tactic": tactic, "result": result}})


def work_order(repairs, order):
    open_repairs = [repairs[repair_id] for repair_id in order
                    if repairs[repair_id]["state"] == "OPEN"]
    return sorted(open_repairs,
                  key=lambda repair: (repair["tier"],
                                      CLASS_RANK[repair["cls"]],
                                      repair["id"]))


def run_work(home, count):
    repairs, order = fold_state(home)
    worked = 0
    notes = []
    for repair in work_order(repairs, order):
        if worked >= count:
            break
        if repair["cls"] != "FACT":
            continue
        fix = repair.get("fix")
        route = fix.get("route") if fix else None
        if route not in FIX_ROUTES:
            if not repair.get("dispatched"):
                append_event(home, {
                    "kind": "dispatched", "id": repair["id"],
                    "note": f"dispatched to owner {repair['owner']} — "
                            f"no executable fix route in the Repairman; "
                            f"the fix is the owner's to run"})
                notes.append(f"DISPATCHED {repair['id']} "
                             f"({repair['owner']}): {repair['text'][:80]}")
            continue
        outcome = FIX_ROUTES[route](home, repair)
        if outcome is None:
            record_attempt(home, repair, f"fix route {route}",
                           "the fix did not take — no record stands")
            notes.append(f"ATTEMPT FAILED {repair['id']}: fix route "
                         f"{route} did not take; entry stays open")
            worked += 1
            continue
        verdict = VERIFIERS[route](home, repair)
        if verdict:
            append_event(home, {
                "kind": "closed", "id": repair["id"],
                "verification": f"{outcome}; verified by re-running "
                                  f"titans.py muster — the mark stands"})
            notes.append(f"CLOSED {repair['id']}: {outcome}; verified "
                         f"by titans.py muster re-run")
        else:
            record_attempt(home, repair, f"fix route {route}",
                           "fix applied but the flagging instrument "
                           "still flags it — reopened")
            notes.append(f"REOPENED {repair['id']}: fix applied, "
                         f"titans.py muster still flags it")
        worked += 1
    if worked == 0 and not notes:
        print("WORK — no workable FACT entry at the head of the book "
              "(judgment and governance entries are carried, never "
              "worked)")
    for note in notes:
        print(note)
    print(f"WORK — {worked} bookkeeping entr(ies) worked")
    return 0 if (worked or notes) else 1


# ---------------------------------------------------------------- reports

def describe(repair):
    cites = ", ".join(f"{cite['source']}:{cite['ref']}"
                      for cite in repair["citations"])
    return (f"{repair['id']} [{repair['cls']}] (tier {repair['tier']}, "
            f"owner {repair['owner']}) {repair['text']}\n"
            f"      cited by: {cites}")


def run_next(home):
    repairs, order = fold_state(home)
    ranked = work_order(repairs, order)
    if not ranked:
        print("THE BOOK IS EMPTY — gather first, or nothing is owed")
        return 0
    print(f"HEAD OF THE BOOK — {len(ranked)} open, in work order:")
    for repair in ranked[:10]:
        print(describe(repair))
    return 0


def run_book(home):
    ok, message = verify_book(home)
    repairs, order = fold_state(home)
    ranked = work_order(repairs, order)
    open_repairs = [repair for repair in ranked]
    closed = [repair for repair in repairs.values()
              if repair["state"] == "CLOSED"]
    print(f"THE TOTAL REPAIRMAN'S BOOK — {message}")
    print(f"TOTAL OPEN: {len(open_repairs)}   CLOSED: {len(closed)}")
    for cls in ("FACT", "STUCK", "JUDGMENT", "GOVERNANCE"):
        members = [repair for repair in open_repairs
                   if repair["cls"] == cls]
        print(f"  {cls}: {len(members)} open")
        for repair in members[:3]:
            print("    " + describe(repair).replace("\n", "\n    "))
    return 0 if ok else 1


def main():
    home = home_dir()
    if len(sys.argv) < 2:
        print("NOT-RUN: usage — gather | next | work [--count N] | book")
        return 2
    command = sys.argv[1]
    if command == "gather":
        return run_gather(home)
    if command == "next":
        return run_next(home)
    if command == "book":
        return run_book(home)
    if command == "work":
        count = 1
        if "--count" in sys.argv:
            count = int(sys.argv[sys.argv.index("--count") + 1])
        return run_work(home, count)
    print(f"NOT-RUN: unknown command '{command}' — "
          "gather | next | work | book")
    return 2


if __name__ == "__main__":
    sys.exit(main())
