#!/usr/bin/env python3
"""Tests for codex.py — birth-evidence dating, foreign-header detection,
the UNDATED exclusion, canonical packing, and the chained ledger.
Fixtures only: a miniature estate in a temp folder. Run: codex_test.py
"""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import chainlog
import codex


def make_estate(root):
    sandbox = root / "sandbox"
    kit = root / "kit"
    tools = root / "tools"
    goals = root / "goals"
    memory = root / "memory"
    for folder in (sandbox, kit, tools, goals, memory):
        folder.mkdir(parents=True)
    (sandbox / "widget.py").write_text(
        '"""A widget."""\nimport json\nprint(json.dumps({}))\n')
    (kit / "widget.py").write_text(
        '"""A widget, kit edition."""\nimport json\n')
    (sandbox / "orphan.py").write_text('"""No record names me."""\n')
    (sandbox / "vendored.py").write_text(
        '"""Vendored thing."""\n# Permission is hereby granted, free of '
        'charge, to any person\nimport requests\n')
    (sandbox / "quoter.py").write_text(
        '"""Quotes a marker string in code; not a header."""\n'
        'MARKER = "Permission is hereby granted, free of charge"\n')
    (sandbox / "useslib.py").write_text(
        '"""Flags a non-stdlib import, stays claimed."""\n'
        'import requests\n')
    (sandbox / "versions.json").write_text(json.dumps([
        {"artifact": "widget.py", "date": "2026-12-20", "venue": "sandbox",
         "status": "live", "evidence": "built on David's order"}]))
    (sandbox / "code-inventory.md").write_text(
        "# inventory\n| useslib.py | flagged helper |\n")
    (memory / "2026-12-21.md").write_text(
        "# day\nDavid ordered the widget: widget.py built tonight.\n")
    codex.SANDBOX = sandbox
    codex.KIT = kit
    codex.TOOLS = tools
    codex.GOALS = goals
    codex.MEMORY_DIR = memory
    codex.VERSIONS_FILE = sandbox / "versions.json"
    codex.INVENTORY_FILE = sandbox / "code-inventory.md"
    codex.NAMES_FILE = kit / "NAMES.md"
    codex.CODEX_DIR = kit / "codex-december"
    codex.CODEX_ZIP = kit / "codex-december.zip"


def check(label, condition):
    print(("PASS " if condition else "FAIL ") + label)
    return condition


def main():
    results = []
    with tempfile.TemporaryDirectory() as folder:
        make_estate(Path(folder))
        rows = codex.run_census()
        by_file = {}
        for row in rows:
            by_file.setdefault(row["file"], []).append(row)
        widget = by_file["widget.py"][0]
        results.append(check(
            "birth evidence: ledger date wins as earliest",
            widget["birth_date"] == "2026-12-20"
            and widget["birth_source"] == "versions.json"))
        orphan = by_file["orphan.py"][0]
        results.append(check(
            "undated file excluded and named UNDATED",
            orphan["status"] == "excluded"
            and orphan["reason"].startswith("UNDATED")))
        vendored = by_file["vendored.py"][0]
        results.append(check(
            "foreign license header excluded with the marker as evidence",
            vendored["status"] == "excluded"
            and "Permission is hereby granted" in vendored["reason"]))
        quoter = by_file["quoter.py"][0]
        results.append(check(
            "marker string quoted in code is not a license header",
            quoter["status"] != "excluded"
            or "license header" not in quoter["reason"]))
        useslib = by_file["useslib.py"][0]
        results.append(check(
            "non-stdlib import flagged, file still claimed",
            useslib["status"] == "claimed"
            and useslib["foreign_imports"] == ["requests"]))
        summary = codex.build()
        results.append(check(
            "build packs the sandbox original as canonical",
            summary["claimed_canonical"] == 2
            and (codex.CODEX_DIR / "city" / "widget.py").exists()))
        results.append(check(
            "zip written and clean",
            summary["zip_clean"] and codex.CODEX_ZIP.exists()))
        ok, message = chainlog.verify_chain(
            str(codex.CODEX_DIR / "codex.jsonl"))
        results.append(check(f"provenance ledger chain verifies ({message})",
                             ok))
        index = (codex.CODEX_DIR / "INDEX.md").read_text()
        results.append(check(
            "index names the excluded with reasons",
            "orphan.py" in index and "UNDATED" in index))
    print(f"{sum(results)}/{len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
