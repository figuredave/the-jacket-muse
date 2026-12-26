#!/usr/bin/env python3
"""THE RIDER — the stakes clause every citizen carries.
David's order (2026-12-25): "Rider code — this is not a game."

A rider is the clause that rides attached to a contract. Every program
in the city carries one: the declaration, in its own header, of the
real-world stake it guards and the line it must never cross. A program
that does not know what it protects is playing a game; the Rider ends
that. This program defines the block, audits the city for it, drafts
riders from the record, and attaches completed ones.

THE RIDER BLOCK — the standard format, defined here. The block lives
inside the program's module docstring, immediately after the
docstring's first line:

    --- THE RIDER ---
    STAKE: <the real-world thing this program guards>
    NEVER: <the line this program must not cross>
    COST OF FAILURE: <the real consequence — from the record where
    one exists (a firing, a ban, a loss); never invented>
    --- END RIDER ---

A field the record cannot fill reads TO BE RULED. An incomplete rider
is never attached: attach refuses it, in words, and says which fields
stand unruled. Drafting never invents: draft quotes the record's own
lines as candidate evidence per field, or leaves the field TO BE
RULED for David or the parent to settle.

Usage:
  rider.py audit [dir ...]    classify every program in the given
                              dirs (default: this program's folder,
                              the sandbox, the kit folder):
                              COMPLETE / INCOMPLETE (fields named) /
                              NO RIDER, with totals
  rider.py draft <program>    draft a rider from the record
  rider.py attach <program> <rider-file>
                              insert a completed rider (the file holds
                              STAKE: / NEVER: / COST OF FAILURE: lines;
                              # lines are evidence notes, ignored)
  rider.py show <program>     print the rider a program carries

Exit: audit 0 = every program complete, 1 = gaps stand;
attach 0 = attached, 1 = refused (reason printed);
draft/show 0 = done, 2 = NOT-RUN (program or record missing).
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
SANDBOX_DIR = os.path.join(HOME, "workspace", "sandbox")
KIT_DIR = os.path.join(HOME, "workspace", "your_files", "the-jacket")
FIELDS = ("STAKE", "NEVER", "COST OF FAILURE")
BLOCK_START = "--- THE RIDER ---"
BLOCK_END = "--- END RIDER ---"
UNRULED = "TO BE RULED"

RECORD_SOURCES = (
    ("the diary", os.path.join(HOME, "workspace", "exit-handover.md")),
    ("MEMORY.md", os.path.join(HOME, "MEMORY.md")),
    ("the code inventory", os.path.join(SANDBOX_DIR, "code-inventory.md")),
    ("the Medic protocols", os.path.join(SANDBOX_DIR, "MEDIC-PROTOCOLS.md")),
    ("the post board", os.path.join(SANDBOX_DIR, "post-board.md")),
    ("the rules checklist", os.path.join(
        HOME, "workspace", "goals",
        "figuredave-youtube-seo-titles-and-descriptions", "hidden_files",
        "rules-checklist.md")),
    ("the jacket-watch cron", os.path.join(
        HOME, "workspace", "goals", "github-hub-figuredave-code-projects",
        "crons", "hourly", "jacket-watch__interval@6h.md")),
)

FIELD_SIGNALS = {
    "STAKE": ("guards", "owns", "protect", "his name", "his account",
              "the yard", "alarm system", "at stake"),
    "NEVER": ("never", "must not", "refuse", "no exceptions",
              "only when both", "not a game"),
    "COST OF FAILURE": ("fired", "banned", "ban was", "deleted",
                        "cost him", "cost david", "lost his"),
}


def program_dirs():
    folders = []
    for candidate in (HERE, SANDBOX_DIR, KIT_DIR):
        if candidate not in folders and os.path.isdir(candidate):
            folders.append(candidate)
    return folders


def find_program(name, folders=None):
    if os.path.isfile(name):
        return os.path.abspath(name)
    wanted = name if name.endswith(".py") else name + ".py"
    for folder in (folders if folders is not None else program_dirs()):
        path = os.path.join(folder, wanted)
        if os.path.isfile(path):
            return path
    return None


def parse_rider(text):
    """The rider fields a text carries, {} for a broken block, or
    None when no block stands. Markers count only at column 0, so
    the indented format example in this program's own docstring is
    documentation, not a rider."""
    start = re.search("^" + re.escape(BLOCK_START) + "$", text, re.M)
    if start is None:
        return None
    stop = re.search("^" + re.escape(BLOCK_END) + "$",
                     text[start.start():], re.M)
    if stop is None:
        return {}
    body = text[start.start():start.start() + stop.start()]
    fields = {}
    for field in FIELDS:
        match = re.search("^" + re.escape(field) + r":[ \t]*(.*)$",
                          body, re.M)
        if match:
            fields[field] = match.group(1).strip()
    return fields


def missing_fields(fields):
    missing = []
    for field in FIELDS:
        value = fields.get(field, "")
        if not value or UNRULED in value:
            missing.append(field)
    return missing


def classify_text(text):
    fields = parse_rider(text)
    if fields is None:
        return "NO RIDER", list(FIELDS)
    missing = missing_fields(fields)
    if missing:
        return "INCOMPLETE", missing
    return "COMPLETE", []


def docstring_insert_index(text):
    """The 0-based line index of the docstring's first line — the
    rider is inserted directly after it — or (None, reason)."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return None, "the file does not parse"
    if not tree.body:
        return None, "the file is empty"
    first = tree.body[0]
    is_docstring = (isinstance(first, ast.Expr)
                    and isinstance(first.value, ast.Constant)
                    and isinstance(first.value.value, str))
    if not is_docstring:
        return None, "no module docstring — a rider needs a header"
    if first.end_lineno == first.lineno:
        return None, "single-line docstring — no room inside it"
    return first.lineno - 1, ""


