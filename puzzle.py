#!/usr/bin/env python3
"""THE PUZZLE — puzzle.py
(built 2026-12-25, David's rule: "It's like a puzzle — all the
pieces connect. That's a rule." Completed the same night: "If he
put together a puzzle, the pieces will fit together.")

THE LAW (patterns.md, THE PUZZLE RULE): every piece of this system
connects to the whole. A piece with no connections is not yet
placed — or not part of this puzzle at all; either way it is a
finding, never a resting state. A piece that connects but
contradicts the picture on the box — the body's declared shape:
the Spine, the separation laws — is MISPLACED: connection alone
is not belonging. At rest the picture stands at zero orphans and
zero misplaced pieces. The Magnet maps the pieces; the Puzzle
judges the map.

THE COROLLARY (David, 2026-12-25 23:39): the puzzle was designed
whole — his rules are the picture — so FIT is guaranteed by the
design. A piece that does not fit indicts THE PIECE, never the
picture. The fit test therefore always names the piece at fault
and says which of the three the evidence supports: wrongly built,
wrongly placed, or foreign. And FORCING is a named failure mode:
an adapter, shim, or special-case whose only job is making a
piece fit is evidence the piece is wrong, never proof it belongs.

Commands:
  puzzle.py check         the whole picture: UNPLACED pieces
                          (each with ranked candidate connections),
                          MISPLACED pieces (each with the
                          contradiction's reference), FOREIGN
                          pieces excluded by citation, and the
                          verdict: COMPLETE / INCOMPLETE /
                          CONTRADICTED, with the coverage line.
  puzzle.py place <piece> the placement worklist for one piece:
                          its candidates ranked with evidence, and
                          the citizen that owns each placement.
                          The Puzzle proposes; placing happens
                          through the owning citizen's records.
  puzzle.py fit <piece>   the FIT TEST: the piece's edges against
                          its neighbors' edges — declared inputs,
                          outputs and formats against what the
                          neighbors actually emit and expect, and
                          its law-domain against the separation
                          rules of the region it sits in. Verdicts:
                          FITS (evidence per edge) / DOES NOT FIT
                          (each bad edge named, the piece indicted)
                          / UNPLACED (no neighbors — routed to the
                          placement worklist). Standing forcings
                          are listed whenever a fit check finds
                          them.
Exit codes: 0 = clean / fits / complete; 1 = findings;
2 = NOT-RUN / usage.
Homes: PUZZLE_HOME overrides the registry directory (default:
beside this file); PUZZLE_SANDBOX_DIR, PUZZLE_KIT_DIR and
PUZZLE_PROJECTS_DIR override the piece homes. With no estate
beside this copy, every command answers NOT-RUN — never a fake
picture.
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.environ.get("PUZZLE_HOME") or HERE
SANDBOX_DIR = os.environ.get("PUZZLE_SANDBOX_DIR") or HOME
KIT_DIR = os.environ.get("PUZZLE_KIT_DIR") or os.path.expanduser(
    "~/workspace/your_files/the-jacket")
PROJECTS_DIR = os.environ.get("PUZZLE_PROJECTS_DIR") or os.path.dirname(
    os.path.abspath(KIT_DIR))

INVENTORY = os.path.join(HOME, "code-inventory.md")
SPINE_FILE = os.path.join(HOME, "spine.json")
ADAPTER_FILE = os.path.join(HOME, "adapter.json")
GRAPH_FILE = os.path.join(HOME, "connections.json")
VERSIONS_FILE = os.path.join(HOME, "versions.json")

STOPWORDS = {
    "the", "a", "an", "and", "or", "of", "to", "in", "on", "for",
    "with", "its", "it", "is", "are", "be", "by", "at", "as", "this",
    "that", "from", "into", "over", "under", "per", "via", "one",
    "two", "all", "any", "each", "every", "when", "what", "which",
    "who", "how", "not", "no", "yes", "do", "does", "did", "run",
    "runs", "file", "files", "code", "program", "built", "david",
    "2026", "12", "25", "night", "py", "json", "md",
}
FOREIGN_CITATION = ("magnet.py graveyard census — playground/ and "
                    "*-venv material is third-party (TRUE DEAD "
                    "class), never a piece of this puzzle")


def read_text(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except (OSError, UnicodeDecodeError):
        return None


def read_json(path):
    text = read_text(path)
    if text is None:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def tokens(text):
    words = re.findall(r"[a-z][a-z0-9_]{2,}", (text or "").lower())
    return {word for word in words if word not in STOPWORDS}


# ----------------------------------------------------------------
# The pieces
# ----------------------------------------------------------------

def scan_home(directory, home):
    pieces = []
    if not directory or not os.path.isdir(directory):
        return pieces
    for name in sorted(os.listdir(directory)):
        full = os.path.join(directory, name)
        if not os.path.isfile(full):
            continue
        if name.endswith(".py"):
            kind = "program"
        elif name.endswith(".json") and home == "sandbox":
            kind = "registry"
        else:
            continue
        pieces.append({"name": name, "home": home, "kind": kind,
                       "path": full, "key": home + ":" + name})
    return pieces


def scan_projects(directory):
    if not directory or not os.path.isdir(directory):
        return []
    pieces = []
    for entry in sorted(os.listdir(directory)):
        folder = os.path.join(directory, entry)
        if not os.path.isdir(folder) or entry == "the-jacket":
            continue
        for piece in scan_home(folder, "project:" + entry):
            if piece["kind"] == "program":
                pieces.append(piece)
    return pieces


def foreign_count(directory):
    """Third-party .py files under the sandbox's foreign ground."""
    count = 0
    if not directory or not os.path.isdir(directory):
        return count
    for entry in sorted(os.listdir(directory)):
        full = os.path.join(directory, entry)
        if not os.path.isdir(full):
            continue
        if entry != "playground" and not entry.endswith("-venv"):
            continue
        for _root, _dirs, files in os.walk(full):
            count += sum(1 for name in files if name.endswith(".py"))
    return count


