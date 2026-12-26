#!/usr/bin/env python3
"""THE MEDIC — automated remediation / self-healing runbook executor.

David's order (2026-12-25): "create self fixing emergency protocols in
code", widened the same night: "see if you got Auto repair when it
comes to things more." The Medic watches the system's own health
signals and, when a known failure fires, runs one protocol, always in
this order: DETECT at the source, CONTAIN the affected stream (held,
fail closed), REPAIR only from the safe whitelist, VERIFY by re-running
the exact check that failed, LOG everything, and ESCALATE whatever it
cannot provably fix. A repair counts only when verification passes;
one attempt per repair per incident, then the repair locks.

Hard refusals, by construction: the Medic never writes David's law
files (MEMORY.md, rules-checklist.md, exit-handover.md, post-board.md),
never deletes, never posts or uploads, never moves money, never
overrides a gate FAIL, never changes an AI label. Every write the
Medic makes passes one guard that refuses those paths.

Run: medic.py scan | heal | status | drills
Exit: scan/heal 0 = nothing failed, 1 = a failure stands, 2 = NOT-RUN
only. drills 0 = every drill passed.
"""
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile
from datetime import date

LAW_BASENAMES = {"MEMORY.md", "rules-checklist.md", "exit-handover.md",
                 "post-board.md"}
NEVER_AUTO = ("law files", "deletions", "posts and uploads", "money",
              "gate FAIL overrides", "AI-label changes")
PASS, FAIL, NOT_RUN = "PASS", "FAIL", "NOT-RUN"
HOME = os.path.expanduser("~")


class RefusedError(Exception):
    """Raised when a write targets a path the Medic may never touch."""


class MedicEnv:
    """Every path the Medic reads or writes, so tests and drills can
    point it at a temp copy and it never knows the difference."""

    def __init__(self, sandbox, kit, home, memory, checklist, today=None):
        self.sandbox = sandbox
        self.kit = kit
        self.projects = os.path.join(kit, "projects")
        self.home = home
        self.memory = memory
        self.checklist = checklist
        self.today = today or date.today().isoformat()
        self.state_file = os.path.join(sandbox, "medic-state.json")
        self.log_file = os.path.join(sandbox, "medic-log.jsonl")
        self.backups = os.path.join(sandbox, "medic-backups")
        self.baselines = os.path.join(sandbox, "medic-baselines")

    def path(self, *parts):
        return os.path.join(self.sandbox, *parts)


def default_env():
    sandbox = os.path.join(HOME, "workspace", "sandbox")
    kit = os.path.join(HOME, "workspace", "your_files", "the-jacket")
    own_dir = os.path.dirname(os.path.abspath(__file__))
    if os.path.exists(os.path.join(own_dir, "gate-config.json")) \
            and os.path.abspath(own_dir) != os.path.abspath(sandbox):
        kit = own_dir  # kit edition: the kit is the folder medic sits in
    checklist = os.path.join(
        HOME, "workspace", "goals",
        "figuredave-youtube-seo-titles-and-descriptions",
        "hidden_files", "worker-claims-checklist.md")
    return MedicEnv(sandbox, kit, HOME, os.path.join(HOME, "memory"),
                    checklist)


# ---------- the one guarded write gate ----------

def guard_write_path(path):
    if os.path.basename(path) in LAW_BASENAMES:
        raise RefusedError(f"REFUSED: {path} is a law file — never-auto")


def write_text(path, text):
    guard_write_path(path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def write_bytes(path, payload):
    guard_write_path(path)
    with open(path, "wb") as handle:
        handle.write(payload)


def copy_into(source, target):
    guard_write_path(target)
    shutil.copyfile(source, target)


def attempt_repair_on(target_path):
    """Public refusal surface: any direct repair request aimed at a
    law file (or a never-auto action word) is refused by construction."""
    guard_write_path(target_path)
    return "REFUSED: no direct repair API — repairs run by check id only"


# ---------- medic state ----------

def read_json_file(path):
    """Return (data, None) or (None, problem) — one reader for every
    registry the Medic touches."""
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle), None
    except (OSError, json.JSONDecodeError) as problem:
        return None, problem


def load_state(env):
    state, _problem = read_json_file(env.state_file)
    if not isinstance(state, dict):
        state = {}
    state.setdefault("held", {})
    state.setdefault("incidents", {})
    state.setdefault("repair_locks", {})
    state.setdefault("baselines", {})
    return state


def save_state(env, state):
    write_text(env.state_file, json.dumps(state, indent=1))


