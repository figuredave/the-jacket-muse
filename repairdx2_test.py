"""Tests for repairdx2.py — REPAIR DIAGNOSTICS, A DIFFERENT VERSION.

Fixture raw sources + a fixture Repairman's book, built in a temp
folder: a planted raw-state contradiction must be derived
independently, the import boundary must hold in the module's own
AST, and the diff must sort agreed / only-v1 / only-v2 correctly —
including a book entry whose raw state has since healed, which must
land ONLY-V1 flagged STALE-SUSPECT.
"""

import ast
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TARGET = HERE / "repairdx2.py"

RESULTS = []


def check(name, condition):
    RESULTS.append((name, bool(condition)))
    print("%s %s" % ("PASS" if condition else "FAIL", name))


def write_json(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def build_fixture(root):
    home = root / "home"
    kit = root / "kit"
    home.mkdir()
    kit.mkdir()
    write_json(home / "gate.json", {
        "venues": {"reddit": {"rules_read": "2026-12-21"}},
        "videos": {
            "vidHalf": {"desc_check": "clean", "studio_ai": None,
                        "posted": []},
            "vidOk": {"desc_check": "clean", "studio_ai": "No",
                      "posted": [{"venue": "nowhere",
                                  "date": "2026-12-25"}]},
        }})
    (home / "alpha.py").write_text("# alpha\n", encoding="utf-8")
    write_json(home / "versions.json", [
        {"artifact": "alpha.py", "version": "v1", "venue": "sandbox",
         "status": "live"},
        {"artifact": "alpha.py", "version": "v2", "venue": "sandbox",
         "status": "live"},
        {"artifact": "beta.py", "version": "v1", "venue": "kit",
         "status": "live"},
        {"artifact": "healed.py", "version": "v1", "venue": "sandbox",
         "status": "live"},
        {"artifact": "healed.py", "version": "v1", "venue": "sandbox",
         "status": "superseded"},
    ])
    (home / "evidence.md").write_text("evidence\n", encoding="utf-8")
    write_json(home / "trustledger.json", {"streams": {"s1": {
        "streak": 5,
        "history": [
            {"kind": "clean", "ref": "evidence.md run one"},
            {"kind": "clean", "ref": "ghost.md run two"},
            {"kind": "failure", "ref": "evidence.md:3 earlier"},
        ]}}})
    write_json(home / "state.json", {
        "pointers": {"bad": "/nonexistent/x.md"},
        "rebuild_queue": [["vidA", "x"], ["vidA", "y"]]})
    (root / "exit-handover.md").write_text("diary\n",
                                           encoding="utf-8")
    write_json(home / "spine.json", {
        "vertebrae": [{"id": "v1", "files": [
            "{sandbox}/gate.json", "{sandbox}/missing.json",
            "{workspace}/exit-handover.md",
            "{goal}/rules-checklist.md"]}],
        "organs": [{"program": "alpha.py", "vertebra": "v1"},
                   {"program": "alpha.py", "vertebra": "nope"}]})
    write_json(home / "balance.json", {"faders": {
        "strictness": {"needle": 90, "locked": False}}})
    write_json(home / "tiers.json", {"strictness": "LAW"})
    (home / "basis.md").write_text("line one\n", encoding="utf-8")
    write_json(home / "margin.json", {"limits": [
        {"name": "crew", "direction": "max", "limit": 4,
         "rule": "minus_one",
         "practice": {"value": 5, "basis": "basis.md:1 ok"}},
        {"name": "lost", "direction": "max", "limit": 4,
         "rule": "minus_one",
         "practice": {"value": 2, "basis": "nofile.md:3 gone"}},
    ]})
    (kit / "beta.py").write_text("# beta\n", encoding="utf-8")
    (kit / "sealed.py").write_text("# sealed\n", encoding="utf-8")
    with zipfile.ZipFile(kit / "the-jacket.zip", "w") as bundle:
        bundle.writestr("sealed.py", "# sealed\n")
        bundle.writestr("ghost.py", "# ghost\n")
    book = [
        {"subject": "alpha.py", "class": "double-live",
         "repair": "two versions live on sandbox"},
        {"subject": "healed.py", "class": "double-live",
         "repair": "was live twice"},
        {"subject": "mystery", "class": "unknown-thing",
         "repair": "v1 instruments saw something"},
    ]
    chained = {"seq": 9, "entry": json.dumps({
        "id": "R-0009", "kind": "gathered",
        "repair": {"id": "R-0009", "key": "margin|crew",
                   "cls": "FACT", "owner": "margin.py",
                   "text": "crew practice past its limit"}})}
    lines = [json.dumps(entry) for entry in book]
    lines.append(json.dumps(chained))
    (home / "repairs.jsonl").write_text(
        "".join(line + "\n" for line in lines), encoding="utf-8")
    return home, kit


def run_tool(home, kit, *args):
    env = dict(os.environ)
    env["REPAIRDX2_HOME"] = str(home)
    env["REPAIRDX2_KIT"] = str(kit)
    return subprocess.run([sys.executable, str(TARGET), *args],
                          capture_output=True, text=True, env=env)


def test_import_boundary():
    tree = ast.parse(TARGET.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0]
                            for alias in node.names)
        if isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    forbidden = {"repairman", "titans", "virus", "puzzle", "keeper"}
    check("import boundary: no v1 instrument imported",
          not (imported & forbidden))


