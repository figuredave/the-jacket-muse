#!/usr/bin/env python3
"""SPINE TESTS — a miniature body: a healthy spine passes whole; a
missing vertebra fractures with its dependents named; a broken chain
link fractures at the named link; a citizen hung on no vertebra is
FLOATING.
Run: python3 spine_test.py
"""
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import chainlog
import spine

failures = []

VIDEO_ID = "bW7cY-fhS60"


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def write_json(path, payload):
    return write(path, json.dumps(payload))


def build_body(root):
    """A miniature body under root; returns (body, anchors)."""
    anchors = {name: os.path.join(root, name) for name in
               ("sandbox", "workspace", "home", "kit", "tools",
                "goal", "memory")}
    sandbox = anchors["sandbox"]
    write_json(os.path.join(sandbox, "gate.json"),
               {"videos": {VIDEO_ID: {"name": "Mini"}}, "venues": {}})
    write_json(os.path.join(sandbox, "versions.json"), [
        {"artifact": VIDEO_ID, "version": "v1", "venue": "youtube",
         "status": "live", "evidence": "the video itself"},
        {"artifact": "keeper.py", "version": "v1", "venue": "sandbox",
         "status": "live", "evidence": "the program on disk"}])
    write_json(os.path.join(sandbox, "vaults.json"), {
        "rule": "mini", "vaults": [
            {"platform": "youtube", "holds": "mini work",
             "seed": [f"Mini work - {VIDEO_ID} (published)"],
             "full_index": "done.json holds the record"}]})
    write(os.path.join(sandbox, "done.json"), "{}")
    write(os.path.join(sandbox, "keeper.py"), "# keeper\n")
    write(os.path.join(sandbox, "floater.py"), "# floater\n")
    write(os.path.join(sandbox, "unity.json"),
          '{"citizens": ["keeper.py", "floater.py"]}')
    write(os.path.join(sandbox, "code-inventory.md"),
          "# mini inventory\n- keeper.py — the keeper\n"
          "- floater.py — the floater\n")
    write(os.path.join(sandbox, "patterns.md"), "# patterns\n")
    write(os.path.join(sandbox, "post-board.md"), "# board\n")
    write(os.path.join(sandbox, "cases.json"), "{}")
    write(os.path.join(sandbox, "spectrums.json"), "{}")
    write(os.path.join(anchors["workspace"], "exit-handover.md"),
          "The keeper is keeper.py; it keeps the readings.\n")
    write(os.path.join(anchors["home"], "MEMORY.md"), "# memory\n")
    write(os.path.join(anchors["goal"], "rules-checklist.md"), "# rules\n")
    log_path = os.path.join(sandbox, "good-log.jsonl")
    chainlog.append_entry(log_path, "first entry")
    chainlog.append_entry(log_path, "second entry")
    body = {
        "vertebrae": [
            {"id": "readings", "name": "The Readings", "keeps": "readings",
             "keeper": "gate.py", "files": ["{sandbox}/gate.json"]},
            {"id": "live-ledger", "name": "The Version Ledger",
             "keeps": "live", "keeper": "versions.py",
             "files": ["{sandbox}/versions.json"]},
            {"id": "chained-logs", "name": "The Chained Logs",
             "keeps": "chained", "keeper": "chainlog.py",
             "files": [], "logs": ["good-log.jsonl"]},
            {"id": "case-book", "name": "The Case Book", "keeps": "diary",
             "keeper": "the diary",
             "files": ["{workspace}/exit-handover.md"]},
            {"id": "standing-law", "name": "The Standing Law",
             "keeps": "law", "keeper": "precedent.py",
             "files": ["{home}/MEMORY.md", "{sandbox}/patterns.md",
                       "{sandbox}/post-board.md",
                       "{goal}/rules-checklist.md",
                       "{sandbox}/cases.json",
                       "{sandbox}/spectrums.json"]},
            {"id": "vault", "name": "The Vault", "keeps": "sealed",
             "keeper": "vault.py", "files": ["{sandbox}/vaults.json"]},
        ],
        "organs": [{"program": "keeper.py", "vertebra": "readings",
                    "note": "keeps the readings"}],
        "floating": [{"program": "floater.py",
                      "reason": "explained in the miniature"}],
    }
    return body, anchors


def kinds(breaks):
    return [item["kind"] for item in breaks]


def main():
    with tempfile.TemporaryDirectory() as root:
        body, anchors = build_body(root)
        breaks, _notes = spine.run_check(body, anchors)
        check("a healthy miniature spine passes whole",
              breaks == [], str(breaks))

        versions_path = os.path.join(anchors["sandbox"], "versions.json")
        saved = open(versions_path, encoding="utf-8").read()
        os.remove(versions_path)
        breaks, _notes = spine.run_check(body, anchors)
        missing = [b for b in breaks if b["kind"] == "VERTEBRA-MISSING"]
        check("a missing vertebra fractures",
              len(missing) == 1 and missing[0]["vertebra"] == "live-ledger",
              str(kinds(breaks)))
        check("the fracture names what hangs below it",
              bool(missing) and "chained-logs" in missing[0]["hangs"]
              and "vault" in missing[0]["hangs"],
              missing[0]["hangs"] if missing else "no fracture")
        write(versions_path, saved)

        log_path = os.path.join(anchors["sandbox"], "good-log.jsonl")
        lines = open(log_path, encoding="utf-8").read().splitlines()
        lines[0] = lines[0].replace("first entry", "forged entry")
        write(log_path, "\n".join(lines) + "\n")
        breaks, _notes = spine.run_check(body, anchors)
        chain = [b for b in breaks if b["kind"] == "CHAIN-BROKEN"]
        check("a broken chain link fractures at the named link",
              len(chain) == 1 and "good-log.jsonl" in chain[0]["detail"],
              str(kinds(breaks)))

        body["floating"] = []
        breaks, _notes = spine.run_check(body, anchors)
        floating = [b for b in breaks if b["kind"] == "FLOATING"]
        check("a citizen hung on no vertebra is FLOATING",
              len(floating) == 1 and "floater.py" in floating[0]["detail"],
              str(kinds(breaks)))

    print(f"\n{len(failures)} failure(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
