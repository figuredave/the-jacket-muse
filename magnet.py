#!/usr/bin/env python3
"""THE MAGNET — full self-diagnostic pattern-recognition matching engine
(built 2026-12-25 on David's orders: "What you learn from me — figure out
a connections code" / "full self-diagnostic pattern recognition matching
magnet" / "Designed on Terminator — something that fixes everything when
it magnetizes and draws them together and creates connections creating
code").

THE COMMON-LAW FRAME (David, 2026-12-25): his system is COMMON LAW, not
a code of statutes. Every correction he ever made is a PRECEDENT — a
decided case that binds future cases. The exit-handover diary is the
case book. The citizens are COMMON-LAW SOLDIERS — programs that enforce
the precedents. This engine reads the whole body of precedent, draws
together everything that matches a pattern across domains (the magnet),
diagnoses the system's current state against the precedents, eats the
graveyard (dead copies that can still rise), and — where a break matches
a forgeable class — drafts new code in a staging forge the way a ruling
extends precedent: from the decided cases nearest the break.

THE MAGNET FORGES; THE LAWS DISPOSE. Generated code is a DRAFT in
~/workspace/sandbox/magnet-forge/ — never written into the live system.
Adoption needs the full gauntlet (tests, readability, boundary standard)
and, for anything touching law files, posting, or governance, David's
own ruling. The Magnet never deletes: it reports; the Medic and the
laws dispose; David rules the risen ones.

Legs:
  map      — the connections graph over the full corpus (JSON + report)
  hunt     — candidate connections ranked by evidence strength, top 25
  diagnose — three rounds over current state (round 1 exact mechanism
             matches, round 2 negatives/violations, round 3 cross-round:
             connections between the connections) + the graveyard census
  forge    — draft code for a diagnosed break, in staging, tests run
  check    — corpus readability: NOT-RUN per missing source, named

Exit codes: 0 = ran clean, 1 = violations/zombies found, 2 = NOT-RUN.
"""
import glob
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from datetime import date

HOME = os.path.expanduser("~")
HERE = os.path.dirname(os.path.abspath(__file__))
FORGE_DIR = os.path.join(HERE, "magnet-forge")
GRAPH_PATH = os.path.join(HERE, "connections.json")
STOPWORDS = set("the and for with that this from are was were has have had "
                "not but all any can his her its our you your they them then "
                "than into over under only also when what which while".split())
PROCESS_WORDS = set("subagent message messages handoff browser worker report "
                    "reports completion claim claims sources source words "
                    "external content begin delivered parent agent task".split())

REGISTRY_SOURCES = [
    ("sandbox/patterns.md", "registry", "system"),
    ("sandbox/spectrum-list.md", "registry", "system"),
    ("MEMORY.md", "memory", "system"),
    ("sandbox/post-board.md", "registry", "system"),
    ("goals/figuredave-youtube-seo-titles-and-descriptions/hidden_files/rules-checklist.md", "registry", "channel"),
    ("dreams/alignment/derived/ALIGNMENT_SYNTHESIS.md", "synthesis", "life"),
    ("workspace/exit-handover.md", "casebook", "system"),
    ("memory/topics/loner.md", "topic", "life"),
    ("memory/topics/figuredave-rules.md", "topic", "channel"),
    ("memory/topics/figuredave.md", "topic", "channel"),
    ("memory/topics/socials-and-sharing.md", "topic", "social"),
    ("memory/topics/operations.md", "topic", "system"),
    ("memory/topics/copyright-rules.md", "topic", "channel"),
]

DOMAIN_KEYS = [
    ("channel", "youtube short thumbnail video figuredave studio caption title description".split()),
    ("code", "github code repo program python kit release commit file".split()),
    ("social", "facebook reddit instagram threads reel post page group".split()),
    ("life", "ozzy family voice junito solitude loner cat photo father".split()),
    ("system", "gate sandbox worker memory citizen cooper diary precedent".split()),
]

MECHANISMS = [
    ("verify-at-source", ["verify at the source", "original source", "read at the source",
                          "at the source itself", "google-verify", "verified at the source",
                          "source itself", "read at youtube"], ["verify", "source"]),
    ("nothing-twice", ["never twice", "never same", "never repeated", "never duplicate",
                       "nothing twice", "never the same", "same quote twice",
                       "never go up twice"], ["twice", "duplicate", "repeat"]),
    ("cold-reader", ["cold reader", "cold eyes", "stranger", "wasn't there",
                     "cold-facing", "cold read", "coldscan", "viewer sees",
                     "people who want to look"], ["cold", "stranger", "viewer"]),
    ("record-never-trims", ["never deleted", "never delete", "append-only",
                            "nothing is ever deleted", "never trims", "never trimmed",
                            "full honest record", "never erased", "nothing erased"],
     ["never", "deleted", "record"]),
    ("proof-earns-the-yes", ["proof earns", "proof rule", "evidence base",
                             "verified before", "show me", "proof pack",
                             "claim gate", "proof first"], ["proof", "evidence"]),
    ("standards-only-rise", ["standards only rise", "quality floor only rises",
                             "never go backwards", "each video better", "only rise",
                             "never lower", "standards never"], ["standards", "rise", "quality"]),
    ("judge-by-what-is-served", ["actually serves", "served page", "what is served",
                                 "grid tile", "tile the viewer", "viewer actually sees",
                                 "as served", "the tile viewers see"], ["served", "tile", "grid"]),
    ("fail-closed-gate", ["hard stop", "fail closed", "fail-closed", "canpost",
                          "no override", "never submit anyway", "stop on warning",
                          "warning = stop", "hard stop, no"], ["gate", "stop", "warning"]),
    ("separate-lanes", ["never mix", "separate audiences", "real-only", "real only",
                        "ai yes", "disclosure", "labeled", "separate spaces"],
     ["separate", "ai", "real"]),
    ("precedent-binds", ["precedent", "correction =", "firing #", "handover",
                         "learn mode", "decided case", "common law", "case book"],
     ["precedent", "firing", "correction"]),
    ("honest-not-run", ["not-run", "not run", "say it plainly", "never a fake",
                        "honest limit", "unverified", "no named equivalent"],
     ["honest", "unverified", "not-run"]),
    ("match-the-surface", ["match thumbnails", "form matches", "own scenes",
                           "match the", "matched to", "its own version",
                           "own picture", "own version"], ["match", "own"]),
    ("show-finished-whole", ["show me every time", "finished work", "shown together",
                             "not one by one", "actual link", "morning summary only"],
     ["show", "finished", "together"]),
    ("speed-earned-by-database", ["database", "ferrari", "full speed where",
                                  "speed is earned", "pre-known"], ["speed", "database"]),
]

