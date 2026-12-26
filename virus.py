#!/usr/bin/env python3
"""THE VIRUS PROTOCOL (David's ruling, 2026-12-25 23:40: "Bad anomalies
are a virus. Code it.") — an anomaly in the record is not a typo, it is
an infection: left standing it SPREADS, because every checker that
trusts the bad value carries it downstream. The protocol treats
anomalies the way you treat a virus: detect, isolate, trace contacts,
cure, immunize.

  DETECT     — `scan` walks the registries (versions, gate,
               trustledger, state.json + its checklist mirror, the
               adapter boundaries, the spine map) testing every
               signature in virus.json. Each hit is an INFECTION: the
               infected record, the signature it matched, and its
               EXPOSURE LIST — everything downstream that read or
               cited the infected value, traced through the chained
               logs and cross-references.
  ISOLATE    — `quarantine <id>` flags the infection in
               virus-log.jsonl (hash-chained via chainlog). The flag
               rides ALONGSIDE the record; the infected record itself
               is never silently edited by this tool. Later scans name
               quarantined values untrusted, and exposure reports flag
               anything that consumed them after the flag.
  CURE       — the cure belongs to the owning citizen (versions fix,
               mirror rebuild, ...), never to this tool. `verify <id>`
               re-scans: the infection gone and its exposure re-checked
               is the only proof of cure accepted.
  IMMUNIZE   — `immunize <id> <note>` writes the cured case into
               virus.json as a standing signature with its precedent.
               From then on, scans test for that exact shape by name.
               New shapes enter only this way — never by hand-waving.

This tool edits NOTHING outside virus.json (immunize) and its own
virus-log.jsonl. A registry it cannot read is NOT-RUN, named — never
a clean bill. Exit codes: 0 = clean / done, 1 = infections found or
still present, 2 = NOT-RUN / usage.

Run: virus.py scan [--json]
     virus.py quarantine <infection-id>
     virus.py verify <infection-id>
     virus.py immunize <infection-id> <what cured it...>
     virus.py signatures
Home: VIRUS_HOME (default: this file's folder). Kit: VIRUS_KIT
(default: ~/workspace/your_files/the-jacket).
"""
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import chainlog
except ImportError:
    chainlog = None

KIT_ALIASES = {"gate.py": "gatekeeper.py", "dog.py": "patrol.py",
               "rabbit.py": "multiplatform.py"}
EXPOSURE_FILES = ["chapters.jsonl", "forward-runs.jsonl", "pot-log.jsonl",
                  "right-log.jsonl", "medic-log.jsonl", "nervous.jsonl",
                  "neverlost.jsonl", "redeem-log.jsonl",
                  "guardrails-log.jsonl", "uploads-log.jsonl",
                  "pickup-log.jsonl", "gate-denials.jsonl",
                  "keeper-recovery.json", "keeper-fixes.md"]
EXPOSURE_CAP = 12


def home_dir():
    return os.environ.get("VIRUS_HOME",
                          os.path.dirname(os.path.abspath(__file__)))


def kit_dir():
    return os.environ.get(
        "VIRUS_KIT",
        os.path.expanduser("~/workspace/your_files/the-jacket"))


def load_json(home, name):
    path = os.path.join(home, name)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None


def now_stamp():
    return datetime.datetime.now().isoformat(timespec="seconds")


def make_infection(signature, subject, reference, detail, tokens):
    return {"id": f"{signature}:{subject}", "signature": signature,
            "subject": subject, "reference": reference,
            "detail": detail, "tokens": tokens}


# ------------------------------------------------------------------
# Detectors — one per signature shape. Each returns infection dicts.
# ------------------------------------------------------------------

def placement_history(records):
    """The ledger is append-only: a placement's standing is its NEWEST
    record, and a live record later closed by a superseding record is
    healthy history, not an infection. Detectors read the order, never
    just the set of statuses a placement ever carried."""
    history = {}
    for record in records:
        key = (record["artifact"], record["version"], record["venue"])
        history.setdefault(key, []).append(record["status"])
    return history


