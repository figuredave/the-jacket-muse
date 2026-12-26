#!/usr/bin/env python3
"""EVIDENCE — the Invocation Default and Instrument-Change Expiry,
as code (David's ruling, 2026-12-26; patterns.md, Composed Reasoning
annex, tweaks 1 and 2, 2026-12-25):

  THE INVOCATION DEFAULT — at any consequential decision point, name
  the instrument that reads it; if none can be named, the item is
  processed as UNREAD regardless of confidence. Confidence is not a
  firing. A named instrument that does not resolve to a real program
  on disk (sandbox or kit) reads UNREAD too — a name is not a firing
  either.

  INSTRUMENT CHANGE = EVIDENCE EXPIRY — when a checker is built,
  repaired, or recalibrated, every verdict it or its predecessor
  produced expires by default and re-enters as UNREAD until re-read
  under the new instrument. Expiry here is computed at read time from
  the instrument registry; the chained decisions log is never
  rewritten to make a verdict expire.

The decisions log is chainlog-chained: every record rides
chainlog.append_entry as a JSON entry string, so tampering with the
history breaks the chain at a named sequence number.

Run: evidence.py decide "<decision>" [--instrument <name>]
     evidence.py instrument <name> --version <v> [--note ..] [--source ..]
     evidence.py reread <decision-id> --instrument <name>
     evidence.py audit
     evidence.py status
Paths default to evidence-decisions.jsonl / evidence-instruments.json
beside this file; --log / --registry override (tests use scratch).
"""
import argparse, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chainlog

DEFAULT_LOG = os.path.join(HERE, "evidence-decisions.jsonl")
DEFAULT_REGISTRY = os.path.join(HERE, "evidence-instruments.json")
KIT_DIR = os.path.expanduser("~/workspace/your_files/the-jacket")
UNREGISTERED = "unregistered"


def base_name(name):
    return name[:-3] if name.endswith(".py") else name


def instrument_resolves(name, search_dirs=None):
    """True only when the name maps to a real program file on disk."""
    if not name:
        return False
    dirs = search_dirs or [HERE, KIT_DIR]
    base = base_name(name)
    for folder in dirs:
        if os.path.isfile(os.path.join(folder, base + ".py")):
            return True
        if os.path.isfile(os.path.join(folder, base)):
            return True
    return False


