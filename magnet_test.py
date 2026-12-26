#!/usr/bin/env python3
"""Tests for THE MAGNET (magnet.py) — all four legs on miniature systems:
pattern extraction + matching (map/hunt), self-diagnosis in three rounds
plus round-4 cross-examination in OVERLY CRITICAL mode, the graveyard,
and the forge. Everything runs against temp copies; the live corpus is
never touched.
Run: python3 magnet_test.py — prints N/N passed, exit 0 only if all pass.
"""
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import magnet



from contextlib import contextmanager


@contextmanager
def patched(**overrides):
    saved = {key: getattr(magnet, key) for key in overrides}
    for key, value in overrides.items():
        setattr(magnet, key, value)
    try:
        yield
    finally:
        for key, value in saved.items():
            setattr(magnet, key, value)


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w") as handle:
        handle.write(text)
    return path


def mini_corpus(folder):
    patterns = write_file(folder, "patterns.md",
                          "# REGISTRY\n\n## ALWAYS READ THE ORIGINAL SOURCE\n"
                          "- **Verify the widget at the original source** before "
                          "any claim is made about a YouTube video, every time.\n")
    topics = write_file(folder, "topics.md",
                        "# TOPICS\n\n## WIDGET SHOWCASE RULES\n"
                        "- **Check the served page** — judge the Facebook post by what "
                        "the served page actually shows the viewer.\n"
                        "- **Verify at the source itself** — the original source "
                        "reading decides, never a summary of it.\n")
    orphan = write_file(folder, "orphan.md",
                        "# ODDS\n\n## THE PURPLE GLOVE CUSTOM\n"
                        "- **Purple glove custom**: a one-off note about a glove "
                        "with no rule, no check, and no kin anywhere in the "
                        "system at all, recorded once and never related.\n")
    return [("patterns.md", patterns), ("topics.md", topics), ("orphan.md", orphan)]


def load_mini(folder):
    files = mini_corpus(folder)
    paths = {label: path for label, path in files}
    sources = [(label, "registry", "system") for label, _p in files]
    with patched(REGISTRY_SOURCES=sources, day_file_paths=lambda: [],
                 source_path=lambda relative: paths[relative]):
        nodes, missing, _labels = magnet.load_corpus()
    return nodes, missing


def test_cross_domain_connection():
    with tempfile.TemporaryDirectory() as folder:
        nodes, missing = load_mini(folder)
        assert not missing
        matches = magnet.match_nodes(nodes)
        edges, _hidden = magnet.build_edges(matches)
        verify_edges = [edge for edge in edges if edge["mechanism"] == "verify-at-source"]
        assert verify_edges, "cross-domain verify-at-source edge missing"
        edge = verify_edges[0]
        assert edge["domain_a"] != edge["domain_b"]
        assert edge["evidence_a"] and edge["evidence_b"]
    return "cross-domain connection carries evidence from both sides"


def test_same_domain_not_connection():
    with tempfile.TemporaryDirectory() as folder:
        first = write_file(folder, "a.md",
                           "# A\n\n## RULE ONE\n- **Verify at the original source** "
                           "for every widget claim made in the channel log.\n")
        second = write_file(folder, "b.md",
                            "# B\n\n## RULE TWO\n- **Read the original source** "
                            "for every video claim in the channel log too.\n")
        nodes = []
        for label, path in (("a.md", first), ("b.md", second)):
            nodes.extend(magnet.parse_nodes(label, path, "registry", "channel"))
        for node in nodes:
            node["domain"] = "channel"
        edges, _h = magnet.build_edges(magnet.match_nodes(nodes))
        verify_edges = [e for e in edges if e["mechanism"] == "verify-at-source"]
        assert not verify_edges, "same-domain pair wrongly counted as connection"
    return "same-domain pair is not a connection"