def docstring_head(source):
    match = re.match(r'\s*(?:#!/[^\n]*\n)?\s*"""(.*?)\n', source or "",
                     re.DOTALL)
    return match.group(1) if match else ""


def load_pieces():
    pieces = scan_home(SANDBOX_DIR, "sandbox")
    pieces += scan_home(KIT_DIR, "kit")
    pieces += scan_projects(PROJECTS_DIR)
    for piece in pieces:
        piece["source"] = ""
        piece["terms"] = tokens(piece["name"].rsplit(".", 1)[0])
        if piece["kind"] == "program":
            piece["source"] = read_text(piece["path"]) or ""
            piece["terms"] |= tokens(docstring_head(piece["source"]))
    return pieces


# ----------------------------------------------------------------
# Connection evidence
# ----------------------------------------------------------------

class Graph:
    def __init__(self):
        self.edges = {}

    def add(self, key_a, key_b, evidence):
        if key_a == key_b:
            return
        for left, right in ((key_a, key_b), (key_b, key_a)):
            self.edges.setdefault(left, {}).setdefault(right, [])
            if evidence not in self.edges[left][right]:
                self.edges[left][right].append(evidence)

    def neighbors(self, key):
        return self.edges.get(key, {})

    def degree(self, key):
        return len(self.edges.get(key, {}))


def by_name(pieces):
    found = {}
    for piece in pieces:
        found.setdefault(piece["name"], []).append(piece)
    return found


def twin_edges(graph, pieces):
    for group in by_name(pieces).values():
        for left in group:
            for right in group:
                graph.add(left["key"], right["key"],
                          "twin edition in " + right["home"])


def link_groups(graph, lefts, rights, evidence):
    for left in lefts:
        for right in rights:
            graph.add(left["key"], right["key"], evidence)


def link_inventory_line(graph, names, found):
    if len(found) < 2:
        return
    subject = found[0]
    for target in found[1:]:
        link_groups(graph, names.get(subject, []),
                    names.get(target, []),
                    "code-inventory.md maps " + subject +
                    " to " + target)


def inventory_edges(graph, pieces, inventory_text):
    """Sandbox piece -> its hub edition, from inventory lines."""
    names = by_name(pieces)
    mentioned = set()
    if inventory_text is None:
        return mentioned
    for line in inventory_text.splitlines():
        found = re.findall(r"[A-Za-z0-9_]+\.py", line)
        mentioned.update(found)
        link_inventory_line(graph, names, found)
    return mentioned


def each_program(pieces):
    for piece in pieces:
        if piece["kind"] == "program":
            yield piece


def import_edges(graph, pieces):
    names = by_name(pieces)
    for piece in each_program(pieces):
        modules = re.findall(r"^\s*(?:import|from)\s+([A-Za-z_][\w]*)",
                             piece["source"], re.MULTILINE)
        for module in modules:
            for target in names.get(module + ".py", []):
                graph.add(piece["key"], target["key"],
                          "imports " + module)


