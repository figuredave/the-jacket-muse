"""THE DECODER — the reading instrument.

David's order (2026-12-26): "You know how dyslexia — my speech patterns
are messed up — and you still talk to me. Discover code for that."

This is the mechanism by which his spoken and typed words — dyslexic
ordering, speech-to-text garble, fragments, names spoken as build
orders — become correct understanding in this system. It worked as
practiced judgment; this program makes the mechanism explicit code, so
the reading survives any reader: a substitution table derived from the
record (every entry carries the recorded instance that proved it), the
reading rules from the pattern registry, and a `read` that shows its
work — substitutions applied with citations, register layers found,
and whatever it could NOT resolve printed UNRESOLVED, never guessed
past.

DESIGN (Google First, David's rule): ASR post-correction in practice
generates candidate corrections from a confusion set — phonetically
plausible substitutions — then ranks the candidates by context
(US Patent App. 20200082808; G-SPIN, ACL 2026: constrain the search
space phonetically first, re-rank contextually second). Dyslexic-text
correction does the same from the other side: categorize the writer's
own error patterns, generate candidates by edit operations, rank by
context (Sahah, MDPI 2019; phonetic sentence-level rewriting of
dyslexic spellers' questions, Interspeech 2007). The Decoder takes
that shape — a closed confusion set, context gates, ranked reads —
but its confusion set is not generic phonetics: it is ONE speaker's
proven substitutions, each admitted only with a recorded instance,
and its context gates are the deciding contexts the record itself
names. The same garble can read two ways in two contexts (Fivez et
al. 2017, context-sensitive correction); where the deciding context
is absent, the read says so instead of choosing.

THE TABLE (decoder.json, beside this file):
- substitutions: garble -> reading, each with its context and its
  evidence (file:line of the recorded instance). An entry with no
  recorded instance does NOT enter the table; load refuses any live
  entry whose evidence is missing or empty, naming it.
- names: phrases that are citizens' names, not garbles — a vivid noun
  phrase spoken as a short burst is a naming (his naming law).
- reading_rules: the pattern registry's reading rules, cited.

COMMANDS:
  decoder.py read "<raw message>"   the ranked read, work shown
  decoder.py table                  the table, with citations
  decoder.py rules                  the reading rules, with citations
  decoder.py learn "<garble>" "<reading>" --evidence <ref> [--context <text>]
      A correction enters the table only with a recorded instance as
      its evidence. The learn event is appended to the chained
      sidecar decoder-learn.jsonl; the table itself is append-only
      with supersede-by-correction — a new entry for a garble marks
      the old one superseded, never deleted, because his speech
      patterns evolve and yesterday's garble may not be tomorrow's.

Exit codes: 0 = read produced / action done, 1 = table refused,
2 = NOT-RUN (table missing/unreadable) or usage.
"""

import json
import re
import sys
from datetime import datetime
from pathlib import Path

HOME = Path(__file__).resolve().parent
TABLE_PATH = HOME / "decoder.json"
LEARN_LOG = HOME / "decoder-learn.jsonl"

# The vocabulary the unresolved scan trusts: common English plus this
# system's own working words. A token outside it, outside the table,
# and not a name is printed UNRESOLVED rather than silently passed.
VOCAB = frozenset("""
the a an and or of to in on at is are was were be been it its this that
these those i you he she we they me him her us them my your his their our
what when where who how why not no yes if then than so as by for with
show showed door doors his
from into about after before over under again once here there all any
both each more most other some such only own same too very can will just
should now do does did done have has had make made take get got go goes
real it's
going went come came see saw say said tell told know knew think thought
want need like look find give keep keeps let put set run ran back there's fix fixed build
built write written code coded thing things way ways day time people
work works first last new old good bad right wrong sure thing really
actually probably maybe always never every one two three something
nothing everything anything someone anyone thing
gate registry clean patrol ledger record records file files system
wishful thinking original app lol
program programs test tests suite suites check checks scan scans post
posts video videos channel hub release releases kit sandbox citizen
zombie graveyard screenshot error errors missed treat treatment virus
anomalies anomaly book books law laws rule rules name names order
orders layer layers surface claim claims evidence source sources live
held hold line lines count counts state states version versions
""".split())