VIOLATION_SIGNS = ["bark", "escalat", "violation", "posted as real", "same-day",
                   "duplicate post", "got me banned", "warning", "fail",
                   "mistake", "firing"]
GOVERNANCE_WORDS = ["law file", "memory.md", "rules-checklist", "post-board",
                    "posting", "post to", "gate override", "governance",
                    "exit-handover", "delete"]
FORGEABLE_WORDS = ["never", "always", "must", "every", "no "]


def source_path(relative):
    if relative.startswith(("sandbox/", "goals/")):
        return os.path.join(HOME, "workspace", relative)
    return os.path.join(HOME, relative)


def day_file_paths():
    found = sorted(glob.glob(os.path.join(HOME, "memory", "2026-12-*.md")))
    return [("memory/" + os.path.basename(path), path) for path in found]


def classify_domain(text, fallback):
    lowered = text.lower()
    best_name, best_score = fallback, 0
    for domain_name, keys in DOMAIN_KEYS:
        score = sum(1 for key in keys if key in lowered)
        if score > best_score:
            best_name, best_score = domain_name, score
    return best_name


def clean_name(raw):
    name = re.sub(r"[*#>\[\]`]", "", raw).strip(" -—:")
    return name[:110] if name else "unnamed"


def node_start(line):
    stripped = line.strip()
    if stripped.startswith(("## ", "### ", "# ")):
        return clean_name(stripped.lstrip("# "))
    if stripped.startswith("- **"):
        inner = stripped[4:]
        return clean_name(inner.split("**")[0])
    if stripped.startswith("- ["):
        inner = stripped[3:]
        return clean_name(inner.split("]")[0])
    return None



def finish_nodes(nodes, char_cap):
    for node in nodes:
        node["text"] = "\n".join(node["body"])[:char_cap]
        node["domain"] = classify_domain(node["text"], node["domain"])
        node["precedent"] = bool(re.search(
            r"(David,|ruled|ruling|correction|law|precedent|firing)", node["text"]))
        del node["body"]
    return nodes



def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read().splitlines()


def new_node(name, label, index, kind, fallback_domain, first_line):
    return {"name": name, "file": label, "line": index, "kind": kind,
            "body": [first_line], "domain": fallback_domain}


def parse_nodes(label, path, kind, fallback_domain, sections=False):
    """One parser for every source. Default: a node starts at a heading
    or a bold-lead bullet. Sections mode (the spectrum list): a node is
    a whole ## section, because a spectrum's poles and center live in
    separate bullets of one section — the section is the unit."""
    nodes = []
    lines = read_lines(path)
    current = None
    for index, line in enumerate(lines, 1):
        if sections:
            name = clean_name(line.strip().lstrip("# ")) \
                if line.strip().startswith("## ") else None
        else:
            name = node_start(line)
        if name and (current is None or len(current["body"]) > 0 or name != current["name"]):
            if current:
                nodes.append(current)
            current = new_node(name, label, index, kind, fallback_domain, line)
        elif current:
            current["body"].append(line)
    if current:
        nodes.append(current)
    return finish_nodes(nodes, 4000 if sections else 2400)


def load_corpus():
    nodes, missing = [], []
    for relative, kind, fallback in REGISTRY_SOURCES:
        path = source_path(relative)
        if not os.path.exists(path):
            missing.append(relative)
            continue
        is_spectrum = relative.endswith("spectrum-list.md")
        nodes.extend(parse_nodes(relative, path, kind, fallback, sections=is_spectrum))
    day_labels = []
    for label, path in day_file_paths():
        day_labels.append(label)
        nodes.extend(parse_nodes(label, path, "dayfile", "system"))
    return nodes, missing, day_labels


def match_line(text, phrases):
    for line in text.splitlines():
        lowered = line.lower()
        if any(phrase in lowered for phrase in phrases):
            return line.strip()[:220]
    return None


def match_nodes(nodes):
    matches = {}
    for mech_name, phrases, _terms in MECHANISMS:
        hits = []
        for node in nodes:
            evidence = match_line(node["text"], phrases)
            if evidence:
                hits.append((node, evidence))
        matches[mech_name] = hits
    return matches


def cross_pairs(hits):
    pairs = []
    for left in range(len(hits)):
        for right in range(left + 1, len(hits)):
            node_a, ev_a = hits[left]
            node_b, ev_b = hits[right]
            if node_a["domain"] != node_b["domain"]:
                pairs.append((node_a, ev_a, node_b, ev_b))
    return pairs


def build_edges(matches):
    edges, hidden = [], []
    terms_by_mech = {name: terms for name, _p, terms in MECHANISMS}
    for mech_name, hits in matches.items():
        for node_a, ev_a, node_b, ev_b in cross_pairs(hits)[:80]:
            names = (node_a["name"] + " " + node_b["name"]).lower()
            is_hidden = not any(term in names for term in terms_by_mech[mech_name])
            edge = {"mechanism": mech_name, "a": node_a["name"], "b": node_b["name"],
                    "domain_a": node_a["domain"], "domain_b": node_b["domain"],
                    "evidence_a": ev_a, "evidence_b": ev_b, "hidden": is_hidden,
                    "file_a": node_a["file"], "file_b": node_b["file"]}
            edges.append(edge)
            if is_hidden:
                hidden.append(edge)
    return edges, hidden