def reference_edges(graph, pieces):
    names = by_name(pieces)
    for piece in each_program(pieces):
        for name, group in names.items():
            if name == piece["name"] or name not in piece["source"]:
                continue
            link_groups(graph, [piece], group,
                        "names " + name + " in its source")


def spine_data():
    data = read_json(SPINE_FILE)
    return data if isinstance(data, dict) else None


def spine_edges(graph, pieces, spine):
    names = by_name(pieces)
    if not spine:
        return
    vertebrae = {row.get("id"): row for row in spine.get("vertebrae", [])}
    for organ in spine.get("organs", []):
        row = vertebrae.get(organ.get("vertebra"), {})
        targets = re.findall(r"[A-Za-z0-9_]+\.(?:py|json)",
                             row.get("keeper", ""))
        targets += [os.path.basename(path) for path in row.get("files", [])]
        rights = []
        for name in targets:
            rights += names.get(name, [])
        link_groups(graph, names.get(organ.get("program", ""), []),
                    rights, "spine.json hangs it on " +
                    str(organ.get("vertebra")))


def boundary_prose(boundary):
    return " ".join([boundary.get("side_a", ""),
                     boundary.get("side_b", ""),
                     boundary.get("crosses", "")])


def adapter_edges(graph, pieces):
    data = read_json(ADAPTER_FILE)
    names = by_name(pieces)
    if not isinstance(data, dict):
        return
    self_key = None
    for piece in names.get("adapter.json", []):
        self_key = piece["key"]
    if self_key is None:
        return
    for boundary in data.get("boundaries", []):
        prose = boundary_prose(boundary)
        for name, group in names.items():
            if name != "adapter.json" and name in prose:
                link_groups(graph, [{"key": self_key}], group,
                            "adapter.json boundary " +
                            str(boundary.get("id")))


def node_files(graph_data, names):
    file_of = {}
    if not isinstance(graph_data, dict):
        return file_of
    for node in graph_data.get("nodes", []):
        base = os.path.basename(node.get("file", ""))
        if base in names:
            file_of[node.get("name")] = base
    return file_of


def graph_edges(graph, pieces, graph_data):
    """Artifact-level edges inside the Magnet's own map."""
    names = by_name(pieces)
    if not isinstance(graph_data, dict):
        return
    file_of = node_files(graph_data, names)
    for edge in graph_data.get("edges", []):
        base_a = file_of.get(edge.get("a"))
        base_b = file_of.get(edge.get("b"))
        if not base_a or not base_b or base_a == base_b:
            continue
        for left in names[base_a]:
            for right in names[base_b]:
                graph.add(left["key"], right["key"],
                          "the Magnet's graph links their records (" +
                          str(edge.get("mechanism")) + ")")


def versions_marks(pieces):
    data = read_json(VERSIONS_FILE)
    marked = set()
    if isinstance(data, list):
        records = data
    elif isinstance(data, dict):
        records = data.get("records", [])
    else:
        records = []
    for record in records:
        if isinstance(record, dict):
            marked.add(record.get("artifact", ""))
    return marked


def build_graph(pieces):
    graph = Graph()
    inventory_text = read_text(INVENTORY)
    mentioned = inventory_edges(graph, pieces, inventory_text)
    twin_edges(graph, pieces)
    import_edges(graph, pieces)
    reference_edges(graph, pieces)
    spine = spine_data()
    spine_edges(graph, pieces, spine)
    adapter_edges(graph, pieces)
    graph_edges(graph, pieces, read_json(GRAPH_FILE))
    return graph, mentioned, spine


# ----------------------------------------------------------------
# Candidates — the Magnet's matching, reduced to shared terms
# ----------------------------------------------------------------

def term_index(pieces):
    frequency = {}
    for piece in pieces:
        for term in piece["terms"]:
            frequency[term] = frequency.get(term, 0) + 1
    return frequency