VERBS = frozenset("""
make fix write build check go put treat is are was were do does have
has say said tell called want need keep get take run runs set show find
""".split())


class TableRefused(Exception):
    """A live table entry failed integrity; the entry is named."""


def load_table(path=TABLE_PATH):
    """Load and integrity-check the table. No uncited entry loads."""
    if not path.exists():
        return None
    table = json.loads(path.read_text(encoding="utf-8"))
    for section in ("substitutions", "names"):
        for entry in table.get(section, []):
            if entry.get("status") != "live":
                continue
            if not entry.get("evidence"):
                raise TableRefused(
                    f"{section} entry '{entry.get('garble') or entry.get('phrase')}'"
                    " has no recorded instance — refused")
    return table


def require_table(suffix=""):
    """The loaded table, or None after printing NOT-RUN."""
    table = load_table()
    if table is None:
        print(f"NOT-RUN: decoder.json is not beside decoder.py{suffix}")
    return table


def live_entries(table, section):
    return [e for e in table.get(section, []) if e.get("status") == "live"]


def gate_fires(entry, lowered):
    """A gated substitution applies only inside its deciding context."""
    if not entry.get("gated"):
        return True
    if any(cue in lowered for cue in entry.get("blocked_when_any", [])):
        return False
    return any(cue in lowered for cue in entry.get("fires_when_any", []))


def apply_phrases(text, entries):
    """Phrase substitutions first, longest garble first. Returns
    (new_text, applied) where applied lists (entry, matched_text)."""
    applied = []
    for entry in sorted(entries, key=lambda e: -len(e["garble"])):
        if entry["kind"] != "phrase":
            continue
        pattern = re.compile(re.escape(entry["garble"]), re.IGNORECASE)
        if pattern.search(text):
            text = pattern.sub(entry["reading"], text)
            applied.append(entry)
    return text, applied


def split_token(token):
    """Split a raw token into (lead_punct, core, trail_punct)."""
    match = re.match(r"^([^A-Za-z]*)(.*?)([^A-Za-z]*)$", token)
    return match.group(1), match.group(2), match.group(3)


def apply_words(text, entries, lowered):
    """Word substitutions over tokens, punctuation preserved. Returns
    (new_text, applied, unfired_notes)."""
    by_garble = {}
    for entry in entries:
        if entry["kind"] == "word":
            by_garble.setdefault(entry["garble"].lower(), entry)
    applied, notes, out = [], [], []
    for token in text.split():
        lead, core, trail = split_token(token)
        entry = by_garble.get(core.lower())
        if entry is None or not core:
            out.append(token)
            continue
        if gate_fires(entry, lowered):
            replacement = entry["reading"]
            if core[:1].isupper():
                replacement = replacement[:1].upper() + replacement[1:]
            out.append(lead + replacement + trail)
            applied.append(entry)
        else:
            out.append(token)
            if entry.get("note_if_unfired"):
                notes.append(entry)
    return " ".join(out), applied, notes


def strip_build_suffix(text):
    """The subject of a 'coded' build order: text minus the suffix."""
    return re.sub(r"[\s,]*\bcoded\b\s*\.?\s*$", "", text, flags=re.IGNORECASE).strip()


