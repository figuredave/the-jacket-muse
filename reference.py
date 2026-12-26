#!/usr/bin/env python3
"""THE REFERENCE POINT (David, 2026-12-25; patterns.md:35) — "There's
always a reference point in everything." Every state gets read against
its reference: a cover against the master, a platform against the
master model, a verdict against precedent. The audit is a DISTANCE
measurement: how far is the subject from the reference?

Before this citizen the law lived inside specific instruments (the Owl
reads covers against the masters, the Spine walks its chain) but no
GENERAL distance-from-reference measurement existed — the Words Hunt
spot-check (words-hunt.md, 2026-12-26) found the built verdict
overstated. This registry + reader is the general instrument.

THE LAW OF THE READING: a distance exists only when the reference's
own measuring citizen produced it, in the reference's own unit (the
registry entry declares both). `measure` records a reading ONLY when
the caller names that citizen and supplies the value that citizen
produced. No citizen on record, a different citizen, or no value =
the reading is NOT-RUN — recorded as NOT-RUN, never estimated, never
filled in from confidence. No reference named = no measurement =
assumption, refused by name.

Run: reference.py list
     reference.py measure <subject> --against <reference>
         [--value <number> --by <citizen>]
     reference.py readings
REFERENCE_FILE overrides the registry path, for tests.
Exit: 0 = reading recorded / listed, 1 = NOT-RUN reading recorded,
2 = usage or unknown reference.
"""
import json, os, sys, datetime

HERE = os.path.dirname(os.path.abspath(__file__))


def registry_path():
    return os.environ.get("REFERENCE_FILE",
                          os.path.join(HERE, "reference.json"))


def load_registry(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def save_registry(path, registry):
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1)


def find_reference(registry, name):
    for entry in registry.get("references") or []:
        if entry.get("name") == name:
            return entry
    return None


def judge_reading(entry, value, by_citizen):
    """(status, reason): MEASURED only when the declared citizen
    produced a supplied value; everything else is NOT-RUN."""
    citizen = entry.get("citizen")
    if not citizen:
        return "NOT-RUN", ("no measuring citizen on record for this "
                           "reference — a distance here would be an "
                           "estimate, and estimates are not readings")
    if value is None:
        return "NOT-RUN", (f"no value supplied — {citizen} has not "
                           "produced a reading in this call")
    if by_citizen != citizen:
        return "NOT-RUN", (f"reading must come from {citizen}, the "
                           f"reference's own citizen (got: "
                           f"{by_citizen or 'none named'})")
    return "MEASURED", f"distance read by {citizen}"


def record_reading(registry, subject, entry, value, by_citizen):
    status, reason = judge_reading(entry, value, by_citizen)
    stamp = datetime.datetime.now().isoformat(timespec="seconds")
    reading = {"at": stamp, "subject": subject,
               "against": entry["name"], "status": status,
               "unit": entry.get("unit"), "reason": reason}
    if status == "MEASURED":
        reading["distance"] = value
        reading["by"] = by_citizen
    registry.setdefault("readings", []).append(reading)
    return reading


def print_list(registry):
    print("REFERENCE POINTS on record:")
    for entry in registry.get("references") or []:
        citizen = entry.get("citizen") or "NONE — readings NOT-RUN"
        print(f"  {entry['name']}: anchors {entry.get('anchors')}")
        print(f"    lives: {entry.get('lives')}")
        print(f"    unit: {entry.get('unit')} | citizen: {citizen}")
    readings = registry.get("readings") or []
    measured = [item for item in readings if item["status"] == "MEASURED"]
    print(f"readings on record: {len(readings)} "
          f"({len(measured)} measured, "
          f"{len(readings) - len(measured)} NOT-RUN)")


def parse_measure(arguments):
    """(subject, name, value, by_citizen) or None on bad shape."""
    if len(arguments) < 4 or arguments[0] != "measure" \
            or arguments[2] != "--against":
        return None
    subject, name = arguments[1], arguments[3]
    value, by_citizen = None, None
    rest = list(arguments[4:])
    while rest:
        flag = rest.pop(0)
        if flag == "--value" and rest:
            try:
                value = float(rest.pop(0))
            except ValueError:
                return None
        elif flag == "--by" and rest:
            by_citizen = rest.pop(0)
        else:
            return None
    return subject, name, value, by_citizen


def measure_command(path, registry, parsed):
    subject, name, value, by_citizen = parsed
    entry = find_reference(registry, name)
    if entry is None:
        print(f"NOT-RUN: no reference point named {name} on "
              "record — no reference named = no measurement = "
              "assumption, refused")
        return 2
    reading = record_reading(registry, subject, entry, value,
                             by_citizen)
    save_registry(path, registry)
    if reading["status"] == "MEASURED":
        print(f"MEASURED: {subject} is {reading['distance']} "
              f"from {name} ({entry.get('unit')}), "
              f"read by {by_citizen}")
        return 0
    print(f"NOT-RUN: {subject} vs {name} — {reading['reason']}")
    return 1


def main(arguments):
    path = registry_path()
    registry = load_registry(path)
    if registry is None:
        print(f"NOT-RUN: no reference registry at {path}")
        return 2
    if arguments == ["list"]:
        print_list(registry)
        return 0
    if arguments == ["readings"]:
        for item in registry.get("readings") or []:
            distance = item.get("distance", "—")
            print(f"{item['at']} {item['subject']} vs "
                  f"{item['against']}: {item['status']} "
                  f"distance={distance} ({item['reason']})")
        return 0
    parsed = parse_measure(arguments)
    if parsed is not None:
        return measure_command(path, registry, parsed)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
