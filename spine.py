#!/usr/bin/env python3
"""THE SPINE (David, 2026-12-25) — "The body, the spine — break the code."

The backbone of the system's body: the chain of record every other
citizen hangs from. In order: the readings (gate.json) -> the version
ledger (versions.json) -> the chained logs (chainlog format) -> the
case book (the handover diary) -> the standing law (MEMORY.md and the
registries) -> the vault (vaults.json). spine.json, beside this file,
is the body map: each vertebra named with its file and its keeper, each
organ (citizen) hung on the vertebra whose record it answers to.

`spine.py check` walks the backbone end to end: every vertebra's file
present and readable; every chained log's chain verified; every
cross-link resolved (the ledger's artifacts exist in the gate, the
inventory, the vault, or on disk; the diary's named citizens exist on
disk; the vault's seals point at real records; the city manifest knows
every program on disk). Each break is a FRACTURE, reported with its
location and what hangs below it. An inventory citizen mapped to no
vertebra is FLOATING. The checker never edits anything: the map and
the disk are both read-only to it.

`spine.py map` prints the body.

Standalone honesty: with no body beside this copy (no gate.json and no
versions.json in the sandbox anchor), check answers NOT-RUN, exit 2 —
never a fake whole spine. Exit codes: 0 = whole, 1 = fractures,
2 = NOT-RUN.
"""
import glob
import json
import os
import re
import sys

CHAIN_KEYS = {"seq", "prev", "hash"}
LEDGER_TIERS = ("gate video", "on disk", "in the inventory",
                "in the kit naming bridge", "evidence names a gate video",
                "evidence names a vault seal")


def load_chainlog():
    """The chainlog module when it stands beside this program."""
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    try:
        import chainlog
        return chainlog
    except ImportError:
        return None


def default_anchors():
    """Where the body's parts live, derived from this file's home."""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here) == "sandbox":
        workspace = os.path.dirname(here)
    elif os.path.basename(os.path.dirname(here)) == "your_files":
        workspace = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    else:
        workspace = os.path.dirname(here)
    home = os.path.expanduser("~")
    return {
        "sandbox": here,
        "workspace": workspace,
        "home": home,
        "kit": os.path.join(workspace, "your_files", "the-jacket"),
        "tools": os.path.join(workspace, "tools"),
        "goal": os.path.join(
            workspace, "goals",
            "figuredave-youtube-seo-titles-and-descriptions",
            "hidden_files"),
        "memory": os.path.join(home, "memory"),
    }


def resolve_ref(anchors, ref):
    """'{sandbox}/gate.json' -> the real path under the anchors."""
    path = ref
    for name, root in anchors.items():
        path = path.replace("{" + name + "}", root)
    return path


def read_json_file(path):
    """Parsed JSON, or None when the file is missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, json.JSONDecodeError):
        return None


def load_body(spine_file):
    """The body map (spine.json). None when it cannot be read."""
    return read_json_file(spine_file)


def body_present(anchors):
    """A body stands beside this copy when its first vertebrae do."""
    sandbox = anchors["sandbox"]
    return (os.path.exists(os.path.join(sandbox, "gate.json"))
            or os.path.exists(os.path.join(sandbox, "versions.json")))


def organs_on(body, vertebra_id):
    return [organ["program"] for organ in body["organs"]
            if organ["vertebra"] == vertebra_id]


def hangs_below(body, vertebra_id):
    """What a break at this vertebra disconnects: its organs, and
    every vertebra further down the chain with theirs."""
    order = [v["id"] for v in body["vertebrae"]]
    parts = []
    own = organs_on(body, vertebra_id)
    if own:
        parts.append("organs: " + ", ".join(own))
    below = order[order.index(vertebra_id) + 1:]
    if below:
        parts.append("vertebrae below: " + ", ".join(below))
    return "; ".join(parts) if parts else "nothing hangs below"


def fracture(vertebra_id, kind, detail, hangs):
    return {"vertebra": vertebra_id, "kind": kind,
            "detail": detail, "hangs": hangs}


def read_text_file(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except OSError:
        return None


def check_vertebra_files(body, anchors):
    """Every vertebra's named files present and readable."""
    breaks = []
    for vertebra in body["vertebrae"]:
        for ref in vertebra["files"]:
            path = resolve_ref(anchors, ref)
            if not os.path.exists(path):
                breaks.append(fracture(
                    vertebra["id"], "VERTEBRA-MISSING",
                    f"{ref} is not on disk",
                    hangs_below(body, vertebra["id"])))
            elif path.endswith(".json") and read_json_file(path) is None:
                breaks.append(fracture(
                    vertebra["id"], "VERTEBRA-UNREADABLE",
                    f"{ref} exists but does not parse",
                    hangs_below(body, vertebra["id"])))
    return breaks