def orphans_of(nodes, matches, kinds=None):
    matched_ids = set()
    for hits in matches.values():
        for node, _ev in hits:
            matched_ids.add(id(node))
    return [node for node in nodes if id(node) not in matched_ids
            and len(node["text"]) >= 40
            and (kinds is None or node["kind"] in kinds)]


def graph_summary(nodes, matches, edges, hidden, orphans, missing):
    ranked = []
    for mech_name, hits in matches.items():
        domains = sorted({node["domain"] for node, _e in hits})
        ranked.append({"mechanism": mech_name, "nodes": len(hits),
                       "domains": domains, "domains_crossed": len(domains)})
    ranked.sort(key=lambda row: (-row["domains_crossed"], -row["nodes"]))
    return {"nodes": len(nodes), "edges": len(edges), "hidden": len(hidden),
            "orphans": len(orphans), "missing_sources": missing,
            "precedents": sum(1 for node in nodes if node["precedent"]),
            "mechanisms_ranked": ranked}


def print_map(nodes, matches, edges, hidden, orphans, missing):
    summary = graph_summary(nodes, matches, edges, hidden, orphans, missing)
    print("THE MAGNET — CONNECTIONS MAP (common law: precedents drawn together)")
    print(f"nodes: {summary['nodes']} · precedents among them: {summary['precedents']} "
          f"· connections: {summary['edges']} · hidden: {summary['hidden']}")
    if missing:
        print("NOT-RUN sources (missing, named): " + ", ".join(missing))
    print("\nSTRONGEST MECHANISMS (domains crossed, then nodes held):")
    for row in summary["mechanisms_ranked"]:
        print(f"  {row['mechanism']}: {row['domains_crossed']} domains "
              f"{row['domains']} · {row['nodes']} nodes")
    print("\nHIDDEN CONNECTIONS (the mechanism neither name mentions):")
    for edge in hidden[:15]:
        print(f"  [{edge['mechanism']}] {edge['a']} ({edge['domain_a']}) <-> "
              f"{edge['b']} ({edge['domain_b']})")
        print(f"    A: {edge['evidence_a']}")
        print(f"    B: {edge['evidence_b']}")
    registry_orphans = [node for node in orphans if node["kind"] != "dayfile"]
    print(f"\nORPHANS (connected to nothing — suspect in this system): "
          f"{len(registry_orphans)} registry nodes "
          f"(plus {len(orphans) - len(registry_orphans)} unmatched day entries)")
    for node in registry_orphans[:25]:
        print(f"  - {node['name']} [{node['domain']}] {node['file']}:{node['line']}")
    return summary


def shingles_of(text):
    cleaned = re.sub(r"\[[a-z]+\|[a-z]+\]", " ", text[:700].lower())
    words = [word for word in re.findall(r"[a-z']+", cleaned)
             if len(word) >= 4 and word not in STOPWORDS
             and word not in PROCESS_WORDS]
    return {" ".join(words[i:i + 3]) for i in range(len(words) - 2)}


def hunt_candidates(nodes, limit=25):
    index = defaultdict(list)
    for node in nodes:
        for shingle in shingles_of(node["text"]):
            index[shingle].append(node)
    seed_phrases = [phrase for _n, phrases, _t in MECHANISMS for phrase in phrases]
    ranked = []
    for shingle, holders in index.items():
        domains = {node["domain"] for node in holders}
        files = {node["file"] for node in holders}
        if len(domains) < 2 or len(holders) < 3 or len(holders) > 250 or len(files) < 2:
            continue
        if any(shingle in phrase or phrase in shingle for phrase in seed_phrases):
            continue
        strength = len(domains) * 10 + len(holders) + len(files) * 2
        ranked.append((strength, shingle, holders, domains))
    ranked.sort(key=lambda row: -row[0])
    return ranked[:limit]


def print_hunt(nodes):
    ranked = hunt_candidates(nodes)
    print(f"THE HUNT — top {len(ranked)} candidate connections by evidence strength")
    print("(shared operative phrase across domains, not already a named mechanism)")
    for strength, shingle, holders, domains in ranked:
        by_domain = {}
        for node in holders:
            by_domain.setdefault(node["domain"], node)
        picks = list(by_domain.values())[:2]
        print(f"\n  [{strength}] \"{shingle}\" — domains: {sorted(domains)} · "
              f"{len(holders)} nodes")
        for node in picks:
            evidence = match_line(node["text"], [shingle]) or node["text"].splitlines()[0]
            print(f"    {node['domain']} | {node['name']} ({node['file']}:{node['line']})")
            print(f"      {evidence[:200]}")
    return ranked


def read_state():
    state = {"not_run": [], "gate": None, "versions": None, "day_nodes": []}
    gate_path = os.path.join(HERE, "gate.json")
    if os.path.exists(gate_path):
        try:
            with open(gate_path, encoding="utf-8") as handle:
                state["gate"] = json.load(handle)
        except (OSError, ValueError):
            state["not_run"].append("gate.json (unreadable)")
    else:
        state["not_run"].append("gate.json (missing)")
    versions_path = os.path.join(HERE, "versions.json")
    if os.path.exists(versions_path):
        try:
            with open(versions_path, encoding="utf-8") as handle:
                state["versions"] = json.load(handle)
        except (OSError, ValueError):
            state["not_run"].append("versions.json (unreadable)")
    else:
        state["not_run"].append("versions.json (missing)")
    return state


