#!/usr/bin/env python3
"""THE DECEMBER CODEX (David's order, 2026-12-25 23:50) — "Create original
code of everything we have done so far this month."

The Codex is the month's authored code, collected as ONE provenance-verified
deliverable. It claims nothing on confidence: a file enters the Codex only
when the record dates its birth to December 2026 (the version ledger, a
dated day file, or the code inventory), and it is claimed as ORIGINAL only
where the originality pass supports it (no third-party license headers, no
vendored code; imports beyond the standard library are flagged on the
file's own ledger line, never hidden).

Homes swept: the sandbox city, the kit editions, the hub projects, the
channel tools, and the goal-workspace programs. Excluded BY CITATION, never
silently: third-party code (the playground/venvs — the Magnet's graveyard
census, memory/2026-12-25.md), the unfinished fragment shot_contrib.py
(code-inventory.md classifies it a fragment, not a finished program), and
data files (registries travel as schemas + counts in the inventory, not as
code). A file whose birth no December record dates is UNDATED: named in
the index, excluded from the month claim.

Run: codex.py census   — print the census + the three-way count
     codex.py build    — pack codex-december/ + INDEX.md + codex.jsonl + zip
"""
import ast
import hashlib
import json
import re
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import chainlog
except ImportError:  # bare folder: same format, written locally
    chainlog = None

HOME_ROOT = Path.home()
SANDBOX = HOME_ROOT / "workspace" / "sandbox"
KIT = HOME_ROOT / "workspace" / "your_files" / "the-jacket"
TOOLS = HOME_ROOT / "workspace" / "tools"
GOALS = HOME_ROOT / "workspace" / "goals"
MEMORY_DIR = HOME_ROOT / "memory"
CODEX_DIR = KIT / "codex-december"
CODEX_ZIP = KIT / "codex-december.zip"
VERSIONS_FILE = SANDBOX / "versions.json"
INVENTORY_FILE = SANDBOX / "code-inventory.md"
NAMES_FILE = KIT / "NAMES.md"
INVENTORY_DATE = "2026-12-25"

HOME_FOLDERS = ("city", "kit", "projects", "channel-tools", "goals")
CANON_PRIORITY = {"city": 0, "channel-tools": 1, "projects": 2, "kit": 3,
                  "goals": 4}
CITED_EXCLUSIONS = {
    "shot_contrib.py": ("unfinished fragment, not a finished program — "
                        "code-inventory.md classification"),
}
FOREIGN_MARKERS = (
    "Permission is hereby granted, free of charge",
    "Apache License",
    "GNU GENERAL PUBLIC LICENSE",
    "GNU LESSER GENERAL PUBLIC LICENSE",
    "SPDX-License-Identifier",
    "Redistribution and use in source and binary forms",
)


def candidate_files():
    """Every .py in the five homes, as (home_folder, path) pairs."""
    found = []
    for path in sorted(SANDBOX.glob("*.py")):
        found.append(("city", path))
    for path in sorted(KIT.glob("*.py")):
        found.append(("kit", path))
    for path in sorted(KIT.glob("projects/*/*.py")):
        found.append(("projects", path))
    for path in sorted(TOOLS.glob("*.py")):
        found.append(("channel-tools", path))
    for path in sorted(GOALS.glob("**/*.py")):
        found.append(("goals", path))
    return found


def load_evidence_sources():
    """The dating record: version ledger, December day files, inventory."""
    versions = []
    if VERSIONS_FILE.exists():
        for record in json.loads(VERSIONS_FILE.read_text(encoding="utf-8")):
            versions.append((record.get("date", ""), json.dumps(record)))
    day_files = {}
    for path in sorted(MEMORY_DIR.glob("2026-12-*.md")):
        day_files[path.stem] = path.read_text(encoding="utf-8",
                                              errors="replace")
    inventory = ""
    if INVENTORY_FILE.exists():
        inventory = INVENTORY_FILE.read_text(encoding="utf-8",
                                             errors="replace")
    return versions, day_files, inventory


def first_line_matching(text, needle):
    for line in text.splitlines():
        if needle in line:
            return line.strip()[:170]
    return ""


def birth_evidence(filename, versions, day_files, inventory):
    """Earliest December dating of this file in the record, or None.

    Returns (date, source_name, quote). The quote is the record line that
    first names the file — the closest thing to its authoring order the
    record holds. A distinctive stem (one carrying an underscore, like a
    test suite's) also counts as naming the file; a bare generic stem
    ("bank") does not — the record must name THIS file, not a word.
    """
    stem = filename[:-3] if filename.endswith(".py") else filename
    needles = [filename]
    if "_" in stem:
        needles.append(stem)
    hits = []
    for date, blob in versions:
        if date.startswith("2026-12") and filename in blob:
            hits.append((date, "versions.json", filename))
    for date, text in day_files.items():
        for needle in needles:
            if needle in text:
                hits.append((date, f"memory/{date}.md",
                             first_line_matching(text, needle)))
                break
    for needle in needles:
        if needle in inventory:
            hits.append((INVENTORY_DATE, "code-inventory.md",
                         first_line_matching(inventory, needle)))
            break
    if not hits:
        return None
    hits.sort()
    date, source, quote = hits[0]
    return date, source, quote or filename