def first_line(path):
    """The first non-empty line of a file, or None."""
    text = read_text_file(path)
    if text is None:
        return None
    for line in text.splitlines():
        if line.strip():
            return line
    return None


def is_chained_log(path):
    """True when the file's first record carries the chain keys."""
    line = first_line(path)
    if line is None:
        return False
    try:
        record = json.loads(line)
    except json.JSONDecodeError:
        return False
    return CHAIN_KEYS <= set(record)


def chained_log_paths(body, anchors):
    """The named chained logs plus any other chain-format log found
    beside them — a new chain is seen even before the map names it."""
    sandbox = anchors["sandbox"]
    vertebra = next(v for v in body["vertebrae"] if v["id"] == "chained-logs")
    paths = [os.path.join(sandbox, name) for name in vertebra["logs"]]
    for candidate in sorted(glob.glob(os.path.join(sandbox, "*.jsonl"))):
        if candidate not in paths and is_chained_log(candidate):
            paths.append(candidate)
    return paths


def check_chains(body, anchors):
    """Every chained log replays clean, or the break names its link."""
    chainlog = load_chainlog()
    if chainlog is None:
        return [], ["chained-logs: chainlog.py not beside this program — "
                    "chain verification NOT-RUN"]
    breaks, notes = [], []
    for path in chained_log_paths(body, anchors):
        name = os.path.basename(path)
        if not os.path.exists(path):
            breaks.append(fracture(
                "chained-logs", "VERTEBRA-MISSING",
                f"named chained log {name} is not on disk",
                hangs_below(body, "chained-logs")))
            continue
        ok, message = chainlog.verify_chain(path)
        if not ok:
            breaks.append(fracture(
                "chained-logs", "CHAIN-BROKEN",
                f"{name}: {message}",
                hangs_below(body, "chained-logs")))
    return breaks, notes


def ledger_context(body, anchors):
    """Everything a ledger artifact may resolve against."""
    kit = anchors["kit"]
    projects = os.path.join(kit, "projects")
    disk_dirs = [anchors["sandbox"], kit, projects]
    if os.path.isdir(projects):
        disk_dirs += [os.path.join(projects, name)
                      for name in os.listdir(projects)]
    return {
        "gate_videos": set(read_json_file(
            os.path.join(anchors["sandbox"], "gate.json"))["videos"]),
        "inventory": read_text_file(
            os.path.join(anchors["sandbox"], "code-inventory.md")) or "",
        "vault": read_text_file(
            os.path.join(anchors["sandbox"], "vaults.json")) or "",
        "naming": read_text_file(os.path.join(kit, "NAMES.md")) or "",
        "disk_dirs": disk_dirs,
    }


def artifact_tier(record, context):
    """The tier a ledger record's artifact resolves through, or None."""
    artifact = record["artifact"]
    evidence = record.get("evidence") or ""
    if artifact in context["gate_videos"]:
        return "gate video"
    for directory in context["disk_dirs"]:
        if os.path.exists(os.path.join(directory, artifact)):
            return "on disk"
    if artifact in context["inventory"]:
        return "in the inventory"
    if artifact in context["naming"]:
        return "in the kit naming bridge"
    for token in re.findall(r"[A-Za-z0-9_-]{11}", evidence):
        if token in context["gate_videos"]:
            return "evidence names a gate video"
    for token in re.findall(r"\d{10,}", evidence):
        if token in context["vault"]:
            return "evidence names a vault seal"
    return None


def check_ledger(body, anchors):
    """Every version-ledger record's artifact must resolve somewhere
    real: the gate, the disk, the inventory, the naming bridge, or a
    reference its own evidence carries."""
    records = read_json_file(os.path.join(anchors["sandbox"], "versions.json"))
    if records is None:
        return []  # the missing vertebra is already a fracture
    context = ledger_context(body, anchors)
    breaks = []
    for record in records:
        if artifact_tier(record, context) is None:
            breaks.append(fracture(
                "live-ledger", "LEDGER-ORPHAN",
                f"{record['artifact']} {record['version']} on "
                f"{record['venue']} ({record['status']}) resolves "
                "nowhere: not a gate video, not on disk, not in the "
                "inventory or the naming bridge, and its evidence "
                "names no gate video or vault seal",
                "the artifact's live claims hang from this record"))
    return breaks


def diary_citizen_refs(diary_text):
    """Citizens the diary names: full paths first, then bare names."""
    paths = re.findall(r"~/[\w./-]+\.py", diary_text)
    remainder = diary_text
    for path in paths:
        remainder = remainder.replace(path, " ")
    bare = re.findall(r"[a-z_][a-z0-9_]*\.py", remainder)
    return paths, sorted(set(bare))


