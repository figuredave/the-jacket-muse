#!/usr/bin/env python3
"""HURRICANE RELIEF — the catastrophe tier (built 2026-12-25,
David's order: "Hurricane relief, coded").

The Medic handles incidents — one stream, one failure, one repair.
Hurricane Relief is for the storm that hits the whole body at once:
corrupted registries, a lost day of record, an account event, a
firing with the work scattered. Relief is not improvised after
landfall; it is PRE-POSITIONED (the supply cache, stocked before the
storm), REHEARSED (drills, or the restore is a hope), and VERIFIED
(the asset's own checker, never the relief crew's word).

THE SUPPLY CACHE (hurricane.json, beside this file) registers every
critical state file with: its backup location + method — what
ACTUALLY exists, never what should — the backup's last-verified
stamp, and its restore procedure, step by step. A critical file
with no verified backup is a RELIEF GAP, and relief gaps print at
the top of every report: supplies you don't have are the first
fact of any storm. A restore never rehearsed is wishful thinking
and is marked UNREHEARSED in words until a drill clears it.

Verbs:
  supplies          audit the cache: gaps first, then every asset
  stock <asset>     pre-position a snapshot of the live asset into
                    hurricane-cache/ and register it as its backup
                    (an asset marked "directory" snapshots every
                    file under its path, members derived at stock
                    time — the day files are the standing case)
  drill <asset> [member]
                    rehearse one restore into scratch (never the
                    live file): restore from backup, verify with
                    the asset's own checker, PASS/FAIL per step
  assess            the post-storm damage picture, composed from
                    the body's own instruments (Spine, Eye,
                    Titans, Tranquility): stands / down / unknown —
                    after a storm the map is not the territory, so
                    unknowns are listed as unknowns
  allclear          ALL CLEAR only when: spine whole, no titan
                    down on TESTED, tranquility at WEIGHT or
                    better, and every relief gap closed or carried
                    as a named debt. Anything less: NOT CLEAR,
                    blockers listed
  carry <asset> <reason...>
                    carry a relief gap as a named debt on the
                    registry (a debt is named, owned, and read at
                    every allclear — never silently dropped)

Exit codes: 0 = the verb's good state, 1 = gaps / drill FAIL /
damage / NOT CLEAR, 2 = NOT-RUN (registry unreadable, usage).
Home override for tests: HURRICANE_HOME. In a bare folder with no
hurricane.json this answers NOT-RUN — the cache describes THIS
body's supplies, and a stranger's folder has none on record.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from zoneinfo import ZoneInfo

EASTERN = ZoneInfo("America/New_York")
TOOL_TIMEOUT = 1500
CACHE_DIRNAME = "hurricane-cache"


def home_dir():
    """The body's home: HURRICANE_HOME, else this file's folder."""
    return os.environ.get("HURRICANE_HOME") or os.path.dirname(
        os.path.abspath(__file__))


def now_stamp():
    return datetime.now(EASTERN).isoformat(timespec="seconds")


def registry_path(home):
    return os.path.join(home, "hurricane.json")


def load_registry(home):
    path = registry_path(home)
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def save_registry(home, registry):
    with open(registry_path(home), "w", encoding="utf-8") as handle:
        json.dump(registry, handle, indent=1)


def resolve(home, path):
    """Registry paths: ~/… from the user home, else home-relative."""
    if path.startswith("~/"):
        return os.path.expanduser(path)
    if os.path.isabs(path):
        return path
    return os.path.join(home, path)


def find_asset(registry, name):
    for asset in registry.get("assets", []):
        if asset.get("name") == name:
            return asset
    return None


def require_asset(registry, name):
    asset = find_asset(registry, name)
    if asset is None:
        print(f"NOT-RUN: no asset named {name!r} in the cache registry")
    return asset


def load_chainlog(home):
    path = os.path.join(home, "chainlog.py")
    if not os.path.isfile(path):
        return None
    spec = importlib.util.spec_from_file_location("hurricane_chainlog", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def verify_json_file(path):
    try:
        with open(path, encoding="utf-8") as handle:
            json.load(handle)
        return True, "parses as JSON"
    except (OSError, ValueError) as problem:
        return False, f"unreadable: {problem}"


def verify_text_file(path):
    if os.path.isfile(path) and os.path.getsize(path) > 0:
        return True, "present and non-empty"
    return False, "missing or empty"


def verify_chain_file(home, path):
    chainlog = load_chainlog(home)
    if chainlog is None:
        return None, "chainlog.py not beside this copy — cannot verify"
    return chainlog.verify_chain(path)


def backup_copies(home, asset):
    """The files a backup consists of: [(source, member_name)]."""
    backup = asset.get("backup") or {}
    location = backup.get("location")
    if not location:
        return []
    root = resolve(home, location)
    members = asset.get("members")
    if members:
        return [(os.path.join(root, name), name) for name in members]
    return [(root, os.path.basename(asset["path"]))]


def check_backup(home, asset):
    """(state, detail): state is ok / broken / none / unknown."""
    copies = backup_copies(home, asset)
    if not copies:
        return "none", "no backup on record"
    kind = asset.get("kind")
    for source, _member in copies:
        if not os.path.isfile(source):
            return "broken", f"backup missing at {source}"
        if kind == "json":
            ok, detail = verify_json_file(source)
        elif kind == "chained-log":
            ok, detail = verify_chain_file(home, source)
            if ok is None:
                return "unknown", detail
        else:
            ok, detail = verify_text_file(source)
        if not ok:
            return "broken", f"backup at {source}: {detail}"
    return "ok", f"{len(copies)} backup file(s) verified now"


def audit_asset(home, asset):
    state, detail = check_backup(home, asset)
    live = resolve(home, asset["path"])
    gap = None
    if state == "none":
        gap = "no backup on record"
    elif state == "broken":
        gap = detail
    elif state == "unknown":
        gap = f"backup present but unverifiable here: {detail}"
    rehearsed = bool(asset.get("rehearsed"))
    if state == "ok" and rehearsed:
        drill_word = "REHEARSED"
    elif state == "ok":
        drill_word = "UNREHEARSED"
    else:
        drill_word = "NO BACKUP TO REHEARSE"
    return {
        "name": asset["name"], "live_present": os.path.exists(live),
        "backup_state": state, "backup_detail": detail, "gap": gap,
        "drill_word": drill_word,
        "backup_verified": asset.get("backup_verified"),
        "backup": asset.get("backup"),
    }


def audit_all(home, registry):
    return [audit_asset(home, asset) for asset in registry.get("assets", [])]


def print_supplies(audits):
    gaps = [audit for audit in audits if audit["gap"]]
    print("HURRICANE RELIEF — SUPPLY CACHE")
    if gaps:
        print(f"RELIEF GAPS ({len(gaps)}) — supplies we do NOT have:")
        for audit in gaps:
            print(f"  GAP: {audit['name']} — {audit['gap']}")
    else:
        print("RELIEF GAPS: none — every critical asset has a "
              "verified backup on record")
    print("ASSETS:")
    for audit in audits:
        backup = audit["backup"] or {}
        print(f"  {audit['name']}: "
              f"live={'present' if audit['live_present'] else 'MISSING'}; "
              f"backup={backup.get('location', 'NONE')} "
              f"({backup.get('method', 'no method on record')}); "
              f"last-verified={audit['backup_verified'] or 'never'}; "
              f"restore={audit['drill_word']} — {audit['backup_detail']}")
    return 1 if gaps else 0


def run_supplies(home, registry):
    return print_supplies(audit_all(home, registry))


def with_asset(home, registry, name, action, *extra):
    asset = require_asset(registry, name)
    if asset is None:
        return 2
    return action(home, registry, asset, *extra)


def directory_members(root):
    """Every file under a directory asset, as relative member names."""
    found = []
    for current, _dirs, files in os.walk(root):
        for filename in files:
            found.append(os.path.relpath(
                os.path.join(current, filename), root))
    return sorted(found)


def stock_target(home, asset, member):
    """Where one stocked file lands: the cache path registered as
    the backup location is the file itself for a single-file asset,
    and the folder holding the members for a members asset — the
    same shape backup_copies reads back."""
    root = os.path.join(home, CACHE_DIRNAME, asset["name"])
    if member is None:
        return root
    return os.path.join(root, member)


def run_stock(home, registry, asset):
    name = asset["name"]
    live_root = resolve(home, asset["path"])
    if asset.get("directory") and os.path.isdir(live_root):
        asset["members"] = directory_members(live_root)
    members = asset.get("members") or [None]
    copied = []
    for member in members:
        source = live_root if member is None \
            else os.path.join(live_root, member)
        if not os.path.isfile(source):
            label = member or os.path.basename(asset["path"])
            print(f"FAIL: live source missing for {label}: {source}")
            return 1
        target = stock_target(home, asset, member)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target)
        copied.append(member or os.path.basename(asset["path"]))
    asset["backup"] = {
        "location": f"{CACHE_DIRNAME}/{name}",
        "method": "hurricane relief cache snapshot (stock)",
    }
    asset["backup_verified"] = now_stamp()
    asset["rehearsed"] = False
    asset.pop("rehearsed_evidence", None)
    save_registry(home, registry)
    print(f"STOCKED: {name} — {len(copied)} file(s) snapshotted to "
          f"{CACHE_DIRNAME}/{name} and registered as its backup. "
          "The restore is UNREHEARSED until a drill passes.")
    return 0


def restore_into_scratch(home, asset, scratch, member):
    """Copy the backup into scratch; return [(restored_path, member)]."""
    restored = []
    for source, name in backup_copies(home, asset):
        if member and name != member:
            continue
        target = os.path.join(scratch, name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(source, target)
        restored.append((target, name))
    return restored


def verify_restored(home, asset, restored):
    kind = asset.get("kind")
    for path, name in restored:
        if kind == "json":
            ok, detail = verify_json_file(path)
        elif kind == "chained-log":
            ok, detail = verify_chain_file(home, path)
            if ok is None:
                return None, detail
        else:
            ok, detail = verify_text_file(path)
        if not ok:
            return False, f"{name}: {detail}"
    return True, f"{len(restored)} file(s) verified by the asset's own checker"


def run_drill(home, registry, asset, member=None):
    name = asset["name"]
    state, detail = check_backup(home, asset)
    if state != "ok":
        print(f"DRILL FAIL: {name} — cannot rehearse a restore: {detail}. "
              "The gap is the finding; stock a backup first.")
        return 1
    scratch = tempfile.mkdtemp(prefix="hurricane-drill-")
    try:
        print(f"DRILL: {name} — restore rehearsed in scratch "
              f"(the live file is never touched)")
        for index, step in enumerate(asset.get("restore", []), 1):
            print(f"  step {index}: {step}")
        restored = restore_into_scratch(home, asset, scratch, member)
        if not restored:
            print(f"DRILL FAIL: no backup member matched {member!r}")
            return 1
        print(f"  restored: {', '.join(name for _p, name in restored)}")
        ok, verdict = verify_restored(home, asset, restored)
        if ok is None:
            print(f"DRILL NOT-RUN: {verdict}")
            return 2
        if not ok:
            print(f"DRILL FAIL: {verdict}")
            return 1
        print(f"DRILL PASS: {verdict}")
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    asset["rehearsed"] = True
    asset["rehearsed_evidence"] = (
        f"drill {now_stamp()} — restored into scratch, {verdict}")
    save_registry(home, registry)
    print("  the UNREHEARSED mark is cleared for this asset")
    return 0


def run_tool(home, program, arguments):
    """Run a sibling instrument; (exit_code, output) or (None, why)."""
    path = os.path.join(home, program)
    if not os.path.isfile(path):
        return None, f"{program} not beside this copy"
    try:
        done = subprocess.run(
            [sys.executable, path] + arguments,
            capture_output=True, text=True, timeout=TOOL_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as problem:
        return None, f"{program} could not run: {problem}"
    return done.returncode, done.stdout + done.stderr


def assess_instruments(home):
    """[(label, state, detail)] — state: stands / down / unknown."""
    readings = []
    code, output = run_tool(home, "spine.py", ["check"])
    if code is None:
        readings.append(("Spine", "unknown", output))
    elif code == 0:
        readings.append(("Spine", "stands", "spine whole, no fractures"))
    elif code == 1:
        readings.append(("Spine", "down", "fractures on record — "
                         "run spine.py check for the named breaks"))
    else:
        readings.append(("Spine", "unknown", "spine check NOT-RUN"))
    code, output = run_tool(home, "eye.py", ["look"])
    if code is None:
        readings.append(("Eye", "unknown", output))
    elif code == 0:
        readings.append(("Eye", "stands", "full view, no blind spots"))
    elif code == 1:
        readings.append(("Eye", "down", "severity-1 readings or "
                         "blind spots present — eye.py look names them"))
    else:
        readings.append(("Eye", "unknown", "eye look NOT-RUN"))
    code, output = run_tool(home, "titans.py", ["muster"])
    if code is None:
        readings.append(("Titans", "unknown", output))
    elif code == 0:
        readings.append(("Titans", "stands", "every titan risen 5/5"))
    elif code == 1:
        down = [line.strip() for line in output.splitlines()
                if line.startswith("DOWN")]
        readings.append(("Titans", "down", "; ".join(down) or
                         "titans down — titans.py muster names them"))
    else:
        readings.append(("Titans", "unknown", "titans muster NOT-RUN"))
    code, verdict = tranquility_verdict(home)
    if code is None:
        readings.append(("Tranquility", "unknown", verdict))
    elif verdict in ("TRANQUIL", "WEIGHT"):
        readings.append(("Tranquility", "stands", f"verdict {verdict}"))
    elif verdict in ("DISTURBED", "BLIND"):
        readings.append(("Tranquility", "down", f"verdict {verdict}"))
    else:
        readings.append(("Tranquility", "unknown",
                         "tranquility state NOT-RUN"))
    return readings


def tranquility_verdict(home):
    """(exit_code, verdict word) from tranquility.py at its source."""
    code, output = run_tool(home, "tranquility.py", ["state"])
    if code is None:
        return None, output
    for line in output.splitlines():
        if line.startswith("TRANQUILITY:"):
            return code, line.split(":", 1)[1].strip()
    return code, None


def run_assess(home):
    readings = assess_instruments(home)
    print("HURRICANE RELIEF — DAMAGE ASSESSMENT "
          "(composed from the body's own instruments)")
    for title, state in (("STANDS", "stands"), ("DOWN", "down"),
                         ("UNKNOWN — the map is not the territory",
                          "unknown")):
        group = [item for item in readings if item[1] == state]
        if group:
            print(f"{title}:")
            for label, _state, detail in group:
                print(f"  {label}: {detail}")
    if any(item[1] == "down" for item in readings):
        return 1
    if any(item[1] == "unknown" for item in readings):
        return 2
    return 0


def allclear_blockers(home, registry):
    blockers = []
    code, _output = run_tool(home, "spine.py", ["check"])
    if code is None:
        blockers.append("spine unknown — spine.py could not run")
    elif code != 0:
        blockers.append("spine not whole (fractures, or check NOT-RUN)")
    code, output = run_tool(home, "titans.py", ["muster"])
    if code is None:
        blockers.append("titans unknown — titans.py could not run")
    elif code != 0:
        tested = [line.strip() for line in output.splitlines()
                  if line.startswith("DOWN") and "TESTED" in line]
        if tested:
            blockers.append("titan(s) down on TESTED: " + "; ".join(tested))
        elif code == 2:
            blockers.append("titans muster NOT-RUN — standing unknown")
    _code, verdict = tranquility_verdict(home)
    if verdict not in ("TRANQUIL", "WEIGHT"):
        blockers.append(f"tranquility at {verdict or 'NOT-RUN'} — "
                        "WEIGHT or better required")
    debts = {debt.get("asset") for debt in registry.get("debts", [])}
    for audit in audit_all(home, registry):
        if audit["gap"] and audit["name"] not in debts:
            blockers.append(f"relief gap neither closed nor carried "
                            f"as a named debt: {audit['name']} — "
                            f"{audit['gap']}")
    return blockers


def run_allclear(home, registry):
    blockers = allclear_blockers(home, registry)
    if blockers:
        print("NOT CLEAR — recovery is not declared:")
        for blocker in blockers:
            print(f"  BLOCKER: {blocker}")
        return 1
    print("ALL CLEAR — spine whole, no titan down on TESTED, "
          "tranquility at WEIGHT or better, and every relief gap "
          "closed or carried as a named debt")
    return 0


def run_carry(home, registry, name, reason):
    if find_asset(registry, name) is None:
        print(f"NOT-RUN: no asset named {name!r} in the cache registry")
        return 2
    debts = registry.setdefault("debts", [])
    if any(debt.get("asset") == name for debt in debts):
        print(f"ALREADY CARRIED: {name} already stands as a named debt")
        return 1
    debts.append({"asset": name, "reason": reason,
                  "recorded": now_stamp()})
    save_registry(home, registry)
    print(f"CARRIED: {name} stands as a named debt — {reason}")
    return 0


def main(arguments):
    home = home_dir()
    registry = load_registry(home)
    if registry is None:
        print("NOT-RUN: no readable hurricane.json beside this copy — "
              "the supply cache describes this body's assets, and "
              "none is on record here")
        return 2
    if not arguments:
        print("NOT-RUN: usage — supplies | stock <asset> | "
              "drill <asset> [member] | assess | allclear | "
              "carry <asset> <reason...>")
        return 2
    command, rest = arguments[0], arguments[1:]
    if command == "supplies" and not rest:
        return run_supplies(home, registry)
    if command == "stock" and len(rest) == 1:
        return with_asset(home, registry, rest[0], run_stock)
    if command == "drill" and 1 <= len(rest) <= 2:
        return with_asset(home, registry, rest[0], run_drill,
                          rest[1] if len(rest) == 2 else None)
    if command == "assess" and not rest:
        return run_assess(home)
    if command == "allclear" and not rest:
        return run_allclear(home, registry)
    if command == "carry" and len(rest) >= 2:
        return run_carry(home, registry, rest[0], " ".join(rest[1:]))
    print(f"NOT-RUN: unknown or malformed command {command!r}")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
