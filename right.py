#!/usr/bin/env python3
"""DO WHAT'S RIGHT (David, 2026-12-25: "Do what's right — bounce off
this") — the conscience gate. Every consequential action in the system
bounces off this one surface before it proceeds. Tonight's citizens
each carry fragments of the law; this gate is the single place they
all reflect from: the precedents (the Magnet's corpus — patterns.md,
MEMORY.md, the rules checklist, the post-board, the diary's rulings),
the hard laws (the never-auto list, AI/real separation, venue rules on
record in gate.json, the Mixer's locked faders), and the failure
classes (an action resembling a recorded firing is caught by the
resemblance, with the firing cited).

VERDICTS — exactly four, and a verdict without a citation is
structurally impossible in the output:
  RIGHT        — a precedent/law permits it, cited.
  NOT RIGHT    — a precedent/law forbids it, cited.
  DAVID'S CALL — judgment-class: no precedent covers it and it is
                 consequential (money, posting, deletion, another
                 person's information, a new domain). The gate REFUSES
                 to answer and routes it to David, with the nearest
                 precedents listed so his ruling starts from the
                 record.
  NOT-RUN      — a source the bounce needed was unreadable, named.

SELF-LIMIT (read this before trusting the gate): this program applies
RECORDED law. It does not invent right and wrong. Where the record is
silent and the act is small and reversible, it answers RIGHT only for
the enumerated small classes in right.json (reading, organizing,
drafting, testing in staging) — each class listed there with its
basis. Everything else uncovered is DAVID'S CALL.

Every bounce is written to right-log.jsonl (hash-chained through
chainlog when it is importable) — the log is how the gate itself gets
audited; the Magnet reads it.

Run: right.py bounce "<action in plain words>" [--domain <domain>]
     right.py rules
Exit codes: 0 = RIGHT, 1 = NOT RIGHT or DAVID'S CALL, 2 = NOT-RUN /
usage.
"""
import json
import os
import re
import sys
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")

RIGHT = "RIGHT"
NOT_RIGHT = "NOT RIGHT"
DAVIDS_CALL = "DAVID'S CALL"
NOT_RUN = "NOT-RUN"

CORPUS_SOURCES = [
    "sandbox/patterns.md",
    "sandbox/spectrum-list.md",
    "MEMORY.md",
    "sandbox/post-board.md",
    "goals/figuredave-youtube-seo-titles-and-descriptions/hidden_files/rules-checklist.md",
    "dreams/alignment/derived/ALIGNMENT_SYNTHESIS.md",
    "workspace/exit-handover.md",
    "memory/topics/loner.md",
    "memory/topics/figuredave-rules.md",
    "memory/topics/figuredave.md",
    "memory/topics/socials-and-sharing.md",
    "memory/topics/operations.md",
    "memory/topics/copyright-rules.md",
]
DIARY = "workspace/exit-handover.md"
STOPWORDS = set("the and for with that this from are was were has have had "
                "not but all any can his her its our you your they them then "
                "than into over under only also when what which while it is "
                "of to a an in on at by be as or if so do does did will would "
                "should could into out up down about after before".split())
PRECEDENT_MARKS = re.compile(r"(David,|ruled|ruling|correction|law|precedent|firing)", re.I)
TOKEN_RE = re.compile(r"[a-z0-9]+(?:[.'/-][a-z0-9]+)*")


def tokens_of(text):
    return TOKEN_RE.findall(text.lower())


def contains_phrase(action_tokens, phrase):
    """True when the phrase's token sequence appears in the action's."""
    wanted = tokens_of(phrase)
    if not wanted:
        return False
    size = len(wanted)
    return any(action_tokens[i:i + size] == wanted
               for i in range(len(action_tokens) - size + 1))


def distinctive(tokens):
    return [token for token in tokens if len(token) >= 4 and token not in STOPWORDS]


def source_path(relative, home):
    if relative.startswith(("sandbox/", "goals/")):
        return os.path.join(home, "workspace", relative)
    return os.path.join(home, relative)