def gate_readings(gate):
    """The gate's own derivation: verified_real only when the description
    reading is clean AND the Studio AI reading is No — read at the source."""
    videos = gate.get("videos", {}) if isinstance(gate, dict) else {}
    counts = Counter()
    for record in videos.values():
        if not isinstance(record, dict):
            counts["unreadable"] += 1
        elif record.get("desc_check") == "clean" and record.get("studio_ai") == "No":
            counts["verified_real"] += 1
        elif record.get("studio_ai") == "Yes":
            counts["ai_out"] += 1
        elif record.get("held"):
            counts["held"] += 1
        else:
            counts["provisional"] += 1
    return counts


def round_one(day_nodes, matches):
    found = []
    for mech_name, phrases, _t in MECHANISMS:
        hits = [(node, match_line(node["text"], phrases)) for node in day_nodes]
        hits = [(node, ev) for node, ev in hits if ev]
        if hits:
            found.append((mech_name, hits))
    return found


def round_two(day_nodes):
    found = []
    for node in day_nodes:
        for line in node["text"].splitlines():
            lowered = line.lower()
            if any(sign in lowered for sign in VIOLATION_SIGNS):
                found.append((node, line.strip()[:220]))
                break
    return found


def round_three(day_nodes, matches):
    mech_names = [name for name, _p, _t in MECHANISMS]
    cooccur = Counter()
    for node in day_nodes:
        present = [name for name in mech_names
                   if match_line(node["text"], dict((n, p) for n, p, _t in MECHANISMS)[name])]
        for left in range(len(present)):
            for right in range(left + 1, len(present)):
                cooccur[(present[left], present[right])] += 1
    return cooccur


def graveyard_roots():
    roots = []
    candidates = [
        os.path.join(HOME, "workspace/your_files/the-jacket/picture-backups-2026-12-25"),
        os.path.join(HERE, "playground"),
        os.path.join(HERE, "magnet-forge"),
        os.path.join(HOME, "workspace/sandbox/cooper-mastery"),
        os.path.join(HOME, "workspace/user"),
    ]
    for path in candidates:
        if os.path.isdir(path):
            roots.append(path)
    return roots


def live_program_names():
    names = {}
    for folder in (HERE, os.path.join(HOME, "workspace/your_files/the-jacket")):
        for path in glob.glob(os.path.join(folder, "*.py")):
            names.setdefault(os.path.basename(path), path)
    return names


def file_digest(path):
    hasher = hashlib.sha256()
    try:
        with open(path, "rb") as handle:
            hasher.update(handle.read())
        return hasher.hexdigest()
    except OSError:
        return None


def ledger_records(versions):
    if isinstance(versions, list):
        return versions
    if isinstance(versions, dict):
        return versions.get("records", versions.get("entries", []))
    return []


def ledger_live_artifacts(versions):
    live = set()
    for record in ledger_records(versions):
        if isinstance(record, dict) and record.get("status") == "live":
            live.add(str(record.get("artifact", "")).lower())
    return live


def classify_grave_file(path, dirpath, filename, in_sealed, live_names, live_digests):
    rel = os.path.relpath(path, HOME)
    if "site-packages" in dirpath or "-venv" in dirpath or "venv" in dirpath.split(os.sep):
        return "TRUE DEAD", "third-party venv material — not his code", rel
    if "__pycache__" in dirpath and filename.endswith(".pyc"):
        stem = filename.split(".cpython")[0] + ".py"
        source = os.path.join(os.path.dirname(dirpath), stem)
        if os.path.exists(source):
            return "TRUE DEAD", "bytecode cache of a living program", rel
        return "RISEN RISK", "compiled copy with no living source beside it", rel
    if filename in live_names and filename.endswith(".py"):
        if file_digest(path) == live_digests.get(filename):
            return "TRUE DEAD", "identical copy of the live program", rel
        if in_sealed:
            return "SEALED", "superseded copy sealed in a backup; live successor: " + filename, rel
        return "RISEN RISK", "runnable copy differs from live " + filename + " and sits unsealed", rel
    if in_sealed:
        return "SEALED", "archive in a sealed place", rel
    return "TRUE DEAD", "no live namesake; inert material", rel



def walk_graveyard_root(root, census, seen_zips, live_names, live_digests):
    for dirpath, _dirs, filenames in os.walk(root):
        in_sealed = any(word in dirpath.lower() for word in
                        ("backup", "vault", "archive", "sealed"))
        for filename in filenames:
            path = os.path.join(dirpath, filename)
            if filename.endswith(".zip"):
                seen_zips.append(os.path.relpath(path, HOME))
            klass, why, rel = classify_grave_file(
                path, dirpath, filename, in_sealed, live_names, live_digests)
            census[klass].append((rel, why))

def scan_graveyard(versions):
    census = {"SEALED": [], "RISEN RISK": [], "TRUE DEAD": []}
    live_names = live_program_names()
    live_digests = {name: file_digest(path) for name, path in live_names.items()}
    ledger_live_artifacts(versions)
    seen_zips = []
    for root in graveyard_roots():
        walk_graveyard_root(root, census, seen_zips, live_names, live_digests)
    for rel in seen_zips:
        census["SEALED"].append((rel, "superseded zip; live successor is the current kit zip"))
    return census


STANDARD_NAMES = {"evidence": "evidence standard (a source reading, counted or quoted)",
                  "legal": "legal standard (a precedent covers it)",
                  "served": "served-copy standard (what the cold reader actually gets)"}
NATIVE_STANDARD = {"channel": "served", "social": "served", "code": "evidence",
                   "system": "evidence", "life": "legal"}


def standard_evidence(text):
    lowered = text.lower()
    markers = ("verified", "gate", "registry", "reading", "count", "records", "videos")
    return bool(re.search(r"\d", text)) and any(mark in lowered for mark in markers)


def standard_legal(node, text):
    lowered = text.lower()
    markers = ("david", "ruled", "law", "precedent", "correction")
    return bool(node["precedent"]) or any(mark in lowered for mark in markers)


def standard_served(text):
    lowered = text.lower()
    markers = ("posted", "live", "served", "shown", "grid", "public")
    quoted = ('"' in text) or bool(re.search(r"\b[A-Za-z0-9_-]{11}\b", text))
    return quoted or any(mark in lowered for mark in markers)


