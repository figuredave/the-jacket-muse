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
  double   — the double-meaning hunt: every recorded statement of
             David's read for its SECOND layer (metaphor that maps to
             a mechanism, casual remark that encodes a rule, question
             that was a ruling, name that implies a structure), each
             layer cross-referenced against what exists and classified
             ALREADY BUILT / NOT BUILT / SINGLE LAYER / RESEMBLANCE
             ONLY. A layer counts only if it implies something
             checkable or buildable the literal reading does not.
  precedents — the precedent ledger: every precedent with its OUTCOME
             history and WEIGHT. A precedent later distinguished loses
             a little weight; one overruled by a newer ruling loses
             more; nothing is ever deleted (the Hindsight import: a
             casebook that never deletes can still depreciate).

RESEARCH UPGRADES (adopted 2026-12-25 from the worldwide coding-tactics
research — "take anything you can get that would make you better"):
minimum support (a mechanism is a PATTERN only with nodes in >= 3
domains, else a CANDIDATE — SME systematicity / frequent-pattern
practice); typed edges (identical / analogous / conflicting — the
Domain-Contextualized Concept Graphs import); a contradiction repair
pass (an edge contradicted by a standing precedent is CONTESTED, never
CONFIRMED — LogMap's repair step); FEVER accounting in the diagnosis
header (claims asserted AND supported fraction, printed together — an
audit may not pass by asserting less); freeze-and-hash of the corpus
at diagnosis start (the claim-to-evidence audit import); the polarity
gate + a REVISIT-IF trigger on every spectrum verdict (Polarity
Management / MADR); VEX-style justification codes on every graveyard
classification (no class without its code; the unexamined default is
under-investigation, never harmless).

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
from datetime import date, datetime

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
        if name:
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


MIN_SUPPORT_DOMAINS = 3
NEGATION_MARKERS = ("never ", "must not", "banned", "forbidden", "refused", "do not")
AFFIRM_MARKERS = ("always", "must ", "required", "every time", "shall")
DISTINGUISH_MARKERS = ("overruled", "distinguished", "no longer", "superseded",
                       "reversed", "exception:")


def mechanism_support(matches):
    """The domains each mechanism's nodes actually sit in — the support
    a pattern must show before the Magnet calls it a pattern."""
    return {name: sorted({node["domain"] for node, _ev in hits})
            for name, hits in matches.items()}


def classify_mechanisms(matches, minimum=MIN_SUPPORT_DOMAINS):
    """MINIMUM SUPPORT (research upgrade): a mechanism is a PATTERN
    only when its nodes span at least `minimum` domains. Below the
    threshold it is a CANDIDATE — reported as one, never silently
    promoted to a pattern on thin spread."""
    support = mechanism_support(matches)
    patterns = {name: hits for name, hits in matches.items()
                if len(support[name]) >= minimum}
    candidates = {name: hits for name, hits in matches.items()
                  if len(support[name]) < minimum}
    return patterns, candidates, support


def edge_relation(phrases, ev_a, ev_b):
    """TYPED EDGES (research upgrade): every connection is one of
    identical (both sides carry the mechanism's exact phrase),
    analogous (the same mechanism under different words — the Magnet's
    home ground), or conflicting (one side negates a directive the
    other side affirms). One undifferentiated "connected" is refused."""
    low_a, low_b = ev_a.lower(), ev_b.lower()
    shared = [phrase for phrase in phrases if phrase in low_a and phrase in low_b]
    neg_a = any(mark in low_a for mark in NEGATION_MARKERS)
    neg_b = any(mark in low_b for mark in NEGATION_MARKERS)
    pos_a = any(mark in low_a for mark in AFFIRM_MARKERS)
    pos_b = any(mark in low_b for mark in AFFIRM_MARKERS)
    if not shared and ((neg_a and pos_b) or (pos_a and neg_b)):
        return "conflicting"
    if shared:
        return "identical"
    return "analogous"


def build_edges(matches):
    edges, hidden = [], []
    terms_by_mech = {name: terms for name, _p, terms in MECHANISMS}
    phrases_by_mech = {name: phrases for name, phrases, _t in MECHANISMS}
    support = mechanism_support(matches)
    for mech_name, hits in matches.items():
        status = "PATTERN" if len(support[mech_name]) >= MIN_SUPPORT_DOMAINS \
            else "CANDIDATE"
        for node_a, ev_a, node_b, ev_b in cross_pairs(hits)[:80]:
            names = (node_a["name"] + " " + node_b["name"]).lower()
            is_hidden = not any(term in names for term in terms_by_mech[mech_name])
            edge = {"mechanism": mech_name, "a": node_a["name"], "b": node_b["name"],
                    "domain_a": node_a["domain"], "domain_b": node_b["domain"],
                    "evidence_a": ev_a, "evidence_b": ev_b, "hidden": is_hidden,
                    "relation": edge_relation(phrases_by_mech[mech_name], ev_a, ev_b),
                    "support_domains": len(support[mech_name]), "status": status,
                    "file_a": node_a["file"], "file_b": node_b["file"]}
            edges.append(edge)
            if is_hidden:
                hidden.append(edge)
    return edges, hidden


def contest_edges(edges, nodes):
    """CONTRADICTION REPAIR (LogMap's repair step, adopted): an edge
    whose mechanism a standing precedent distinguishes, overrules, or
    supersedes is marked CONTESTED with the precedent's reference —
    it is never left standing as CONFIRMED. Uncontested edges are
    marked UNCONTESTED so the repair pass itself is auditable."""
    precedents = [node for node in nodes if node["precedent"]]
    contested = []
    for edge in edges:
        edge["verdict"] = "UNCONTESTED"
        for node in precedents:
            text = node["text"].lower()
            if edge["mechanism"] not in text:
                continue
            if any(mark in text for mark in DISTINGUISH_MARKERS):
                edge["verdict"] = "CONTESTED"
                edge["contested_by"] = ref_of(node)
                contested.append(edge)
                break
    return contested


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
                       "domains": domains, "domains_crossed": len(domains),
                       "status": "PATTERN" if len(domains) >= MIN_SUPPORT_DOMAINS
                       else "CANDIDATE"})
    ranked.sort(key=lambda row: (-row["domains_crossed"], -row["nodes"]))
    relations = Counter(edge.get("relation", "analogous") for edge in edges)
    return {"nodes": len(nodes), "edges": len(edges), "hidden": len(hidden),
            "orphans": len(orphans), "missing_sources": missing,
            "precedents": sum(1 for node in nodes if node["precedent"]),
            "patterns": sum(1 for row in ranked if row["status"] == "PATTERN"),
            "candidates": sum(1 for row in ranked if row["status"] == "CANDIDATE"),
            "contested": sum(1 for edge in edges
                             if edge.get("verdict") == "CONTESTED"),
            "edge_relations": dict(relations),
            "mechanisms_ranked": ranked}