def load_registry(registry_path):
    if not os.path.exists(registry_path):
        return {}
    with open(registry_path, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(registry_path, registry):
    with open(registry_path, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1, sort_keys=True)
        handle.write("\n")


def register_instrument(name, version, note="", source="",
                        registry_path=DEFAULT_REGISTRY):
    """Record a build / repair / recalibration event for an instrument."""
    registry = load_registry(registry_path)
    base = base_name(name)
    prior = registry.get(base, {})
    event = {"version": str(version), "note": note, "source": source,
             "previous": prior.get("version")}
    history = prior.get("history", []) + [event]
    registry[base] = {"version": str(version), "history": history,
                      "resolves": instrument_resolves(base)}
    save_registry(registry_path, registry)
    return registry[base]


def current_version(registry, name):
    entry = registry.get(base_name(name)) if name else None
    return entry["version"] if entry else UNREGISTERED


def append_record(log_path, payload):
    record = chainlog.append_entry(log_path, json.dumps(payload,
                                                        sort_keys=True))
    return record["seq"]


def reading_fields(instrument, registry_path, search_dirs=None):
    """The invocation, resolved once: name, version, and whether the
    name fires a real program on disk."""
    registry = load_registry(registry_path)
    resolved = instrument_resolves(instrument, search_dirs)
    return {"instrument": base_name(instrument) if instrument else None,
            "instrument_version": (current_version(registry, instrument)
                                   if resolved else None),
            "resolved": bool(resolved)}


def record_decision(decision, instrument=None, log_path=DEFAULT_LOG,
                    registry_path=DEFAULT_REGISTRY, search_dirs=None):
    fields = reading_fields(instrument, registry_path, search_dirs)
    payload = {"kind": "decision", "decision": decision, **fields,
               "stamped": "READ" if fields["resolved"] else "UNREAD"}
    payload["id"] = append_record(log_path, payload)
    return payload


def record_reread(decision_id, instrument, log_path=DEFAULT_LOG,
                  registry_path=DEFAULT_REGISTRY, search_dirs=None):
    fields = reading_fields(instrument, registry_path, search_dirs)
    payload = {"kind": "reread",
               "target": int(str(decision_id).lstrip("Dd")), **fields}
    append_record(log_path, payload)
    return payload


def read_payloads(log_path):
    if not os.path.exists(log_path):
        return []
    payloads = []
    for record in chainlog.read_records(log_path):
        payload = json.loads(record["entry"])
        payload["seq"] = record["seq"]
        payloads.append(payload)
    return payloads


def compute_statuses(log_path=DEFAULT_LOG, registry_path=DEFAULT_REGISTRY):
    """Fold decisions + rereads + registry into READ/UNREAD/EXPIRED.

    Expiry is computed here, at read time — the log is never rewritten.
    """
    registry = load_registry(registry_path)
    readings = {}
    origins = {}
    order = []
    for payload in read_payloads(log_path):
        if payload["kind"] == "decision":
            readings[payload["seq"]] = payload
            origins[payload["seq"]] = payload
            order.append(payload["seq"])
        elif payload["kind"] == "reread" and payload["target"] in readings:
            readings[payload["target"]] = payload
    statuses = []
    for sequence in order:
        reading = readings[sequence]
        row = {"id": sequence, "decision": origins[sequence]["decision"],
               "instrument": reading.get("instrument"),
               "version": reading.get("instrument_version")}
        if not reading.get("resolved"):
            row["status"] = "UNREAD"
            row["detail"] = "no instrument named" \
                if not reading.get("instrument") else \
                f"instrument '{reading.get('instrument')}' does not " \
                "resolve to a program on disk"
        else:
            live = current_version(registry, reading["instrument"])
            if live != reading.get("instrument_version"):
                row["status"] = "EXPIRED"
                row["detail"] = (f"{reading['instrument']} "
                                 f"{reading.get('instrument_version')} "
                                 f"-> {live}")
            else:
                row["status"] = "READ"
                row["detail"] = (f"read by {reading['instrument']} "
                                 f"@ {live}")
        statuses.append(row)
    return statuses


def format_audit(statuses):
    unread = [row for row in statuses if row["status"] == "UNREAD"]
    lines = [f"UNREAD decisions: {len(unread)}"]
    for row in unread:
        lines.append(f"  #{row['id']} UNREAD — {row['decision']} "
                     f"({row['detail']})")
    return lines


def format_status(statuses):
    counts = {"READ": 0, "UNREAD": 0, "EXPIRED": 0}
    for row in statuses:
        counts[row["status"]] += 1
    lines = [f"READ {counts['READ']} / UNREAD {counts['UNREAD']} / "
             f"EXPIRED {counts['EXPIRED']}",
             f"total decisions: {len(statuses)}"]
    for row in statuses:
        if row["status"] == "EXPIRED":
            lines.append(f"  #{row['id']} EXPIRED — {row['decision']} "
                         f"(expired by {row['detail']})")
    return lines


def build_parser():
    parser = argparse.ArgumentParser(prog="evidence.py")
    parser.add_argument("--log", default=DEFAULT_LOG)
    parser.add_argument("--registry", default=DEFAULT_REGISTRY)
    commands = parser.add_subparsers(dest="command", required=True)
    decide = commands.add_parser("decide")
    decide.add_argument("decision")
    decide.add_argument("--instrument")
    register = commands.add_parser("instrument")
    register.add_argument("name")
    register.add_argument("--version", required=True)
    register.add_argument("--note", default="")
    register.add_argument("--source", default="")
    reread = commands.add_parser("reread")
    reread.add_argument("decision_id")
    reread.add_argument("--instrument", required=True)
    commands.add_parser("audit")
    commands.add_parser("status")
    return parser


def main(argv=None):
    args = build_parser().parse_args(argv)
    if args.command == "decide":
        payload = record_decision(args.decision, args.instrument,
                                  args.log, args.registry)
        print(f"DECISION #{payload['id']} stamped {payload['stamped']} "
              f"— {args.decision}")
        return 0
    if args.command == "instrument":
        entry = register_instrument(args.name, args.version, args.note,
                                    args.source, args.registry)
        print(f"INSTRUMENT {base_name(args.name)} now @ "
              f"{entry['version']} — verdicts under any older version "
              "are EXPIRED until re-read")
        return 0
    if args.command == "reread":
        payload = record_reread(args.decision_id, args.instrument,
                                args.log, args.registry)
        state = "READ" if payload["resolved"] else "UNREAD"
        print(f"RE-READ #{payload['target']} under "
              f"{payload['instrument']} @ "
              f"{payload['instrument_version']} — {state}")
        return 0
    statuses = compute_statuses(args.log, args.registry)
    lines = format_audit(statuses) if args.command == "audit" \
        else format_status(statuses)
    for line in lines:
        print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