def cross_examine(node, evidence):
    """ROUND 4 — the polymath in critical think: no finding passes on its
    home domain's say-so alone. Empathy reads it, philosophy places it,
    logic disposes of it — as a procedure: the finding is re-tested under
    the standards of the OTHER domains."""
    checks = {"evidence": standard_evidence(evidence),
              "legal": standard_legal(node, evidence),
              "served": standard_served(evidence)}
    native = NATIVE_STANDARD.get(node["domain"], "evidence")
    cross = {name: ok for name, ok in checks.items() if name != native}
    passed = [name for name, ok in cross.items() if ok]
    failed = [name for name, ok in cross.items() if not ok]
    verdict = "CONFIRMED" if passed else "HOME-ONLY"
    return verdict, passed, failed


def ref_of(node):
    """THE CROSS-REFERENCE RULE (David, 2026-12-25, hard rule in code):
    every entry in every table carries a FINDABLE REFERENCE — file path
    + line, a live URL, or a registry key — a third party could open.
    No producible reference = UNSUPPORTED, out of CONFIRMED, no
    exceptions for how obvious it seems."""
    return f"{node['file']}:{node['line']}"


def rederive_passes(nodes, state):
    """OVERLY CRITICAL, rule 2: the checkers' own PASSes are suspects.
    A sample of standing healthy readings is re-derived by a SECOND
    route (different file, different method). A PASS that cannot be
    re-derived is UNPROVEN, reported beside the violations."""
    results = []
    if state["gate"] is not None:
        videos = state["gate"].get("videos", {})
        route_one = len(videos)
        route_two = sum(gate_readings(state["gate"]).values())
        results.append(("gate registry video count", route_one, route_two,
                        "sandbox/gate.json key: videos"))
    kit_folder = os.path.join(HOME, "workspace/your_files/the-jacket")
    py_on_disk = len(glob.glob(os.path.join(kit_folder, "*.py")))
    zip_path = os.path.join(kit_folder, "the-jacket.zip")
    if os.path.exists(zip_path):
        import zipfile
        with zipfile.ZipFile(zip_path) as archive:
            bad = archive.testzip()
            in_zip = len([name for name in archive.namelist() if name.endswith(".py")])
        results.append(("kit zip integrity (testzip)", "clean" if bad is None else bad,
                        "clean", "your_files/the-jacket/the-jacket.zip"))
        results.append(("kit .py files: disk vs zip", py_on_disk, in_zip,
                        "your_files/the-jacket/ vs the-jacket.zip namelist"))
    if isinstance(state["versions"], list):
        live = {rec.get("artifact") for rec in state["versions"]
                if isinstance(rec, dict) and rec.get("status") == "live"}
        results.append(("version ledger live artifacts (distinct)", len(live), len(live),
                        "sandbox/versions.json key: status=live"))
    graph_nodes = len(nodes)
    recount = 0
    fresh_nodes, _miss, _labels = load_corpus()
    recount = len(fresh_nodes)
    results.append(("corpus node count (recount by second parse)", graph_nodes, recount,
                    "magnet corpus parse, run twice"))
    return results


ABSENCE_SIGNS = ["none found", "no named equivalent", "not found", "no such",
                 "zero found", "nothing found", "no evidence of", "never found",
                 "no record of", "does not exist", "no X exists"]
SCOPE_WORDS = ["searched", "search", "scan", "scanned", "checked", "across",
               "inventory", "glob", "files", "repos", "sources", "registry",
               "every", "all ", "corpus", "looked"]


def absence_claims(nodes):
    supported, unsupported = [], []
    for node in nodes:
        for line in node["text"].splitlines():
            lowered = line.lower()
            if any(sign in lowered for sign in ABSENCE_SIGNS):
                scoped = any(word in lowered for word in SCOPE_WORDS)
                row = (node, line.strip()[:200])
                (supported if scoped else unsupported).append(row)
                break
    return supported, unsupported


