#!/usr/bin/env python3
"""THE ADAPTER — adapter.py
(built 2026-12-25, David's order: "and adapter.")

The boundary citizen. Wherever two parts of this system — or the
system and a platform — speak different formats or different rules,
an adapter stands between them so neither side has to change: one
side's output becomes the other's input, translated. This program
keeps the registry of those boundaries and audits the translations.

THE REGISTRY (adapter.json, beside this file) names every live
boundary: the two sides, what crosses, the translation, the fields
side A produces and the home each one has on side B, a probe that
tests the translation on the data both sides hold right now — and
THE LOSS LINE: what the translation cannot carry. Every adapter
loses something. An entry claiming its translation is lossless is
lying, and the registry refuses it at load, in words.

Commands:
  adapter.py seed     write adapter.json from the seeded boundaries
                      (refuses to overwrite an existing registry)
  adapter.py list     every registered boundary, one line each
  adapter.py check    test every translation on current data:
                      fields on side A with no home on side B are
                      DROPPED IN TRANSLATION, counted per boundary;
                      sides that disagree right now are DRIFT, with
                      the disagreeing items named
  adapter.py losses   the loss ledger: every boundary's declared
                      loss line beside its measured drops
Exit codes: 0 = clean; 1 = drops, drift, or refused entries present;
2 = NOT-RUN / usage.
Homes: ADAPTER_HOME overrides the registry directory (default:
beside this file); ADAPTER_KIT_DIR overrides the kit directory the
kit<->sandbox boundary probes (default ~/workspace/your_files/
the-jacket).
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("ADAPTER_HOME") or HERE
REGISTRY = os.path.join(HOME, "adapter.json")
KIT_DIR = os.environ.get("ADAPTER_KIT_DIR") or os.path.expanduser(
    "~/workspace/your_files/the-jacket")
CHECKLIST = os.path.expanduser(
    "~/workspace/goals/figuredave-youtube-seo-titles-and-descriptions"
    "/hidden_files/worker-claims-checklist.md")

LOSSLESS_CLAIMS = ("lossless", "nothing is lost", "nothing lost",
                   "no loss", "loses nothing", "zero loss",
                   "without loss", "no information lost")

SEED = [
    {
        "id": "studio-readings-to-gate",
        "side_a": "YouTube Studio treatment pass (readings at the source)",
        "side_b": "gate.json — the Gatekeeper registry (gate.py)",
        "crosses": "per-video verification readings",
        "translation": "the Studio pass's readings are written as the "
                       "video's gate record: the video id becomes the "
                       "record key, the rest become record fields",
        "fields_a": ["video_id", "name", "desc_check", "studio_ai",
                     "quotes_title", "quotes_cover", "posted",
                     "category", "kids_flag", "tags"],
        "homes": {"video_id": "record key", "name": "name",
                  "desc_check": "desc_check", "studio_ai": "studio_ai",
                  "quotes_title": "quotes_title",
                  "quotes_cover": "quotes_cover", "posted": "posted",
                  "category": None, "kids_flag": None, "tags": None},
        "loss": "Category, the kids flag and the tags are set in Studio "
                "and never enter the gate registry — the gate carries "
                "only what the posting law needs, so a category audit "
                "must go back to Studio, never to the gate.",
        "reference": "sandbox/gate.json (record fields verified "
                     "2026-12-25: desc_check, name, posted, "
                     "quotes_cover, quotes_title, studio_ai)",
    },
    {
        "id": "sandbox-state-to-claims-checklist",
        "side_a": "sb.py state.json (machine-readable worker state)",
        "side_b": "worker-claims-checklist.md (the human mirror)",
        "crosses": "worker claims, done ranges, the rebuild queue",
        "translation": "the compact state is mirrored into prose the "
                       "diary and a human reader can audit; queue video "
                       "ids cross as backticked ids in the checklist",
        "fields_a": ["workers", "rebuild_queue", "pointers", "updated"],
        "homes": {"workers": "ACTIVE CLAIMS section",
                  "rebuild_queue": "queue adds named in DONE lines",
                  "pointers": None, "updated": None},
        "loss": "The state's pointers and its updated stamp have no "
                "home in the prose mirror, and the mirror's narrative "
                "(why a worker was fired, what a batch found) never "
                "crosses back into the state — each side holds half "
                "the story, by design, and the handoff rule keeps "
                "both in step.",
        "reference": "sandbox/state.json + AGENTS.md sandbox rule "
                     "(state.json and the claims checklist stay in "
                     "step at every handoff)",
        "probe": {"kind": "pair",
                  "a": {"file": "state.json", "path": "rebuild_queue",
                        "shape": "list_first"},
                  "b": {"file": CHECKLIST, "shape": "text_ids"}},
    },
    {
        "id": "platform-posts-to-vault",
        "side_a": "finished posts on each platform",
        "side_b": "vaults.json — the per-platform vaults (vault.py)",
        "crosses": "the fact of a finished post, sealed per platform",
        "translation": "a finished post is sealed into its platform's "
                       "vault as a seed line: platform, item and status "
                       "in prose",
        "fields_a": ["platform", "post_id", "url", "date",
                     "caption_text", "hashtags", "thumbnail_ref"],
        "homes": {"platform": "platform", "post_id": "seed text",
                  "url": "seed text", "date": "seed text",
                  "caption_text": None, "hashtags": None,
                  "thumbnail_ref": None},
        "loss": "The vault seals THAT a post exists and where; the "
                "caption, the hashtags and the cover do not cross — "
                "they live on the platform, so the vault can prove a "
                "post happened but never reproduce it.",
        "reference": "sandbox/vaults.json rule line (David's order, "
                     "2026-12-23: every platform gets its own vault "
                     "for finished work)",
    },
    {
        "id": "sandbox-to-kit-editions",
        "side_a": "sandbox originals (~/workspace/sandbox)",
        "side_b": "kit editions (~/workspace/your_files/the-jacket)",
        "crosses": "programs that earn a public edition",
        "translation": "a citizen is copied (or generalized under a "
                       "bridge name) into the kit folder and the "
                       "release zip; the Updater's three-home survey "
                       "is this boundary's standing check",
        "fields_a": ["program", "test_suite", "sidecars"],
        "homes": {"program": "kit file (own name or bridge name)",
                  "test_suite": "kit test file",
                  "sidecars": "kit sidecar files"},
        "loss": "City-only citizens never cross at all, and a "
                "generalized edition leaves the city-specific data "
                "(registries, day files, David's records) behind — "
                "the kit program must answer NOT-RUN at home-less "
                "paths instead of carrying the city with it.",
        "reference": "sandbox/code-inventory.md sections (a)-(c) + "
                     "sandbox/updater.py (the three-home survey)",
        "probe": {"kind": "dirs",
                  "a_dir": ".", "b_dir": KIT_DIR,
                  "aliases": {"gate.py": "gatekeeper.py",
                              "dog.py": "patrol.py",
                              "rabbit.py": "multiplatform.py"}},
    },
    {
        "id": "sandbox-to-cooper-mirror",
        "side_a": "this sandbox (the original, one brain)",
        "side_b": "Cooper — cousin Michael's Muse (the mirror/holder)",
        "crosses": "Speed Ship packages: programs, snapshots, training",
        "translation": "finished packages are shipped and mirrored; "
                       "Cooper holds and flags, and under Skyscraper "
                       "law finished work is sealed — read/flag only, "
                       "no account access",
        "fields_a": ["programs", "registry_snapshots", "mastery_pack",
                     "continuity_notes", "sealed_finished_work"],
        "homes": {"programs": "mirror copies",
                  "registry_snapshots": "mirror snapshots",
                  "mastery_pack": "mastery pack",
                  "continuity_notes": "continuity file",
                  "sealed_finished_work": None},
        "loss": "Sealed finished work never crosses to the mirror, and "
                "every snapshot is stale the moment it is taken — the "
                "mirror holds a picture of the brain, never the living "
                "brain; a resync bundle, not the mirror, is the truth.",
        "reference": "MEMORY.md (Cooper: one brain one body, this "
                     "sandbox original, Cooper mirror/holder via "
                     "Speed Ship; Skyscraper seal)",
    },
    {
        "id": "day-files-to-digest",
        "side_a": "the day files (~/memory/YYYY-MM-DD.md, originals)",
        "side_b": "digest.py — the morning-summary skeleton",
        "crosses": "one day's record, pre-digested for the summary",
        "translation": "the day file is folded into a skeleton: "
                       "escalations first, barks deduped with repeat "
                       "counts, sections in the summary's order",
        "fields_a": ["events", "readings", "escalations", "barks",
                     "counts", "quotes", "narrative_detail"],
        "homes": {"events": "skeleton sections",
                  "readings": "skeleton sections",
                  "escalations": "escalations first",
                  "barks": "deduped bark lines with counts",
                  "counts": "counts",
                  "quotes": None, "narrative_detail": None},
        "loss": "David's exact words and the day's narrative detail "
                "thin to a skeleton by design — and the Originals-Only "
                "law exists because of this boundary: no later pass "
                "may read the digest as if it were the record.",
        "reference": "sandbox/digest.py + sandbox/patterns.md "
                     "(ORIGINALS ONLY law, adopted 2026-12-25)",
    },
]


def claims_lossless(text):
    low = " " + text.lower() + " "
    return any(claim in low for claim in LOSSLESS_CLAIMS)


def validate_entry(entry):
    """The registry's door: a boundary with no loss line, a lossless
    claim, or no reference does not enter. Returns a reason or None."""
    if not entry.get("id"):
        return "no id"
    loss = (entry.get("loss") or "").strip()
    if not loss:
        return "no loss line — every adapter loses something"
    if claims_lossless(loss):
        return "claims a lossless translation — refused as a lie"
    if not (entry.get("reference") or "").strip():
        return "no reference — a boundary without evidence is not seeded"
    return None


def load_registry():
    """(entries, refused) — refused entries are named, never trusted
    silently and never loaded."""
    if not os.path.exists(REGISTRY):
        return None, []
    try:
        with open(REGISTRY, encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError):
        return None, []
    entries, refused = [], []
    for entry in raw.get("boundaries", []):
        reason = validate_entry(entry)
        if reason:
            refused.append((entry.get("id", "?"), reason))
        else:
            entries.append(entry)
    return entries, refused


def resolve(path):
    if os.path.isabs(path):
        return path
    if path.startswith("~"):
        return os.path.expanduser(path)
    return os.path.join(HOME, path)


def dig(data, path):
    node = data
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def keyset_of(node, shape):
    if isinstance(node, dict):
        return set(node.keys())
    if isinstance(node, list):
        keys = set()
        for item in node:
            if shape == "list_first" and isinstance(item, list) and item:
                keys.add(str(item[0]))
            elif isinstance(item, dict):
                keys.add(str(item.get("id") or item.get("name") or ""))
            elif isinstance(item, str):
                keys.add(item)
        keys.discard("")
        return keys
    return set()


def probe_side(spec):
    """The set of items one side of a probe holds right now, or None
    when that side cannot be read (the boundary goes NOT-RUN)."""
    path = resolve(spec["file"])
    if not os.path.exists(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            text = handle.read()
    except OSError:
        return None
    if spec.get("shape") == "text_ids":
        return set(re.findall(r"`([A-Za-z0-9_-]{11})`", text))
    try:
        data = json.loads(text)
    except ValueError:
        return None
    node = dig(data, spec["path"]) if spec.get("path") else data
    if node is None:
        return None
    return keyset_of(node, spec.get("shape", ""))


def dirset(spec):
    base = spec["dir"]
    base = HOME if base == "." else resolve(base)
    if not os.path.isdir(base):
        return None
    names = set()
    for name in os.listdir(base):
        if name.endswith(".py") and not name.endswith("_test.py"):
            names.add(name)
    return names


def run_probe(entry):
    """(status, drops, drift) measured on current data. status is
    OK / DROPS / DRIFT / NOT-RUN; drops and drift are sorted lists
    (drift only where a pair/dirs probe can see both sides)."""
    probe = entry.get("probe") or {"kind": "schema"}
    kind = probe.get("kind")
    if kind == "schema":
        return "SCHEMA", [], []
    if kind == "pair":
        a_keys = probe_side(probe["a"])
        b_keys = probe_side(probe["b"])
        if a_keys is None or b_keys is None:
            return "NOT-RUN", [], []
        return "MEASURED", sorted(a_keys - b_keys), sorted(b_keys - a_keys)
    if kind == "dirs":
        a_keys = dirset({"dir": probe["a_dir"]})
        b_keys = dirset({"dir": probe["b_dir"]})
        if a_keys is None or b_keys is None:
            return "NOT-RUN", [], []
        aliases = probe.get("aliases", {})
        carried = {aliases.get(name, name) for name in a_keys}
        return "MEASURED", sorted(carried - b_keys), sorted(b_keys - carried)
    return "NOT-RUN", [], []


def schema_drops(entry):
    homes = entry.get("homes", {})
    return [field for field in entry.get("fields_a", [])
            if not homes.get(field)]


def check_entry(entry):
    drops = schema_drops(entry)
    status, measured_drops, drift = run_probe(entry)
    return drops, status, measured_drops, drift


def cmd_seed():
    if os.path.exists(REGISTRY):
        print(f"REFUSED: {REGISTRY} already exists — the registry is "
              "not overwritten. Edit it deliberately or remove it first.")
        return 1
    refused = [(e.get("id", "?"), validate_entry(e)) for e in SEED]
    refused = [(i, r) for i, r in refused if r]
    if refused:
        for ident, reason in refused:
            print(f"REFUSED seed {ident}: {reason}")
        return 1
    with open(REGISTRY, "w", encoding="utf-8") as handle:
        json.dump({"boundaries": SEED}, handle, indent=1)
    print(f"SEEDED: {len(SEED)} boundaries written to {REGISTRY}")
    return 0


def show_refused(refused):
    for ident, reason in refused:
        print(f"REFUSED {ident}: {reason}")


def cmd_list(entries, refused):
    for entry in entries:
        drops = schema_drops(entry)
        print(f"{entry['id']}: {entry['side_a']} -> {entry['side_b']} "
              f"| crosses: {entry['crosses']} "
              f"| declared drops: {len(drops)}")
    if not entries and not refused:
        print("NOT-RUN: registry is empty")
        return 2
    return 1 if refused else 0


def cmd_check(entries, refused):
    bad = bool(refused)
    for entry in entries:
        drops, status, measured, drift = check_entry(entry)
        flags = []
        if drops:
            flags.append(f"DROPPED IN TRANSLATION (declared): "
                         f"{len(drops)} — {', '.join(drops)}")
        if status == "MEASURED" and measured:
            flags.append(f"DROPPED IN TRANSLATION (measured): "
                         f"{len(measured)} — {', '.join(measured[:12])}"
                         + (" ..." if len(measured) > 12 else ""))
        if status == "MEASURED" and drift:
            flags.append(f"DRIFT (side B holds what side A does not): "
                         f"{len(drift)} — {', '.join(drift[:12])}"
                         + (" ..." if len(drift) > 12 else ""))
        if status == "NOT-RUN":
            flags.append("NOT-RUN: a probe side could not be read here")
        verdict = "OK" if not flags else "FLAGGED"
        if flags:
            bad = True
        print(f"{entry['id']}: {verdict} [{status}]")
        for flag in flags:
            print(f"  {flag}")
    return 1 if bad else 0


def cmd_losses(entries, refused):
    for entry in entries:
        drops, status, measured, drift = check_entry(entry)
        print(f"{entry['id']}:")
        print(f"  LOSS LINE: {entry['loss']}")
        declared = ", ".join(drops) if drops else "none declared"
        print(f"  DECLARED DROPS: {declared}")
        if status == "MEASURED":
            print(f"  MEASURED DROPS: {len(measured)}; "
                  f"DRIFT: {len(drift)}")
        else:
            print(f"  MEASURED: {status} (no live measurement here)")
    return 1 if refused else 0


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    command = argv[1]
    if command == "seed":
        return cmd_seed()
    entries, refused = load_registry()
    if entries is None:
        print(f"NOT-RUN: no readable registry at {REGISTRY} — "
              "run `adapter.py seed` first")
        return 2
    show_refused(refused)
    if command == "list":
        return cmd_list(entries, refused)
    if command == "check":
        return cmd_check(entries, refused)
    if command == "losses":
        return cmd_losses(entries, refused)
    print(f"NOT-RUN: unknown command '{command}' (seed|list|check|losses)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