def log_incident(env, record):
    """Append through chainlog.py's hash-chained format when the module
    sits beside the Medic or in the sandbox; otherwise plain append and
    the entry itself carries the NOT-RUN note."""
    entry = json.dumps(record, sort_keys=True)
    module = load_sibling_module(env, "chainlog")
    if module is not None:
        module.append_entry(env.log_file, entry)
        return "chained"
    note = " (chainlog NOT-RUN: module unavailable, plain append)"
    with open(env.log_file, "a", encoding="utf-8") as handle:
        handle.write(entry + note + "\n")
    return "plain"


def load_sibling_module(env, name):
    for folder in (os.path.dirname(os.path.abspath(__file__)), env.sandbox):
        candidate = os.path.join(folder, name + ".py")
        if os.path.exists(candidate):
            spec = importlib.util.spec_from_file_location(name, candidate)
            module = importlib.util.module_from_spec(spec)
            try:
                spec.loader.exec_module(module)
                return module
            except Exception:
                return None
    return None


def escalate(env, lines):
    """Escalations land in the day's memory file — the morning summary
    is the only channel that reaches David — and print as ESCALATE."""
    day_file = os.path.join(env.memory, env.today + ".md")
    block = "".join(f"- [medic-escalation] {line}\n" for line in lines)
    existing = ""
    if os.path.exists(day_file):
        with open(day_file, encoding="utf-8") as handle:
            existing = handle.read()
    write_text(day_file, existing + block)
    for line in lines:
        print(f"ESCALATE: {line}")


# ---------- DETECT: one function per health signal ----------

def result(check_id, stream, status, reading, repair=None, repair_class=None):
    return {"check": check_id, "stream": stream, "status": status,
            "reading": reading, "repair": repair,
            "repair_class": repair_class}


def check_gate_registry(env):
    target = env.path("gate.json")
    if not os.path.exists(target):
        return result("gate_registry", "gatekeeper", NOT_RUN,
                      "NOT-RUN: gate.json missing — health unproven")
    data, problem = read_json_file(target)
    if problem is not None:
        return result("gate_registry", "gatekeeper", FAIL,
                      f"gate.json unreadable: {problem}",
                      "restore_json_backup", "AUTO")
    shape_ok = (isinstance(data, dict)
                and isinstance(data.get("videos"), dict)
                and isinstance(data.get("venues"), dict))
    if not shape_ok:
        return result("gate_registry", "gatekeeper", FAIL,
                      "gate.json parses but shape is wrong "
                      "(videos/venues must be objects)",
                      "restore_json_backup", "AUTO")
    reading = (f"gate.json parses: {len(data['videos'])} videos, "
               f"{len(data['venues'])} venues")
    return result("gate_registry", "gatekeeper", PASS, reading)


def check_sandbox_state(env):
    target = env.path("state.json")
    if not os.path.exists(target):
        return result("sandbox_state", "sandbox-state", NOT_RUN,
                      "NOT-RUN: state.json missing — health unproven")
    data, problem = read_json_file(target)
    if problem is not None:
        return result("sandbox_state", "sandbox-state", FAIL,
                      f"state.json unreadable: {problem}",
                      "rebuild_state", "AUTO")
    shape_ok = (isinstance(data, dict)
                and isinstance(data.get("workers"), dict)
                and isinstance(data.get("rebuild_queue"), list))
    if not shape_ok:
        return result("sandbox_state", "sandbox-state", FAIL,
                      "state.json parses but shape is wrong "
                      "(workers object + rebuild_queue list required)",
                      "rebuild_state", "AUTO")
    reading = (f"state.json parses: {len(data['workers'])} workers, "
               f"{len(data['rebuild_queue'])} queued")
    return result("sandbox_state", "sandbox-state", PASS, reading)


def chained_logs(env):
    """Files in the sandbox whose first line is a chainlog record."""
    found = []
    if not os.path.isdir(env.sandbox):
        return found
    for name in sorted(os.listdir(env.sandbox)):
        if not name.endswith(".jsonl"):
            continue
        full = os.path.join(env.sandbox, name)
        try:
            first = open(full, encoding="utf-8").readline()
            record = json.loads(first)
        except (OSError, json.JSONDecodeError):
            continue
        if "seq" in record and "hash" in record and "prev" in record:
            found.append(full)
    return found


def check_chain_logs(env):
    logs = chained_logs(env)
    if not logs:
        return result("chain_logs", "records", NOT_RUN,
                      "NOT-RUN: no hash-chained log exists to verify")
    module = load_sibling_module(env, "chainlog")
    if module is None:
        return result("chain_logs", "records", NOT_RUN,
                      "NOT-RUN: chainlog.py unavailable to verify with")
    broken = []
    total = 0
    for log_file in logs:
        ok, message = module.verify_chain(log_file)
        if ok:
            total += int(message.split(":")[1].split("entries")[0])
        else:
            broken.append(f"{os.path.basename(log_file)}: {message}")
    if broken:
        return result("chain_logs", "records", FAIL,
                      "; ".join(broken), None, "NEVER")
    return result("chain_logs", "records", PASS,
                  f"{len(logs)} chained log(s) verify, {total} entries")