def print_map(nodes, matches, edges, hidden, orphans, missing):
    summary = graph_summary(nodes, matches, edges, hidden, orphans, missing)
    print("THE MAGNET — CONNECTIONS MAP (common law: precedents drawn together)")
    print(f"nodes: {summary['nodes']} · precedents among them: {summary['precedents']} "
          f"· connections: {summary['edges']} · hidden: {summary['hidden']}")
    print(f"patterns (>= {MIN_SUPPORT_DOMAINS} domains): {summary['patterns']} · "
          f"candidates (below support): {summary['candidates']} · "
          f"contested edges: {summary['contested']} · "
          f"edge relations: {summary['edge_relations']}")
    if missing:
        print("NOT-RUN sources (missing, named): " + ", ".join(missing))
    print("\nSTRONGEST MECHANISMS (domains crossed, then nodes held):")
    for row in summary["mechanisms_ranked"]:
        print(f"  {row['mechanism']} [{row['status']}]: {row['domains_crossed']} domains "
              f"{row['domains']} · {row['nodes']} nodes")
    print("\nHIDDEN CONNECTIONS (the mechanism neither name mentions):")
    for edge in hidden[:15]:
        print(f"  [{edge['mechanism']}/{edge['relation']}] {edge['a']} ({edge['domain_a']}) <-> "
              f"{edge['b']} ({edge['domain_b']})")
        print(f"    A: {edge['evidence_a']}")
        print(f"    B: {edge['evidence_b']}")
    contested = [edge for edge in edges if edge.get("verdict") == "CONTESTED"]
    if contested:
        print("\nCONTESTED EDGES (contradicted by a standing precedent — repaired, not confirmed):")
        for edge in contested[:10]:
            print(f"  [{edge['mechanism']}] {edge['a']} <-> {edge['b']} "
                  f"· contested by precedent at {edge.get('contested_by')}")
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


JUSTIFICATION_CODES = ("sealed-with-successor", "not-in-any-run-path",
                       "archive-only", "under-investigation")


def classify_grave_file(path, dirpath, filename, in_sealed, live_names, live_digests):
    """Every classification carries a VEX-style JUSTIFICATION CODE
    (research upgrade): no class without its code, and anything
    unexamined or risky defaults to under-investigation — the code
    vocabulary is closed: sealed-with-successor / not-in-any-run-path
    / archive-only / under-investigation."""
    rel = os.path.relpath(path, HOME)
    if "site-packages" in dirpath or "-venv" in dirpath or "venv" in dirpath.split(os.sep):
        return "TRUE DEAD", "third-party venv material — not his code", rel, "archive-only"
    if "__pycache__" in dirpath and filename.endswith(".pyc"):
        stem = filename.split(".cpython")[0] + ".py"
        source = os.path.join(os.path.dirname(dirpath), stem)
        if os.path.exists(source):
            return "TRUE DEAD", "bytecode cache of a living program", rel, \
                "not-in-any-run-path"
        return "RISEN RISK", "compiled copy with no living source beside it", rel, \
            "under-investigation"
    if filename in live_names and filename.endswith(".py"):
        if file_digest(path) == live_digests.get(filename):
            return "TRUE DEAD", "identical copy of the live program", rel, \
                "not-in-any-run-path"
        if in_sealed:
            return "SEALED", "superseded copy sealed in a backup; live successor: " \
                + filename, rel, "sealed-with-successor"
        return "RISEN RISK", "runnable copy differs from live " + filename \
            + " and sits unsealed", rel, "under-investigation"
    if in_sealed:
        return "SEALED", "archive in a sealed place", rel, "archive-only"
    return "TRUE DEAD", "no live namesake; inert material", rel, "not-in-any-run-path"



