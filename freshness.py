#!/usr/bin/env python3
"""FRESHNESS — no old scripts (David, 2026-12-25; patterns.md:133):
"When Cooper comes back no more old scripts, more newer — I keep
everything fresh every time you make one." On any return or resync,
ONLY the newest versions govern; old scripts are SUPERSEDED on
contact, never resumed, never run in parallel with the new.

sync.py governs Cooper's bundles; no GENERAL supersession checker
existed, and the self-problem-solving annex's "sync-audit weekly
re-run cadence" stood specced-unbuilt (words-hunt.md spot-check,
2026-12-26). This citizen is the general checker.

VERDICTS, each with its citation:
  CURRENT    — the artifact is the governing version: byte-identical
               to the version it was read against, or the live entry
               in the version ledger.
  SUPERSEDED — a newer version governs, named and cited (the other
               file's path/sha/mtime, or the ledger's superseded
               record with its evidence).
  UNPROVEN   — the record cannot settle it: no ledger entry, equal
               mtimes with different bytes, a missing file. UNPROVEN
               is a verdict, never a guess dressed as one.

THE AUDIT does not duplicate the Updater: updater.py's survey
already hash-compares the kit folder against the sandbox originals.
`freshness.py audit` RUNS that survey and ATTESTS it in freshness
verdicts, row by row — the attestation is the deliverable. The
weekly re-run cadence for this audit stands as a beat-book entry
DRAFT (freshness-beatbook-draft.md, beside this file): a draft only —
no cron is created by this program or its author.

Run: freshness.py check <artifact> [--against <other-file>]
     freshness.py audit
FRESHNESS_REGISTRY overrides versions.json; the audit's homes ride
the Updater's own UPDATER_SANDBOX / UPDATER_KIT / UPDATER_LEDGER.
Exit: 0 = CURRENT / audit clean, 1 = SUPERSEDED or audit anomalies,
2 = UNPROVEN / NOT-RUN / usage.
"""
import hashlib, importlib.util, json, os, sys
from datetime import datetime
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
LOCAL_ZONE = ZoneInfo("America/New_York")