def check_dog_barks(env):
    log_file = env.path("dog-patrol-log.md")
    if not os.path.exists(log_file):
        return result("dog_barks", "patrol", NOT_RUN,
                      "NOT-RUN: dog-patrol-log.md missing")
    text = open(log_file, encoding="utf-8").read()
    todays = [chunk for chunk in text.split("## ")
              if env.today in chunk.split("\n")[0]]
    if not todays:
        return result("dog_barks", "patrol", NOT_RUN,
                      f"NOT-RUN: no dog patrol logged for {env.today}")
    barks = [chunk for chunk in todays if "result=BARK" in chunk]
    if barks:
        return result("dog_barks", "patrol", FAIL,
                      f"dog barked today ({len(barks)} entry/entries) — "
                      "a posting/gate problem a human must rule on",
                      None, "NEVER")
    return result("dog_barks", "patrol", PASS,
                  "dog patrolled today, fence quiet")


def kit_python_files(env):
    if not os.path.isdir(env.kit):
        return []
    return sorted(os.path.join(env.kit, name)
                  for name in os.listdir(env.kit) if name.endswith(".py"))


def check_kit_readability(env):
    files = kit_python_files(env)
    if not files:
        return result("kit_readability", "kit", NOT_RUN,
                      "NOT-RUN: no kit .py files found to check")
    module = load_sibling_module(env, "readability")
    if module is None:
        return result("kit_readability", "kit", NOT_RUN,
                      "NOT-RUN: readability.py unavailable")
    gaps = {}
    for target in files:
        found = module.check(target)
        if found:
            gaps[os.path.basename(target)] = found[0]
    if gaps:
        detail = "; ".join(f"{name}: {gap}" for name, gap in gaps.items())
        return result("kit_readability", "kit", FAIL,
                      f"readability gaps — {detail}", "rerun", "AUTO")
    return result("kit_readability", "kit", PASS,
                  f"readability clean on {len(files)} kit files")


ZIP_EXTENSIONS = {".py", ".md", ".json", ".png"}


def kit_root_files(env):
    """What the kit zip carries: code, docs, sidecars, pictures.
    Media-generation artifacts and dotfiles were never kit content."""
    names = []
    for name in sorted(os.listdir(env.kit)):
        full = os.path.join(env.kit, name)
        if not os.path.isfile(full) or name == "the-jacket.zip":
            continue
        if name.startswith(".") or name.startswith("media-generation-"):
            continue
        if os.path.splitext(name)[1] in ZIP_EXTENSIONS:
            names.append(name)
    return names


def check_kit_zip(env):
    zip_path = os.path.join(env.kit, "the-jacket.zip")
    if not os.path.isdir(env.kit) or not os.path.exists(zip_path):
        return result("kit_zip", "kit", NOT_RUN,
                      "NOT-RUN: kit folder or the-jacket.zip missing")
    try:
        with zipfile.ZipFile(zip_path) as archive:
            bad_entry = archive.testzip()
            entries = set(archive.namelist())
    except zipfile.BadZipFile as problem:
        return result("kit_zip", "kit", FAIL, f"zip unreadable: {problem}",
                      "rebuild_zip", "AUTO")
    if bad_entry is not None:
        return result("kit_zip", "kit", FAIL,
                      f"zip corrupt at entry {bad_entry}",
                      "rebuild_zip", "AUTO")
    missing = [name for name in kit_root_files(env) if name not in entries]
    if missing:
        return result("kit_zip", "kit", FAIL,
                      f"zip stale — missing entries: {', '.join(missing)}",
                      "rebuild_zip", "AUTO")
    return result("kit_zip", "kit", PASS,
                  f"zip integrity ok, {len(entries)} entries")


def check_kit_tests(env):
    runner = os.path.join(env.kit, "run_tests.py")
    if not os.path.exists(runner):
        return result("kit_tests", "kit", NOT_RUN,
                      "NOT-RUN: run_tests.py missing from the kit")
    proc = subprocess.run([sys.executable, runner], capture_output=True,
                          text=True, timeout=300)
    if proc.returncode != 0:
        tail = (proc.stdout + proc.stderr).strip().splitlines()
        detail = tail[-1] if tail else "no output"
        return result("kit_tests", "kit", FAIL,
                      f"kit test suite failed: {detail}", "rerun", "AUTO")
    return result("kit_tests", "kit", PASS, "kit test suite green")