def find_layers(raw, literal, table):
    """Register layers, read in parallel (patterns.md:170-171)."""
    layers = []
    lowered = raw.lower()
    subject = strip_build_suffix(literal)
    named = None
    for name_entry in live_entries(table, "names"):
        if lowered.strip(" .") == name_entry["phrase"]:
            named = name_entry
    if named:
        layers.append(("name", named["reading"]))
    elif subject and len(subject.split()) <= 5 and not (
            {t.lower().strip(".,") for t in subject.split()} & VERBS):
        layers.append(("name", f"'{subject}' reads as a name — a thing being named into the system"))
    if subject != literal.strip() or "write the code" in lowered or "code it" in lowered:
        layers.append(("build-order", f"build as code: {subject or literal}"))
    callout = re.match(r"^(.*?)\s+called it\s*\.?\s*$", literal, re.IGNORECASE)
    if callout:
        layers.append(("call-out", f"'{callout.group(1)}' is named and called out — flagged as a thing to hunt"))
    if "that's a rule" in lowered or "that is a rule" in lowered:
        layers.append(("ruling", "stated as a rule — codify it, never debate it"))
    if len(literal.split()) > 6 and ({t.lower().strip(".,") for t in literal.split()} & VERBS):
        layers.append(("operating-order", "a working instruction — the literal layer is the order"))
    if not layers:
        layers.append(("literal", "the statement at face value"))
    return layers


def unresolved_tokens(raw, table):
    """Tokens no part of the reading accounts for — printed, not passed."""
    known = set(VOCAB)
    for entry in live_entries(table, "substitutions"):
        known.add(entry["garble"].lower())
        known.update(w.lower() for w in entry["reading"].split())
    for name_entry in live_entries(table, "names"):
        known.update(w.lower().strip(".,") for w in name_entry["phrase"].split())
    found = []
    tokens = raw.split()
    for index, token in enumerate(tokens):
        _, core, _ = split_token(token)
        word = core.lower()
        if len(word) < 3 or word in known:
            continue
        if core[:1].isupper() and index > 0:
            continue  # a capitalized mid-message token is a name
        if word not in found:
            found.append(word)
    return found


def compose_instruction(layers, literal):
    """The resulting instruction, in plain words."""
    kinds = [kind for kind, _ in layers]
    if "build-order" in kinds:
        subject = dict(layers)["build-order"].split("build as code: ", 1)[1]
        return f"Build as code: {subject}."
    if "call-out" in kinds:
        return f"Name and call it out — {dict(layers)['call-out']}"
    if kinds == ["name"]:
        return dict(layers)["name"]
    return literal.strip()


def read_message(raw, table):
    """One full read: substitutions, layers, instruction, unresolved."""
    lowered = raw.lower()
    entries = live_entries(table, "substitutions")
    text, applied = apply_phrases(raw, entries)
    text, word_applied, notes = apply_words(text, entries, lowered)
    applied = applied + word_applied
    layers = find_layers(raw, text, table)
    evidence_count = sum(len(e["evidence"]) for e in applied)
    evidence_count += len({name for name, _ in layers})
    return {
        "instruction": compose_instruction(layers, text),
        "literal": text,
        "applied": applied,
        "notes": notes,
        "layers": layers,
        "evidence_count": evidence_count,
        "unresolved": unresolved_tokens(raw, table),
    }


def alternate_read(raw, table, note_entry):
    """The second-ranked read: a context-gated candidate applied.
    Ranked below the primary because its deciding context is absent —
    shown, never silently chosen (patterns.md:11)."""
    forced = json.loads(json.dumps(table))
    for entry in forced["substitutions"]:
        if entry["garble"] == note_entry["garble"]:
            entry["gated"] = False
    return read_message(raw, forced)


def print_read(raw, read, rank):
    print(f"{rank}. {read['instruction']}")
    print(f"   literal: {read['literal']}")
    if read["applied"]:
        for entry in read["applied"]:
            cites = ", ".join(entry["evidence"])
            print(f"   substitution: {entry['garble']} -> {entry['reading']} [{cites}]")
    else:
        print("   substitutions: none")
    layer_names = ", ".join(kind for kind, _ in read["layers"])
    print(f"   layers: {layer_names}")
    for kind, detail in read["layers"]:
        print(f"     - {kind}: {detail}")
    print(f"   evidence behind this read: {read['evidence_count']} recorded instances/rules")
    if read["unresolved"]:
        print(f"   UNRESOLVED: {', '.join(read['unresolved'])}")
    else:
        print("   unresolved: none")