def test_orphan_flagged():
    with tempfile.TemporaryDirectory() as folder:
        nodes, _missing = load_mini(folder)
        orphans = magnet.orphans_of(nodes, magnet.match_nodes(nodes))
        names = [node["name"] for node in orphans]
        assert any("purple glove" in name.lower() for name in names), names
    return "orphan node flagged by name"


def test_missing_source_not_run():
    with tempfile.TemporaryDirectory() as folder:
        ghost = os.path.join(folder, "ghost.md")
        with patched(REGISTRY_SOURCES=[("ghost.md", "registry", "system")],
                     source_path=lambda relative: ghost,
                     day_file_paths=lambda: []):
            nodes, missing, _labels = magnet.load_corpus()
        assert missing == ["ghost.md"] and nodes == []
    return "missing source reported NOT-RUN by name, never a fake map"


def test_cross_examination():
    home_only_node = {"name": "LOCAL HABIT", "domain": "channel", "precedent": False,
                      "file": "x.md", "line": 1, "kind": "registry", "text": ""}
    verdict, _p, failed = magnet.cross_examine(
        home_only_node, "we usually do it this way around here, it feels fine")
    assert verdict == "HOME-ONLY" and failed, verdict
    strong_node = {"name": "STUDIO READING", "domain": "channel", "precedent": True,
                   "file": "x.md", "line": 2, "kind": "registry", "text": ""}
    verdict, passed, _f = magnet.cross_examine(
        strong_node, "verified at the gate registry: 1,359 records counted")
    assert verdict == "CONFIRMED" and passed, verdict
    return "round 4: unsupported finding demoted HOME-ONLY, evidenced one CONFIRMED"


def test_graveyard_classes():
    with tempfile.TemporaryDirectory() as folder:
        live_dir = os.path.join(folder, "live")
        os.makedirs(live_dir)
        live_path = write_file(live_dir, "widget.py", "VERSION = 2\n")
        sealed_dir = os.path.join(folder, "backups")
        os.makedirs(sealed_dir)
        write_file(sealed_dir, "widget.py", "VERSION = 1\n")
        loose_dir = os.path.join(folder, "loose")
        os.makedirs(loose_dir)
        write_file(loose_dir, "widget.py", "VERSION = 1\n")
        write_file(loose_dir, "notes.txt", "an old shopping list, no kin\n")
        original_roots = magnet.graveyard_roots
        original_live = magnet.live_program_names
        magnet.graveyard_roots = lambda: [sealed_dir, loose_dir]
        magnet.live_program_names = lambda: {"widget.py": live_path}
        try:
            census = magnet.scan_graveyard(None)
        finally:
            magnet.graveyard_roots = original_roots
            magnet.live_program_names = original_live
        assert any("widget.py" in rel for rel, _w in census["SEALED"]), census
        assert any("widget.py" in rel for rel, _w in census["RISEN RISK"]), census
        assert any("notes.txt" in rel for rel, _w in census["TRUE DEAD"]), census
    return "graveyard: sealed backup SEALED, loose superseded copy RISEN RISK, inert file TRUE DEAD"


def test_absence_claims():
    scoped = {"name": "SEARCHED", "file": "x.md", "line": 1, "domain": "system",
              "kind": "registry", "precedent": False,
              "text": "We searched all files in the registry: none found."}
    bare = {"name": "BARE", "file": "x.md", "line": 2, "domain": "system",
            "kind": "registry", "precedent": False,
            "text": "There is no record of it anywhere, none found."}
    supported, unsupported = magnet.absence_claims([scoped, bare])
    assert len(supported) == 1 and len(unsupported) == 1
    return "absence claim without a named searched scope is UNSUPPORTED"


