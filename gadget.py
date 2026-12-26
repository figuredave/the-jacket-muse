#!/usr/bin/env python3
"""PROJECT INSPECTOR GADGET (David, 2026-12-25) — the inspector with a
tool for everything. The Eye sees the whole body at a glance; the
Gadget puts ONE thing on the table and goes over it with every
applicable tool. It extends the right probe for the thing's kind —
every probe is an existing citizen or registry invoked, never
re-implemented here.

Kinds and their probes live in gadget.json (the probe registry):
  program — compiles, suite, readability, rider state, spine
    placement, adapter boundaries, titan marks, trust streak.
  video   — the gate record (both readings at the source), the quote
    scan state, posted venues against the venue rules on record,
    version-ledger entries, neverlost membership.
  release — zip integrity, ledger records, proof-shot presence,
    the Updater's survey state.
  post    — the vault seal, the gate link and canpost history of the
    video it carries, breadcrumb presence.

THE EXTENSIBILITY LAW: a new kind joins by registering probes that
already exist as citizens; the Gadget grows arms, never organs. It
INSPECTS, it does not fix — every finding names its owner, and fixes
route to the owning citizen.

THE HONESTY LAW: a probe that cannot run reports NOT-RUN with its
reason, never silence. An inspection with silent gaps is a failed
inspection, so the verdict line is NOT-RUN whenever a probe could
not run and nothing worse was found.

Exit codes: 0 = SOUND, 1 = FINDINGS, 2 = NOT-RUN / refused / usage.
Run: gadget.py inspect <thing>
     gadget.py probes
"""
import json
import os
import re
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REGISTRY_PATH = os.path.join(HERE, "gadget.json")
VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
RELEASE_TAG = re.compile(r"^v\d+\.\d+$")
TOOL_TIMEOUT = 300
MUSTER_TIMEOUT = 900