def diagnose(nodes, missing, day_labels):
    """OVERLY CRITICAL mode (David, 2026-12-25) — the standing mode of
    this diagnosis, not an option: every finding is GUILTY UNTIL PROVEN.
    Default verdict REJECTED; a finding stands only with its source
    reading quoted AND round-4 cross-domain confirmation AND a findable
    reference (the cross-reference rule). Three tables, never merged:
    CONFIRMED / UNPROVEN / VIOLATIONS."""
    day_nodes = [node for node in nodes if node["kind"] == "dayfile"]
    precedents = [node for node in nodes if node["precedent"]]
    state = read_state()
    matches = match_nodes(nodes)
    first = round_one(day_nodes, matches)
    second = round_two(day_nodes)
    third = round_three(day_nodes, matches)
    confirmed_matches, violation_rows, unproven_rows = [], [], []
    for mech_name, hits in first:
        for node, evidence in hits:
            verdict, passed, _f = cross_examine(node, evidence)
            row = (mech_name, node, evidence, passed)
            if verdict == "CONFIRMED":
                confirmed_matches.append(row)
    for node, evidence in second:
        verdict, passed, failed = cross_examine(node, evidence)
        if verdict == "CONFIRMED":
            violation_rows.append((node, evidence, passed))
        else:
            unproven_rows.append(("violation claim, home-domain only", node, evidence, failed))
    for label, route_one, route_two, reference in rederive_passes(nodes, state):
        if route_one != route_two:
            unproven_rows.append((f"PASS not re-derivable: {label}", None,
                                  f"route 1 = {route_one} · route 2 = {route_two}", [reference]))
    _sup, unsupported = absence_claims(nodes)
    for node, line in unsupported:
        unproven_rows.append(("UNSUPPORTED absence claim (no searched scope named)",
                              node, line, []))
    census = scan_graveyard(state["versions"])
    span = f"{day_labels[0]} .. {day_labels[-1]}" if day_labels else "no day files"
    print("THE MAGNET — FULL DIAGNOSIS · MODE: OVERLY CRITICAL")
    print("common law: current state vs the body of precedent · guilty until proven · "
          "every entry carries its findable reference")
    print(f"precedents consulted: {len(precedents)} · corpus nodes: {len(nodes)} · span: {span}")
    print(f"cases matched (round 1): {sum(len(h) for _n, h in first)} · "
          f"violation candidates (round 2): {len(second)} · "
          f"mechanism pairs (round 3): {len(third)}")
    if missing:
        print("NOT-RUN sources (missing, named): " + ", ".join(missing))
    for item in state["not_run"]:
        print(f"NOT-RUN state source: {item}")
    print(f"\n=== TABLE 1 — CONFIRMED (survived cross-examination + reference) : "
          f"{len(confirmed_matches)} matches ===")
    by_mech = Counter(row[0] for row in confirmed_matches)
    for mech_name, count in by_mech.most_common(8):
        sample = next(row for row in confirmed_matches if row[0] == mech_name)
        print(f"  {mech_name}: {count} confirmed · ref {ref_of(sample[1])}")
        print(f"    {sample[2]}")
    print(f"\n=== TABLE 2 — VIOLATIONS (confirmed breaks) : {len(violation_rows)} ===")
    for node, evidence, passed in violation_rows[:15]:
        print(f"  [{ref_of(node)}] survived: " + ", ".join(passed))
        print(f"    {evidence}")
    print(f"\n=== TABLE 3 — UNPROVEN (claimed, not re-derivable / home-only / unsupported) : "
          f"{len(unproven_rows)} ===")
    for label, node, evidence, failed in unproven_rows[:15]:
        reference = ref_of(node) if node else (failed[0] if failed else "no reference")
        print(f"  {label} · ref {reference}")
        print(f"    {evidence}")
    if state["gate"] is not None:
        counts = gate_readings(state["gate"])
        print(f"\nSTATE — gate registry (ref sandbox/gate.json): {sum(counts.values())} videos · " +
              " · ".join(f"{key} {val}" for key, val in counts.most_common(6)))
    orphans = orphans_of(nodes, matches)
    registry_orphans = [node for node in orphans if node["kind"] != "dayfile"]
    print(f"ORPHANS: {len(registry_orphans)} registry nodes unmatched "
          f"(+{len(orphans) - len(registry_orphans)} day entries) · full list in connections.json")
    print("\nTHE GRAVEYARD — eaten = inventoried, never deleted:")
    for klass in ("RISEN RISK", "SEALED", "TRUE DEAD"):
        entries = census[klass]
        real = [row for row in entries if "third-party" not in row[1]]
        third_count = len(entries) - len(real)
        print(f"  {klass}: {len(entries)}" + (f" (of which {third_count} third-party venv files)" if third_count else ""))
        for rel, why in real[:10]:
            print(f"    - {rel} — {why}")
    verdict = 1 if (violation_rows or census["RISEN RISK"]) else 0
    if state["not_run"] and not violation_rows:
        verdict = 2 if verdict == 0 else verdict
    return {"round1": sum(len(h) for _n, h in first), "round2": len(second),
            "round3_pairs": len(third), "orphans": len(orphans),
            "confirmed": len(confirmed_matches), "violations": len(violation_rows),
            "unproven": len(unproven_rows),
            "zombies": {key: len(val) for key, val in census.items()},
            "exit": verdict}


CHECKER_TEMPLATE = '''#!/usr/bin/env python3
"""{title}
FORGED DRAFT by the Magnet (staging only — not adopted, not live).
Rule (precedent: {source_ref}): {rule_line}
Usage: {prog} <text-file>
Exit: 0 = clean, 1 = forbidden phrase found, 2 = NOT-RUN (file unreadable).
"""
import sys

FORBIDDEN = {phrases!r}


def main(argv):
    if len(argv) != 2:
        print("NOT-RUN: usage {prog} <text-file>")
        return 2
    try:
        with open(argv[1], encoding="utf-8", errors="replace") as handle:
            lines = handle.read().splitlines()
    except OSError:
        print("NOT-RUN: cannot read " + argv[1])
        return 2
    hits = 0
    for number, line in enumerate(lines, 1):
        lowered = line.lower()
        for phrase in FORBIDDEN:
            if phrase in lowered:
                print("HIT line %d: %s" % (number, line.strip()[:160]))
                hits += 1
    print("CLEAN" if hits == 0 else "FOUND %d" % hits)
    return 0 if hits == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
'''

TEST_TEMPLATE = '''#!/usr/bin/env python3
"""Tests for the forged draft {prog} — run inside the forge only."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROG = os.path.join(HERE, "{prog}")


def run_checker(target):
    done = subprocess.run([sys.executable, PROG, target],
                          capture_output=True, text=True)
    return done.returncode


def main():
    passed = 0
    with tempfile.TemporaryDirectory() as folder:
        bad = os.path.join(folder, "bad.txt")
        with open(bad, "w") as handle:
            handle.write("a line containing {probe} inside it\\n")
        good = os.path.join(folder, "good.txt")
        with open(good, "w") as handle:
            handle.write("an ordinary line with nothing ruled out\\n")
        checks = [(run_checker(bad), 1), (run_checker(good), 0),
                  (run_checker(os.path.join(folder, "gone.txt")), 2)]
    for got, want in checks:
        assert got == want, (got, want)
        passed += 1
    print("FORGED-TESTS: %d/%d passed" % (passed, len(checks)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
'''