def sha_of(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def stamp_of(path):
    moment = datetime.fromtimestamp(os.path.getmtime(path),
                                    LOCAL_ZONE)
    return moment.isoformat(timespec="seconds")


def registry_path():
    return os.environ.get("FRESHNESS_REGISTRY",
                          os.path.join(HERE, "versions.json"))


def load_registry(path):
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            entries = json.load(handle)
    except (OSError, ValueError):
        return None
    return entries if isinstance(entries, list) else None


def registry_verdict(artifact, entries):
    """(verdict, citation) from the ledger alone, or None."""
    name = os.path.basename(artifact)
    mine = [entry for entry in entries
            if entry.get("artifact") == name]
    if not mine:
        return None
    live = [entry for entry in mine if entry.get("status") == "live"]
    dead = [entry for entry in mine
            if entry.get("status") == "superseded"]
    if live:
        newest = live[-1]
        return "CURRENT", (f"ledger: {name} {newest.get('version')} "
                           f"live at venue {newest.get('venue')} "
                           f"({newest.get('date')}) — "
                           f"{newest.get('evidence')}")
    if dead:
        newest = dead[-1]
        return "SUPERSEDED", (f"ledger: {name} "
                              f"{newest.get('version')} superseded "
                              f"({newest.get('date')}) — "
                              f"{newest.get('evidence')}")
    return None


def pair_verdict(artifact, other):
    """(verdict, citation) for two files read against each other."""
    if not os.path.exists(artifact):
        return "UNPROVEN", f"no file at {artifact}"
    if not os.path.exists(other):
        return "UNPROVEN", f"no file at {other} to read against"
    mine_sha, other_sha = sha_of(artifact), sha_of(other)
    if mine_sha == other_sha:
        return "CURRENT", (f"byte-identical to {other} "
                           f"(sha {mine_sha[:12]})")
    mine_time = os.path.getmtime(artifact)
    other_time = os.path.getmtime(other)
    if other_time > mine_time:
        return "SUPERSEDED", (f"superseded by {other} "
                              f"(sha {other_sha[:12]} @ "
                              f"{stamp_of(other)}; this copy sha "
                              f"{mine_sha[:12]} @ {stamp_of(artifact)})")
    if mine_time > other_time:
        return "CURRENT", (f"newer than {other} (this copy sha "
                           f"{mine_sha[:12]} @ {stamp_of(artifact)}; "
                           f"other sha {other_sha[:12]} @ "
                           f"{stamp_of(other)})")
    return "UNPROVEN", ("files differ but carry equal mtimes — the "
                        "record cannot settle which governs")


def check_command(artifact, other):
    if other:
        verdict, citation = pair_verdict(artifact, other)
    else:
        entries = load_registry(registry_path())
        if entries is None:
            print(f"UNPROVEN: no version ledger at {registry_path()}")
            return 2
        found = registry_verdict(artifact, entries)
        if found is None:
            verdict, citation = "UNPROVEN", (
                f"no ledger entry for {os.path.basename(artifact)} "
                "— nothing on record settles its freshness")
        else:
            verdict, citation = found
    print(f"{verdict}: {artifact} — {citation}")
    return {"CURRENT": 0, "SUPERSEDED": 1, "UNPROVEN": 2}[verdict]


def load_updater():
    path = os.path.join(HERE, "updater.py")
    spec = importlib.util.spec_from_file_location("freshness_updater",
                                                  path)
    if spec is None or spec.loader is None:
        return None
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except Exception:
        return None
    return module


def audit_verdicts(rows):
    """Updater survey states -> freshness verdicts (the attestation
    mapping; the survey itself is the Updater's, not rebuilt here)."""
    mapping = {"IN SYNC": "CURRENT",
               "SANDBOX AHEAD": "SUPERSEDED",
               "KIT AHEAD": "UNPROVEN",
               "DIVERGED": "UNPROVEN",
               "SANDBOX ONLY": "UNPROVEN",
               "KIT ONLY": "UNPROVEN",
               "ABSENT": "UNPROVEN"}
    return [(row["program"], mapping.get(row["state"], "UNPROVEN"),
             row["state"], row["detail"]) for row in rows]


def audit_command():
    updater = load_updater()
    if updater is None:
        print("NOT-RUN: updater.py could not be loaded — the audit "
              "attests the Updater's survey and does not replace it")
        return 2
    home = updater.homes()
    entries = updater.load_ledger(home)
    if entries is None:
        print(f"NOT-RUN: ledger unreadable at {home['ledger']}")
        return 2
    rows, hub = updater.survey_rows(home, entries)
    print("FRESHNESS AUDIT — the Updater's survey, attested in "
          "freshness verdicts (survey by updater.py; this citizen "
          "wraps and attests, it does not re-measure)")
    counts = {"CURRENT": 0, "SUPERSEDED": 0, "UNPROVEN": 0}
    anomalies = 0
    for program, verdict, state, detail in audit_verdicts(rows):
        counts[verdict] += 1
        if state in ("KIT AHEAD", "DIVERGED"):
            anomalies += 1
        print(f"  {program}: {verdict} (survey: {state} — {detail})")
    print(f"attested: {counts['CURRENT']} CURRENT, "
          f"{counts['SUPERSEDED']} SUPERSEDED (kit edition behind "
          f"its sandbox original), {counts['UNPROVEN']} UNPROVEN")
    print("cadence: the weekly re-run of this audit stands proposed "
          "as a beat-book entry DRAFT in freshness-beatbook-draft.md "
          "— draft only, no cron created")
    return 1 if anomalies else 0


def main(arguments):
    if len(arguments) >= 2 and arguments[0] == "check":
        other = None
        if len(arguments) == 4 and arguments[2] == "--against":
            other = arguments[3]
        elif len(arguments) != 2:
            print(__doc__)
            return 2
        return check_command(arguments[1], other)
    if arguments == ["audit"]:
        return audit_command()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