def load_json(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def load_registry():
    return load_json(REGISTRY_PATH)


def default_home():
    return os.environ.get("GADGET_HOME", HERE)


def default_kit(home):
    env_kit = os.environ.get("GADGET_KIT")
    if env_kit:
        return env_kit
    if os.path.isfile(os.path.join(home, "the-jacket.zip")):
        return home
    return os.path.join(home, "..", "your_files", "the-jacket")


def run_tool(home, script, args, timeout=TOOL_TIMEOUT):
    path = os.path.join(home, script)
    if not os.path.isfile(path):
        return None
    try:
        done = subprocess.run(
            [sys.executable, path] + args,
            capture_output=True, text=True, timeout=timeout, cwd=home)
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.returncode, done.stdout + done.stderr


def outcome(probe, status, detail, ref="", owner="", severity=0):
    return {"probe": probe, "status": status, "detail": detail,
            "ref": ref, "owner": owner, "severity": severity}


def finding(probe, detail, owner, severity, ref=""):
    return outcome(probe, "FINDING", detail, ref, owner, severity)


def not_run(probe, reason):
    return outcome(probe, "NOT-RUN", reason)


def sound(probe, detail, ref=""):
    return outcome(probe, "ok", detail, ref)


def program_path(thing, home, kit):
    for folder in (home, kit):
        candidate = os.path.join(folder, thing)
        if os.path.isfile(candidate):
            return candidate
    return None


def gate_videos(home):
    gate = load_json(os.path.join(home, "gate.json"))
    if not gate:
        return {}
    return gate.get("videos", {})


def vault_hits(thing, home):
    vaults = load_json(os.path.join(home, "vaults.json"))
    if not vaults:
        return []
    hits = []
    for vault in vaults.get("vaults", []):
        entries = vault.get("seed", []) + vault.get("full_index", [])
        for entry in entries:
            if thing in str(entry):
                hits.append((vault.get("platform", "?"), str(entry)))
    return hits


def detect_kind(thing, home, kit):
    if RELEASE_TAG.match(thing):
        return "release", {}
    if thing.endswith(".py"):
        path = program_path(thing, home, kit)
        if path:
            return "program", {"path": path}
    if thing in gate_videos(home):
        return "video", {}
    hits = vault_hits(thing, home)
    if hits:
        return "post", {"hits": hits}
    return None, {}


# ---------------- program probes ----------------

def probe_compiles(ctx):
    path = ctx["info"]["path"]
    try:
        source = open(path, encoding="utf-8").read()
        compile(source, path, "exec")
    except SyntaxError as problem:
        return finding("compiles", f"does not compile: {problem}",
                       "the program's own crew", 3, path)
    except OSError as problem:
        return not_run("compiles", f"program unreadable: {problem}")
    return sound("compiles", "compiles clean", path)


def probe_suite(ctx):
    path = ctx["info"]["path"]
    stem = os.path.basename(path)[:-3]
    suite = os.path.join(os.path.dirname(path), stem + "_test.py")
    if not os.path.isfile(suite):
        return finding("suite", "no test suite on record",
                       "the program's own crew", 2, path)
    ran = run_tool(os.path.dirname(path), os.path.basename(suite), [])
    if ran is None:
        return not_run("suite", "the suite could not be run")
    code, text = ran
    if code != 0:
        tail = text.strip().splitlines()[-1] if text.strip() else ""
        return finding("suite", f"suite fails (exit {code}): {tail}",
                       "the program's own crew", 3, suite)
    return sound("suite", "suite passes", suite)


def probe_readability(ctx):
    path = ctx["info"]["path"]
    ran = run_tool(ctx["home"], "readability.py", [path])
    if ran is None:
        return not_run("readability", "readability.py not on hand")
    code, text = ran
    first = text.strip().splitlines()[0] if text.strip() else ""
    if code != 0:
        return finding("readability", first or "readability gaps",
                       "the program's own crew", 2, "readability.py")
    return sound("readability", first or "CLEAN", "readability.py")


def probe_rider(ctx):
    name = os.path.basename(ctx["info"]["path"])
    ran = run_tool(ctx["home"], "rider.py", ["show", name])
    if ran is None:
        return not_run("rider", "rider.py not on hand")
    text = ran[1]
    if "NO RIDER" in text:
        return finding("rider", "carries NO RIDER — plays without "
                       "knowing its stake", "the rider crew", 1,
                       "rider.py audit")
    if "STAKE" in text:
        return sound("rider", "rider COMPLETE and attached", "rider.py")
    return not_run("rider", "rider.py answered in an unreadable shape")


def probe_spine(ctx):
    name = os.path.basename(ctx["info"]["path"])
    spine = load_json(os.path.join(ctx["home"], "spine.json"))
    if spine is None:
        return not_run("spine", "spine.json unreadable")
    for organ in spine.get("organs", []):
        if organ.get("program") == name:
            return sound("spine", "organ on the "
                         + str(organ.get("vertebra", "?")) + " vertebra",
                         "spine.json")
    for floater in spine.get("floating", []):
        if floater.get("program") == name:
            return finding("spine", "FLOATING: "
                           + str(floater.get("reason", "")),
                           "the spine crew", 1, "spine.json")
    return finding("spine", "no spine placement on record",
                   "the spine crew", 1, "spine.json")


def probe_adapter(ctx):
    name = os.path.basename(ctx["info"]["path"])
    adapter = load_json(os.path.join(ctx["home"], "adapter.json"))
    if adapter is None:
        return not_run("adapter", "adapter.json unreadable")
    hits = [edge.get("id", "?") for edge in adapter.get("boundaries", [])
            if name in json.dumps(edge)]
    if hits:
        return sound("adapter", "sits on boundaries: " + ", ".join(hits),
                     "adapter.json")
    return sound("adapter", "sits on no registered boundary",
                 "adapter.json")


def probe_titans(ctx):
    name = os.path.basename(ctx["info"]["path"])
    roll = load_json(os.path.join(ctx["home"], "titans.json"))
    if roll is None:
        return not_run("titans", "titans.json unreadable")
    titan = next((t for t in roll if t.get("program") == name), None)
    if titan is None:
        return sound("titans", "not on the titans roll", "titans.json")
    ran = run_tool(ctx["home"], "titans.py", ["muster"], MUSTER_TIMEOUT)
    if ran is None:
        return not_run("titans", "the muster could not be run")
    for line in ran[1].splitlines():
        if name in line and ("RISEN" in line or "DOWN" in line):
            if "RISEN" in line:
                return sound("titans", line.strip(), "titans.py muster")
            return finding("titans", line.strip(), "the titan's crew",
                           3, "titans.py muster")
    return not_run("titans", "the muster named no line for this titan")


def probe_trust(ctx):
    stem = os.path.basename(ctx["info"]["path"])[:-3]
    ledger = load_json(os.path.join(ctx["home"], "trustledger.json"))
    if ledger is None:
        return not_run("trust", "trustledger.json unreadable")
    streams = ledger.get("streams", {})
    match = next((key for key in streams
                  if key == stem or key.startswith(stem + "-")
                  or key.startswith(stem)), None)
    if match is None:
        return not_run("trust", "no trust stream on record for it")
    record = streams[match]
    detail = (f"stream {match}: streak {record.get('streak')} "
              f"(best {record.get('best')})")
    return sound("trust", detail, "trustledger.json")


# ---------------- video probes ----------------

def gate_record(ctx):
    ran = run_tool(ctx["home"], "gate.py", ["check", ctx["thing"]])
    if ran is None:
        return None
    try:
        return json.loads(ran[1].strip().splitlines()[-1])
    except (ValueError, IndexError):
        return None


def probe_gate_record(ctx):
    record = gate_record(ctx)
    if record is None:
        return not_run("gate-record", "gate.py check gave no reading")
    detail = (f"status {record.get('status')} — desc_check "
              f"{record.get('desc_check')}, studio_ai "
              f"{record.get('studio_ai')}")
    missing = record.get("missing", [])
    if missing:
        return finding("gate-record", detail + "; missing readings: "
                       + ", ".join(missing), "the gatekeeper", 3,
                       "gate.py check")
    return sound("gate-record", detail, "gate.py check")


def probe_quotes(ctx):
    record = gate_videos(ctx["home"]).get(ctx["thing"], {})
    title = record.get("quotes_title")
    cover = record.get("quotes_cover")
    if title and cover:
        return sound("quotes", "done signal on title AND cover",
                     "gate.json")
    return finding("quotes", f"quote scan incomplete — title {title}, "
                   f"cover {cover}", "the thumbnail crew", 1, "gate.json")


def probe_venues(ctx):
    gate = load_json(os.path.join(ctx["home"], "gate.json"))
    if gate is None:
        return not_run("venues", "gate.json unreadable")
    record = gate.get("videos", {}).get(ctx["thing"], {})
    venues = gate.get("venues", {})
    results = []
    for post in record.get("posted", []):
        venue = post.get("venue", "?")
        rules = venues.get(venue, {}).get("rules_read")
        if rules:
            results.append(sound("venues", f"{venue}: rules on record "
                                 f"(read {rules})", "gate.json"))
        else:
            results.append(finding(
                "venues", f"posted to {venue} with NO venue rules on "
                "record", "the gatekeeper", 3, "gate.json"))
    if not results:
        return sound("venues", "no posts on record", "gate.json")
    return results


def ledger_records(home, artifact):
    records = load_json(os.path.join(home, "versions.json"))
    if records is None:
        return None
    return [r for r in records if artifact in json.dumps(r)]


def probe_video_ledger(ctx):
    records = ledger_records(ctx["home"], ctx["thing"])
    if records is None:
        return not_run("video-ledger", "versions.json unreadable")
    if not records:
        return finding("video-ledger", "no version-ledger entries",
                       "the version ledger crew", 1, "versions.json")
    return sound("video-ledger", f"{len(records)} ledger record(s)",
                 "versions.json")


def probe_neverlost(ctx):
    path = os.path.join(ctx["home"], "neverlost.jsonl")
    try:
        text = open(path, encoding="utf-8").read()
    except OSError:
        return not_run("neverlost", "neverlost.jsonl unreadable")
    if ctx["thing"] in text:
        return finding("neverlost", "named in the loss registry — "
                       "a loss was recorded for this thing",
                       "the keeper crew", 2, "neverlost.jsonl")
    return sound("neverlost", "not in the loss registry",
                 "neverlost.jsonl")


# ---------------- release probes ----------------

def probe_release_ledger(ctx):
    artifact = ctx["registry"].get("release_artifact", "the-jacket-muse")
    all_records = ledger_records(ctx["home"], artifact)
    if all_records is None:
        return not_run("release-ledger", "versions.json unreadable")
    records = [r for r in all_records if r.get("version") == ctx["thing"]]
    if not records:
        return finding("release-ledger", f"no ledger records for "
                       f"{artifact} {ctx['thing']}", "the version "
                       "ledger crew", 3, "versions.json")
    lines = [f"{r.get('venue')}: {r.get('status')}" for r in records]
    live = any(r.get("status") == "live" for r in records)
    if live:
        return sound("release-ledger", "; ".join(lines), "versions.json")
    return finding("release-ledger", "no live record: " + "; ".join(lines),
                   "the version ledger crew", 2, "versions.json")


def probe_zip(ctx):
    zip_path = os.path.join(ctx["kit"], "the-jacket.zip")
    if not os.path.isfile(zip_path):
        return not_run("zip", "the-jacket.zip not on hand")
    try:
        with zipfile.ZipFile(zip_path) as archive:
            bad = archive.testzip()
            count = len(archive.namelist())
    except zipfile.BadZipFile as problem:
        return finding("zip", f"zip unreadable: {problem}",
                       "the updater crew", 3, zip_path)
    if bad:
        return finding("zip", f"corrupt entry: {bad}",
                       "the updater crew", 3, zip_path)
    return sound("zip", f"zip integrity clean, {count} entries", zip_path)


def probe_proof(ctx):
    artifact = ctx["registry"].get("release_artifact", "the-jacket-muse")
    shots = os.path.join(ctx["kit"], "proof-shots")
    name = f"release-{artifact}-{ctx['thing']}.png"
    if os.path.isfile(os.path.join(shots, name)):
        return sound("proof", "proof shot on record: " + name, shots)
    return finding("proof", "no proof shot on record for this release",
                   "the keeper crew", 1, shots)


def probe_survey(ctx):
    ran = run_tool(ctx["home"], "updater.py", ["survey"])
    if ran is None:
        return not_run("survey", "updater.py survey could not be run")
    artifact = ctx["registry"].get("release_artifact", "the-jacket-muse")
    for line in ran[1].splitlines():
        if artifact in line:
            return sound("survey", line.strip(), "updater.py survey")
    return not_run("survey", "the survey named no line for the kit")


# ---------------- post probes ----------------

def probe_seal(ctx):
    hits = ctx["info"]["hits"]
    platform, entry = hits[0]
    detail = f"sealed in the {platform} vault: {entry[:120]}"
    if len(hits) > 1:
        detail += f" (+{len(hits) - 1} more entries)"
    return sound("seal", detail, "vaults.json")


def linked_video(ctx):
    gate = load_json(os.path.join(ctx["home"], "gate.json"))
    if not gate:
        return None
    for video_id, record in gate.get("videos", {}).items():
        for post in record.get("posted", []):
            if ctx["thing"] in str(post.get("url", "")):
                return video_id
    return None


def probe_gate_link(ctx):
    video_id = linked_video(ctx)
    if video_id is None:
        return not_run("gate-link", "no gate record links this post "
                       "to a video")
    sub = dict(ctx, thing=video_id)
    record = gate_record(sub)
    if record is None:
        return not_run("gate-link", "gate.py check gave no reading")
    return sound("gate-link", f"carries video {video_id} — gate status "
                 f"{record.get('status')}", "gate.py check")


def probe_breadcrumb(ctx):
    platform, entry = ctx["info"]["hits"][0]
    if "youtu" in entry or "youtube.com" in entry:
        return sound("breadcrumb", "the vault entry itself carries the "
                     "trail home", "vaults.json")
    return finding("breadcrumb", "breadcrumb not evidenced in the local "
                   "record — the trail home rides in a comment the "
                   "vault entry does not carry", "the sharing crew", 1,
                   "vaults.json")


PROBE_FUNCS = {
    "compiles": probe_compiles, "suite": probe_suite,
    "readability": probe_readability, "rider": probe_rider,
    "spine": probe_spine, "adapter": probe_adapter,
    "titans": probe_titans, "trust": probe_trust,
    "gate-record": probe_gate_record, "quotes": probe_quotes,
    "venues": probe_venues, "video-ledger": probe_video_ledger,
    "neverlost": probe_neverlost,
    "release-ledger": probe_release_ledger, "zip": probe_zip,
    "proof": probe_proof, "survey": probe_survey,
    "seal": probe_seal, "gate-link": probe_gate_link,
    "breadcrumb": probe_breadcrumb,
}


def run_probes(ctx):
    names = ctx["registry"]["kinds"][ctx["kind"]]["probes"]
    results = []
    for name in names:
        func = PROBE_FUNCS.get(name)
        if func is None:
            results.append(not_run(name, "registered but no such probe"))
            continue
        produced = func(ctx)
        results.extend(produced if isinstance(produced, list)
                       else [produced])
    return results


def verdict_line(results):
    finds = [r for r in results if r["status"] == "FINDING"]
    gaps = [r for r in results if r["status"] == "NOT-RUN"]
    if finds:
        worst = max(finds, key=lambda r: r["severity"])
        return ("FINDINGS", len(finds),
                f"worst: {worst['probe']} — {worst['detail']}", 1)
    if gaps:
        names = ", ".join(r["probe"] for r in gaps)
        return ("NOT-RUN", 0, f"probes that could not run: {names}", 2)
    return ("SOUND", 0, "every applicable probe ran clean", 0)


def inspect_thing(thing, home, kit, registry):
    kind, info = detect_kind(thing, home, kit)
    if kind is None:
        print(f"REFUSED: {thing!r} is not a program, video, release, "
              "or vaulted post on record — nothing to inspect.")
        return 2
    ctx = {"thing": thing, "kind": kind, "info": info, "home": home,
           "kit": kit, "registry": registry}
    results = run_probes(ctx)
    print(f"INSPECTOR GADGET — {thing} ({kind})")
    for r in results:
        line = f"  [{r['probe']}] {r['status']}: {r['detail']}"
        if r["ref"]:
            line += f" ({r['ref']})"
        if r["owner"]:
            line += f" [owner: {r['owner']}]"
        print(line)
    word, count, tail, code = verdict_line(results)
    if word == "FINDINGS":
        print(f"VERDICT: FINDINGS ({count}) — {tail}")
    else:
        print(f"VERDICT: {word} — {tail}")
    return code


def print_probes(registry):
    print("PROJECT INSPECTOR GADGET — the probe registry")
    print("rule: " + registry.get("rule", ""))
    for kind, spec in registry.get("kinds", {}).items():
        print(f"{kind}: detected as {spec.get('detect', '?')}")
        for name in spec.get("probes", []):
            owner = registry.get("owners", {}).get(name, "")
            print(f"  - {name}" + (f" (findings owned by {owner})"
                                   if owner else ""))


def main(argv):
    registry = load_registry()
    if registry is None:
        print("NOT-RUN: gadget.json (the probe registry) is unreadable")
        return 2
    if len(argv) == 2 and argv[1] == "probes":
        print_probes(registry)
        return 0
    if len(argv) == 3 and argv[1] == "inspect":
        home = default_home()
        return inspect_thing(argv[2], home, default_kit(home), registry)
    print("NOT-RUN: usage — gadget.py inspect <thing> | probes")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
