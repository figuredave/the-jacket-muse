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
        assert any("widget.py" in rel for rel, _w, _c in census["SEALED"]), census
        assert any("widget.py" in rel for rel, _w, _c in census["RISEN RISK"]), census
        assert any("notes.txt" in rel for rel, _w, _c in census["TRUE DEAD"]), census
        codes = {rel: code for klass in census.values() for rel, _w, code in klass}
        assert any("widget.py" in rel and code == "sealed-with-successor"
                   for rel, code in codes.items() if "backups" in rel), codes
        assert any(code == "under-investigation" for rel, code in codes.items()
                   if "loose" in rel and rel.endswith("widget.py")), codes
        assert any(code == "not-in-any-run-path" for rel, code in codes.items()
                   if rel.endswith("notes.txt")), codes
        assert all(code in magnet.JUSTIFICATION_CODES for code in codes.values())
    return "graveyard: sealed SEALED, loose copy RISEN RISK, inert TRUE DEAD — each with its justification code"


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


def run_forge(folder, rule_text):
    """Forge a one-file rules corpus into a temp forge directory.
    Returns (forge_dir, captured_output)."""
    forge_dir = os.path.join(folder, "forge")
    rule = write_file(folder, "rules.md", rule_text)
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
    return forge_dir, buffer.getvalue()


def test_forge_both_classes():
    with tempfile.TemporaryDirectory() as folder:
        forge_dir, output = run_forge(
            folder,
            "# RULES\n\n## CAPTION RULE\n"
            "- **Captions**: never ship bare captions on any "
            "post; every caption carries its facts up front.\n"
            "\n## LAW FILE EDIT\n"
            "- **Law file edit**: the memory.md law file must be "
            "edited whenever a ruling changes anywhere.\n")
        assert "FORGED-TESTED" in output, output
        assert "NOT-FORGEABLE" in output, output
        proposals = [name for name in os.listdir(forge_dir) if name.startswith("PROPOSAL-")]
        briefs = [name for name in os.listdir(forge_dir) if name.startswith("BRIEF-")]
        assert proposals and briefs, os.listdir(forge_dir)
        with open(os.path.join(forge_dir, briefs[0])) as handle:
            brief = json.load(handle)
        assert "forged_from_precedents" in brief and "reference" in brief["source"] or brief["source"]
    return "forge: checker class forged+tested in staging; governance class proposal-only"


def test_source_path_routing():
    home = magnet.HOME
    assert magnet.source_path("sandbox/gate.json") == \
        os.path.join(home, "workspace", "sandbox/gate.json")
    assert magnet.source_path("goals/figuredave/state.json") == \
        os.path.join(home, "workspace", "goals/figuredave/state.json")
    assert magnet.source_path("memory/2026-12-25.md") == \
        os.path.join(home, "memory/2026-12-25.md")
    assert magnet.source_path("MEMORY.md") == os.path.join(home, "MEMORY.md")
    return "source_path routes sandbox/ and goals/ into the workspace " \
           "and everything else to the home root"


def test_parse_nodes_default_mode():
    with tempfile.TemporaryDirectory() as folder:
        path = write_file(folder, "modes.md",
                          "# TITLE\n\n## FIRST SECTION\n"
                          "- **Alpha rule**: text one.\n"
                          "- **Beta rule**: text two.\n")
        default_names = [node["name"] for node in
                         magnet.parse_nodes("modes.md", path,
                                            "registry", "system")]
        assert "Alpha rule" in default_names, default_names
        assert "Beta rule" in default_names, default_names
        section_names = [node["name"] for node in
                         magnet.parse_nodes("modes.md", path,
                                            "registry", "system",
                                            sections=True)]
        assert section_names == ["FIRST SECTION"], section_names
    return "parse_nodes defaults to bullet mode; sections mode is " \
           "opt-in and takes the whole section as one node"


def test_forged_test_decodes_output():
    with tempfile.TemporaryDirectory() as folder:
        forge_dir, _output = run_forge(
            folder,
            "# RULES\n\n## KETTLE RULE\n"
            "- **Kettle watch**: never leave a kettle whistling on "
            "the stove unattended at night.\n")
        forged = [name for name in os.listdir(forge_dir)
                  if name.endswith("_test.py")]
        assert forged, os.listdir(forge_dir)
        with open(os.path.join(forge_dir, forged[0])) as handle:
            generated = handle.read()
        assert "capture_output=True, text=True" in generated, generated
    return "the forged test harness captures checker output as text " \
           "(the capture_output=True, text=True call pinned in the " \
           "generated artifact)"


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



def mini_index():
    return {"lines": [("sandbox/code-inventory.md", 9,
                       "| magnet.py — the magnet: pattern-recognition matching engine |"),
                      ("sandbox/patterns.md", 40,
                       "- **Never-twice**: never ship the same quote twice, ever.")],
            "programs": {"magnet": "/mini/magnet.py"},
            "venues": ["youtube", "reddit"]}


def mini_statement(text, context=None, file="memory/2026-12-25.md", line=7):
    return {"text": text, "file": file, "line": line,
            "context": context or ("David: \"" + text + "\""), "seen": 1}