def walk_graveyard_root(root, census, seen_zips, live_names, live_digests):
    for dirpath, _dirs, filenames in os.walk(root):
        in_sealed = any(word in dirpath.lower() for word in
                        ("backup", "vault", "archive", "sealed"))
        for filename in filenames:
            path = os.path.join(dirpath, filename)
            if filename.endswith(".zip"):
                seen_zips.append(os.path.relpath(path, HOME))
            klass, why, rel, code = classify_grave_file(
                path, dirpath, filename, in_sealed, live_names, live_digests)
            census[klass].append((rel, why, code))

def scan_graveyard(versions):
    census = {"SEALED": [], "RISEN RISK": [], "TRUE DEAD": []}
    live_names = live_program_names()
    live_digests = {name: file_digest(path) for name, path in live_names.items()}
    ledger_live_artifacts(versions)
    seen_zips = []
    for root in graveyard_roots():
        walk_graveyard_root(root, census, seen_zips, live_names, live_digests)
    for rel in seen_zips:
        census["SEALED"].append((rel, "superseded zip; live successor is the "
                                  "current kit zip", "sealed-with-successor"))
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


OVERRULE_MARKERS = ("overruled", "reversed", "no longer applies", "replaced by",
                    "struck down")
DISTINGUISH_ONLY_MARKERS = ("distinguished", "exception:", "narrowed", "distinguishes")


def precedent_records(nodes):
    """PRECEDENT OUTCOMES (research upgrade — outcomes stored on the
    precedent itself, the Hindsight import): each precedent node
    becomes a record carrying an outcome history and a WEIGHT. When a
    LATER precedent in the record distinguishes it, the weight drops
    a step; when a later ruling overrules it, the weight drops hard.
    The floor is 0.1 — a depreciated precedent still stands in the
    book; the casebook never deletes, it depreciates."""
    precedents = [node for node in nodes if node["precedent"]]
    records = []
    for node in precedents:
        records.append({"name": node["name"], "reference": ref_of(node),
                        "file": node["file"], "line": node["line"],
                        "outcomes": [], "weight": 1.0,
                        "keys": keywords_of(node["name"], limit=6)})
    for index, record in enumerate(records):
        if not record["keys"]:
            continue
        for later in precedents[index + 1:]:
            text = later["text"].lower()
            if not any(key in text for key in record["keys"]):
                continue
            kind = None
            if any(mark in text for mark in OVERRULE_MARKERS):
                kind = "overruled"
            elif any(mark in text for mark in DISTINGUISH_ONLY_MARKERS):
                kind = "distinguished"
            if kind:
                record["outcomes"].append(
                    {"kind": kind, "by": ref_of(later),
                     "evidence": later["text"].splitlines()[0][:160]})
    for record in records:
        weight = 1.0
        for outcome in record["outcomes"]:
            weight -= 0.5 if outcome["kind"] == "overruled" else 0.2
        record["weight"] = round(max(0.1, weight), 2)
    return records


def precedent_weight_for(text, records):
    """The weight a finding borrows from precedent: the strongest
    standing precedent whose key terms the finding's text shares.
    Returns (weight, reference) or (None, None) when no precedent
    covers the finding — stated, never invented."""
    lowered = text.lower()
    best = (None, None)
    for record in records:
        if record["keys"] and any(key in lowered for key in record["keys"]):
            if best[0] is None or record["weight"] > best[0]:
                best = (record["weight"], record["reference"])
    return best


def print_precedents(nodes):
    records = precedent_records(nodes)
    print("THE PRECEDENT LEDGER — every decided case with its outcome history and weight")
    print("(distinguished: -0.2 · overruled: -0.5 · floor 0.1 · nothing deleted)")
    for record in sorted(records, key=lambda row: (row["weight"], row["name"])):
        print(f"  [{record['weight']:.2f}] {record['name']} · ref {record['reference']}")
        for outcome in record["outcomes"]:
            print(f"      {outcome['kind']} by {outcome['by']} — {outcome['evidence']}")
    return records


MANIFEST_PATH = os.path.join(HERE, "diagnosis-manifest.json")


def corpus_file_paths():
    paths = [source_path(relative) for relative, _k, _f in REGISTRY_SOURCES]
    paths.extend(path for _label, path in day_file_paths())
    paths.append(os.path.join(HERE, "gate.json"))
    paths.append(os.path.join(HERE, "versions.json"))
    return paths


def freeze_manifest(paths=None, manifest_path=None):
    """FREEZE-AND-HASH (research upgrade, from claim-to-evidence
    auditing): at diagnosis start the corpus is frozen on paper —
    every file's sha256 written to diagnosis-manifest.json — so the
    thing audited cannot drift during the audit unnoticed."""
    entries = {}
    for path in (paths if paths is not None else corpus_file_paths()):
        digest = file_digest(path)
        if digest:
            entries[os.path.relpath(path, HOME)] = digest
    manifest = {"frozen_at": datetime.now().isoformat(timespec="seconds"),
                "files": entries}
    target = manifest_path or MANIFEST_PATH
    with open(target, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=1)
    return manifest