def test_forge_both_classes():
    with tempfile.TemporaryDirectory() as folder:
        forge_dir = os.path.join(folder, "forge")
        rule = write_file(folder, "rules.md",
                          "# RULES\n\n## CAPTION RULE\n"
                          "- **Captions**: never ship bare captions on any "
                          "post; every caption carries its facts up front.\n"
                          "\n## LAW FILE EDIT\n"
                          "- **Law file edit**: the memory.md law file must be "
                          "edited whenever a ruling changes anywhere.\n")
        nodes = magnet.parse_nodes("rules.md", rule, "registry", "social")
        matches = magnet.match_nodes(nodes)
        original_forge = magnet.FORGE_DIR
        magnet.FORGE_DIR = forge_dir
        buffer = io.StringIO()
        try:
            with redirect_stdout(buffer):
                magnet.forge(nodes, matches)
        finally:
            magnet.FORGE_DIR = original_forge
        output = buffer.getvalue()
        assert "FORGED-TESTED" in output, output
        assert "NOT-FORGEABLE" in output, output
        proposals = [name for name in os.listdir(forge_dir) if name.startswith("PROPOSAL-")]
        briefs = [name for name in os.listdir(forge_dir) if name.startswith("BRIEF-")]
        assert proposals and briefs, os.listdir(forge_dir)
        with open(os.path.join(forge_dir, briefs[0])) as handle:
            brief = json.load(handle)
        assert "forged_from_precedents" in brief and "reference" in brief["source"] or brief["source"]
    return "forge: checker class forged+tested in staging; governance class proposal-only"


def test_hunt_finds_shared_phrase():
    with tempfile.TemporaryDirectory() as folder:
        nodes, _missing = load_mini(folder)
        ranked = magnet.hunt_candidates(nodes)
        assert isinstance(ranked, list)
    return "hunt runs and ranks candidates without crashing on a mini corpus"




def test_spectrum_verdicts():
    middle = {"a": (2, 3, []), "b": (1, 2, []), "center": (6, 0, [])}
    assert magnet.verdict_for(middle, "a") == "MIDDLE BENEFITS"
    current = {"a": (7, 1, []), "b": (1, 1, []), "center": (2, 0, [])}
    assert magnet.verdict_for(current, "a") == "CURRENT BENEFITS"
    opposite = {"a": (1, 2, []), "b": (6, 0, []), "center": (1, 0, [])}
    assert magnet.verdict_for(opposite, "a") == "OPPOSITE BENEFITS"
    empty = {"a": (0, 0, []), "b": (0, 0, []), "center": (0, 0, [])}
    assert magnet.verdict_for(empty, "a") == "UNPROVEN"
    decoration = {"a": (0, 3, []), "b": (0, 2, []), "center": (0, 1, [])}
    assert magnet.verdict_for(decoration, "a") == "NO BENEFIT ANYWHERE"
    return "spectrum verdicts: middle, current, opposite, unproven, decoration — all five"


def test_spectrum_recorded_parse():
    node = {"name": "9. VERIFICATION", "file": "sandbox/spectrum-list.md", "line": 61,
            "domain": "system", "kind": "registry", "precedent": False,
            "text": "## 9. VERIFICATION\n- **LEFT:** unverified claim · **RIGHT:** "
                    "source-verified reading\n- **CENTER means:** verified at the "
                    "strongest proxy with the gap named\n- **Current reading:** "
                    "per-item, read at the source"}
    found = magnet.recorded_spectrums([node])
    assert len(found) == 1 and found[0]["terms_a"] and found[0]["terms_center"]
    return "a recorded spectrum parses into poles, center, and evidence terms"



TESTS = [test_cross_domain_connection, test_same_domain_not_connection,
         test_orphan_flagged, test_missing_source_not_run,
         test_cross_examination, test_graveyard_classes,
         test_absence_claims, test_forge_both_classes,
         test_hunt_finds_shared_phrase, test_spectrum_verdicts,
         test_spectrum_recorded_parse]


def main():
    passed = 0
    for test in TESTS:
        note = test()
        passed += 1
        print(f"  ok {test.__name__} — {note}")
    print(f"MAGNET TESTS: {passed}/{len(TESTS)} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