def test_derive(home, kit):
    run = run_tool(home, kit, "derive")
    out = run.stdout
    check("derive exit 1 (repairs derived)", run.returncode == 1)
    check("planted half-reading derived independently",
          "incomplete-reading" in out and "vidHalf" in out)
    check("unregistered venue post derived",
          "unregistered-venue-post" in out)
    check("double-live derived by record order",
          "double-live" in out and "alpha.py" in out)
    check("healed version NOT derived (record order respected)",
          "healed.py" not in out)
    check("live-but-unsealed derived", "live-but-unsealed" in out)
    check("streak mismatch derived", "streak-mismatch" in out)
    check("missing evidence derived", "evidence-missing" in out)
    check("dangling pointer derived", "dangling-pointer" in out)
    check("duplicate in queue derived", "duplicate-in-queue" in out)
    check("unsealed kit file derived", "unsealed-file" in out)
    check("ghost zip entry derived", "ghost-zip-entry" in out)
    check("dangling vertebra derived",
          "dangling-vertebra-file" in out)
    check("unplaced organ derived", "organ-unplaced" in out)
    check("law fader open derived", "law-fader-open" in out)
    check("margin breach derived", "margin-breach" in out)
    check("dangling basis derived", "basis-dangling" in out)
    check("workspace-placeholder vertebra file NOT flagged",
          "{workspace}" not in out)
    check("unresolvable placeholder skipped, never flagged",
          "{goal}" not in out)
    check("file:line evidence ref NOT flagged as missing",
          out.count("evidence-missing") == 1)


def test_diff(home, kit):
    run = run_tool(home, kit, "diff")
    out = run.stdout
    check("diff exit 1 (disagreements exist)", run.returncode == 1)
    agreed_at = out.find("AGREED")
    only_v1_at = out.find("ONLY-V1")
    only_v2_at = out.find("ONLY-V2")
    check("three lists printed in order",
          -1 < agreed_at < only_v1_at < only_v2_at)
    agreed_block = out[agreed_at:only_v1_at]
    v1_block = out[only_v1_at:only_v2_at]
    v2_block = out[only_v2_at:]
    check("agreed: alpha.py double-live on both sides",
          "alpha.py" in agreed_block)
    check("agreed: chained book entry unwrapped and matched (crew)",
          "crew" in agreed_block)
    check("only-v1: healed entry lands there",
          "healed.py" in v1_block)
    check("only-v1: healed entry flagged STALE-SUSPECT",
          "STALE-SUSPECT" in v1_block)
    check("only-v1: mystery entry NOT stale-flagged",
          "mystery" in v1_block
          and v1_block.count("STALE-SUSPECT") == 1)
    check("only-v2: the book's misses listed (vidHalf)",
          "vidHalf" in v2_block)


def test_missing_book(home, kit):
    run = run_tool(home, kit, "diff", "--book",
                   str(home / "no-such-book.jsonl"))
    check("missing book: exit 2 NOT-RUN", run.returncode == 2)
    check("missing book: NOT-RUN named, derivation still printed",
          "NOT-RUN" in run.stdout and "vidHalf" in run.stdout)


def main():
    test_import_boundary()
    with tempfile.TemporaryDirectory() as folder:
        home, kit = build_fixture(Path(folder))
        test_derive(home, kit)
        test_diff(home, kit)
        test_missing_book(home, kit)
    failed = [name for name, ok in RESULTS if not ok]
    print("%d/%d checks passed" % (len(RESULTS) - len(failed),
                                   len(RESULTS)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