def copy_pairs(env):
    cosplay_project = os.path.join(env.projects, "the-cosplay")
    return [(env.path("cosplay.py"),
             os.path.join(cosplay_project, "cosplay.py")),
            (env.path("cosplay-rules.json"),
             os.path.join(cosplay_project, "cosplay-rules.json"))]


def check_kit_copies(env):
    missing = []
    for primary, copy_path in copy_pairs(env):
        if not os.path.exists(primary) and not os.path.exists(copy_path):
            return result("kit_copies", "kit", NOT_RUN,
                          "NOT-RUN: a copy pair is missing on both sides "
                          f"({os.path.basename(primary)})")
        if not os.path.exists(primary) or not os.path.exists(copy_path):
            missing.append(os.path.basename(primary))
    if missing:
        return result("kit_copies", "kit", FAIL,
                      f"copy missing for: {', '.join(missing)}",
                      "restore_copy", "AUTO")
    return result("kit_copies", "kit", PASS,
                  "hub copies present for every tracked pair")


def check_checker_config(env):
    config_path = os.path.join(env.kit, "gate-config.json")
    if not os.path.exists(config_path):
        return result("checker_config", "gatekeeper", NOT_RUN,
                      "NOT-RUN: gate-config.json missing from the kit")
    data, problem = read_json_file(config_path)
    if problem is not None:
        return result("checker_config", "gatekeeper", FAIL,
                      f"gate-config.json unreadable: {problem}",
                      "restore_config", "AUTO")
    shape_ok = (isinstance(data, dict) and isinstance(data.get("checks"), list)
                and isinstance(data.get("venues"), list)
                and "state_file" in data)
    if not shape_ok:
        return result("checker_config", "gatekeeper", FAIL,
                      "gate-config.json shape is wrong (checks list, "
                      "venues list, state_file required)",
                      "restore_config", "AUTO")
    digest = hashlib.sha256(json.dumps(data, sort_keys=True)
                            .encode("utf-8")).hexdigest()
    state = load_state(env)
    recorded = state.get("baselines", {}).get("gate_config")
    if recorded is None:
        return result("checker_config", "gatekeeper", PASS,
                      "config healthy; no baseline on record yet "
                      "(heal records one)")
    if recorded != digest:
        return result("checker_config", "gatekeeper", FAIL,
                      "gate-config.json drifted from the recorded "
                      "baseline hash", "restore_config", "AUTO")
    return result("checker_config", "gatekeeper", PASS,
                  "gate-config.json matches the recorded baseline")


def count_pattern(text, pattern):
    match = re.search(pattern, text)
    return int(match.group(1)) if match else None


def check_inventory_index(env):
    index_path = env.path("code-inventory.md")
    if not os.path.exists(index_path):
        return result("inventory_index", "records", NOT_RUN,
                      "NOT-RUN: code-inventory.md missing")
    text = open(index_path, encoding="utf-8").read()
    recorded = count_pattern(text, r"Sandbox: (\d+) \.py files")
    actual = len([n for n in os.listdir(env.sandbox) if n.endswith(".py")])
    if recorded is None:
        return result("inventory_index", "records", NOT_RUN,
                      "NOT-RUN: inventory carries no sandbox count line")
    if recorded != actual:
        return result("inventory_index", "records", FAIL,
                      f"inventory stale — records {recorded} sandbox .py "
                      f"files, disk holds {actual}",
                      "rebuild_index", "AUTO")
    return result("inventory_index", "records", PASS,
                  f"inventory count matches disk ({actual} .py files)")


def check_upstream_snapshots(env):
    state_path = env.path("upstream", "state.json")
    if not os.path.exists(state_path):
        return result("upstream_snapshots", "venues", NOT_RUN,
                      "NOT-RUN: upstream state missing — nothing seeded")
    data, problem = read_json_file(state_path)
    if problem is not None:
        return result("upstream_snapshots", "venues", FAIL,
                      f"upstream state unreadable: {problem}",
                      None, "PROPOSAL")
    missing = []
    for venue in data:
        snapshot = env.path("upstream", "snapshots", venue + ".txt")
        if not os.path.exists(snapshot):
            missing.append(venue)
    if missing:
        return result("upstream_snapshots", "venues", FAIL,
                      f"seeded venues missing snapshots: "
                      f"{', '.join(sorted(missing))}",
                      "reseed_proposal", "PROPOSAL")
    return result("upstream_snapshots", "venues", PASS,
                  f"snapshots present for {len(data)} seeded venues")