def candidates(piece, pieces, frequency, limit=3):
    scored = []
    for other in pieces:
        if other["key"] == piece["key"]:
            continue
        shared = piece["terms"] & other["terms"]
        shared = {term for term in shared
                  if frequency.get(term, 99) <= max(3, len(pieces) // 4)}
        if not shared:
            continue
        score = sum(1.0 / frequency[term] for term in shared)
        scored.append((score, other, sorted(shared)))
    scored.sort(key=lambda row: (-row[0], row[1]["key"]))
    return scored[:limit]


# ----------------------------------------------------------------
# Misplacement — connections that contradict the picture
# ----------------------------------------------------------------

def vertebra_of(spine, program):
    if not spine:
        return None
    for organ in spine.get("organs", []):
        if organ.get("program") == program:
            return organ.get("vertebra")
    return None


def vertebra_files(spine):
    """Vertebra id -> the file basenames that vertebra keeps."""
    found = {}
    for row in spine.get("vertebrae", []):
        names = set(re.findall(r"[A-Za-z0-9_]+\.(?:py|json)",
                               row.get("keeper", "")))
        names |= {os.path.basename(path) for path in row.get("files", [])}
        found[row.get("id")] = names
    return found


def spine_denied(piece, graph, spine, pieces):
    """An organ whose code connections all deny its vertebra."""
    vertebra = vertebra_of(spine, piece["name"])
    if vertebra is None or not spine:
        return None
    kept = vertebra_files(spine)
    own = kept.get(vertebra, set())
    linked_names = set()
    for neighbor_key, evidence in graph.neighbors(piece["key"]).items():
        if not any(text.startswith(("imports", "names "))
                   for text in evidence):
            continue
        for candidate in pieces:
            if candidate["key"] == neighbor_key:
                linked_names.add(candidate["name"])
    mentioned = set(re.findall(r"[A-Za-z0-9_]+\.(?:py|json|md)",
                               piece["source"]))
    for files in kept.values():
        linked_names |= mentioned & files
    if not linked_names or linked_names & own:
        return None
    keepers = {}
    for vid, files in kept.items():
        if vid != vertebra and linked_names & files:
            keepers[vid] = sorted(linked_names & files)
    if not keepers:
        return None
    where = ", ".join(f"{vid} ({', '.join(files)})"
                      for vid, files in sorted(keepers.items()))
    return ("spine.json hangs it on " + vertebra + ", but its code "
            "connections run only to " + where)


def cooper_crossing(piece):
    """A write whose destination is Cooper, outside the mirror.

    The crossing lives in the write's target, never in a mention:
    a piece that documents the boundary, or scans the mirror's
    ground, does not cross it."""
    if piece["kind"] != "program" or piece["name"] == "sync.py":
        return None
    source = piece["source"]
    target = None
    for path, mode in open_calls(source):
        if mode in ("w", "a") and "cooper" in path.lower():
            target = path
    for line in source.splitlines():
        if re.search(r"\.write_text\s*\(", line) and re.search(
                r"[\"'][^\"']*cooper", line, re.IGNORECASE):
            target = line.strip()
    if target is None:
        return None
    line_no = next((i + 1 for i, line in enumerate(source.splitlines())
                    if "cooper" in line.lower()), 0)
    return ("crosses the sealed/open separation outside the "
            "registered mirror: adapter.json boundary "
            "sandbox-to-cooper-mirror seals finished work to "
            "Cooper read/flag only, and this piece writes toward "
            "Cooper (" + str(target) + ") at " + piece["name"] +
            ":" + str(line_no))


def conflicting_edges(pieces, graph_data):
    names = by_name(pieces)
    found = {}
    if not isinstance(graph_data, dict):
        return found
    file_of = node_files(graph_data, names)
    for edge in graph_data.get("edges", []):
        if edge.get("relation") != "conflicting":
            continue
        for base in (file_of.get(edge.get("a")), file_of.get(edge.get("b"))):
            if base:
                found.setdefault(base, []).append(
                    "the Magnet's graph records a conflicting edge "
                    "on mechanism " + str(edge.get("mechanism")) +
                    " touching its record (connections.json)")
    return found


def misplaced(pieces, graph, spine, mentioned):
    graph_data = read_json(GRAPH_FILE)
    conflicts = conflicting_edges(pieces, graph_data)
    rows = []
    for piece in pieces:
        reasons = []
        denied = spine_denied(piece, graph, spine, pieces)
        if denied:
            reasons.append(denied)
        crossing = cooper_crossing(piece)
        if crossing:
            reasons.append(crossing)
        for reason in conflicts.get(piece["name"], []):
            reasons.append(reason)
        if piece["home"] == "kit" and piece["name"] not in mentioned:
            twin = any(other["name"] == piece["name"]
                       and other["home"] != "kit" for other in pieces)
            if not twin:
                reasons.append(
                    "stands in the kit with no sandbox original and "
                    "no mention in code-inventory.md — the record's "
                    "picture does not include it")
        if reasons:
            rows.append((piece, reasons))
    return rows


# ----------------------------------------------------------------
# The fit test
# ----------------------------------------------------------------

def open_calls(source):
    """(literal path, mode) per open() call with a literal path."""
    found = []
    pattern = r"open\(\s*[\"']([^\"']+)[\"']\s*(?:,\s*[\"']([rwa])[\"'])?"
    for match in re.finditer(pattern, source or ""):
        found.append((match.group(1), match.group(2) or "r"))
    return found


def stance(source, filename):
    """How a program treats one file: single-json / jsonl / None.

    Derived from the source's own calls. Both call shapes present
    is ambiguous and answers None — the edge is NOT-RUN, never
    guessed."""
    if filename not in (source or ""):
        return None
    whole = bool(re.search(r"json\.(?:dump|load)\(", source))
    per_line = bool(re.search(r"json\.(?:dumps|loads)\(", source))
    if whole and per_line:
        return None
    if whole:
        return "single-json"
    if per_line:
        return "jsonl"
    return None


def shared_files(piece, other):
    mine = {os.path.basename(path)
            for path, _mode in open_calls(piece["source"])}
    theirs = {os.path.basename(path)
              for path, _mode in open_calls(other["source"])}
    named = set()
    if other["name"] in piece["source"]:
        named.add(other["name"])
    return mine & theirs, named


def fit_edges(piece, graph, pieces):
    by_key = {row["key"]: row for row in pieces}
    rows = []
    for neighbor_key, evidence in sorted(graph.neighbors(piece["key"]).items()):
        other = by_key[neighbor_key]
        shared, _named = shared_files(piece, other)
        if other["kind"] != "program" or piece["kind"] != "program":
            rows.append((other, "fits", "record link: " + evidence[0]))
            continue
        if not shared:
            rows.append((other, "fits",
                         "no shared file edge; link: " + evidence[0]))
            continue
        for filename in sorted(shared):
            mine = stance(piece["source"], filename)
            theirs = stance(other["source"], filename)
            if mine is None or theirs is None:
                rows.append((other, "unknown",
                             filename + ": format not derivable from "
                             "one side's source — NOT-RUN for this "
                             "edge"))
            elif mine == theirs:
                rows.append((other, "fits",
                             filename + ": both sides treat it as " +
                             mine))
            else:
                rows.append((other, "bad",
                             filename + ": this piece treats it as " +
                             mine + ", " + other["name"] +
                             " treats it as " + theirs))
    return rows


def forcings_for(piece):
    data = read_json(ADAPTER_FILE)
    found = []
    if not isinstance(data, dict):
        return found
    stem = piece["name"].rsplit(".", 1)[0]
    for boundary in data.get("boundaries", []):
        prose = boundary_prose(boundary)
        if piece["name"] not in prose and stem not in prose.lower():
            continue
        dropped = [field for field, home in
                   boundary.get("homes", {}).items() if home is None]
        if dropped:
            found.append((boundary.get("id"), dropped,
                          boundary.get("loss", "")))
    return found


def fit_verdict(piece, graph, pieces, spine, mentioned, marked):
    rows = fit_edges(piece, graph, pieces)
    if not rows:
        return "UNPLACED", rows, [], []
    bad = [row for row in rows if row[1] == "bad"]
    law_rows = []
    notes = []
    for reason in (cooper_crossing(piece),
                   spine_denied(piece, graph, spine, pieces)):
        if reason:
            law_rows.append(reason)
            notes.append("wrongly placed")
    if not bad and not law_rows:
        return "FITS", rows, law_rows, notes
    claimed = (piece["name"] in mentioned or
               vertebra_of(spine, piece["name"]) is not None or
               piece["name"] in marked)
    if not claimed and not law_rows:
        notes.append("foreign")
    elif "wrongly placed" not in notes:
        notes.append("wrongly built")
    return "DOES NOT FIT", rows, law_rows, notes


# ----------------------------------------------------------------
# Commands
# ----------------------------------------------------------------

def estate_ready():
    return os.path.isfile(INVENTORY) and os.path.isfile(SPINE_FILE)


def show_candidates(piece, pieces, frequency, indent="    "):
    found = candidates(piece, pieces, frequency)
    if not found:
        print(indent + "candidates: none — no piece shares its terms")
        return
    for _score, other, shared in found:
        print(indent + "candidate: " + other["key"] +
              " — shared terms: " + ", ".join(shared[:6]))


def cmd_check(pieces, graph, spine, mentioned):
    frequency = term_index(pieces)
    unplaced = [piece for piece in pieces
                if graph.degree(piece["key"]) == 0]
    bad_rows = misplaced(pieces, graph, spine, mentioned)
    foreign = foreign_count(SANDBOX_DIR)
    placed = len(pieces) - len(unplaced)
    print("THE PICTURE — " + str(placed) + " of " + str(len(pieces)) +
          " pieces placed; " + str(len(unplaced)) + " unplaced; " +
          str(len(bad_rows)) + " misplaced")
    if foreign:
        print("FOREIGN — " + str(foreign) +
              " third-party .py files excluded, citation: " +
              FOREIGN_CITATION)
    for piece in unplaced:
        print("UNPLACED " + piece["key"] +
              " — an open question, not a resting state")
        show_candidates(piece, pieces, frequency)
    for piece, reasons in bad_rows:
        for reason in reasons:
            print("MISPLACED " + piece["key"] + " — " + reason)
    if bad_rows:
        verdict = "CONTRADICTED"
    elif unplaced:
        verdict = "INCOMPLETE"
    else:
        verdict = "COMPLETE"
    print("PICTURE: " + verdict)
    return 0 if verdict == "COMPLETE" else 1


def find_piece(pieces, wanted):
    for piece in pieces:
        if wanted in (piece["name"], piece["key"]):
            return piece
    return None


def require_piece(pieces, wanted):
    piece = find_piece(pieces, wanted)
    if piece is None:
        print("NOT-RUN: no piece named " + wanted + " in the estate")
    return piece


def cmd_place(pieces, graph, wanted):
    piece = require_piece(pieces, wanted)
    if piece is None:
        return 2
    frequency = term_index(pieces)
    print("PLACEMENT WORKLIST — " + piece["key"])
    degree = graph.degree(piece["key"])
    print("current connections: " + str(degree))
    if degree:
        for neighbor, evidence in sorted(
                graph.neighbors(piece["key"]).items()):
            print("  already linked: " + neighbor + " — " + evidence[0])
    show_candidates(piece, pieces, frequency, indent="  ")
    print("  placing happens through the owning citizen: the "
          "Magnet's records (connections), spine.json's body map, "
          "or code-inventory.md's mapping — the Puzzle only judges "
          "and proposes")
    return 0


def cmd_fit(pieces, graph, spine, mentioned, wanted):
    piece = require_piece(pieces, wanted)
    if piece is None: return 2
    marked = versions_marks(pieces)
    verdict, rows, law_rows, notes = fit_verdict(
        piece, graph, pieces, spine, mentioned, marked)
    print("FIT TEST — " + piece["key"])
    if verdict == "UNPLACED":
        print("UNPLACED — no neighbors to fit against; routed to "
              "the placement worklist (puzzle.py place " +
              piece["name"] + ")")
        return 1
    for other, state, evidence in rows:
        label = {"fits": "FITS", "bad": "DOES NOT FIT",
                 "unknown": "NOT-RUN"}[state]
        print("  edge to " + other["key"] + ": " + label +
              " — " + evidence)
    for reason in law_rows:
        print("  law edge: DOES NOT FIT — " + reason)
    for boundary_id, dropped, loss in forcings_for(piece):
        print("  FORCING standing for this piece: adapter boundary "
              + str(boundary_id) + " drops " +
              ", ".join(dropped) + " in translation — \"" + loss +
              "\" A forcing is evidence the piece is wrong, never "
              "proof it belongs.")
    if verdict == "DOES NOT FIT":
        print("DOES NOT FIT — the piece is indicted, not the "
              "picture: " + ", ".join(notes))
        return 1
    print("FITS — every edge checked matches, evidence above")
    return 0


def main(argv):
    if not argv or argv[0] not in ("check", "place", "fit"):
        print("NOT-RUN: usage — check | place <piece> | fit <piece> "
              "(see docstring)")
        return 2
    if not estate_ready():
        print("NOT-RUN: no estate beside this copy (code-inventory.md "
              "and spine.json not found in " + HOME + ")")
        return 2
    pieces = load_pieces()
    if not pieces:
        print("NOT-RUN: the estate holds no pieces")
        return 2
    graph, mentioned, spine = build_graph(pieces)
    if argv[0] == "check":
        return cmd_check(pieces, graph, spine, mentioned)
    if len(argv) < 2:
        print("NOT-RUN: " + argv[0] + " needs a piece name")
        return 2
    if argv[0] == "place":
        return cmd_place(pieces, graph, argv[1])
    return cmd_fit(pieces, graph, spine, mentioned, argv[1])


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