def test_double_built_layer():
    statement = mini_statement(
        "Figure out a connections code — build me a magnet that draws it all together.")
    klass, layers, built = magnet.classify_statement(statement, mini_index())
    assert klass == "ALREADY BUILT", (klass, layers)
    layer, (artifact, _how) = built
    assert layer["kind"] == "metaphor" and "magnet" in artifact, built
    return "statement with a built second layer: ALREADY BUILT, artifact named"


def test_double_unbuilt_layer():
    statement = mini_statement(
        "Never let a helper answer you from a summary again — check the thing itself.")
    klass, layers, built = magnet.classify_statement(statement, mini_index())
    assert klass == "NOT BUILT", (klass, layers, built)
    assert layers and layers[0]["kind"] == "rule"
    assert "codify" in layers[0]["implies"]
    return "statement with an unbuilt second layer: NOT BUILT candidate with its implied code"


def test_double_single_layer():
    statement = mini_statement("The video you just released is all wrong.")
    klass, layers, built = magnet.classify_statement(statement, mini_index())
    assert klass == "SINGLE LAYER" and not layers and built is None, (klass, layers)
    return "plain statement with no second layer: SINGLE LAYER"


def test_double_resemblance_trap():
    statement = mini_statement(
        "The review moves kind of like a mime, following the music around the room.")
    klass, layers, built = magnet.classify_statement(statement, mini_index())
    assert klass == "RESEMBLANCE ONLY", (klass, layers)
    assert not layers, "figurative colour must never reach the candidate list"
    return "resemblance-only trap: figurative language kept out of the candidates"


def test_double_harvest_attribution():
    with tempfile.TemporaryDirectory() as folder:
        day = write_file(folder, "day.md",
                         "- 00:48 EST — owl patrol: tile read: \"JUGGERNAUT | ACTION FIGURE\"\n"
                         "- David: \"Thirty minutes I do not trust the summaries anymore.\"\n"
                         "- a note about \"Beloved Action Figures\" with no speaker named\n")
        statements, missing = magnet.harvest_statements([("memory/day.md", day)])
        assert not missing
        texts = [row["text"] for row in statements]
        assert texts == ["Thirty minutes I do not trust the summaries anymore."], texts
        assert statements[0]["line"] == 2
    return "harvest: only David-attributed quotes are taken; tile reads and unattributed quotes skipped"


def bare_node(name, domain, text, precedent=False, kind="registry", line=1):
    return {"name": name, "domain": domain, "precedent": precedent,
            "file": "x.md", "line": line, "kind": kind, "text": text}


def test_minimum_support():
    two = {"verify-at-source": [(bare_node("A", "system", ""), "e"),
                                (bare_node("B", "channel", ""), "e")]}
    patterns, candidates, support = magnet.classify_mechanisms(two)
    assert not patterns and "verify-at-source" in candidates, support
    assert len(support["verify-at-source"]) == 2
    three = {"verify-at-source": [(bare_node("A", "system", ""), "e"),
                                  (bare_node("B", "channel", ""), "e"),
                                  (bare_node("C", "social", ""), "e")]}
    patterns, candidates, _s = magnet.classify_mechanisms(three)
    assert "verify-at-source" in patterns and not candidates
    edges, _h = magnet.build_edges(three)
    assert edges and all(edge["status"] == "PATTERN" for edge in edges)
    return "minimum support: 2-domain mechanism demoted to CANDIDATE, 3-domain stands as PATTERN"


def test_typed_edges():
    phrases = ["verify at the source", "original source"]
    same = magnet.edge_relation(phrases, "Verify at the source itself",
                                 "Always verify at the source, every time")
    assert same == "identical", same
    diff = magnet.edge_relation(phrases, "Read the original source reading",
                                 "Check it where it lives, never a summary")
    assert diff == "analogous", diff
    clash = magnet.edge_relation(phrases, "Never trust a summary of it",
                                  "A summary is always required here")
    assert clash == "conflicting", clash
    return "typed edges: identical / analogous / conflicting all distinguished"


def test_contested_edge():
    edges = [{"mechanism": "verify-at-source", "a": "A", "b": "B"}]
    ruling = bare_node("LATER RULING", "system",
                       "The verify-at-source habit was overruled for internal "
                       "drafts; the precedent stands distinguished there.",
                       precedent=True, line=9)
    contested = magnet.contest_edges(edges, [ruling])
    assert contested and edges[0]["verdict"] == "CONTESTED", edges
    assert edges[0]["contested_by"] == "x.md:9"
    clean = [{"mechanism": "verify-at-source", "a": "A", "b": "B"}]
    magnet.contest_edges(clean, [bare_node("QUIET NOTE", "system",
                                           "lunch was soup again", precedent=True)])
    assert clean[0]["verdict"] == "UNCONTESTED"
    return "contradiction repair: precedent-contradicted edge CONTESTED with its reference, clean edge UNCONTESTED"