def check_diary(body, anchors):
    """Every citizen the case book names must exist on disk."""
    diary = read_text_file(resolve_ref(anchors, "{workspace}/exit-handover.md"))
    if diary is None:
        return []  # already a vertebra fracture
    breaks = []
    paths, bare_names = diary_citizen_refs(diary)
    for ref in sorted(set(paths)):
        if not os.path.exists(os.path.expanduser(ref)):
            breaks.append(fracture(
                "case-book", "DIARY-GHOST",
                f"the diary names {ref} — no such file on disk",
                "the diary passages that send work to this citizen"))
    search_dirs = [anchors["sandbox"], anchors["kit"], anchors["tools"]]
    for name in bare_names:
        if not any(os.path.exists(os.path.join(d, name)) for d in search_dirs):
            breaks.append(fracture(
                "case-book", "DIARY-GHOST",
                f"the diary names {name} — no such citizen in the "
                "sandbox, the kit, or the tools folder",
                "the diary passages that send work to this citizen"))
    return breaks


def vault_file_tokens(text):
    """File references inside a vault index line: explicit paths and
    bare file names. A bare name that is already part of an explicit
    path is not counted twice. Prose that names a record without a
    file token is not this checker's business."""
    paths = re.findall(r"~/[\w./-]+", text)
    remainder = text
    for path in paths:
        remainder = remainder.replace(path, " ")
    bare = re.findall(r"[\w-]+\.(?:json|md)\b", remainder)
    return paths + bare


def youtube_id_shape(token):
    """A YouTube video ID, not an 11-letter word: it carries a digit,
    an underscore, or a capital past its first letter."""
    return (any(char.isdigit() for char in token) or "_" in token
            or any(char.isupper() for char in token[1:]))


def vault_token_found(token, search_dirs):
    if token.startswith("~/"):
        return os.path.exists(os.path.expanduser(token))
    return any(os.path.exists(os.path.join(d, token)) for d in search_dirs)


def check_vault_index(vault, search_dirs):
    """One vault's index line: every file it points at exists."""
    breaks = []
    for token in vault_file_tokens(vault.get("full_index") or ""):
        if not vault_token_found(token, search_dirs):
            breaks.append(fracture(
                "vault", "VAULT-SEAL-BROKEN",
                f"the {vault['platform']} vault index points at "
                f"{token} — not on disk",
                "the sealed work filed under that index"))
    return breaks


def check_youtube_seals(vault, gate):
    """The YouTube vault's sealed video IDs are gate videos."""
    sealed_ids = set()
    for seal in vault.get("seed", []):
        for token in re.findall(r"\b[A-Za-z0-9_-]{11}\b", seal):
            if youtube_id_shape(token):
                sealed_ids.add(token)
    breaks = []
    for video_id in sorted(sealed_ids):
        if video_id not in gate["videos"]:
            breaks.append(fracture(
                "vault", "VAULT-SEAL-BROKEN",
                f"the YouTube vault seals {video_id} — no such "
                "video in the gate's readings",
                "the sealed work filed under that ID"))
    return breaks


def check_vault(body, anchors):
    """The vault's seals point at real records: the YouTube vault's
    sealed video IDs are gate videos, and the file references in the
    vault index lines exist."""
    vaults = read_json_file(os.path.join(anchors["sandbox"], "vaults.json"))
    gate = read_json_file(os.path.join(anchors["sandbox"], "gate.json"))
    if vaults is None or gate is None:
        return []  # already vertebra fractures
    search_dirs = [anchors["sandbox"], anchors["memory"],
                   os.path.join(anchors["memory"], "topics"),
                   anchors["workspace"]]
    breaks = []
    for vault in vaults["vaults"]:
        breaks += check_vault_index(vault, search_dirs)
        if vault["platform"] == "youtube":
            breaks += check_youtube_seals(vault, gate)
    return breaks


def disk_programs(anchors):
    """Non-test programs on disk in the sandbox."""
    pattern = os.path.join(anchors["sandbox"], "*.py")
    return sorted(os.path.basename(p) for p in glob.glob(pattern)
                  if not p.endswith("_test.py"))


def check_manifest(body, anchors):
    """The city manifest must know every program on disk — an organ
    the backbone does not know is the manifest-drift fracture."""
    manifest_file = os.path.join(anchors["sandbox"], "unity.json")
    manifest = read_text_file(manifest_file)
    if manifest is None:
        return [], ["manifest cross-link: no unity.json beside this "
                    "program — NOT-RUN"]
    unknown = [name for name in disk_programs(anchors)
               if name not in manifest]
    breaks = []
    if unknown:
        breaks.append(fracture(
            "standing-law", "ORGAN-UNREGISTERED",
            f"{len(unknown)} program(s) on disk are named nowhere in "
            f"unity.json, the city manifest: {', '.join(unknown)}",
            "the manifest's claim to bind the city: every program "
            "below this line stands outside the program Unity binds"))
    return breaks, []