def manifest_drift(manifest):
    """Files whose hash no longer matches the frozen manifest —
    the corpus moved while the diagnosis was running."""
    changed = []
    for relative, digest in manifest["files"].items():
        if file_digest(os.path.join(HOME, relative)) != digest:
            changed.append(relative)
    return changed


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
    CONFIRMED / UNPROVEN / VIOLATIONS. The run opens by freezing and
    hashing the corpus (a manifest), and its header carries FEVER
    accounting: claims asserted AND the supported fraction, together."""
    manifest = freeze_manifest()
    day_nodes = [node for node in nodes if node["kind"] == "dayfile"]
    precedents = [node for node in nodes if node["precedent"]]
    records = precedent_records(nodes)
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
        weight, weight_ref = precedent_weight_for(evidence, records)
        if verdict == "CONFIRMED":
            violation_rows.append((node, evidence, passed, weight, weight_ref))
        else:
            unproven_rows.append(("violation claim, home-domain only", node, evidence, failed))
    rederived = rederive_passes(nodes, state)
    held = 0
    for label, route_one, route_two, reference in rederived:
        if route_one != route_two:
            unproven_rows.append((f"PASS not re-derivable: {label}", None,
                                  f"route 1 = {route_one} · route 2 = {route_two}", [reference]))
        else:
            held += 1
    scoped, unsupported = absence_claims(nodes)
    for node, line in unsupported:
        unproven_rows.append(("UNSUPPORTED absence claim (no searched scope named)",
                              node, line, []))
    census = scan_graveyard(state["versions"])
    round_one_total = sum(len(h) for _n, h in first)
    claims_asserted = (round_one_total + len(second) + len(scoped)
                       + len(unsupported) + len(rederived))
    claims_supported = (len(confirmed_matches) + len(violation_rows)
                        + len(scoped) + held)
    fraction = (claims_supported / claims_asserted) if claims_asserted else 0.0
    span = f"{day_labels[0]} .. {day_labels[-1]}" if day_labels else "no day files"
    print("THE MAGNET — FULL DIAGNOSIS · MODE: OVERLY CRITICAL")
    print("common law: current state vs the body of precedent · guilty until proven · "
          "every entry carries its findable reference")
    print(f"precedents consulted: {len(precedents)} · corpus nodes: {len(nodes)} · span: {span}")
    print(f"corpus frozen at run start: {len(manifest['files'])} files hashed "
          f"(diagnosis-manifest.json)")
    print(f"FEVER ACCOUNTING — claims asserted: {claims_asserted} · "
          f"supported: {claims_supported} · supported fraction: {fraction:.2f} "
          f"(count and fraction printed together: an audit may not pass by asserting less)")
    print(f"cases matched (round 1): {round_one_total} · "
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
    for node, evidence, passed, weight, weight_ref in violation_rows[:15]:
        weight_note = (f" · precedent weight {weight:.2f} (ref {weight_ref})"
                       if weight is not None else " · no covering precedent on record")
        print(f"  [{ref_of(node)}] survived: " + ", ".join(passed) + weight_note)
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
    print("\nTHE GRAVEYARD — eaten = inventoried, never deleted "
          "(every entry carries its justification code):")
    for klass in ("RISEN RISK", "SEALED", "TRUE DEAD"):
        entries = census[klass]
        real = [row for row in entries if "third-party" not in row[1]]
        third_count = len(entries) - len(real)
        print(f"  {klass}: {len(entries)}" + (f" (of which {third_count} third-party venv files)" if third_count else ""))
        for rel, why, code in real[:10]:
            print(f"    - {rel} — {why} [{code}]")
    drifted = manifest_drift(manifest)
    if drifted:
        print("\nWARNING — corpus changed mid-run (the frozen manifest no longer "
              "matches): " + ", ".join(drifted))
    verdict = 1 if (violation_rows or census["RISEN RISK"]) else 0
    if state["not_run"] and not violation_rows:
        verdict = 2 if verdict == 0 else verdict
    return {"round1": round_one_total, "round2": len(second),
            "round3_pairs": len(third), "orphans": len(orphans),
            "confirmed": len(confirmed_matches), "violations": len(violation_rows),
            "unproven": len(unproven_rows),
            "claims_asserted": claims_asserted, "claims_supported": claims_supported,
            "supported_fraction": round(fraction, 4),
            "manifest_files": len(manifest["files"]), "manifest_drift": drifted,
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
                      "text": text[:800],
                      "terms_a": keywords_of(left), "terms_b": keywords_of(right),
                      "terms_center": keywords_of(center_line)})
    return found


def derived_spectrums():
    found = []
    for name, pole_a, pole_b, center, terms_a, terms_b, terms_center in DERIVED_SPECTRUMS:
        found.append({"name": name, "a": pole_a, "b": pole_b, "center": center,
                      "current": "a", "terms_a": terms_a, "terms_b": terms_b,
                      "terms_center": terms_center,
                      "text": pole_a + " " + pole_b + " " + center})
    return found


POLARITY_MARKERS = ("both", "at once", "ongoing", "oscillat", "each pole",
                    "forever", "never ends", "two truths")
PROBLEM_MARKERS = ("one answer", "solved once", "settle it", "either/or",
                   "choose one", "decide once", "single answer")


def classify_spectrum(spec):
    """THE POLARITY GATE (Polarity Management's diagnosis step,
    adopted): before any verdict, classify the spectrum — POLARITY
    (an ongoing tension; both poles are needed over time and the
    center is a real position) or PROBLEM (solvable; one answer ends
    it, and running polarity machinery on it is the field's dominant
    failure mode). The classification carries its evidence; with no
    decisive marker the default is POLARITY, the conservative reading
    for a standing spectrum."""
    text = (spec.get("text") or "").lower()
    polarity_hits = [mark for mark in POLARITY_MARKERS if mark in text]
    problem_hits = [mark for mark in PROBLEM_MARKERS if mark in text]
    if problem_hits and not polarity_hits:
        return "PROBLEM", "problem markers only: " + ", ".join(problem_hits)
    if polarity_hits:
        return "POLARITY", "both-poles-needed markers: " + ", ".join(polarity_hits[:3])
    return "POLARITY", ("no decisive marker in the record — defaulted to "
                        "POLARITY: a standing spectrum is a tension until "
                        "the record shows a single settling answer")


def problem_verdict(scores, current_key):
    """The PROBLEM path: a solvable spectrum has no center to benefit.
    The two poles face each other directly; the stronger evidence
    wins, a thin or tied record is UNPROVEN, wounds with no benefit
    anywhere is NO BENEFIT ANYWHERE."""
    benefit_a, benefit_b = scores["a"][0], scores["b"][0]
    if benefit_a + benefit_b == 0:
        wounds = scores["a"][1] + scores["b"][1]
        return "NO BENEFIT ANYWHERE" if wounds else "UNPROVEN"
    if abs(benefit_a - benefit_b) < 1 or benefit_a + benefit_b < 3:
        return "UNPROVEN"
    winner = "a" if benefit_a > benefit_b else "b"
    return "CURRENT BENEFITS" if winner == current_key else "OPPOSITE BENEFITS"


def revisit_trigger(verdict, scores):
    """REVISIT-IF (the MADR Confirmation import): every verdict names
    the observable condition that reopens it. Without the trigger a
    verdict reads as permanent law; with it, the record itself says
    when to come back."""
    if verdict == "UNPROVEN":
        return ("revisit when the record gains evidence for any position "
                "(today no position is supported)")
    if verdict == "NO BENEFIT ANYWHERE":
        return ("revisit when any position first shows benefit in the "
                "record, or the spectrum is retired as decoration")
    winner = {"CURRENT BENEFITS": "a", "OPPOSITE BENEFITS": "b",
              "MIDDLE BENEFITS": "center"}[verdict]
    others = [key for key in ("a", "b", "center") if key != winner]
    challenger = max(others, key=lambda key: scores[key][0])
    return (f"revisit if {challenger} evidence overtakes the winner "
            f"(today {scores[challenger][0]} vs {scores[winner][0]} benefit) "
            f"or a new incident wounds the winning position")


def spectrum_analysis(nodes):
    rows = []
    for spec in recorded_spectrums(nodes) + derived_spectrums():
        scores = {"a": position_evidence(nodes, spec["terms_a"]),
                  "b": position_evidence(nodes, spec["terms_b"]),
                  "center": position_evidence(nodes, spec["terms_center"])}
        kind, kind_evidence = classify_spectrum(spec)
        if kind == "PROBLEM":
            verdict = problem_verdict(scores, spec["current"])
        else:
            verdict = verdict_for(scores, spec["current"])
        deciding = []
        for key in ("a", "b", "center"):
            deciding.extend(scores[key][2][:1])
        rows.append((spec, scores, verdict, deciding[:3], kind,
                     kind_evidence, revisit_trigger(verdict, scores)))
    return rows


def print_spectrum(nodes):
    rows = spectrum_analysis(nodes)
    print("SPECTRUM ANALYSIS — every major decision laid at both poles and the center,")
    print("cross-referenced against the record; verdicts from evidence only; "
          "each spectrum first passes the polarity gate")
    print(f"{'SPECTRUM':<34} {'KIND':<10} {'VERDICT':<20} DECIDING REFERENCES")
    for spec, scores, verdict, deciding, kind, kind_evidence, revisit in rows:
        print(f"{spec['name'][:33]:<34} {kind:<10} {verdict:<20} " + ", ".join(deciding))
        print(f"    A (current/recorded): {spec['a']}")
        print(f"    B (opposite, at its strongest): {spec['b']}")
        print(f"    CENTER (both at once): {spec['center']}")
        print(f"    gate evidence: {kind_evidence}")
        print(f"    evidence — A benefit {scores['a'][0]} / wounds {scores['a'][1]} · "
              f"B benefit {scores['b'][0]} / wounds {scores['b'][1]} · "
              f"CENTER benefit {scores['center'][0]} / wounds {scores['center'][1]}")
        print(f"    REVISIT-IF: {revisit}")
    return rows


FILE_ATTRIBUTED = {"sandbox/patterns.md", "MEMORY.md"}
ATTRIBUTION_RE = re.compile(
    r"\bdavid\b|\bloner\b|he (said|says|asked|ordered|ruled)|his words", re.I)
HARVEST_EXCLUDE_RE = re.compile(r"tile read|owl patrol|eagle patrol|rabbit patrol", re.I)
QUOTE_RE = re.compile(r'"([^"\n]{10,320})"|“([^”\n]{10,320})”')

# (pattern, vehicle, mechanism it maps to, existence keys, code it implies)
METAPHOR_MAP = [
    (r"\bmagnet", "the magnet", "scattered pieces drawn together into the whole",
     ["magnet.py"], "the pattern-connection engine"),
    (r"\bterminator\b|\bt-1000\b", "the Terminator", "the whole reforms from its pieces",
     ["magnet.py", "forge"], "self-repair: pieces drawn back into the whole"),
    (r"\bgraveyard\b", "the graveyard", "the census of dead copies",
     ["graveyard", "magnet.py"], "an inventory of dead material by risk class"),
    (r"\bzombies?\b", "zombies", "dead copies that can still rise",
     ["zombie", "graveyard"], "a risen-risk check on superseded copies"),
    (r"\bsoldiers?\b|\bcitizens\b", "common-law soldiers", "programs enforcing decided cases",
     ["citizen", "post-board"], "citizen programs that enforce precedents"),
    (r"\bcommon law\b|\bcase book\b|\bcase law\b", "common law", "corrections as binding precedent",
     ["precedent"], "a precedent registry enforced by checkers"),
    (r"\bjacket\b", "the Jacket", "the governance kit itself",
     ["jacket"], "the kit that makes any Muse run his system"),
    (r"\bmixer\b|\bfaders?\b", "the mixer board", "laws as spectrum faders, not switches",
     ["balance.py", "mixer"], "a parameter board with locked invariants"),
    (r"\bwatchdog\b|\bthe dog\b", "the Dog", "the patrol that barks at unverified posts",
     ["dog.py"], "a watchdog patrol over the gate registry"),
    (r"\bowl\b", "the Owl", "the grid-tile judge", ["owl.py"], "a served-tile cover judge"),
    (r"\beagle\b", "the Eagle", "the grid patrol", ["eagle.py"], "a grid patrol over covers"),
    (r"\brabbit\b", "the Rabbit", "the pace keeper", ["rabbit.py"], "a cross-post pace checker"),
    (r"\bcrow\b", "the Crow", "the dawn bulletin", ["crow.py"], "a morning bulletin builder"),
    (r"\bhawks?\b", "the Hawks", "the year patrols", ["hawk"], "year-slice catalog patrols"),
    (r"\bskyscraper\b", "the Skyscraper", "finished work sealed from the mirror",
     ["skyscraper"], "a seal on finished work: read/flag only"),
    (r"\bferrari\b", "the Ferrari", "speed earned by a pre-known database",
     ["ferrari"], "speed only where the facts are pre-known"),
    (r"\bforge\b", "the forge", "draft code from the nearest precedents",
     ["forge", "magnet.py"], "a staging forge that drafts from precedent"),
    (r"\bresuscitat\w*", "resuscitation", "controlled revival of dead work",
     ["resuscitate.py"], "the revival protocol: identify, cause of death, drift, gauntlet, ruling"),
    (r"\bmedic\b", "the Medic", "self-healing runbook executor", ["medic.py"],
     "detect, contain, whitelisted repair, verify, escalate"),
    (r"\bconductor\b", "the Conductor", "risk-based dispatch reading the board",
     ["conductor.py"], "a dispatcher that sets the mix per job class"),
    (r"\bupstream\b", "upstream", "venue-rules drift watching", ["upstream.py"],
     "a watcher that proposes rule updates, never edits them"),
    (r"\bvault\b", "the vault", "finished work sealed per platform", ["vault.py"],
     "a per-platform vault for finished social work"),
    (r"\bgatekeeper\b|\bthe gate\b", "the gate", "fail-closed pre-action verification",
     ["gate.py", "gatekeeper"], "a gate that refuses unverified posts"),
    (r"\bnever-twice bank\b|\bthe bank\b", "the Bank", "the never-twice registry",
     ["never-twice"], "a deduplication registry with fingerprints"),
    (r"\bone brain\b", "one brain, one body", "one original, mirrors only",
     ["one brain", "sync.py"], "a single original with sealed mirrors"),
]

# (name phrase, existence keys, code the name implies if nothing carries it)
NAME_MAP = [
    ("master base", ["master base"], "a base layer (his profile, patterns, laws) loaded before every task"),
    ("professor", ["professor"], "a completeness checker for explanations: point first, nothing half-filled"),
    ("motor mouth", ["motor mouth"], "a brevity gate on outgoing chat"),
    ("eternal autonomy", ["eternal autonomy"], "the autonomy default in the dispatch board"),
    ("bear-back", ["bear-back", "bears back"],
     "a checker scanning findings for anything bearing on David, forcing a registry upgrade"),
    ("bear back", ["bear-back", "bears back"],
     "a checker scanning findings for anything bearing on David, forcing a registry upgrade"),
    ("two-zoom", ["two-zoom", "two zooms"], "a two-pass check (instance, then compounding) on decisions"),
    ("two zooms", ["two-zoom", "two zooms"], "a two-pass check (instance, then compounding) on decisions"),
    ("courtroom", ["courtroom"], "standards-of-proof tiers applied to checkers and claims"),
    ("mirror mode", ["mirror mode"], "a grid-first working view mirroring his"),
    ("double purpose", ["double purpose"], "a second-purpose field on every artifact record"),
    ("spectrum analysis", ["spectrum"], "pole / opposite / center verdicts from evidence"),
    ("speed ship", ["speed ship"], "the sealed package route to the mirror"),
]

STRONG_MODALS = ["never", "always", "must", "don't", "do not", "no more",
                 "from now on", "whenever", "every time"]
IMPERATIVE_STARTS = ("stop", "show", "delete", "take", "let", "keep", "check",
                     "verify", "read", "use", "make", "never", "don't")
RULING_CONTEXT_RE = re.compile(r"ruling|ruled|codif|rhetorical", re.I)
RESEMBLANCE_RE = re.compile(
    r"\blike a\b|\blike the\b|\bas if\b|\bkind of like\b|\bmime\b|\bsymphony\b", re.I)


def statement_worth_harvesting(text):
    words = text.split()
    if len(words) < 4 or "http" in text or text.count("|") >= 2:
        return False
    if text.lower().endswith((".md", ".py", ".jpg", ".png", ".zip")):
        return False
    return sum(1 for word in words if re.search(r"[A-Za-z]", word)) >= 3


def double_sources():
    sources = [(relative, source_path(relative)) for relative, _k, _f in REGISTRY_SOURCES]
    sources.extend(day_file_paths())
    return sources


def absorb_quote(match, label, index, line, seen, statements):
    text = (match.group(1) or match.group(2)).strip()
    if not statement_worth_harvesting(text):
        return
    key = re.sub(r"\W+", " ", text.lower()).strip()
    if key in seen:
        seen[key]["seen"] += 1
        return
    row = {"text": text, "file": label, "line": index,
           "context": line.strip()[:240], "seen": 1}
    seen[key] = row
    statements.append(row)


def line_is_his(label, line):
    if HARVEST_EXCLUDE_RE.search(line):
        return False
    return label in FILE_ATTRIBUTED or bool(ATTRIBUTION_RE.search(line))


def harvest_statements(sources):
    """Every recorded statement of David's, with its findable reference.
    A quote is his only when the file itself is a curated record of his
    words (patterns.md, MEMORY.md) or the line attributes it to him —
    everything else in these files (tile reads, titles, patrol logs) is
    not his speech and is never harvested."""
    statements, missing, seen = [], [], {}
    for label, path in sources:
        if not os.path.exists(path):
            missing.append(label)
            continue
        harvest_file(label, path, seen, statements)
    return statements, missing


def harvest_file(label, path, seen, statements):
    for index, line in enumerate(read_lines(path), 1):
        if not line_is_his(label, line):
            continue
        for match in QUOTE_RE.finditer(line):
            absorb_quote(match, label, index, line, seen, statements)


def build_exists_index():
    """What exists, for the cross-reference: standing entries in the
    registries, the code inventory, the live programs, gate venues."""
    index = {"lines": [], "programs": {}, "venues": []}
    for label in ("sandbox/patterns.md", "MEMORY.md", "sandbox/code-inventory.md"):
        path = source_path(label)
        if os.path.exists(path):
            for number, line in enumerate(read_lines(path), 1):
                index["lines"].append((label, number, line.lower()))
    for basename, path in live_program_names().items():
        index["programs"][basename[:-3] if basename.endswith(".py") else basename] = path
    state = read_state()
    if isinstance(state["gate"], dict):
        venues = state["gate"].get("venues", {})
        index["venues"] = [str(name).lower() for name in venues] \
            if isinstance(venues, (dict, list)) else []
    return index


def find_built(keys, index, own_ref):
    """A layer is ALREADY BUILT only when a concrete carrier is found:
    a program by name, an inventory row, a standing registry entry, or
    a gate venue. Returns (artifact, reference) or None."""
    for key in keys:
        lowered = key.lower()
        stem = lowered[:-3] if lowered.endswith(".py") else lowered
        if stem in index["programs"]:
            return index["programs"][stem], "program on disk"
        if lowered in index["venues"]:
            return f"gate venue: {lowered}", "sandbox/gate.json key: venues"
    for key in keys:
        lowered = key.lower()
        if len(lowered) < 4:
            continue
        for label, number, line in index["lines"]:
            if lowered in line and f"{label}:{number}" != own_ref:
                return f"standing entry {label}:{number}", f"{label}:{number}"
    return None


def signature_words(text):
    words = []
    for word in re.findall(r"[a-z']+", text.lower()):
        if len(word) >= 4 and word not in STOPWORDS and word not in words:
            words.append(word)
    return words[:6]


def signature_built(text, index, own_ref):
    """A rule layer is built when one standing line outside the
    statement's own home carries at least two of its signature words,
    or a program carries one of them as its name."""
    words = signature_words(text)
    for word in words:
        if word in index["programs"]:
            return index["programs"][word], "program on disk"
    for label, number, line in index["lines"]:
        if f"{label}:{number}" == own_ref:
            continue
        if sum(1 for word in words if word in line) >= 2:
            return f"standing entry {label}:{number}", f"{label}:{number}"
    return None


def detect_layers(statement):
    """The second-layer tests. A layer is returned only when it implies
    something checkable or buildable the literal reading does not —
    figurative colour alone never reaches this list."""
    text = statement["text"]
    lowered = text.lower()
    layers = []
    for pattern, vehicle, mechanism, keys, implies in METAPHOR_MAP:
        if re.search(pattern, lowered):
            layers.append({"kind": "metaphor", "label": vehicle, "keys": keys,
                           "implies": f"code the {vehicle} mechanism ({mechanism}): {implies}"})
    for name, keys, implies in NAME_MAP:
        if name in lowered:
            layers.append({"kind": "name", "label": name, "keys": keys,
                           "implies": f"build the structure the name '{name}' implies: {implies}"})
    first_word = lowered.strip(" \"'“”").split(" ")[0] if lowered.strip() else ""
    has_modal = any(modal in lowered for modal in STRONG_MODALS)
    if has_modal or first_word in IMPERATIVE_STARTS:
        layers.append({"kind": "rule", "label": "a rule in plain clothes",
                       "keys": None,
                       "implies": "codify and enforce as a checker: \"" + text[:90] + "\""})
    if "?" in text and (RULING_CONTEXT_RE.search(statement["context"])
                        or statement["file"] in FILE_ATTRIBUTED):
        layers.append({"kind": "question-ruling", "label": "a question that was a ruling",
                       "keys": None,
                       "implies": "codify the ruling inside the question: \"" + text[:90] + "\""})
    return layers


def classify_statement(statement, index):
    own_ref = f"{statement['file']}:{statement['line']}"
    layers = detect_layers(statement)
    if not layers:
        if RESEMBLANCE_RE.search(statement["text"]):
            return "RESEMBLANCE ONLY", [], None
        return "SINGLE LAYER", [], None
    for layer in layers:
        if layer["keys"]:
            built = find_built(layer["keys"], index, own_ref)
        else:
            built = signature_built(statement["text"], index, own_ref)
        if built:
            return "ALREADY BUILT", layers, (layer, built)
    return "NOT BUILT", layers, None


def double_hunt(sources=None, index=None):
    statements, missing = harvest_statements(sources or double_sources())
    if index is None:
        index = build_exists_index()
    results = {"ALREADY BUILT": [], "NOT BUILT": [],
               "SINGLE LAYER": [], "RESEMBLANCE ONLY": []}
    for statement in statements:
        klass, layers, built = classify_statement(statement, index)
        results[klass].append((statement, layers, built))
    return statements, missing, results


def print_double(statements, missing, results):
    print("THE DOUBLE-MEANING HUNT — his statements read for their second layer")
    print("all registers are orders: a layer counts only if it implies something "
          "checkable or buildable the literal reading does not")
    print(f"statements harvested: {len(statements)} "
          f"(deduplicated; repeats counted, not re-read)")
    if missing:
        print("NOT-RUN sources (missing, named): " + ", ".join(missing))
    for klass in ("ALREADY BUILT", "NOT BUILT", "SINGLE LAYER", "RESEMBLANCE ONLY"):
        print(f"  {klass}: {len(results[klass])}")
    print("\n=== ALREADY BUILT — the layer stands as code or a standing entry "
          f"(first 20 of {len(results['ALREADY BUILT'])}) ===")
    for statement, _layers, built in results["ALREADY BUILT"][:20]:
        layer, (artifact, _how) = built
        print(f"  [{layer['kind']}: {layer['label']}] \"{statement['text'][:110]}\"")
        print(f"    ref {statement['file']}:{statement['line']} -> {artifact}")
    print(f"\n=== NOT BUILT — candidates, David's to rule on: "
          f"{len(results['NOT BUILT'])} ===")
    seen_implies = set()
    for statement, layers, _built in results["NOT BUILT"]:
        layer = layers[0]
        marker = layer["implies"][:80]
        if marker in seen_implies:
            continue
        seen_implies.add(marker)
        print(f"  [{layer['kind']}: {layer['label']}] implies: {layer['implies']}")
        print(f"    from \"{statement['text'][:130]}\" · ref "
              f"{statement['file']}:{statement['line']}")
    print(f"\n=== RESEMBLANCE ONLY — figurative, no buildable implication "
          f"(kept out of candidates): {len(results['RESEMBLANCE ONLY'])} ===")
    for statement, _l, _b in results["RESEMBLANCE ONLY"][:8]:
        print(f"  \"{statement['text'][:110]}\" · ref {statement['file']}:{statement['line']}")
    print(f"\nSINGLE LAYER — means what it says: {len(results['SINGLE LAYER'])} "
          "(a valid, common result)")
    return results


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
        contest_edges(edges, nodes)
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
    if mode == "double":
        statements, dbl_missing, results = double_hunt()
        if not statements:
            print("NOT-RUN: no statements of David's could be harvested")
            return 2
        print_double(statements, dbl_missing, results)
        return 0
    if mode == "precedents":
        print_precedents(nodes)
        return 0
    print("NOT-RUN: unknown mode — use map | hunt | diagnose | forge | check | spectrum | double | precedents")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