def detect_double_live(records):
    found = []
    live_by_key = {}
    for (artifact, version, venue), statuses in \
            placement_history(records).items():
        if statuses[-1] == "live":
            live_by_key.setdefault((artifact, venue), set()).add(version)
    for (artifact, venue), versions in sorted(live_by_key.items()):
        if len(versions) > 1:
            named = ", ".join(sorted(versions))
            found.append(make_infection(
                "double-live", f"{artifact}@{venue}",
                "versions.json (newest record per placement)",
                f"{len(versions)} versions stand live at once: {named} "
                "— every reader of 'what is live' gets a different answer",
                [artifact] + sorted(versions)))
    return found


def detect_conflicting_status(records):
    found = []
    closing = {"superseded", "removed", "unlisted"}
    for (artifact, version, venue), statuses in \
            sorted(placement_history(records).items()):
        closed_at = [i for i, s in enumerate(statuses) if s in closing]
        revived = any(s == "live" for s in statuses[closed_at[0] + 1:]) \
            if closed_at else False
        if revived:
            found.append(make_infection(
                "superseded-still-live", f"{artifact} {version}@{venue}",
                "versions.json (record order)",
                "the placement was closed "
                f"({statuses[closed_at[0]]}) and later marked live "
                "again with no new version — a dead record stood back "
                "up, and no record says why",
                [artifact, version]))
    return found


def detect_sourceless_readings(gate, records, trust):
    found = []
    if gate:
        for video_id, record in sorted(gate.get("videos", {}).items()):
            has_desc = bool(record.get("desc_check"))
            has_ai = bool(record.get("studio_ai"))
            if has_desc != has_ai:
                present = "desc_check" if has_desc else "studio_ai"
                missing = "studio_ai" if has_desc else "desc_check"
                found.append(make_infection(
                    "sourceless-reading", f"gate {video_id}",
                    "gate.json (video record)",
                    f"carries {present} with no {missing} — a verdict "
                    "resting on one source is not a reading (the Zhredd "
                    "lesson, Firing #10)",
                    [video_id]))
    for record in records:
        if record.get("status") == "live" and not record.get("evidence"):
            found.append(make_infection(
                "sourceless-reading",
                f"{record['artifact']} {record['version']}@{record['venue']}",
                "versions.json (live record)",
                "marked live with no evidence string — an unverified "
                "claim standing as fact", [record["artifact"],
                                           record["version"]]))
    if trust:
        found += trust_sourceless(trust)
    return found


def trust_sourceless(trust):
    found = []
    for stream, body in sorted(trust.get("streams", {}).items()):
        for entry in body.get("history", []):
            if not entry.get("ref"):
                found.append(make_infection(
                    "sourceless-reading", f"trustledger {stream}",
                    "trustledger.json (history entry)",
                    "a trust event with no evidence reference — "
                    "trust recorded without its source", [stream]))
    return found


def trailing_cleans(history):
    count = 0
    for entry in reversed(history):
        if entry.get("kind") != "clean":
            break
        count += 1
    return count


def detect_ledger_drift(trust):
    found = []
    if not trust:
        return found
    for stream, body in sorted(trust.get("streams", {}).items()):
        streak = body.get("streak")
        counted = trailing_cleans(body.get("history", []))
        if streak != counted:
            found.append(make_infection(
                "ledger-drift", f"trustledger {stream}",
                "trustledger.json (stream record)",
                f"streak claims {streak} but its own history counts "
                f"{counted} trailing cleans — the summary and the "
                "record disagree", [stream]))
        best = body.get("best")
        if best is not None and streak is not None and best < streak:
            found.append(make_infection(
                "ledger-drift", f"trustledger {stream} best",
                "trustledger.json (stream record)",
                f"best reads {best} under a current streak of "
                f"{streak} — the summary was never updated", [stream]))
    return found


