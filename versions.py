#!/usr/bin/env python3
"""THE VERSION LEDGER — which version of what is live where
(built 2026-12-25, David's order: "Research helpers and create
helpers for you").

Pattern stolen from real release practice: a deployment ledger
(CloudBees artifact registration; the MLflow model registry) keeps
two records separate — what was BUILT and what was DEPLOYED WHERE —
because the question that breaks in production is never "what did
we make" but "which version is live in which place right now".

Why it exists in this city: on 2026-12-24 three versions of one
video existed across two platforms and nobody could say which cut
was posted where — David was left sorting identities himself. The
done-ledger (library.py) records that things finished; it cannot
answer "what is live where". This ledger can: every placement is
one record — artifact, version, venue, date, status, evidence —
and `live` answers from the records, never from memory.

Rules of the ledger:
  - Every record carries a `purpose2` field: the artifact's second
    purpose, stated by the writer in their own words at write time
    (the Magnet's "double purpose" — a second-purpose field on
    every artifact record). `add` refuses a record without one;
    `check` flags any record that lacks one. Records written
    before the field existed are migrated by `migrate`, which
    stamps them "UNRECORDED" — a purpose is never invented for
    an old record after the fact.
  - A placement without an evidence string is an UNVERIFIED claim;
    `check` flags every live placement that has none.
  - Two different versions marked live for one artifact on one
    venue is the exact 2026-12-24 failure; `check` flags it.
  - Records are append-only history. A version stops being live by
    a newer record (live, or superseded/unlisted/removed), never
    by editing the old record away.

Usage:
  versions.py add <artifact> <version> <venue> <status> <purpose2> <evidence...>
  versions.py where <artifact>
  versions.py live <artifact>
  versions.py check
  versions.py list
  versions.py migrate
Statuses: live, superseded, unlisted, draft, held, removed, museum
(museum = revived into the study home by resuscitate.py — on record,
explicitly not production).
Exit codes: 0 = clean, 1 = flags raised, 2 = NOT-RUN / usage.
The registry lives beside this file (versions.json); an empty or
missing registry answers NOT-RUN, never a guessed "nothing live".
"""
import json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo

REGISTRY_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "versions.json")
STATUSES = {"live", "superseded", "unlisted", "draft", "held", "removed",
            "museum"}
USAGE = ("NOT-RUN: usage — add|where|live|check|list|migrate "
         "(see docstring)")


def load_registry():
    if not os.path.isfile(REGISTRY_PATH):
        return None
    with open(REGISTRY_PATH, encoding="utf-8") as handle:
        return json.load(handle)


def save_registry(entries):
    with open(REGISTRY_PATH, "w", encoding="utf-8") as handle:
        json.dump(entries, handle, indent=1)


def live_versions(entries, artifact, venue):
    """Versions whose LAST record on this venue says live. A version
    stops being live only when a later record for that same version
    closes it (superseded, unlisted, removed) — append-only history,
    nothing is edited away."""
    last_by_version = {}
    for position, entry in enumerate(entries):
        if entry["artifact"] == artifact and entry["venue"] == venue:
            last_by_version[entry["version"]] = (position, entry)
    live_here = {}
    for version, (position, entry) in last_by_version.items():
        if entry["status"] == "live":
            live_here[version] = (position, entry)
    return live_here


def current_live(entries, artifact):
    """The current live version per venue: the live version whose
    closing state was recorded most recently. If two versions both
    stand live on one venue, `check` flags it — current here is
    only the tie-break answer, never a silent resolution."""
    venues = {entry["venue"] for entry in entries
              if entry["artifact"] == artifact}
    live_by_venue = {}
    for venue in venues:
        live_here = live_versions(entries, artifact, venue)
        if live_here:
            newest = max(live_here.values(), key=lambda pair: pair[0])
            live_by_venue[venue] = newest[1]
    return live_by_venue


def run_add(arguments):
    if len(arguments) < 6:
        print("NOT-RUN: add needs artifact, version, venue, status, "
              "purpose2, evidence — purpose2 is required: the "
              "artifact's second purpose, in your own words")
        return 2
    artifact, version, venue, status, purpose2 = arguments[:5]
    evidence = " ".join(arguments[5:])
    if status not in STATUSES:
        print(f"NOT-RUN: status must be one of {sorted(STATUSES)}")
        return 2
    if not purpose2.strip() or purpose2.strip() == "UNRECORDED":
        print("NOT-RUN: purpose2 must state the artifact's second "
              "purpose in your own words — a blank or UNRECORDED "
              "purpose2 is refused on a new record (UNRECORDED is "
              "the migration stamp for old records only)")
        return 2
    entries = load_registry() or []
    entries.append({
        "artifact": artifact, "version": version, "venue": venue,
        "date": datetime.now(ZoneInfo("America/New_York")).date().isoformat(),
        "status": status, "purpose2": purpose2,
        "evidence": evidence,
    })
    save_registry(entries)
    print(f"RECORDED: {artifact} {version} on {venue} = {status}")
    if status == "live":
        live_now = current_live(entries, artifact)
        mine = live_now.get(venue)
        if mine and mine["version"] != version:
            print(f"WARNING: {mine['version']} is also recorded live "
                  f"on {venue} — run check")
            return 1
    return 0