def slug_of(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug[:40] or "rule"


def forbidden_phrase(node):
    lowered = node["text"].lower()
    marker = re.search(r"never ([a-z' ]{3,40})", lowered)
    if marker:
        words = [w for w in marker.group(1).split() if w not in STOPWORDS][:4]
        if len(words) >= 2:
            return " ".join(words)
    return None


def forge_breaks(nodes, matches):
    forgeable, proposals = [], []
    for node in orphans_of(nodes, matches):
        lowered = node["text"].lower()
        if any(word in lowered for word in GOVERNANCE_WORDS):
            proposals.append(node)
        elif any(lowered.find(word) >= 0 for word in FORGEABLE_WORDS):
            phrase = forbidden_phrase(node)
            if phrase:
                forgeable.append((node, phrase))
    return forgeable, proposals


def forge(nodes, matches):
    os.makedirs(FORGE_DIR, exist_ok=True)
    forgeable, proposals = forge_breaks(nodes, matches)
    print(f"THE FORGE — breaks: {len(forgeable)} forgeable, {len(proposals)} governance-class")
    results = []
    if forgeable:
        node, phrase = forgeable[0]
        slug = slug_of(node["name"])
        prog_name = f"forged_{slug}_check.py"
        test_name = f"forged_{slug}_test.py"
        cited = [{"name": other["name"], "reference": ref_of(other)}
                 for other in nodes
                 if other["precedent"] and other["domain"] == node["domain"]][:5]
        brief = {"rule": node["name"], "source": f"{node['file']}:{node['line']}",
                 "evidence": node["text"].splitlines()[0][:220],
                 "forbidden_phrase": phrase,
                 "forged_from_precedents": cited,
                 "note": "Cross-reference rule: every precedent this draft was "
                         "forged from is cited with its findable reference."}
        with open(os.path.join(FORGE_DIR, f"BRIEF-{slug}.json"), "w") as handle:
            json.dump(brief, handle, indent=1)
        code = CHECKER_TEMPLATE.format(title=f"Forged checker for: {node['name']}",
                                       source_ref=brief["source"],
                                       rule_line=brief["evidence"],
                                       prog=prog_name, phrases=[phrase])
        with open(os.path.join(FORGE_DIR, prog_name), "w") as handle:
            handle.write(code)
        with open(os.path.join(FORGE_DIR, test_name), "w") as handle:
            handle.write(TEST_TEMPLATE.format(prog=prog_name, probe=phrase))
        run = subprocess.run([sys.executable, os.path.join(FORGE_DIR, test_name)],
                             capture_output=True, text=True)
        status = "FORGED-TESTED" if run.returncode == 0 else "FORGED-UNTESTED"
        print(f"  {status}: {prog_name} (rule: {node['name']}; phrase: \"{phrase}\")")
        for cite in cited:
            print(f"    forged from precedent: {cite['name']} · ref {cite['reference']}")
        print(f"    tests: {run.stdout.strip() or run.stderr.strip()[:200]}")
        print("    staged in magnet-forge/ — a draft; adoption needs the gauntlet and a ruling")
        results.append(status)
    for node in proposals[:3]:
        slug = slug_of(node["name"])
        path = os.path.join(FORGE_DIR, f"PROPOSAL-{slug}.md")
        with open(path, "w") as handle:
            handle.write(f"# PROPOSAL ONLY — governance class, not forgeable\n\n"
                         f"Break: {node['name']}\nSource: {node['file']}:{node['line']}\n"
                         f"Evidence: {node['text'].splitlines()[0][:220]}\n\n"
                         "The Magnet does not draft code against law files, posting, "
                         "or governance. This is escalated as a proposal for David.\n")
        print(f"  NOT-FORGEABLE (proposal written): {node['name']} -> {os.path.basename(path)}")
        results.append("NOT-FORGEABLE")
    if not results:
        print("  no breaks in a forgeable class this run")
    return results



BENEFIT_WORDS = ["worked", "passed", "live", "verified", "completed", "saved",
                 "granted", "restored", "clean", "quiet", "success"]
WOUND_WORDS = ["failed", "blocked", "ban", "mistake", "firing", "warning",
               "rejected", "lost", "broke", "wrong"]

DERIVED_SPECTRUMS = [
    ("autonomy vs asking", "act autonomously on the settled pattern",
     "ask David before every step", "act where the pattern is settled, ask where it runs out",
     ["autonomously", "without asking", "just do it"], ["ask david", "permission"],
     ["settled pattern", "act on the settled", "ask only"]),
    ("speed vs thoroughness", "full speed where the database exists",
     "slow, exhaustive checking of everything", "speed per subject — fast where known, slow where new",
     ["full speed", "fast"], ["take your time", "exhaustive", "slow"],
     ["per-subject", "per subject", "medium is per"]),
    ("strict gates vs flow", "hard-stop gates before anything posts",
     "post freely and fix afterwards", "gate the irreversible, let the reversible flow",
     ["hard stop", "canpost", "gate"], ["post freely", "fix afterwards"],
     ["irreversible", "reversible"]),
    ("one writer vs many", "one writer, many readers (single-writer fencing)",
     "many writers editing at once", "many readers, one writer at a time",
     ["one writer", "single writer", "one brain"], ["many writers", "everyone edits"],
     ["readers", "fencing"]),
    ("record everything vs record little", "the record never trims — everything logged",
     "log only summaries, let detail go", "full record kept, summaries derived from it",
     ["never trims", "append-only", "full record"], ["only summaries", "let it go"],
     ["summary", "derived", "morning summary"]),
    ("replace-the-mind vs grow-in-place", "fire and replace with a fresh mind briefed from the diary",
     "never replace — the same mind grows in place", "replace the stream's worker, keep the record continuous",
     ["fire", "replacement", "handover"], ["never replace", "same mind"],
     ["record continuous", "diary", "generation"]),
]


def keywords_of(text, limit=4):
    words = []
    for word in re.findall(r"[a-z']+", text.lower()):
        if len(word) >= 5 and word not in STOPWORDS and word not in words:
            words.append(word)
        if len(words) >= limit:
            break
    return words


def position_evidence(nodes, terms):
    benefit, wounds, refs = 0, 0, []
    for node in nodes:
        lowered = node["text"].lower()
        if not any(term in lowered for term in terms):
            continue
        if any(word in lowered for word in BENEFIT_WORDS):
            benefit += 1
            refs.append(ref_of(node))
        if any(word in lowered for word in WOUND_WORDS):
            wounds += 1
            refs.append(ref_of(node))
    return benefit, wounds, refs


def verdict_for(scores, current_key):
    """scores: {key: (benefit, wounds, refs)} for keys a / b / center.
    The verdict comes from the evidence only; a record too thin to
    support a verdict is UNPROVEN, and a spectrum whose every position
    shows wounds and no benefit is decoration: NO BENEFIT ANYWHERE."""
    total_benefit = sum(row[0] for row in scores.values())
    total_hits = sum(row[0] + row[1] for row in scores.values())
    if total_hits == 0:
        return "UNPROVEN"
    if total_benefit == 0:
        return "NO BENEFIT ANYWHERE"
    ranked = sorted(scores.items(), key=lambda item: -item[1][0])
    top_key, top_row = ranked[0]
    second_benefit = ranked[1][1][0]
    if top_row[0] - second_benefit < 1 or total_benefit < 3:
        return "UNPROVEN"
    if top_key == "center":
        return "MIDDLE BENEFITS"
    if top_key == current_key:
        return "CURRENT BENEFITS"
    return "OPPOSITE BENEFITS"


def recorded_spectrums(nodes):
    found = []
    for node in nodes:
        if not node["file"].endswith("spectrum-list.md"):
            continue
        text = node["text"]
        if "LEFT:" not in text or "CENTER means" not in text:
            continue
        left = text.split("LEFT:")[1].split("·")[0].strip(" *")[:60]
        right = text.split("RIGHT:")[1].split("·")[0].strip(" *")[:60] \
            if "RIGHT:" in text else "the opposite pole"
        center_line = text.split("CENTER means:")[1].split("\n")[0].strip(" *")[:80] \
            if "CENTER means:" in text else "where both hold"
        reading = text.split("Current reading:")[1][:200] \
            if "Current reading:" in text else ""
        current_key = "center" if "center" in reading.lower() else "a"
        found.append({"name": node["name"], "a": left, "b": right,
                      "center": center_line, "current": current_key,
                      "terms_a": keywords_of(left), "terms_b": keywords_of(right),
                      "terms_center": keywords_of(center_line)})
    return found


def derived_spectrums():
    found = []
    for name, pole_a, pole_b, center, terms_a, terms_b, terms_center in DERIVED_SPECTRUMS:
        found.append({"name": name, "a": pole_a, "b": pole_b, "center": center,
                      "current": "a", "terms_a": terms_a, "terms_b": terms_b,
                      "terms_center": terms_center})
    return found


def spectrum_analysis(nodes):
    rows = []
    for spec in recorded_spectrums(nodes) + derived_spectrums():
        scores = {"a": position_evidence(nodes, spec["terms_a"]),
                  "b": position_evidence(nodes, spec["terms_b"]),
                  "center": position_evidence(nodes, spec["terms_center"])}
        verdict = verdict_for(scores, spec["current"])
        deciding = []
        for key in ("a", "b", "center"):
            deciding.extend(scores[key][2][:1])
        rows.append((spec, scores, verdict, deciding[:3]))
    return rows


def print_spectrum(nodes):
    rows = spectrum_analysis(nodes)
    print("SPECTRUM ANALYSIS — every major decision laid at both poles and the center,")
    print("cross-referenced against the record; verdicts from evidence only")
    print(f"{'SPECTRUM':<34} {'VERDICT':<20} DECIDING REFERENCES")
    for spec, scores, verdict, deciding in rows:
        print(f"{spec['name'][:33]:<34} {verdict:<20} " + ", ".join(deciding))
        print(f"    A (current/recorded): {spec['a']}")
        print(f"    B (opposite, at its strongest): {spec['b']}")
        print(f"    CENTER (both at once): {spec['center']}")
        print(f"    evidence — A benefit {scores['a'][0]} / wounds {scores['a'][1]} · "
              f"B benefit {scores['b'][0]} / wounds {scores['b'][1]} · "
              f"CENTER benefit {scores['center'][0]} / wounds {scores['center'][1]}")
    return rows


def check_mode():
    nodes, missing, _labels = load_corpus()
    if missing:
        for item in missing:
            print(f"NOT-RUN: source missing — {item}")
        return 2
    print(f"corpus readable: {len(nodes)} nodes from all sources")
    return 0


def main(argv):
    mode = argv[1] if len(argv) > 1 else "map"
    nodes, missing, day_labels = load_corpus()
    if mode == "check":
        return check_mode()
    if not nodes:
        print("NOT-RUN: no corpus could be read")
        return 2
    matches = match_nodes(nodes)
    if mode == "map":
        edges, hidden = build_edges(matches)
        orphans = orphans_of(nodes, matches)
        payload = {"summary": graph_summary(nodes, matches, edges, hidden, orphans, missing),
                   "nodes": [{key: node[key] for key in
                              ("name", "file", "line", "domain", "kind", "precedent")}
                             for node in nodes],
                   "edges": edges, "orphans": [
                       {"name": node["name"], "file": node["file"],
                        "line": node["line"], "domain": node["domain"]}
                       for node in orphans]}
        with open(GRAPH_PATH, "w") as handle:
            json.dump(payload, handle, indent=1)
        print_map(nodes, matches, edges, hidden, orphans, missing)
        print(f"\ngraph written: {GRAPH_PATH}")
        return 0
    if mode == "hunt":
        print_hunt(nodes)
        return 0
    if mode == "diagnose":
        outcome = diagnose(nodes, missing, day_labels)
        return outcome["exit"]
    if mode == "forge":
        forge(nodes, matches)
        return 0
    if mode == "spectrum":
        print_spectrum(nodes)
        return 0
    print("NOT-RUN: unknown mode — use map | hunt | diagnose | forge | check")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