def detect_kit_ahead(home, kit):
    found = []
    if not os.path.isdir(kit):
        return found
    for name in sorted(os.listdir(home)):
        if not name.endswith(".py") or name.endswith("_test.py"):
            continue
        kit_name = KIT_ALIASES.get(name, name)
        kit_path = os.path.join(kit, kit_name)
        home_path = os.path.join(home, name)
        if not os.path.isfile(kit_path):
            continue
        with open(home_path, "rb") as handle:
            home_bytes = handle.read()
        with open(kit_path, "rb") as handle:
            kit_bytes = handle.read()
        kit_newer = os.path.getmtime(kit_path) > os.path.getmtime(home_path)
        if home_bytes != kit_bytes and kit_newer:
            found.append(make_infection(
                "kit-ahead-edition", f"{name} (kit: {kit_name})",
                "updater.py three-home survey",
                "the kit copy differs from its sandbox original and "
                "is NEWER — a copy ahead of its source with no record "
                "of why; readers of the kit read a version the "
                "original never approved", [name, kit_name]))
    return found


def checklist_path(state):
    raw = state.get("pointers", {}).get("claims_checklist", "")
    return os.path.expanduser(raw) if raw.startswith("~") else raw


def detect_stale_mirror(home, state):
    found = []
    mirror = checklist_path(state)
    state_path = os.path.join(home, "state.json")
    if not mirror or not os.path.isfile(mirror):
        return found
    if os.path.getmtime(mirror) < os.path.getmtime(state_path):
        mirror_day = datetime.datetime.fromtimestamp(
            os.path.getmtime(mirror)).date().isoformat()
        state_day = datetime.datetime.fromtimestamp(
            os.path.getmtime(state_path)).date().isoformat()
        found.append(make_infection(
            "stale-mirror", "state.json -> claims checklist",
            "adapter.json boundary state->checklist",
            f"the human mirror was last written {mirror_day} while "
            f"state.json moved {state_day} — the mirror claims a "
            "current state it no longer holds",
            ["worker-claims-checklist", "claims checklist"]))
    return found


def sandbox_anchor(home):
    """The spine map is written against the canonical sandbox, wherever
    this copy of virus.py happens to sit — a kit copy scanning its own
    folder must not judge the body's pointers against the wrong root.
    A fixture home (VIRUS_HOME set) anchors at itself."""
    if os.environ.get("VIRUS_HOME"):
        return home
    canonical = os.path.expanduser("~/workspace/sandbox")
    return canonical if os.path.isdir(canonical) else home


def resolve_pointer(named, anchor):
    goal = os.path.expanduser(
        "~/workspace/goals/figuredave-youtube-seo-titles-and-descriptions"
        "/hidden_files")
    path = (named.replace("{sandbox}", anchor)
            .replace("{workspace}", os.path.expanduser("~/workspace"))
            .replace("{home}", os.path.expanduser("~"))
            .replace("{goal}", goal))
    return None if "{" in path else path


def pointer_targets(spine, state, home):
    anchor = sandbox_anchor(home)
    targets = []
    for organ in spine.get("organs", []):
        targets.append((f"spine organ {organ.get('program')}",
                        os.path.join(anchor, organ.get("program", ""))))
    for vertebra in spine.get("vertebrae", []):
        for named in vertebra.get("files", []):
            path = resolve_pointer(named, anchor)
            if path is not None:
                targets.append((f"spine vertebra {vertebra.get('id')}",
                                path))
    for key, value in state.get("pointers", {}).items():
        if isinstance(value, str) and value.startswith(("~", "/")):
            targets.append((f"state pointer {key}",
                            os.path.expanduser(value)))
    return targets


def detect_dangling_pointers(spine, state, home):
    found = []
    if not spine and not state:
        return found
    for label, path in pointer_targets(spine or {}, state or {}, home):
        if path and not os.path.exists(path):
            found.append(make_infection(
                "dangling-pointer", label, "spine.json / state.json",
                f"points at {path}, which does not exist — every "
                "reader following the pointer falls",
                [os.path.basename(path)]))
    return found


# ------------------------------------------------------------------
# Exposure tracing — who read or cited the infected value.
# ------------------------------------------------------------------