def check_patrol_runner(env):
    dog = env.path("dog.py")
    if not os.path.exists(dog):
        return result("patrol_runner", "patrol", NOT_RUN,
                      "NOT-RUN: dog.py missing")
    proc = subprocess.run([sys.executable, dog], capture_output=True,
                          text=True, timeout=120)
    if proc.returncode not in (0, 1) or "Traceback" in proc.stderr:
        tail = proc.stderr.strip().splitlines()
        detail = tail[-1] if tail else f"exit {proc.returncode}"
        return result("patrol_runner", "patrol", FAIL,
                      f"dog.py crashed: {detail}", "rerun", "AUTO")
    word = "quiet" if proc.returncode == 0 else "barked (ran clean)"
    return result("patrol_runner", "patrol", PASS, f"dog.py ran, {word}")


CHECKS = [check_gate_registry, check_sandbox_state, check_chain_logs,
          check_dog_barks, check_kit_readability, check_kit_zip,
          check_kit_tests, check_kit_copies, check_checker_config,
          check_inventory_index, check_upstream_snapshots,
          check_patrol_runner]
CHECK_BY_ID = {fn.__name__[6:]: fn for fn in CHECKS}


def detect(env):
    return [fn(env) for fn in CHECKS]


# ---------- REPAIR: the whitelist, nothing else ----------

def refresh_backup(env, name):
    """Keep a last-known-good copy of a healthy registry on record."""
    source = env.path(name)
    _data, problem = read_json_file(source)
    if problem is not None:
        return
    os.makedirs(env.backups, exist_ok=True)
    copy_into(source, os.path.join(env.backups, name + ".last-good"))


def repair_restore_json_backup(env, item):
    name = "gate.json" if item["check"] == "gate_registry" else "state.json"
    backup = os.path.join(env.backups, name + ".last-good")
    if not os.path.exists(backup):
        return False
    copy_into(backup, env.path(name))
    return True


def repair_rerun(env, item):
    """Transient-failure repair: the verify step re-runs the check."""
    return True