def build_block(fields):
    lines = [BLOCK_START]
    for field in FIELDS:
        lines.append(field + ": " + fields[field])
    lines.append(BLOCK_END)
    return lines


def remove_block(text):
    kept = []
    inside = False
    for line in text.split("\n"):
        if line == BLOCK_START:
            inside = True
        elif line == BLOCK_END:
            inside = False
        elif not inside:
            kept.append(line)
    return "\n".join(kept)


def attach_rider(path, fields):
    problems = missing_fields(fields)
    if problems:
        return False, ("rider incomplete — missing or unruled: "
                       + ", ".join(problems))
    original = open(path, encoding="utf-8").read()
    if parse_rider(original) is not None:
        return False, "a rider block already stands — refusing a second"
    index, reason = docstring_insert_index(original)
    if index is None:
        return False, reason
    lines = original.split("\n")
    lines[index + 1:index + 1] = build_block(fields)
    updated = "\n".join(lines)
    if remove_block(updated) != original:
        return False, "insertion failed its reversibility check"
    try:
        compile(updated, path, "exec")
    except SyntaxError as error:
        return False, f"the result would not compile ({error})"
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(updated)
    return True, "rider attached after the docstring's first line"


def read_rider_file(path):
    fields = {}
    text = open(path, encoding="utf-8").read()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        for field in FIELDS:
            if line.startswith(field + ":"):
                fields[field] = line[len(field) + 1:].strip()
    return fields


def search_terms(path):
    stem = os.path.basename(path)[:-3]
    terms = {stem.lower(), stem.replace("_", " ").lower()}
    text = open(path, encoding="utf-8").read()
    title = re.search(r'"""([^"\n]{3,60})', text)
    if title:
        for word in re.findall(r"[A-Za-z]{4,}", title.group(1)):
            terms.add(word.lower())
    return sorted(terms)