def imported_modules(text):
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return set(), False
    modules = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            modules.add(node.module.split(".")[0])
    return modules, True


def header_region(text):
    """The file's leading comment/docstring block — where a license
    header lives. Marker strings quoted later in real code (this file's
    own FOREIGN_MARKERS tuple, a checker's fixtures) are not headers."""
    collected = []
    in_docstring = False
    for line in text.splitlines():
        stripped = line.strip()
        if in_docstring:
            collected.append(line)
            if '"""' in stripped or "'''" in stripped:
                in_docstring = False
            continue
        if not stripped or stripped.startswith("#"):
            collected.append(line)
            continue
        if stripped.startswith(('"""', "'''")):
            collected.append(line)
            if stripped.count('"""') < 2 and stripped.count("'''") < 2:
                in_docstring = True
            continue
        break
    return "\n".join(collected)


def foreign_marker(text):
    head = header_region(text)
    for marker in FOREIGN_MARKERS:
        if marker in head:
            return marker
    return None


def file_facts(path, local_names):
    text = path.read_text(encoding="utf-8", errors="replace")
    modules, parsed = imported_modules(text)
    foreign_imports = sorted(name for name in modules
                             if name not in sys.stdlib_module_names
                             and name not in local_names)
    return {
        "lines": text.count("\n") + (1 if text and not text.endswith("\n")
                                     else 0),
        "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "foreign_imports": foreign_imports,
        "foreign_marker": foreign_marker(text),
        "parses": parsed,
    }


def naming_bridge():
    """filename / project slug -> (his name, technical subtitle)."""
    bridge = {}
    if not NAMES_FILE.exists():
        return bridge
    for line in NAMES_FILE.read_text(encoding="utf-8").splitlines():
        cells = [cell.strip().strip("*") for cell in line.split("|")]
        cells = [cell for cell in cells if cell]
        if len(cells) < 2:
            continue
        match = re.search(r"([a-z0-9_]+\.py)", line)
        if match:
            bridge[match.group(1)] = (cells[0], cells[1])
        slug = re.sub(r"[^a-z0-9]+", "-", cells[0].lower()).strip("-")
        bridge.setdefault(f"slug:{slug}", (cells[0], cells[1]))
    return bridge


def display_name(path, home, bridge):
    if path.name in bridge:
        return bridge[path.name]
    if home == "projects":
        slug = path.parent.name
        if f"slug:{slug}" in bridge:
            return bridge[f"slug:{slug}"]
    return "", ""


def classify(home, path, evidence, facts):
    """One candidate's disposition: claimed / edition-decided later /
    excluded with a reason. Editions are resolved in the pack step."""
    if path.name in CITED_EXCLUSIONS:
        return "excluded", CITED_EXCLUSIONS[path.name]
    if facts["foreign_marker"]:
        return "excluded", (f"third-party license header on record: "
                            f"{facts['foreign_marker']}")
    if evidence is None:
        return "excluded", ("UNDATED — no December-dated birth evidence in "
                            "the version ledger, day files, or inventory")
    return "claimed", ""


def run_census():
    candidates = candidate_files()
    local_names = {path.stem for _, path in candidates}
    versions, day_files, inventory = load_evidence_sources()
    bridge = naming_bridge()
    rows = []
    for home, path in candidates:
        facts = file_facts(path, local_names)
        evidence = birth_evidence(path.name, versions, day_files, inventory)
        status, reason = classify(home, path, evidence, facts)
        his_name, subtitle = display_name(path, home, bridge)
        rows.append({
            "file": path.name, "home": home,
            "path": str(path), "lines": facts["lines"],
            "sha256": facts["sha256"],
            "foreign_imports": facts["foreign_imports"],
            "parses": facts["parses"],
            "birth_date": evidence[0] if evidence else "",
            "birth_source": evidence[1] if evidence else "",
            "order_quote": evidence[2] if evidence else "",
            "his_name": his_name, "subtitle": subtitle,
            "status": status, "reason": reason,
        })
    return rows


def canonical_rows(rows):
    """Split claimed rows into canonical copies and editions by basename."""
    by_name = {}
    for row in rows:
        if row["status"] == "claimed":
            by_name.setdefault(row["file"], []).append(row)
    canonical, editions = [], []
    for group in by_name.values():
        group.sort(key=lambda row: CANON_PRIORITY[row["home"]])
        canonical.append(group[0])
        for extra in group[1:]:
            extra["status"] = "edition"
            extra["reason"] = (f"edition of the canonical copy in "
                               f"{group[0]['home']} (same program, "
                               f"second home)")
            editions.append(extra)
    return canonical, editions


def pack_path(row):
    if row["home"] == "projects":
        project = Path(row["path"]).parent.name
        return Path("projects") / project / row["file"]
    return Path(row["home"]) / row["file"]