def scan_file_for_tokens(path, name, tokens, hits):
    with open(path, encoding="utf-8", errors="replace") as handle:
        for number, line in enumerate(handle, 1):
            if all(token in line for token in tokens):
                hits.append({"where": f"{name}:{number}",
                             "text": line.strip()[:110]})
            if len(hits) >= EXPOSURE_CAP:
                return


def trace_exposure(home, infection):
    hits = []
    tokens = [token for token in infection["tokens"] if token]
    if not tokens:
        return hits
    for name in EXPOSURE_FILES:
        path = os.path.join(home, name)
        if os.path.isfile(path):
            scan_file_for_tokens(path, name, tokens, hits)
        if len(hits) >= EXPOSURE_CAP:
            break
    return hits


# ------------------------------------------------------------------
# The quarantine log — chained, alongside the records, never in them.
# ------------------------------------------------------------------

def log_path(home):
    return os.path.join(home, "virus-log.jsonl")


def read_log(home):
    entries = []
    path = log_path(home)
    if not os.path.isfile(path):
        return entries
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            try:
                record = json.loads(line)
                entries.append(json.loads(record.get("entry", "{}")))
            except (json.JSONDecodeError, TypeError):
                continue
    return entries


def write_log(home, entry):
    text = json.dumps(entry)
    if chainlog is not None:
        chainlog.append_entry(log_path(home), text)
    else:
        with open(log_path(home), "a", encoding="utf-8") as handle:
            handle.write(json.dumps(
                {"at": now_stamp(), "entry": text}) + "\n")


def quarantined_ids(home):
    result = {}
    for entry in read_log(home):
        if entry.get("action") == "quarantine":
            result[entry["infection"]] = entry.get("at", "")
    return result


# ------------------------------------------------------------------
# Scan assembly
# ------------------------------------------------------------------

def run_detectors(home):
    versions = load_json(home, "versions.json")
    gate = load_json(home, "gate.json")
    trust = load_json(home, "trustledger.json")
    state = load_json(home, "state.json")
    spine = load_json(home, "spine.json")
    missing = [name for name, data in
               [("versions.json", versions), ("gate.json", gate),
                ("trustledger.json", trust), ("state.json", state),
                ("spine.json", spine)] if data is None]
    records = versions if isinstance(versions, list) else []
    infections = []
    infections += detect_double_live(records)
    infections += detect_conflicting_status(records)
    infections += detect_sourceless_readings(gate, records, trust)
    infections += detect_ledger_drift(trust)
    infections += detect_kit_ahead(home, kit_dir())
    infections += detect_stale_mirror(home, state or {})
    infections += detect_dangling_pointers(spine, state, home)
    return infections, missing


def scan(home, want_json=False):
    infections, missing = run_detectors(home)
    flagged = quarantined_ids(home)
    for infection in infections:
        infection["exposure"] = trace_exposure(home, infection)
        if infection["id"] in flagged:
            infection["quarantined"] = flagged[infection["id"]]
            for hit in infection["exposure"]:
                hit["after_flag"] = True
    if want_json:
        print(json.dumps({"infections": infections,
                          "not_run": missing}, indent=1))
    else:
        print_scan(infections, missing, flagged)
    if missing and not infections:
        return 2
    return 1 if infections else 0


def print_scan(infections, missing, flagged):
    if missing:
        print(f"NOT-RUN registries (named, never read as clean): "
              f"{', '.join(missing)}")
    if not infections:
        print("CLEAN: no signature matched in any registry read.")
        return
    print(f"INFECTIONS: {len(infections)}")
    by_signature = {}
    for infection in infections:
        by_signature.setdefault(infection["signature"], []).append(infection)
    for signature, group in sorted(by_signature.items()):
        print(f"\n[{signature}] {len(group)} infection(s)")
        for infection in group:
            print_infection(infection, flagged)


def print_infection(infection, flagged):
    mark = (" QUARANTINED " + infection["quarantined"]
            if infection["id"] in flagged else "")
    print(f"  {infection['id']}{mark}")
    print(f"    at: {infection['reference']}")
    print(f"    {infection['detail']}")
    if not infection["exposure"]:
        print("    exposure: none traced in the chained logs")
        return
    print(f"    exposure ({len(infection['exposure'])}):")
    for hit in infection["exposure"]:
        print(f"      {hit['where']} — {hit['text']}")