def cmd_read(table, raw):
    print(f"READ of: \"{raw}\"")
    primary = read_message(raw, table)
    print_read(raw, primary, 1)
    rank = 2
    for note_entry in primary["notes"]:
        print(f"   note: '{note_entry['garble']}' also reads as '{note_entry['reading']}'"
              " in its recorded context — that context is absent here, so the primary"
              " read does not apply it; the alternate read follows.")
        print_read(raw, alternate_read(raw, table, note_entry), rank)
        rank += 1
    return 0


def cmd_table(table):
    for entry in live_entries(table, "substitutions"):
        cites = ", ".join(entry["evidence"])
        print(f"{entry['garble']} -> {entry['reading']} [{entry['kind']}] [{cites}]")
        print(f"   context: {entry['context']}")
    for name_entry in live_entries(table, "names"):
        cites = ", ".join(name_entry["evidence"])
        print(f"NAME: {name_entry['phrase']} — {name_entry['reading']} [{cites}]")
    return 0


def cmd_rules(table):
    for rule in table.get("reading_rules", []):
        cites = ", ".join(rule["evidence"])
        print(f"{rule['name']}: {rule['rule']} [{cites}]")
    return 0


def load_chainlog():
    """The chainlog module when it stands beside this program."""
    try:
        import chainlog
        return chainlog
    except ImportError:
        return None


def cmd_learn(table, garble, reading, evidence, context):
    if not evidence:
        print("REFUSED: a correction enters the table only with a recorded"
              " instance as its evidence (--evidence <ref>)")
        return 1
    stamp = datetime.now().astimezone().isoformat(timespec="seconds")
    event = {"garble": garble, "reading": reading, "evidence": evidence,
             "context": context or "", "stamp": stamp}
    chainlog = load_chainlog()
    if chainlog is not None:
        chainlog.append_entry(LEARN_LOG, event)
    else:
        with LEARN_LOG.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event) + "\n")
    for entry in table["substitutions"]:
        if entry["garble"].lower() == garble.lower() and entry["status"] == "live":
            entry["status"] = "superseded"
            entry["superseded_by"] = stamp
    table["substitutions"].append({
        "garble": garble, "reading": reading, "kind": "word", "gated": False,
        "context": context or "learned by correction", "evidence": [evidence],
        "status": "live"})
    TABLE_PATH.write_text(json.dumps(table, indent=1) + "\n", encoding="utf-8")
    print(f"learned: {garble} -> {reading} [{evidence}] (sidecar: {LEARN_LOG.name})")
    return 0


def parse_learn_args(argv):
    """learn "<garble>" "<reading>" --evidence <ref> [--context <text>]"""
    if len(argv) < 2:
        return None
    garble, reading = argv[0], argv[1]
    evidence, context = "", ""
    index = 2
    while index < len(argv):
        if argv[index] == "--evidence" and index + 1 < len(argv):
            evidence = argv[index + 1]
            index += 2
        elif argv[index] == "--context" and index + 1 < len(argv):
            context = argv[index + 1]
            index += 2
        else:
            return None
    return garble, reading, evidence, context


def main(argv):
    if not argv:
        print(__doc__.split("COMMANDS:")[1].split("Exit codes:")[0].strip())
        return 2
    command, rest = argv[0], argv[1:]
    parsed = parse_learn_args(rest) if command == "learn" else None
    if command == "learn" and parsed is None:
        print("usage: decoder.py learn \"<garble>\" \"<reading>\""
              " --evidence <ref> [--context <text>]")
        return 2
    known = (command == "read" and len(rest) == 1) or (
        command in ("table", "rules") and not rest) or command == "learn"
    if not known:
        print("usage: decoder.py read \"<message>\" | table | rules | learn ...")
        return 2
    suffix = " — the table is the instrument" if command == "read" else ""
    try:
        table = require_table(suffix)
        if table is None:
            return 2
        if command == "read":
            return cmd_read(table, rest[0])
        if command == "table":
            return cmd_table(table)
        if command == "rules":
            return cmd_rules(table)
        return cmd_learn(table, *parsed)
    except TableRefused as refused:
        print(f"TABLE REFUSED: {refused}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