def append_ledger(logfile, payload):
    text = json.dumps(payload, sort_keys=True)
    if chainlog is not None:
        chainlog.append_entry(str(logfile), text)
    else:
        import datetime
        previous, sequence = "0" * 64, 1
        if logfile.exists():
            lines = logfile.read_text(encoding="utf-8").splitlines()
            if lines:
                last = json.loads(lines[-1])
                previous, sequence = last["hash"], last["seq"] + 1
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        material = f"{previous}|{sequence}|{stamp}|{text}"
        record = {"seq": sequence, "at": stamp, "prev": previous,
                  "entry": text,
                  "hash": hashlib.sha256(material.encode()).hexdigest()}
        with open(logfile, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")


def write_index(rows, canonical, editions):
    claimed_lines = sum(row["lines"] for row in canonical)
    excluded = [row for row in rows if row["status"] == "excluded"]
    out = ["# THE DECEMBER CODEX — Index",
           "",
           "Every program authored for David in December 2026, collected "
           "from the record: the sandbox city, the kit editions, the hub "
           "projects, the channel tools, and the goal workspaces. A file "
           "is claimed here only with December-dated birth evidence and a "
           "clean originality pass; everything else is named below with "
           "its reason.",
           "",
           "## The count, three ways",
           "",
           f"- Files claimed (canonical copies, December-dated birth "
           f"evidence): **{len(canonical)}**",
           f"- Total lines in the claimed set: **{claimed_lines}**",
           f"- Files excluded, each with its reason below: "
           f"**{len(excluded)}** (plus {len(editions)} edition copies "
           f"recorded in the ledger, not double-counted)",
           ""]
    for folder in HOME_FOLDERS:
        group = [row for row in canonical if row["home"] == folder]
        if not group:
            continue
        out.append(f"## {folder} ({len(group)} programs, "
                   f"{sum(r['lines'] for r in group)} lines)")
        out.append("")
        out.append("| Program | His name | Technical subtitle | Born | "
                   "The order on record | Lines |")
        out.append("|---|---|---|---|---|---|")
        for row in sorted(group, key=lambda r: r["file"]):
            name = row["his_name"] or "—"
            subtitle = row["subtitle"] or "—"
            quote = (row["order_quote"] or "—").replace("|", "/")
            out.append(f"| {row['file']} | {name} | {subtitle} | "
                       f"{row['birth_date']} | {quote} | {row['lines']} |")
        out.append("")
    out.append(f"## Excluded — named, with reasons ({len(excluded)})")
    out.append("")
    for row in sorted(excluded, key=lambda r: (r["home"], r["file"])):
        out.append(f"- **{row['file']}** ({row['home']}, "
                   f"{row['lines']} lines) — {row['reason']}")
    out.append("")
    out.append("Provenance for every candidate — claimed, edition, and "
               "excluded — is in `codex.jsonl`, hash-chained via "
               "chainlog. Rebuild any time with `codex.py build` in the "
               "sandbox.")
    (CODEX_DIR / "INDEX.md").write_text("\n".join(out) + "\n",
                                        encoding="utf-8")
    return claimed_lines, excluded


def build():
    rows = run_census()
    canonical, editions = canonical_rows(rows)
    if CODEX_DIR.exists():
        import shutil
        shutil.rmtree(CODEX_DIR)
    CODEX_DIR.mkdir(parents=True)
    for row in canonical:
        target = CODEX_DIR / pack_path(row)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(Path(row["path"]).read_bytes())
        row["packed_as"] = str(pack_path(row))
    logfile = CODEX_DIR / "codex.jsonl"
    for row in sorted(rows, key=lambda r: (r["home"], r["file"])):
        append_ledger(logfile, {key: row[key] for key in
                                ("file", "home", "sha256", "lines",
                                 "birth_date", "birth_source",
                                 "order_quote", "foreign_imports",
                                 "status", "reason")})
    claimed_lines, excluded = write_index(rows, canonical, editions)
    with zipfile.ZipFile(CODEX_ZIP, "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(CODEX_DIR.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(CODEX_DIR.parent))
    bad = zipfile.ZipFile(CODEX_ZIP).testzip()
    summary = {
        "candidates": len(rows),
        "claimed_canonical": len(canonical),
        "claimed_lines": claimed_lines,
        "editions_recorded": len(editions),
        "excluded": len(excluded),
        "zip_clean": bad is None,
        "codex_dir": str(CODEX_DIR),
        "zip": str(CODEX_ZIP),
    }
    print(json.dumps(summary, indent=1))
    return summary


def census_report():
    rows = run_census()
    canonical, editions = canonical_rows(rows)
    excluded = [row for row in rows if row["status"] == "excluded"]
    print(f"candidates {len(rows)} · claimed {len(canonical)} "
          f"({sum(r['lines'] for r in canonical)} lines) · editions "
          f"{len(editions)} · excluded {len(excluded)}")
    for row in excluded:
        print(f"  EXCLUDED {row['home']}/{row['file']} — {row['reason']}")
    return rows


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "census"
    if command == "build":
        build()
    elif command == "census":
        census_report()
    else:
        print(f"unknown command {command!r} — use census or build")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