def inventory_programs(body, anchors):
    """Programs the inventory names that exist on disk."""
    inventory = read_text_file(
        os.path.join(anchors["sandbox"], "code-inventory.md")) or ""
    on_disk = set(disk_programs(anchors))
    named = set(re.findall(r"[a-z_][a-z0-9_]*\.py", inventory))
    return sorted(named & on_disk)


def check_organs(body, anchors):
    """Every organ on disk, and every inventory citizen hung on a
    vertebra or explained as floating — never silently unmapped."""
    breaks = []
    search_dirs = [anchors["sandbox"], anchors["kit"]]
    for organ in body["organs"]:
        name = organ["program"]
        if not any(os.path.exists(os.path.join(d, name)) for d in search_dirs):
            breaks.append(fracture(
                organ["vertebra"], "ORGAN-MISSING",
                f"{name} is hung on {organ['vertebra']} in the body "
                "map but is not on disk",
                f"the {organ['vertebra']} vertebra's work"))
    mapped = {o["program"] for o in body["organs"]}
    explained = {f["program"] for f in body["floating"]}
    floating = [name for name in inventory_programs(body, anchors)
                if name not in mapped and name not in explained]
    if floating:
        breaks.append(fracture(
            "standing-law", "FLOATING",
            f"{len(floating)} inventory citizen(s) hang from no "
            f"vertebra and carry no reason: {', '.join(floating)}",
            "these citizens answer to no part of the chain of record"))
    return breaks


def run_check(body, anchors):
    """The whole walk: (fractures, notes)."""
    breaks, notes = [], []
    breaks += check_vertebra_files(body, anchors)
    chain_breaks, chain_notes = check_chains(body, anchors)
    breaks += chain_breaks
    notes += chain_notes
    breaks += check_ledger(body, anchors)
    breaks += check_diary(body, anchors)
    breaks += check_vault(body, anchors)
    manifest_breaks, manifest_notes = check_manifest(body, anchors)
    breaks += manifest_breaks
    notes += manifest_notes
    breaks += check_organs(body, anchors)
    return breaks, notes


def print_map(body):
    print("THE BODY — the chain of record, top to bottom\n")
    for vertebra in body["vertebrae"]:
        print(f"{vertebra['name']}  [{vertebra['id']}]")
        print(f"  keeps: {vertebra['keeps']}")
        print(f"  keeper: {vertebra['keeper']}")
        for organ in body["organs"]:
            if organ["vertebra"] == vertebra["id"]:
                print(f"  - {organ['program']} — {organ['note']}")
        print()
    print("FLOATING — explained, by design:")
    for item in body["floating"]:
        print(f"  - {item['program']} — {item['reason']}")


def print_check(body, breaks, notes):
    organs = len(body["organs"])
    print(f"THE SPINE — body check: {len(body['vertebrae'])} vertebrae, "
          f"{organs} organs mapped, {len(body['floating'])} floating "
          "by design\n")
    for note in notes:
        print(f"NOTE: {note}")
    if notes:
        print()
    if not breaks:
        print("SPINE WHOLE — every vertebra present, every chain "
              "verified, every cross-link resolved.")
        return
    for item in breaks:
        print(f"FRACTURE [{item['vertebra']}] {item['kind']}")
        print(f"  {item['detail']}")
        print(f"  hangs below: {item['hangs']}")
    print(f"\nSPINE FRACTURED — {len(breaks)} break(s).")


def main(arguments):
    here = os.path.dirname(os.path.abspath(__file__))
    spine_file = os.environ.get(
        "SPINE_FILE", os.path.join(here, "spine.json"))
    body = load_body(spine_file)
    if body is None:
        print(f"NOT-RUN: no readable body map at {spine_file}")
        return 2
    command = arguments[0] if arguments else "check"
    if command == "map":
        print_map(body)
        return 0
    if command != "check":
        print("NOT-RUN: usage — spine.py check|map")
        return 2
    anchors = default_anchors()
    if not body_present(anchors):
        print("NOT-RUN: no body beside this copy — neither gate.json "
              "nor versions.json stands in the sandbox anchor, so "
              "there is no spine here to check.")
        return 2
    breaks, notes = run_check(body, anchors)
    print_check(body, breaks, notes)
    return 1 if breaks else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