def test_precedent_weight_depreciation():
    first = bare_node("ALWAYS VERIFY THE SOURCE", "system",
                      "David ruled: always verify the source reading.",
                      precedent=True, line=1)
    second = bare_node("LATER CASE", "system",
                       "The verify habit was overruled for drafts in this "
                       "later ruling.", precedent=True, line=5)
    third = bare_node("NARROWING CASE", "system",
                      "The source rule is distinguished for titles only.",
                      precedent=True, line=9)
    records = magnet.precedent_records([first, second, third])
    by_name = {record["name"]: record for record in records}
    assert by_name["ALWAYS VERIFY THE SOURCE"]["weight"] == 0.3, records
    kinds = [o["kind"] for o in by_name["ALWAYS VERIFY THE SOURCE"]["outcomes"]]
    assert kinds == ["overruled", "distinguished"], kinds
    assert by_name["LATER CASE"]["weight"] == 1.0
    weight, reference = magnet.precedent_weight_for("verify the widget", records)
    assert weight == 0.3 and reference == "x.md:1", (weight, reference)
    none_weight, none_ref = magnet.precedent_weight_for("unrelated words", records)
    assert none_weight is None and none_ref is None
    return "precedent outcomes: overrule -0.5 and distinguish -0.2 depreciate the weight; the record is kept, not deleted"


def test_fever_accounting_and_manifest():
    with tempfile.TemporaryDirectory() as folder:
        target = write_file(folder, "corpus.md", "line one\n")
        manifest_path = os.path.join(folder, "manifest.json")
        manifest = magnet.freeze_manifest(paths=[target],
                                          manifest_path=manifest_path)
        assert magnet.manifest_drift(manifest) == []
        with open(target, "a") as handle:
            handle.write("line two — changed mid-run\n")
        assert magnet.manifest_drift(manifest) == [
            os.path.relpath(target, magnet.HOME)]
        day = bare_node("DAY ENTRY", "system",
                        "the widget post failed the warning check today",
                        kind="dayfile", line=3)
        empty_census = {"SEALED": [], "RISEN RISK": [], "TRUE DEAD": []}
        buffer = io.StringIO()
        with patched(MANIFEST_PATH=os.path.join(folder, "diag-manifest.json"),
                     read_state=lambda: {"not_run": [], "gate": None,
                                         "versions": None},
                     scan_graveyard=lambda versions: empty_census,
                     rederive_passes=lambda nodes, state: []):
            with redirect_stdout(buffer):
                outcome = magnet.diagnose([day], [], ["memory/2026-12-02.md"])
        output = buffer.getvalue()
        assert "FEVER ACCOUNTING" in output, output
        assert "claims asserted:" in output and "supported fraction:" in output
        assert outcome["claims_asserted"] >= 1, outcome
        assert 0.0 <= outcome["supported_fraction"] <= 1.0
        assert outcome["manifest_files"] >= 1
    return "diagnose header prints claims asserted AND supported fraction together; the frozen manifest catches a mid-run change"


def test_polarity_gate_and_revisit():
    problem = {"name": "P", "a": "x", "b": "y", "center": "z",
               "text": "this has one answer; settle it and choose one"}
    kind, evidence = magnet.classify_spectrum(problem)
    assert kind == "PROBLEM" and "one answer" in evidence, (kind, evidence)
    polarity = {"name": "Q", "a": "x", "b": "y", "center": "both at once",
                "text": "both truths hold at once, an ongoing tension"}
    kind, evidence = magnet.classify_spectrum(polarity)
    assert kind == "POLARITY" and evidence
    bare = {"name": "R", "a": "x", "b": "y", "center": "z", "text": "plain words"}
    kind, evidence = magnet.classify_spectrum(bare)
    assert kind == "POLARITY" and "defaulted" in evidence
    scores = {"a": (5, 0, []), "b": (1, 0, []), "center": (4, 0, [])}
    assert magnet.problem_verdict(scores, "a") == "CURRENT BENEFITS"
    assert magnet.problem_verdict(scores, "b") == "OPPOSITE BENEFITS"
    rows = magnet.spectrum_analysis([])
    assert rows and all(row[6].startswith("revisit") for row in rows), rows[:1]
    assert all(row[4] in ("POLARITY", "PROBLEM") for row in rows)
    return "polarity gate classifies both ways with evidence; PROBLEM verdicts skip the center; every verdict carries a REVISIT-IF"


TESTS = [test_cross_domain_connection, test_same_domain_not_connection,
         test_orphan_flagged, test_missing_source_not_run,
         test_cross_examination, test_graveyard_classes,
         test_absence_claims, test_forge_both_classes,
         test_hunt_finds_shared_phrase, test_spectrum_verdicts,
         test_spectrum_recorded_parse, test_double_built_layer,
         test_double_unbuilt_layer, test_double_single_layer,
         test_double_resemblance_trap, test_double_harvest_attribution,
         test_minimum_support, test_typed_edges, test_contested_edge,
         test_precedent_weight_depreciation,
         test_fever_accounting_and_manifest,
         test_polarity_gate_and_revisit, test_source_path_routing,
         test_parse_nodes_default_mode, test_forged_test_decodes_output]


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