def run_where(arguments, entries):
    if not arguments:
        print("NOT-RUN: where needs an artifact name")
        return 2
    artifact = arguments[0]
    mine = [entry for entry in entries if entry["artifact"] == artifact]
    if not mine:
        print(f"NOT-RUN: no placements recorded for {artifact}")
        return 2
    live_now = current_live(entries, artifact)
    for entry in mine:
        marker = ""
        current = live_now.get(entry["venue"])
        if current is entry and entry["status"] == "live":
            marker = "  <- LIVE HERE"
        print(f"{entry['date']}  {entry['venue']:<10} "
              f"{entry['version']:<10} {entry['status']:<11} "
              f"{entry['evidence']}{marker}")
    return 0


def run_live(arguments, entries):
    if not arguments:
        print("NOT-RUN: live needs an artifact name")
        return 2
    live_now = current_live(entries, arguments[0])
    if not live_now:
        print(f"{arguments[0]}: no live placement recorded")
        return 1
    for venue in sorted(live_now):
        entry = live_now[venue]
        print(f"{arguments[0]} on {venue}: {entry['version']} "
              f"(since {entry['date']}) — {entry['evidence']}")
    return 0


def run_check(entries):
    flags = []
    artifacts = sorted({entry["artifact"] for entry in entries})
    for artifact in artifacts:
        venues = sorted({entry["venue"] for entry in entries
                         if entry["artifact"] == artifact})
        for venue in venues:
            live_here = live_versions(entries, artifact, venue)
            if len(live_here) > 1:
                flags.append(f"DOUBLE-LIVE {artifact} on {venue}: "
                             f"{sorted(live_here)}")
        for entry in entries:
            if entry["artifact"] != artifact:
                continue
            if entry["status"] == "live" and not entry["evidence"].strip():
                flags.append(f"UNVERIFIED {artifact} {entry['version']} "
                             f"on {entry['venue']}: live with no evidence")
            if not entry.get("purpose2"):
                flags.append(f"NO-PURPOSE2 {artifact} {entry['version']} "
                             f"on {entry['venue']}: record has no "
                             f"second-purpose field (run migrate)")
    for flag in flags:
        print(f"FLAG: {flag}")
    print(f"VERSION CHECK: {len(artifacts)} artifact(s), "
          f"{len(entries)} record(s), {len(flags)} flag(s)")
    return 1 if flags else 0


def run_migrate():
    """Stamp every record that predates the purpose2 field with
    purpose2 = "UNRECORDED", through this ledger's own write path
    (load_registry / save_registry). In-place field append, on
    purpose: the ledger's append-only rule forbids editing a
    record away or superseding it to change its meaning — adding
    the missing schema field changes no record's artifact,
    version, venue, date, status or evidence, and preserves
    record order and identity, so live answers are untouched.
    Appending superseding duplicates instead would rewrite the
    history the ledger exists to keep. A purpose is never
    invented for an old record: UNRECORDED says plainly that
    nobody stated one at write time. Idempotent — records that
    already carry a purpose2 are left exactly as written."""
    entries = load_registry()
    if not entries:
        print("NOT-RUN: version registry is empty — nothing to migrate")
        return 2
    migrated = 0
    for entry in entries:
        if not entry.get("purpose2"):
            entry["purpose2"] = "UNRECORDED"
            migrated += 1
    if migrated:
        save_registry(entries)
    print(f"MIGRATED: {migrated} record(s) stamped UNRECORDED, "
          f"{len(entries) - migrated} already carried a purpose2, "
          f"{len(entries)} record(s) total")
    return 0


def run_list(entries):
    for artifact in sorted({entry["artifact"] for entry in entries}):
        live_now = current_live(entries, artifact)
        venues = ", ".join(
            f"{venue}={live_now[venue]['version']}"
            for venue in sorted(live_now)) or "nothing live"
        print(f"{artifact}: {venues}")
    return 0


def main():
    readers = {"where": run_where, "live": run_live,
               "check": run_check, "list": run_list}
    if len(sys.argv) < 2:
        print(USAGE)
        return 2
    command = sys.argv[1]
    if command == "add":
        return run_add(sys.argv[2:])
    if command == "migrate":
        return run_migrate()
    if command not in readers:
        print(USAGE)
        return 2
    entries = load_registry()
    if not entries:
        print("NOT-RUN: version registry is empty — nothing recorded")
        return 2
    if command in ("where", "live"):
        return readers[command](sys.argv[2:], entries)
    return readers[command](entries)


if __name__ == "__main__":
    sys.exit(main())