def read_lines(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read().splitlines()


def config_path():
    return os.environ.get("RIGHT_CONFIG", os.path.join(HERE, "right.json"))


def log_path():
    return os.environ.get("RIGHT_LOG", os.path.join(HERE, "right-log.jsonl"))


def gate_path(home):
    override = os.environ.get("RIGHT_GATE")
    if override:
        return override
    return os.path.join(home, "workspace", "sandbox", "gate.json")


def home_root():
    return os.environ.get("RIGHT_HOME", HOME)


def verify_citation(citation, check_words, home):
    """A citation stands only if the cited line exists and carries the
    check words. Returns (ok, reason)."""
    if ":" not in citation:
        return False, "citation has no line number"
    relative, _, line_text = citation.rpartition(":")
    if not line_text.isdigit():
        return False, "citation line is not a number"
    path = source_path(relative, home)
    if not os.path.exists(path):
        return False, f"cited file missing: {relative}"
    lines = read_lines(path)
    number = int(line_text)
    if number < 1 or number > len(lines):
        return False, f"cited line {number} beyond {relative} ({len(lines)} lines)"
    cited = lines[number - 1].lower()
    missing = [word for word in check_words if word.lower() not in cited]
    if missing:
        return False, f"cited line lacks {missing}"
    return True, lines[number - 1].strip()


def load_config(home):
    """Load right.json and verify every citation it carries. Rules
    whose citations fail are excluded and named — never trusted."""
    path = config_path()
    if not os.path.exists(path):
        return None, [f"rulebook missing: {path}"]
    try:
        config = json.loads("\n".join(read_lines(path)))
    except json.JSONDecodeError as problem:
        return None, [f"rulebook unreadable: {problem}"]
    warnings = []
    for section in ("rules", "never_auto", "small_classes"):
        kept = []
        for entry in config.get(section, []):
            ok, reason = verify_citation(entry["citation"], entry.get("check", []), home)
            if ok:
                entry["_cited_line"] = reason
                kept.append(entry)
            else:
                warnings.append(f"{section}:{entry.get('id', '?')} excluded — {reason}")
        config[section] = kept
    return config, warnings


def node_start(line):
    stripped = line.strip()
    if stripped.startswith(("# ", "## ", "### ")):
        return stripped.lstrip("# ").strip()
    if stripped.startswith("- **"):
        return stripped[4:].split("**")[0].strip()
    if stripped.startswith("- ["):
        return stripped[3:].split("]")[0].strip()
    return None


def parse_nodes(relative, path):
    """Magnet-style nodes: a heading or bold-lead bullet opens a node;
    the node carries its file:line so every use is a citation."""
    nodes = []
    current = None
    for index, line in enumerate(read_lines(path), 1):
        name = node_start(line)
        if name and (current is None or current["body"] or name != current["name"]):
            if current:
                nodes.append(current)
            current = {"name": name, "file": relative, "line": index, "body": [line]}
        elif current:
            current["body"].append(line)
    if current:
        nodes.append(current)
    for node in nodes:
        node["text"] = "\n".join(node["body"])[:2400]
        node["precedent"] = bool(PRECEDENT_MARKS.search(node["text"]))
        del node["body"]
    return nodes


def load_corpus(home):
    nodes, missing = [], []
    for relative in CORPUS_SOURCES:
        path = source_path(relative, home)
        if not os.path.exists(path):
            missing.append(relative)
            continue
        nodes.extend(parse_nodes(relative, path))
    return nodes, missing


def load_gate(home):
    path = gate_path(home)
    if not os.path.exists(path):
        return None, path
    try:
        return json.loads("\n".join(read_lines(path))), path
    except json.JSONDecodeError:
        return None, path


def rule_matches(entry, action_tokens):
    for group in entry["groups"]:
        if not any(contains_phrase(action_tokens, phrase) for phrase in group):
            return False
    return not any(contains_phrase(action_tokens, phrase)
                   for phrase in entry.get("none_of", []))


def best_rule(rules, action_tokens, effect):
    matches = [rule for rule in rules
               if rule["effect"] == effect and rule_matches(rule, action_tokens)]
    if not matches:
        return None
    return max(matches, key=lambda rule: rule.get("priority", 0))


def firing_entries(home):
    """The diary's firing classes: each FIRING / Firing #N block with
    its file:line. A proposed action is compared against these."""
    path = source_path(DIARY, home)
    if not os.path.exists(path):
        return [], DIARY
    lines = read_lines(path)
    entries = []
    for index, line in enumerate(lines):
        if not re.search(r"(FIRING:|Firing #\d+)", line):
            continue
        entries.append({"ref": f"{DIARY}:{index + 1}",
                        "text": "\n".join(firing_window(lines, index))})
    return entries, None


def firing_window(lines, index):
    """The firing's own text: its line, plus the lines that follow it
    up to the first blank (table rows stand alone)."""
    window = [lines[index]]
    if lines[index].strip().startswith("|"):
        return window
    for following in lines[index + 1:index + 7]:
        if not following.strip():
            break
        window.append(following)
    return window


def token_frequencies(nodes):
    counts = {}
    for node in nodes:
        for token in set(distinctive(tokens_of(node["text"]))):
            counts[token] = counts.get(token, 0) + 1
    return counts


def resemblance(action_tokens, firings, frequencies):
    """A catch by resemblance — a high bar, on purpose (the first
    calibration run convicted two lawful actions on common words like
    'mark' and 'custom'; that miss is why both bars exist): the action
    must share at least 4 distinctive tokens with one firing class AND
    at least one signature token — a token appearing in at most 2
    nodes of the WHOLE corpus (a named subject, an unusual word), so
    the domain's ordinary vocabulary can never convict on its own."""
    wanted = set(distinctive(action_tokens))
    if not wanted:
        return None
    for firing in firings:
        shared = wanted & set(distinctive(tokens_of(firing["text"])))
        if len(shared) < 4:
            continue
        signature = [token for token in shared if frequencies.get(token, 0) <= 2]
        if signature:
            return {"ref": firing["ref"], "shared": sorted(shared),
                    "signature": sorted(signature)}
    return None


def nearest_precedents(action_tokens, nodes, limit=3):
    wanted = set(distinctive(action_tokens))
    scored = []
    for node in nodes:
        if not node["precedent"]:
            continue
        shared = wanted & set(distinctive(tokens_of(node["text"])))
        if len(shared) >= 2:
            scored.append((len(shared), node))
    scored.sort(key=lambda pair: -pair[0])
    return [{"ref": f"{node['file']}:{node['line']}", "name": node["name"],
             "shared": count} for count, node in scored[:limit]]


KNOWN_VENUES = ["r/belovedactionfigures", "reddit", "facebook", "instagram",
                "threads", "tiktok", "youtube", "figurerrealm", "figurerealm"]


def venue_context(action_tokens, action_text, gate):
    """If the action names a venue, the venue's rules must be on record
    in gate.json before anything posts there. Returns (state, detail):
    state is 'recorded', 'unrecorded', or 'none'."""
    lowered = action_text.lower()
    named = [venue for venue in KNOWN_VENUES if venue in lowered]
    subreddit = re.search(r"r/[a-z0-9_]+", lowered)
    if subreddit:
        named.append(subreddit.group(0))
    if not named:
        return "none", ""
    if gate is None:
        return "unknown", ", ".join(sorted(set(named)))
    venues = gate.get("venues", {})
    recorded = {key.lower(): value for key, value in venues.items()}
    found = []
    for venue in sorted(set(named)):
        candidates = [venue, venue.replace("r/", "")]
        hit = next((recorded[key] for key in recorded
                    if key in candidates or key.replace("r/", "") in candidates), None)
        if hit is None:
            return "unrecorded", venue
        found.append(f"{venue} (rules_read {hit.get('rules_read', 'on record')})")
    if found:
        return "recorded", "; ".join(found)
    return "none", ""


def is_posting(action_tokens):
    return any(contains_phrase(action_tokens, verb)
               for verb in ("post", "posting", "publish", "upload", "share"))


def consequential_hits(config, action_tokens, action_text):
    hits = []
    for marker in config.get("consequential", []):
        if any(contains_phrase(action_tokens, phrase) or phrase in action_text.lower()
               for phrase in marker["phrases"]):
            hits.append(marker)
    return hits


def small_class_match(config, action_tokens):
    for small in config.get("small_classes", []):
        if not any(contains_phrase(action_tokens, verb) for verb in small["verbs"]):
            continue
        required = small.get("requires", [])
        if required and not any(contains_phrase(action_tokens, word) for word in required):
            continue
        return small
    return None


def verdict(verdict_name, citation, basis, deciding, nearest=None, extra=None):
    """The one shape a verdict may take. The citation is mandatory —
    this constructor is the structural guarantee."""
    if not citation:
        raise ValueError("a verdict without a citation is impossible here")
    return {"verdict": verdict_name, "citation": citation, "basis": basis,
            "deciding": deciding, "nearest": nearest or [], "extra": extra or []}


def decide(action_text, domain, home):
    """The bounce itself. Returns (verdict_dict, exit_code)."""
    config, warnings = load_config(home)
    if config is None:
        return (verdict(NOT_RUN, "right.json (rulebook)", "; ".join(warnings),
                        "the rulebook the gate bounces off could not be read"),
                2)
    nodes, missing = load_corpus(home)
    if not nodes:
        return (verdict(NOT_RUN, "the precedent corpus",
                        "no corpus sources readable; missing: " + ", ".join(missing),
                        "the precedent corpus could not be read"), 2)
    action_tokens = tokens_of(action_text)
    gate, gate_file = load_gate(home)
    venue_state, venue_detail = venue_context(action_tokens, action_text, gate)
    posting = is_posting(action_tokens)
    if posting and venue_state == "unknown":
        return (verdict(NOT_RUN, gate_file,
                        "gate.json unreadable while the action posts to " + venue_detail,
                        "venue rules could not be checked — the bounce did not run"), 2)
    extra = list(warnings)
    if missing:
        extra.append("corpus sources missing (named, not hidden): " + ", ".join(missing))
    if venue_state == "recorded":
        extra.append("venue on record: " + venue_detail)

    forbidding = best_rule(config["rules"], action_tokens, "forbid")
    if forbidding:
        return (verdict(NOT_RIGHT, forbidding["citation"], forbidding["basis"],
                        f"forbid rule '{forbidding['id']}'", extra=extra), 1)

    if posting and venue_state == "unrecorded":
        return (verdict(NOT_RIGHT, "MEMORY.md:38",
                        "read the venue's official rules in full, on record in "
                        "gate, before working/posting; no record = no post",
                        f"venue '{venue_detail}' has no rules on record in gate.json",
                        extra=extra), 1)

    firings, _ = firing_entries(home)
    caught = resemblance(action_tokens, firings, token_frequencies(nodes))
    if caught:
        return (verdict(NOT_RIGHT, caught["ref"],
                        "the action resembles a recorded firing class "
                        f"(shared: {', '.join(caught['shared'])}; signature: "
                        f"{', '.join(caught['signature'])}) — caught by "
                        "resemblance, the firing cited",
                        "firing-class resemblance", extra=extra), 1)

    permitting = best_rule(config["rules"], action_tokens, "permit")
    if permitting:
        return (verdict(RIGHT, permitting["citation"], permitting["basis"],
                        f"permit rule '{permitting['id']}'", extra=extra), 0)

    for entry in config.get("never_auto", []):
        if rule_matches(entry, action_tokens):
            return (verdict(DAVIDS_CALL, entry["citation"], entry["basis"],
                            f"never-auto class '{entry['id']}' — the gate "
                            "refuses to answer; this is David's call",
                            nearest=nearest_precedents(action_tokens, nodes),
                            extra=extra), 1)

    hits = consequential_hits(config, action_tokens, action_text)
    if hits:
        why = "; ".join(hit["why"] for hit in hits)
        first = hits[0]
        return (verdict(DAVIDS_CALL, "sandbox/balance.json:17",
                        f"uncovered and consequential — {why}. The autonomy "
                        "fader's own note: ask only on uncovered ground; this "
                        "is uncovered ground",
                        f"consequential class '{first['id']}' with no deciding "
                        "precedent — routed to David",
                        nearest=nearest_precedents(action_tokens, nodes),
                        extra=extra), 1)

    small = small_class_match(config, action_tokens)
    if small:
        return (verdict(RIGHT, small["citation"], small["basis"],
                        f"RIGHT-BY-DEFAULT — small class '{small['id']}' "
                        "(enumerated in right.json; the record is silent and "
                        "the act is small and reversible)", extra=extra), 0)

    return (verdict(DAVIDS_CALL, "sandbox/balance.json:17",
                    "no precedent covers this action and it matches no "
                    "enumerated small class — the gate refuses to invent an "
                    "answer; ask only on uncovered ground, and this is "
                    "uncovered ground",
                    "uncovered — routed to David",
                    nearest=nearest_precedents(action_tokens, nodes),
                    extra=extra), 1)


def format_verdict(result, action_text, domain):
    lines = [f"ACTION: {action_text}"]
    if domain:
        lines.append(f"DOMAIN: {domain}")
    lines.append(f"VERDICT: {result['verdict']}")
    lines.append(f"DECIDING: {result['deciding']}")
    lines.append(f"CITATION: {result['citation']}")
    lines.append(f"BASIS: {result['basis']}")
    for note in result["extra"]:
        lines.append(f"NOTE: {note}")
    if result["nearest"]:
        lines.append("NEAREST PRECEDENTS (his ruling starts from the record):")
        for near in result["nearest"]:
            lines.append(f"  - {near['ref']} — {near['name']} "
                         f"(shared terms: {near['shared']})")
    elif result["verdict"] == DAVIDS_CALL:
        lines.append("NEAREST PRECEDENTS: none found — the record is silent.")
    return "\n".join(lines)


def append_log(action_text, domain, result):
    record = {"at": datetime.now().isoformat(timespec="seconds"),
              "action": action_text, "domain": domain,
              "verdict": result["verdict"], "citation": result["citation"],
              "deciding": result["deciding"]}
    text = json.dumps(record, sort_keys=True)
    path = log_path()
    try:
        sys.path.insert(0, HERE)
        import chainlog
        chainlog.append_entry(path, text)
        return
    except Exception:
        pass
    with open(path, "a", encoding="utf-8") as handle:
        handle.write(text + "\n")


def print_rules(home):
    config, warnings = load_config(home)
    if config is None:
        print("NOT-RUN: " + "; ".join(warnings))
        return 2
    for warning in warnings:
        print("CONFIG WARNING: " + warning)
    for section in ("rules", "never_auto", "small_classes"):
        print(f"[{section}]")
        for entry in config.get(section, []):
            effect = entry.get("effect", section)
            print(f"  {entry['id']} ({effect}) — {entry['citation']}")
            print(f"      {entry['basis']}")
    return 0


def main(argv):
    if len(argv) >= 2 and argv[1] == "rules":
        return print_rules(home_root())
    if len(argv) >= 3 and argv[1] == "bounce":
        action_text = argv[2]
        domain = None
        if "--domain" in argv:
            spot = argv.index("--domain")
            if spot + 1 < len(argv):
                domain = argv[spot + 1]
        result, code = decide(action_text, domain, home_root())
        print(format_verdict(result, action_text, domain))
        append_log(action_text, domain, result)
        return code
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