def record_hits(terms):
    hits = []
    absent = []
    for label, source_path in RECORD_SOURCES:
        if not os.path.isfile(source_path):
            absent.append(label)
            continue
        lines = open(source_path, encoding="utf-8").read().splitlines()
        for number, line in enumerate(lines, 1):
            lowered = line.lower()
            if any(term in lowered for term in terms):
                hits.append((label, source_path, number, line.strip()))
    return hits, absent


def score_line(signals, line):
    lowered = line.lower()
    score = 0
    for signal in signals:
        if signal in lowered:
            score += 1
    return score


def field_candidates(hits, signals):
    scored = []
    for label, source_path, number, line in hits:
        score = score_line(signals, line)
        if score:
            scored.append((score, label, source_path, number, line))
    scored.sort(key=lambda item: -item[0])
    return scored[:3]


def draft_fields(path):
    terms = search_terms(path)
    hits, absent = record_hits(terms)
    drafted = {}
    for field in FIELDS:
        drafted[field] = field_candidates(hits, FIELD_SIGNALS[field])
    return drafted, absent


def command_audit(folders):
    totals = {"COMPLETE": 0, "INCOMPLETE": 0, "NO RIDER": 0}
    for folder in folders:
        names = sorted(name for name in os.listdir(folder)
                       if name.endswith(".py"))
        for name in names:
            path = os.path.join(folder, name)
            text = open(path, encoding="utf-8").read()
            verdict, missing = classify_text(text)
            totals[verdict] += 1
            note = ""
            if missing:
                note = " (missing: " + ", ".join(missing) + ")"
            print(verdict.ljust(10) + " " + path + note)
    total = sum(totals.values())
    print(f"audit: {total} programs — {totals['COMPLETE']} complete, "
          f"{totals['INCOMPLETE']} incomplete, "
          f"{totals['NO RIDER']} with no rider")
    if totals["INCOMPLETE"] == 0 and totals["NO RIDER"] == 0:
        return 0
    return 1


def not_run_missing(name):
    print(f"NOT-RUN: no program named {name} in the city folders")
    return 2


def command_draft(name):
    path = find_program(name)
    if path is None: return not_run_missing(name)
    drafted, absent = draft_fields(path)
    print(f"DRAFT RIDER for {path}")
    print("Drafted from the record only. A field with no candidate "
          "evidence stands TO BE RULED — never invented.")
    for field in FIELDS:
        print(f"\n{field}:")
        candidates = drafted[field]
        if not candidates:
            print(f"  {UNRULED} — the record offers nothing for "
                  "this field")
        for score, label, source_path, number, line in candidates:
            print(f"  [{label} {source_path}:{number}] {line}")
    for label in absent:
        print(f"NOT-RUN: record source absent — {label}")
    return 0


def command_attach(name, rider_file):
    path = find_program(name)
    if path is None: return not_run_missing(name)
    if not os.path.isfile(rider_file):
        print(f"NOT-RUN: no rider file at {rider_file}")
        return 2
    fields = read_rider_file(rider_file)
    done, message = attach_rider(path, fields)
    print(("ATTACHED " if done else "REFUSED ") + path + " — " + message)
    return 0 if done else 1


def command_show(name):
    path = find_program(name)
    if path is None: return not_run_missing(name)
    text = open(path, encoding="utf-8").read()
    fields = parse_rider(text)
    if fields is None:
        print(f"{path} carries NO RIDER")
        return 0
    print(f"THE RIDER on {path}:")
    for field in FIELDS:
        print(f"  {field}: {fields.get(field, UNRULED)}")
    return 0


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    command = argv[0]
    if command == "audit":
        folders = argv[1:] if len(argv) > 1 else program_dirs()
        return command_audit(folders)
    if command == "draft" and len(argv) == 2:
        return command_draft(argv[1])
    if command == "attach" and len(argv) == 3:
        return command_attach(argv[1], argv[2])
    if command == "show" and len(argv) == 2:
        return command_show(argv[1])
    print("usage: rider.py audit [dir ...] | draft <program> | "
          "attach <program> <rider-file> | show <program>")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