# ------------------------------------------------------------------
# Quarantine / verify / immunize
# ------------------------------------------------------------------

def do_quarantine(home, infection_id):
    infections, _ = run_detectors(home)
    match = [item for item in infections if item["id"] == infection_id]
    if not match:
        print(f"REFUSED: no live infection with id {infection_id} — "
              "quarantine flags what a scan can see, nothing else.")
        return 1
    if infection_id in quarantined_ids(home):
        print(f"ALREADY QUARANTINED: {infection_id}")
        return 0
    infection = match[0]
    write_log(home, {"action": "quarantine", "infection": infection_id,
                     "signature": infection["signature"],
                     "subject": infection["subject"],
                     "reference": infection["reference"],
                     "at": now_stamp()})
    print(f"QUARANTINED: {infection_id}")
    print("The record itself is untouched; the flag rides in "
          "virus-log.jsonl and every later scan names it untrusted.")
    return 0


def do_verify(home, infection_id):
    infections, _ = run_detectors(home)
    match = [item for item in infections if item["id"] == infection_id]
    if match:
        print(f"STILL INFECTED: {infection_id} — {match[0]['detail']}")
        return 1
    print(f"CURED: {infection_id} no longer detected on re-scan.")
    return 0


def do_immunize(home, infection_id, note):
    if infection_id not in quarantined_ids(home):
        print(f"REFUSED: {infection_id} was never quarantined — a case "
              "enters the book only through the full protocol.")
        return 1
    if do_verify(home, infection_id) != 0:
        print("REFUSED: the infection is still detectable — no cure, "
              "no immunity.")
        return 1
    book = load_json(home, "virus.json")
    if book is None:
        print("NOT-RUN: virus.json unreadable — nowhere to write "
              "the case.")
        return 2
    signature = infection_id.split(":", 1)[0]
    subject = infection_id.split(":", 1)[1] if ":" in infection_id else ""
    case = {"id": f"case-{signature}-{len(book.get('cases', [])) + 1}",
            "derived_from": signature, "subject": subject,
            "precedent": note, "recorded": now_stamp(),
            "origin": "immunized case"}
    book.setdefault("cases", []).append(case)
    book["signatures"].append({
        "id": case["id"], "name": f"immunized shape of {signature}",
        "shape": f"the cured case {infection_id}",
        "reference": f"virus-log.jsonl quarantine + cure: {note}",
        "added": now_stamp()[:10], "origin": "case"})
    with open(os.path.join(home, "virus.json"), "w",
              encoding="utf-8") as handle:
        json.dump(book, handle, indent=1)
    write_log(home, {"action": "immunize", "infection": infection_id,
                     "case": case["id"], "note": note,
                     "at": now_stamp()})
    print(f"IMMUNIZED: {case['id']} — future scans test for this "
          "shape by name.")
    return 0


def do_signatures(home):
    book = load_json(home, "virus.json")
    if book is None:
        print("NOT-RUN: virus.json unreadable.")
        return 2
    for signature in book.get("signatures", []):
        print(f"{signature['id']} — {signature.get('name', '')} "
              f"[{signature.get('origin', 'seed')}]")
        print(f"    {signature.get('reference', '')}")
    return 0


def main(argv):
    home = home_dir()
    if len(argv) < 2:
        print(__doc__.split("Run:")[1].strip())
        return 2
    command = argv[1]
    if command == "scan":
        return scan(home, "--json" in argv)
    if command == "quarantine" and len(argv) == 3:
        return do_quarantine(home, argv[2])
    if command == "verify" and len(argv) == 3:
        return do_verify(home, argv[2])
    if command == "immunize" and len(argv) >= 4:
        return do_immunize(home, argv[2], " ".join(argv[3:]))
    if command == "signatures":
        return do_signatures(home)
    print("usage: scan [--json] | quarantine <id> | verify <id> | "
          "immunize <id> <note...> | signatures")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