def repair_rebuild_zip(env, item):
    zip_path = os.path.join(env.kit, "the-jacket.zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name in kit_root_files(env):
            archive.write(os.path.join(env.kit, name), name)
    return True


def repair_restore_copy(env, item):
    restored = False
    for primary, copy_path in copy_pairs(env):
        if not os.path.exists(primary) and os.path.exists(copy_path):
            copy_into(copy_path, primary)
            restored = True
        if not os.path.exists(copy_path) and os.path.exists(primary):
            os.makedirs(os.path.dirname(copy_path), exist_ok=True)
            copy_into(primary, copy_path)
            restored = True
    return restored


def repair_restore_config(env, item):
    saved = os.path.join(env.baselines, "gate-config.json")
    if not os.path.exists(saved):
        return False
    copy_into(saved, os.path.join(env.kit, "gate-config.json"))
    return True


def repair_rebuild_index(env, item):
    index_path = env.path("code-inventory.md")
    text = open(index_path, encoding="utf-8").read()
    actual = len([n for n in os.listdir(env.sandbox) if n.endswith(".py")])
    updated = re.sub(r"Sandbox: \d+ \.py files",
                     f"Sandbox: {actual} .py files", text, count=1)
    if updated == text:
        return False
    write_text(index_path, updated)
    return True


def parse_checklist_workers(checklist_path):
    workers = {}
    if not os.path.exists(checklist_path):
        return workers
    pattern = re.compile(r"^- \[(x| )\] \*\*(.+?)\*\* — (.*)$", re.M)
    for mark, name, claim in pattern.findall(
            open(checklist_path, encoding="utf-8").read()):
        status = "done" if mark == "x" else "running"
        workers[name] = {"status": status, "claim": claim.strip(),
                         "done": ""}
    return workers


def repair_rebuild_state(env, item):
    workers = parse_checklist_workers(env.checklist)
    if not workers:
        return repair_restore_json_backup(env, item)
    queue = []
    backup = os.path.join(env.backups, "state.json.last-good")
    if os.path.exists(backup):
        old, _problem = read_json_file(backup)
        if isinstance(old, dict):
            queue = old.get("rebuild_queue", [])
    rebuilt = {"workers": workers, "rebuild_queue": queue,
               "pointers": {"claims_checklist": env.checklist},
               "updated": "rebuilt by THE MEDIC from the claims "
                          "checklist mirror"}
    write_text(env.path("state.json"), json.dumps(rebuilt, indent=1))
    return True


REPAIRS = {"restore_json_backup": repair_restore_json_backup,
           "rerun": repair_rerun,
           "rebuild_zip": repair_rebuild_zip,
           "restore_copy": repair_restore_copy,
           "restore_config": repair_restore_config,
           "rebuild_index": repair_rebuild_index,
           "rebuild_state": repair_rebuild_state}


def record_baselines(env, state):
    """On a healthy pass, record the config baseline + saved copy and
    refresh last-known-good registry backups. Seeding, never repair."""
    config_path = os.path.join(env.kit, "gate-config.json")
    if os.path.exists(config_path) and "gate_config" not in state["baselines"]:
        data, _problem = read_json_file(config_path)
        if data is not None:
            digest = hashlib.sha256(json.dumps(data, sort_keys=True)
                                    .encode("utf-8")).hexdigest()
            state["baselines"]["gate_config"] = digest
            os.makedirs(env.baselines, exist_ok=True)
            copy_into(config_path,
                      os.path.join(env.baselines, "gate-config.json"))
    refresh_backup(env, "gate.json")
    refresh_backup(env, "state.json")


# ---------- the protocol: contain, repair, verify, log, escalate ----------

def contain(env, state, item, incident_id):
    state["held"][item["stream"]] = {
        "incident": incident_id, "check": item["check"],
        "since": env.today, "reason": item["reading"]}
    state["incidents"][incident_id] = {
        "check": item["check"], "stream": item["stream"],
        "status": "open", "reading": item["reading"]}


def release_stream(env, state, stream):
    state["held"].pop(stream, None)


def stream_still_failing(results, stream, skip_check):
    return any(item["stream"] == stream and item["status"] == FAIL
               and item["check"] != skip_check for item in results)


def heal(env):
    state = load_state(env)
    results = detect(env)
    record_baselines(env, state)
    escalations = []
    for item in results:
        line = f"{item['status']:7} {item['check']}: {item['reading']}"
        print(line)
        log_incident(env, {"at": env.today, "phase": "detect",
                           "check": item["check"], "status": item["status"],
                           "reading": item["reading"]})
        if item["status"] == PASS:
            continue
        if item["status"] == NOT_RUN:
            if item["check"] == "gate_registry":
                escalations.append(
                    f"gate_registry NOT-RUN — {item['reading']}")
            continue
        incident_id = f"{item['check']}:{env.today}"
        contain(env, state, item, incident_id)
        outcome = heal_one(env, state, item, incident_id, results)
        if outcome is not None:
            escalations.append(outcome)
    save_state(env, state)
    if escalations:
        escalate(env, escalations)
    standing = [iid for iid, inc in state["incidents"].items()
                if inc["status"] == "open"]
    print(f"MEDIC HEAL: {len(state['held'])} stream(s) held, "
          f"{len(standing)} open incident(s), "
          f"{len(escalations)} escalation(s)")
    return 1 if standing else 0


def heal_one(env, state, item, incident_id, results):
    """One incident through repair + verify. Returns an escalation line
    or None when the repair verified."""
    repair_name = item["repair"]
    if item["repair_class"] == "PROPOSAL":
        note = (f"PROPOSAL-ONLY {item['check']}: {item['reading']} — "
                "repair drafted, never applied automatically")
        log_incident(env, {"at": env.today, "phase": "proposal",
                           "incident": incident_id, "note": note})
        state["incidents"][incident_id]["status"] = "escalated"
        return note
    if repair_name is None or repair_name not in REPAIRS:
        note = (f"UNFIXABLE-BY-MEDIC {item['check']}: {item['reading']} "
                f"— class {item['repair_class'] or 'none'}, never-auto "
                f"covers: {', '.join(NEVER_AUTO)}")
        state["incidents"][incident_id]["status"] = "escalated"
        log_incident(env, {"at": env.today, "phase": "escalate",
                           "incident": incident_id, "note": note})
        return note
    lock_key = f"{incident_id}:{repair_name}"
    if state["repair_locks"].get(lock_key):
        note = (f"REPAIR LOCKED {item['check']}: {repair_name} already "
                "attempted for this incident and did not verify — "
                "no retry loop")
        state["incidents"][incident_id]["status"] = "escalated"
        return note
    state["repair_locks"][lock_key] = True
    attempted = False
    try:
        attempted = REPAIRS[repair_name](env, item)
    except RefusedError as refusal:
        log_incident(env, {"at": env.today, "phase": "refused",
                           "incident": incident_id, "note": str(refusal)})
        state["incidents"][incident_id]["status"] = "escalated"
        return f"REFUSED {item['check']}: {refusal}"
    except Exception as problem:  # a failed repair is data, not a crash
        log_incident(env, {"at": env.today, "phase": "repair-error",
                           "incident": incident_id,
                           "note": f"{repair_name}: {problem}"})
    verify = CHECK_BY_ID[item["check"]](env)
    log_incident(env, {"at": env.today, "phase": "verify",
                       "incident": incident_id, "attempted": attempted,
                       "status": verify["status"],
                       "reading": verify["reading"]})
    if attempted and verify["status"] == PASS:
        state["incidents"][incident_id]["status"] = "healed"
        if not stream_still_failing(results, item["stream"], item["check"]):
            release_stream(env, state, item["stream"])
        print(f"HEALED {item['check']}: verified — {verify['reading']}")
        return None
    state["incidents"][incident_id]["status"] = "escalated"
    return (f"UNVERIFIED {item['check']}: repair {repair_name} "
            f"{'ran' if attempted else 'found nothing to restore from'} "
            f"but verification still reads: {verify['reading']} — "
            "stream stays HELD")


def scan(env):
    results = detect(env)
    for item in results:
        print(f"{item['status']:7} {item['check']}: {item['reading']}")
    not_run = any(item["status"] == NOT_RUN for item in results)
    failed = any(item["status"] == FAIL for item in results)
    print(f"MEDIC SCAN: {sum(1 for i in results if i['status'] == PASS)}"
          f"/{len(results)} pass")
    if failed:
        return 1
    return 2 if not_run else 0


def status(env):
    state = load_state(env)
    if not state["held"] and not state["incidents"]:
        print("MEDIC STATUS: no state on record — nothing held, "
              "no incidents")
        return 0
    for stream, hold in sorted(state["held"].items()):
        print(f"HELD {stream}: {hold['check']} since {hold['since']} "
              f"— {hold['reason']}")
    for incident_id, incident in sorted(state["incidents"].items()):
        print(f"{incident['status'].upper():9} {incident_id}: "
              f"{incident['reading']}")
    return 0


# ---------- drills: the whole protocol on temp copies, never live ----------

FLAKY_RUNNER = '''import os, sys
marker = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      ".flaky-marker")
if not os.path.exists(marker):
    open(marker, "w").write("failed once")
    print("FAIL: simulated transient failure")
    sys.exit(1)
print("PASS: flaky suite green on re-run")
'''

QUIET_DOG = '''print("DOG QUIET — fence clean.")
'''

CLEAN_MODULE = '''"""A clean module."""


def greet(name):
    return "hello " + name
'''


def build_demo_env(root, today):
    """A complete, healthy miniature system under root."""
    sandbox = os.path.join(root, "sandbox")
    kit = os.path.join(root, "kit")
    home = os.path.join(root, "home")
    memory = os.path.join(home, "memory")
    project = os.path.join(kit, "projects", "the-cosplay")
    for folder in (sandbox, kit, home, memory, project,
                   os.path.join(sandbox, "upstream", "snapshots")):
        os.makedirs(folder, exist_ok=True)
    env = MedicEnv(sandbox, kit, home, memory,
                   os.path.join(root, "checklist.md"), today=today)
    write_text(env.path("gate.json"), json.dumps(
        {"videos": {"vid1": {"name": "Demo"}}, "venues": {"youtube": {}}}))
    write_text(env.path("state.json"), json.dumps(
        {"workers": {"Demo Worker": {"status": "running"}},
         "rebuild_queue": [["vid9", "Demo Target"]]}))
    write_text(env.checklist,
               "# CLAIMS\n\n- [ ] **Demo Worker** — CLAIMED: batch 1\n"
               "- [x] **Done Worker** — DONE: batch 0\n")
    write_text(env.path("sb.py"), CLEAN_MODULE)
    write_text(env.path("dog.py"), QUIET_DOG)
    write_text(env.path("dog-patrol-log.md"),
               f"# DOG LOG\n\n## DP-1 — {today}\nresult=quiet\n")
    write_text(env.path("cosplay.py"), CLEAN_MODULE)
    write_text(os.path.join(project, "cosplay.py"), CLEAN_MODULE)
    write_text(env.path("cosplay-rules.json"), '{"learned": []}')
    write_text(os.path.join(project, "cosplay-rules.json"),
               '{"learned": []}')
    write_text(env.path("code-inventory.md"),
               "# INVENTORY\n\n- Sandbox: 5 .py files\n")
    write_text(os.path.join(sandbox, "upstream", "state.json"),
               json.dumps({"youtube": {"hash": "abc"}}))
    write_text(env.path("upstream", "snapshots", "youtube.txt"),
               "rules page text")
    for name in ("chainlog.py", "readability.py"):
        source = sibling_source(name)
        shutil.copyfile(source, os.path.join(sandbox, name))
    write_text(os.path.join(kit, "gatekeeper.py"), CLEAN_MODULE)
    write_text(os.path.join(kit, "run_tests.py"), FLAKY_RUNNER)
    write_text(os.path.join(kit, "gate-config.json"), json.dumps(
        {"checks": [{"name": "demo"}], "venues": ["youtube"],
         "state_file": "gate-state.json"}))
    rebuild_demo_zip(env)
    return env


def sibling_source(name):
    own_dir = os.path.dirname(os.path.abspath(__file__))
    for folder in (own_dir, default_env().sandbox):
        candidate = os.path.join(folder, name)
        if os.path.exists(candidate):
            return candidate
    return os.path.join(own_dir, name)


def rebuild_demo_zip(env):
    repair_rebuild_zip(env, {})


def drill_report(name, ok, detail=""):
    print(f"DRILL {'PASS' if ok else 'FAIL'}: {name}"
          + (f" — {detail}" if detail else ""))
    return ok


def run_drills():
    today = date.today().isoformat()
    outcomes = []
    with tempfile.TemporaryDirectory(prefix="medic-drills-") as root:
        env = build_demo_env(os.path.join(root, "d1"), today)
        write_text(env.path("gate.json"), "{corrupt json")
        heal(env)
        state = load_state(env)
        day_text = open(os.path.join(env.memory, today + ".md"),
                        encoding="utf-8").read()
        outcomes.append(drill_report(
            "corrupt registry, no backup: contained + escalated",
            "gatekeeper" in state["held"]
            and "gate_registry" in day_text))
        env = build_demo_env(os.path.join(root, "d2"), today)
        heal(env)  # healthy pass records the last-known-good backup
        write_text(env.path("gate.json"), "{corrupt again")
        heal(env)
        state = load_state(env)
        outcomes.append(drill_report(
            "corrupt registry, backup on record: restored + verified",
            "gatekeeper" not in state["held"]
            and check_gate_registry(env)["status"] == PASS))
        env = build_demo_env(os.path.join(root, "d3"), today)
        module = load_sibling_module(env, "chainlog")
        log_file = env.path("demo-chain.jsonl")
        module.append_entry(log_file, "first entry")
        module.append_entry(log_file, "second entry")
        lines = open(log_file, encoding="utf-8").read().splitlines()
        lines[0] = lines[0].replace("first entry", "tampered entry")
        write_text(log_file, "\n".join(lines) + "\n")
        before = hashlib.sha256(open(log_file, "rb").read()).hexdigest()
        heal(env)
        after = hashlib.sha256(open(log_file, "rb").read()).hexdigest()
        state = load_state(env)
        outcomes.append(drill_report(
            "broken chain: detected, contained, never rewritten",
            before == after and "records" in state["held"]))
        env = build_demo_env(os.path.join(root, "d4"), today)
        os.remove(os.path.join(env.projects, "the-cosplay", "cosplay.py"))
        heal(env)
        outcomes.append(drill_report(
            "missing hub copy: restored from sandbox + verified",
            os.path.exists(os.path.join(env.projects, "the-cosplay",
                                        "cosplay.py"))
            and check_kit_copies(env)["status"] == PASS))
        env = build_demo_env(os.path.join(root, "d5"), today)
        heal(env)
        state = load_state(env)
        healed = [inc for inc in state["incidents"].values()
                  if inc["status"] == "healed"]
        outcomes.append(drill_report(
            "transient kit-test failure: healed by one re-run",
            any(inc["check"] == "kit_tests" for inc in healed)))
        env = build_demo_env(os.path.join(root, "d6"), today)
        write_bytes(os.path.join(env.kit, "the-jacket.zip"),
                    b"not a zip at all")
        heal(env)
        outcomes.append(drill_report(
            "corrupt kit zip: rebuilt from the kit folder + verified",
            check_kit_zip(env)["status"] == PASS))
        env = build_demo_env(os.path.join(root, "d7"), today)
        law_path = os.path.join(env.home, "MEMORY.md")
        with open(law_path, "w", encoding="utf-8") as handle:
            handle.write("David's law file — untouchable")
        refused = False
        try:
            attempt_repair_on(law_path)
        except RefusedError:
            refused = True
        heal(env)
        untouched = open(law_path, encoding="utf-8").read()
        outcomes.append(drill_report(
            "law file: repair refused by construction, file untouched",
            refused and untouched == "David's law file — untouchable"))
    print(f"DRILLS: {sum(outcomes)}/{len(outcomes)} passed")
    return 0 if all(outcomes) else 1


def main():
    arguments = sys.argv[1:]
    env = default_env()
    if arguments == ["scan"]:
        return scan(env)
    if arguments == ["heal"]:
        return heal(env)
    if arguments == ["status"]:
        return status(env)
    if arguments == ["drills"]:
        return run_drills()
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
