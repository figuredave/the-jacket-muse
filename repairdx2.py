"""REPAIR DIAGNOSTICS — A DIFFERENT VERSION (repairdx2.py)

David's order (2026-12-25 23:49): "Write a code for repair Diagnostics
a different version." The Total Repairman (repairman.py) keeps the
repair book by gathering every instrument's fix list. This is the
SECOND, INDEPENDENT diagnosis of the same body. It reads no
instrument's output and no repair book while deriving — it re-derives
what needs repair directly from the ORIGINALS: the raw registries,
the chained state, the disk, the zip. Then `diff` sets the two
diagnoses side by side. Verifier independence is the point: the
checker is never the voice that made the work.

WHAT THE RESEARCH SAYS (Google First, David's rule 2026-12-25 23:47 —
researched before the first line of this build):
- Radiology double reading: a systematic review (Insights into
  Imaging 2018, doi 10.1007/s13244-018-0599-0) found discrepancy
  rates of 0.4–22% between first and second reads of the SAME images,
  and blinded independent re-reads surface discrepancies that
  peer-review programs miss — the second reader must not see the
  first report first. Taken here: the derivation never reads the
  book; the diff is the first moment the two meet.
- Differential diagnosis / second opinions in medicine: Van Such et
  al. (Mayo Clinic, J Eval Clin Pract 2017) — 21% of referred cases
  left with a completely different diagnosis, 66% refined. Taken
  here: disagreement between the diagnoses is expected, is itself a
  finding, and is printed in full — never averaged away.
- N-version programming (Chen & Avizienis, 1977): independently
  developed versions of one function, compared at decision points.
  And its standing caveat (Knight & Leveson, 1986): independent
  development does NOT guarantee independent failure — versions
  share the specification, so a spec misreading fails in common.
  Taken here: v2 shares no CODE with v1 (the import boundary is
  asserted by its own test suite) but shares the SPEC — the rules
  the raw sources themselves declare. A repair both diagnoses miss
  because the declared rule itself is wrong is the known common-mode
  limit, named here rather than hidden.
- Differential testing (McKeeman, 1998): two implementations of one
  specification serve as each other's oracle; where they disagree,
  at least one side — or the specification — is wrong, and the
  disagreement localizes the fault. Taken here: the diff's three
  lists are the deliverable; AGREED earns confidence, ONLY-V1 and
  ONLY-V2 are triaged, never silently merged.

THE DERIVATION (raw sources only; a repair is derived when raw state
contradicts a rule the source itself declares):
- gate.json — a video whose record carries exactly one of the two
  readings (desc_check / studio_ai) is an incomplete reading: the
  gate's own law is that verified_real needs BOTH. A post to a venue
  with no rules on record in the same file, and a same-venue
  same-date duplicate post, contradict the venue rules the file
  itself keeps.
- versions.json — standing is re-derived by RECORD ORDER here (the
  newest record for an artifact x version x venue decides; this
  reading is re-implemented, not imported): two versions of one
  artifact standing live on one venue = double-live; a live .py
  record whose file is absent from its venue's home = live-but-
  missing; a live kit record absent from the kit zip =
  live-but-unsealed.
- trustledger.json — each stream's streak is recomputed from its own
  history (consecutive cleans at the tail); a recorded streak that
  disagrees is a mismatch. A history entry whose cited evidence file
  does not exist is evidence-missing.
- state.json — a pointer whose value is a file path that does not
  resolve is a dangling pointer; a video id twice in the rebuild
  queue is a duplicate.
- the kit folder vs the-jacket.zip — a kit-root file absent from the
  zip is unsealed; a zip entry with no file on disk is a ghost.
- spine.json — a vertebra file or an organ program that does not
  exist on disk is dangling; an organ hung on an undeclared vertebra
  is unplaced.
- balance.json vs tiers.json — a LAW-tier fader must stand locked at
  100 (the tiers file declares the tier; balance declares the lock);
  a locked fader off 100, or any needle outside 0..100, contradicts
  the board's own declarations.
- margin.json — practice is re-judged against each limit by its own
  direction and inner-line rule (minus_one / plus_one): past the
  limit = breach, between the inner line and the limit = on the
  line. A practice basis cited as FILE:line that does not resolve
  is a dangling basis.

THE DIFF (`diff`): the derivation runs blind, THEN the Repairman's
book (repairs.jsonl) is read — the one permitted contact, for the
comparison only. The book is hash-chained — each line wraps its
entry — and it classes repairs by workability (FACT / JUDGMENT /
GOVERNANCE) where v2 classes by defect kind; the taxonomies are
orthogonal, so matching runs on subject. Matching rules, stated:
subjects are normalized (lowercase, alphanumerics only); two
entries match when their normalized subjects are equal, or one
contains the other (minimum length 6), or the v2 subject appears
in the book entry's own text; AND their classes are compatible
(equal, or either side unclassed). Matching is greedy and
one-to-one. Three lists print:
AGREED (both diagnoses name it — confidence earned), ONLY-V1 (the
book has it, raw state does not derive it: either v1's instruments
see what raw state cannot, or it is stale — flagged STALE-SUSPECT
when v2 examined that subject's raw state and found it clean),
ONLY-V2 (derived here, absent from the book: the book's misses,
addressed to the Repairman's next gather). This tool works NO
repairs — diagnosis only.

INDEPENDENCE, STRUCTURAL: this module imports nothing from
repairman.py, titans.py, virus.py, puzzle.py, or keeper.py; its test
suite asserts the boundary from the module's own AST.

Home resolution: REPAIRDX2_HOME, else the folder this file sits in.
Kit folder: REPAIRDX2_KIT, else ../your_files/the-jacket relative to
home, else home itself. Book: --book, else home/repairs.jsonl.
Exit: derive — 0 no repairs derived, 1 repairs derived, 2 NOT-RUN
(every source unreadable). diff — 0 full agreement, 1 disagreements,
2 NOT-RUN (book absent/unreadable: the derivation still prints,
under an ONLY-V2 (UNDIFFED) heading, never dressed as a diff).
"""

import argparse
import json
import os
import re
import sys
import zipfile
from pathlib import Path

FORBIDDEN_IMPORTS = ("repairman", "titans", "virus", "puzzle", "keeper")
KIT_ALIASES = {"gate.py": "gatekeeper.py", "gatekeeper.py": "gate.py",
               "dog.py": "patrol.py", "patrol.py": "dog.py",
               "rabbit.py": "multiplatform.py",
               "multiplatform.py": "rabbit.py"}
SOURCE_NAMES = ("gate", "versions", "trust", "state", "kit",
                "spine", "balance", "margin")


def find_home():
    env = os.environ.get("REPAIRDX2_HOME")
    if env:
        return Path(env).expanduser()
    return Path(__file__).resolve().parent


def find_kit(home):
    env = os.environ.get("REPAIRDX2_KIT")
    if env:
        return Path(env).expanduser()
    sibling = home.parent / "your_files" / "the-jacket"
    if sibling.is_dir():
        return sibling
    return home


def basis_roots(home):
    return (home, home.parent, home.parent.parent, Path.home())


def load_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def load_dict(home, name):
    data = load_json(home / name)
    return data if isinstance(data, dict) else None


def repair(subject, kind, detail, source):
    return {"subject": subject, "class": kind,
            "detail": detail, "source": source}


def kit_file_names(name):
    names = {name}
    if name in KIT_ALIASES:
        names.add(KIT_ALIASES[name])
    return names


# --- gate.json -------------------------------------------------------------

def gate_repairs(home):
    data = load_dict(home, "gate.json")
    return gate_from(data) if data is not None else None


def gate_from(data):
    found = []
    venues = data.get("venues") or {}
    for video_id, record in (data.get("videos") or {}).items():
        found += gate_record_repairs(video_id, record, venues)
    return found


def gate_record_repairs(video_id, record, venues):
    found = []
    has_desc = bool(record.get("desc_check"))
    has_ai = bool(record.get("studio_ai"))
    if has_desc != has_ai:
        missing = "studio_ai" if has_desc else "desc_check"
        found.append(repair(video_id, "incomplete-reading",
                            "record carries one reading, %s missing; "
                            "verified_real needs both" % missing,
                            "gate.json"))
    seen_posts = set()
    for post in record.get("posted") or []:
        venue = post.get("venue")
        if venue and venue not in venues:
            found.append(repair(video_id, "unregistered-venue-post",
                                "posted to %s, no rules on record"
                                % venue, "gate.json"))
        key = (venue, post.get("date"))
        if key in seen_posts:
            found.append(repair(video_id, "same-day-duplicate-post",
                                "posted to %s twice on %s" % key,
                                "gate.json"))
        seen_posts.add(key)
    return found


# --- versions.json ---------------------------------------------------------

def standing_records(records):
    standing = {}
    for record in records:
        key = (record.get("artifact"), record.get("version"),
               record.get("venue"))
        standing[key] = record
    return standing


def versions_repairs(home, kit):
    records = load_json(home / "versions.json")
    if not isinstance(records, list):
        return None
    standing = standing_records(records)
    found = live_conflicts(standing)
    found += live_file_checks(standing, home, kit)
    return found


def live_conflicts(standing):
    live = {}
    for (artifact, version, venue), record in standing.items():
        if record.get("status") == "live":
            live.setdefault((artifact, venue), []).append(version)
    found = []
    for (artifact, venue), versions in sorted(live.items()):
        if len(versions) > 1:
            found.append(repair(artifact, "double-live",
                                "versions %s all standing live on %s"
                                % (", ".join(sorted(versions)), venue),
                                "versions.json"))
    return found


def live_file_checks(standing, home, kit):
    zip_names = zip_entry_names(kit)
    found = []
    for (artifact, version, venue), record in standing.items():
        if record.get("status") != "live":
            continue
        if not str(artifact).endswith(".py"):
            continue
        found += one_live_file_check(artifact, venue, home, kit,
                                     zip_names)
    return found


def one_live_file_check(artifact, venue, home, kit, zip_names):
    if venue == "sandbox":
        folder, label = home, "sandbox"
    elif venue == "kit":
        folder, label = kit, "kit"
    else:
        return []
    names = kit_file_names(artifact)
    if not any((folder / name).is_file() for name in names):
        return [repair(artifact, "live-but-missing",
                       "standing live on %s but no file in the %s home"
                       % (venue, label), "versions.json")]
    if venue == "kit" and zip_names is not None:
        if not any(name in zip_names for name in names):
            return [repair(artifact, "live-but-unsealed",
                           "standing live on kit but absent from "
                           "the-jacket.zip", "versions.json")]
    return []


def zip_entry_names(kit):
    archive = kit / "the-jacket.zip"
    if not archive.is_file():
        return None
    try:
        with zipfile.ZipFile(archive) as bundle:
            return set(bundle.namelist())
    except (OSError, zipfile.BadZipFile):
        return None


# --- trustledger.json ------------------------------------------------------

def trust_repairs(home):
    data = load_dict(home, "trustledger.json")
    return trust_from(home, data) if data is not None else None


def trust_from(home, data):
    found = []
    for stream, record in (data.get("streams") or {}).items():
        found += stream_repairs(home, stream, record)
    return found


def stream_repairs(home, stream, record):
    found = []
    history = record.get("history") or []
    recomputed = tail_clean_streak(history)
    if record.get("streak") != recomputed:
        found.append(repair(stream, "streak-mismatch",
                            "recorded streak %s, history tail "
                            "recomputes to %s"
                            % (record.get("streak"), recomputed),
                            "trustledger.json"))
    for entry in history:
        ref = str(entry.get("ref") or "")
        token = ref.split()[0] if ref.split() else ""
        token = re.sub(r":\d+$", "", token)
        if token and not (home / token).exists():
            found.append(repair(stream, "evidence-missing",
                                "history cites %s, not on disk"
                                % token, "trustledger.json"))
    return found


def tail_clean_streak(history):
    streak = 0
    for entry in reversed(history):
        if entry.get("kind") != "clean":
            break
        streak += 1
    return streak


# --- state.json ------------------------------------------------------------

def state_repairs(home):
    data = load_dict(home, "state.json")
    return state_from(data) if data is not None else None


def state_from(data):
    found = []
    for key, value in (data.get("pointers") or {}).items():
        text = str(value)
        if "/" in text and text.split()[0].endswith(
                (".md", ".json", ".py")):
            target = Path(text.split()[0]).expanduser()
            if not target.exists():
                found.append(repair(key, "dangling-pointer",
                                    "pointer names %s, not on disk"
                                    % text.split()[0], "state.json"))
    seen_ids = set()
    for entry in data.get("rebuild_queue") or []:
        video_id = entry[0] if entry else None
        if video_id in seen_ids:
            found.append(repair(str(video_id), "duplicate-in-queue",
                                "video id twice in rebuild_queue",
                                "state.json"))
        seen_ids.add(video_id)
    return found


# --- kit folder vs zip -----------------------------------------------------

def kit_repairs(home, kit):
    zip_names = zip_entry_names(kit)
    if zip_names is None:
        return None
    found = []
    disk_names = set()
    for path in sorted(kit.iterdir()):
        if path.name == "the-jacket.zip" or path.is_dir():
            continue
        if path.suffix not in (".py", ".md", ".json", ".png"):
            continue
        disk_names.add(path.name)
        if path.name not in zip_names:
            found.append(repair(path.name, "unsealed-file",
                                "kit file absent from the-jacket.zip",
                                "the-jacket folder"))
    for name in sorted(zip_names):
        if "/" not in name and name not in disk_names:
            found.append(repair(name, "ghost-zip-entry",
                                "zip entry with no file in the kit "
                                "folder", "the-jacket.zip"))
    return found


# --- spine.json ------------------------------------------------------------

def resolve_spine_file(home, name):
    """Resolve a spine file entry against its placeholder root.
    {sandbox}, {workspace} and {home} resolve here; any other
    placeholder (e.g. {goal}) names a symbolic root this reader
    cannot resolve, and the entry is skipped — never flagged on a
    guess."""
    roots = {"{sandbox}": home, "{workspace}": home.parent,
             "{home}": Path.home()}
    for marker, root in roots.items():
        if name.startswith(marker + "/"):
            return root / name[len(marker) + 1:]
    if name.startswith("{"):
        return None
    return home / name


def spine_repairs(home):
    data = load_dict(home, "spine.json")
    return spine_from(home, data) if data is not None else None


def spine_from(home, data):
    found = []
    vertebra_ids = set()
    for vertebra in data.get("vertebrae") or []:
        vertebra_ids.add(vertebra.get("id"))
        for name in vertebra.get("files") or []:
            target = resolve_spine_file(home, name)
            if target is not None and not target.exists():
                found.append(repair(name, "dangling-vertebra-file",
                                    "vertebra %s names it, not on "
                                    "disk" % vertebra.get("id"),
                                    "spine.json"))
    for organ in data.get("organs") or []:
        program = organ.get("program") or ""
        if program and not (home / program).exists():
            found.append(repair(program, "organ-missing",
                                "organ on vertebra %s, program not "
                                "on disk" % organ.get("vertebra"),
                                "spine.json"))
        if organ.get("vertebra") not in vertebra_ids:
            found.append(repair(program, "organ-unplaced",
                                "hung on undeclared vertebra %s"
                                % organ.get("vertebra"), "spine.json"))
    return found


# --- balance.json vs tiers.json --------------------------------------------

def balance_repairs(home):
    board = load_json(home / "balance.json")
    tiers = load_json(home / "tiers.json")
    if not isinstance(board, dict) or not isinstance(tiers, dict):
        return None
    found = []
    for name, fader in (board.get("faders") or {}).items():
        needle = fader.get("needle")
        if needle is not None and not 0 <= needle <= 100:
            found.append(repair(name, "needle-out-of-range",
                                "needle %s outside 0..100" % needle,
                                "balance.json"))
        if tiers.get(name) == "LAW" and (
                not fader.get("locked") or needle != 100):
            found.append(repair(name, "law-fader-open",
                                "LAW tier but locked=%s needle=%s; "
                                "the law stands locked at 100"
                                % (fader.get("locked"), needle),
                                "balance.json + tiers.json"))
        elif fader.get("locked") and needle != 100:
            found.append(repair(name, "locked-fader-moved",
                                "locked but needle %s, not 100"
                                % needle, "balance.json"))
    return found


# --- margin.json -----------------------------------------------------------

def margin_repairs(home):
    data = load_dict(home, "margin.json")
    return margin_from(home, data) if data is not None else None


def margin_from(home, data):
    found = []
    for limit in data.get("limits") or []:
        found += one_margin_repairs(home, limit)
    return found


def inner_line(limit):
    if limit.get("rule") == "minus_one":
        return limit["limit"] - 1
    if limit.get("rule") == "plus_one":
        return limit["limit"] + 1
    return limit["limit"]


def one_margin_repairs(home, limit):
    found = []
    practice = limit.get("practice") or {}
    value = practice.get("value")
    if value is not None:
        found += margin_value_repairs(limit, value)
    basis = str(practice.get("basis") or "")
    found += basis_repairs(home, limit, basis)
    return found


def margin_value_repairs(limit, value):
    edge = limit["limit"]
    inner = inner_line(limit)
    name = limit.get("name")
    if limit.get("direction") == "max":
        if value > edge:
            return [repair(name, "margin-breach",
                           "practice %s past limit %s" % (value, edge),
                           "margin.json")]
        if value > inner:
            return [repair(name, "margin-on-the-line",
                           "practice %s inside limit %s but past "
                           "the inner line %s" % (value, edge, inner),
                           "margin.json")]
    if limit.get("direction") == "min":
        if value < edge:
            return [repair(name, "margin-breach",
                           "practice %s under floor %s" % (value, edge),
                           "margin.json")]
        if value < inner:
            return [repair(name, "margin-on-the-line",
                           "practice %s above floor %s but under "
                           "the inner line %s" % (value, edge, inner),
                           "margin.json")]
    return []


def basis_repairs(home, limit, basis):
    token = basis.split()[0] if basis.split() else ""
    if ":" not in token:
        return []
    name, _, line = token.rpartition(":")
    if not line.isdigit():
        return []
    for root in basis_roots(home):
        candidate = root / name
        if candidate.is_file():
            lines = candidate.read_text(
                encoding="utf-8", errors="replace").splitlines()
            if len(lines) >= int(line):
                return []
            return [repair(limit.get("name"), "basis-dangling",
                           "basis cites %s:%s, file has %s lines"
                           % (name, line, len(lines)), "margin.json")]
    return [repair(limit.get("name"), "basis-dangling",
                   "basis cites %s, file not found" % name,
                   "margin.json")]


# --- derivation driver -----------------------------------------------------

DERIVERS = {
    "gate": lambda home, kit: gate_repairs(home),
    "versions": lambda home, kit: versions_repairs(home, kit),
    "trust": lambda home, kit: trust_repairs(home),
    "state": lambda home, kit: state_repairs(home),
    "kit": lambda home, kit: kit_repairs(home, kit),
    "spine": lambda home, kit: spine_repairs(home),
    "balance": lambda home, kit: balance_repairs(home),
    "margin": lambda home, kit: margin_repairs(home),
}


def derive(home, kit):
    derived = []
    not_run = []
    clean_subjects = set()
    for name in SOURCE_NAMES:
        result = DERIVERS[name](home, kit)
        if result is None:
            not_run.append(name)
            continue
        derived += result
    clean_subjects = examined_clean(home, kit, derived)
    return derived, not_run, clean_subjects


def examined_clean(home, kit, derived):
    """Subjects v2 examined at raw state and found clean — the set
    the diff uses to flag ONLY-V1 entries STALE-SUSPECT."""
    dirty = {normalize(item["subject"]) for item in derived}
    clean = set()
    records = load_json(home / "versions.json")
    if isinstance(records, list):
        for record in records:
            key = normalize(str(record.get("artifact")))
            if key and key not in dirty:
                clean.add(key)
    ledger = load_json(home / "trustledger.json")
    if isinstance(ledger, dict):
        for stream in (ledger.get("streams") or {}):
            key = normalize(stream)
            if key not in dirty:
                clean.add(key)
    return clean


# --- the book (read for the diff only) -------------------------------------

def normalize(text):
    return "".join(ch for ch in str(text).lower() if ch.isalnum())


def first_string_field(entry, words):
    for key, value in entry.items():
        if any(word in key for word in words):
            if isinstance(value, str) and value:
                return value
    return ""


def book_subject(entry):
    return first_string_field(
        entry, ("subject", "artifact", "target", "piece", "name"))


def book_class(entry):
    return first_string_field(entry, ("class", "kind", "category"))


def unwrap_entry(line):
    """One book line -> its entry dict. The book is hash-chained:
    each line wraps the entry (sometimes as a JSON string) under
    'entry'. Flat unwrapped lines are accepted too — the reader is
    tolerant because the book is another citizen's format, read
    here for the comparison only."""
    try:
        outer = json.loads(line)
    except ValueError:
        return None
    if not isinstance(outer, dict):
        return None
    entry = outer.get("entry", outer)
    if isinstance(entry, str):
        try:
            entry = json.loads(entry)
        except ValueError:
            return None
    return entry if isinstance(entry, dict) else None


def book_entry(entry):
    """A chained entry -> the repair it carries, or None (manifest
    lines and other non-repair events carry none). The book classes
    repairs by workability (FACT / JUDGMENT / GOVERNANCE); v2
    classes by defect kind. The taxonomies are orthogonal, so the
    class here stays empty — matching runs on subject, and the
    compatibility rule treats an unclassed side as compatible."""
    repair = entry.get("repair")
    if not isinstance(repair, dict):
        if book_subject(entry):
            return {"subject": book_subject(entry),
                    "class": book_class(entry),
                    "text": str(entry.get("repair") or ""),
                    "raw": entry}
        return None
    key = str(repair.get("key") or "")
    slug = key.split("|", 1)[1] if "|" in key else key
    return {"subject": slug or book_subject(repair),
            "class": "",
            "text": str(repair.get("text") or ""),
            "raw": repair}


def load_book(path):
    if not path.is_file():
        return None
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    entries = []
    for line in lines:
        if not line.strip():
            continue
        entry = unwrap_entry(line)
        if entry is None:
            continue
        carried = book_entry(entry)
        if carried is not None:
            entries.append(carried)
    return entries


def subjects_match(left, right):
    if not left or not right:
        return False
    if left == right:
        return True
    return min(len(left), len(right)) >= 6 and (
        left in right or right in left)


def classes_compatible(left, right):
    if not left or not right:
        return True
    return normalize(left) == normalize(right)


def diff_lists(derived, book, clean_subjects):
    agreed = []
    only_v2 = list(derived)
    only_v1 = []
    used = set()
    for index, entry in enumerate(book):
        match = find_match(entry, only_v2)
        if match is None:
            only_v1.append(book_verdict(entry, clean_subjects))
            continue
        used.add(id(match))
        agreed.append({"subject": match["subject"],
                       "class": match["class"],
                       "v1": entry, "v2": match})
        only_v2.remove(match)
    return agreed, only_v1, only_v2


def find_match(entry, candidates):
    subject = normalize(entry["subject"])
    for candidate in candidates:
        if not subjects_match(subject,
                              normalize(candidate["subject"])):
            continue
        if classes_compatible(entry["class"], candidate["class"]):
            return candidate
    text = normalize(entry.get("text") or "")
    for candidate in candidates:
        key = normalize(candidate["subject"])
        if len(key) >= 6 and key in text:
            if classes_compatible(entry["class"],
                                  candidate["class"]):
                return candidate
    return None


def book_verdict(entry, clean_subjects):
    subject = normalize(entry["subject"])
    stale = subject in clean_subjects
    return {"subject": entry["subject"] or "(unsubjected)",
            "class": entry["class"],
            "flag": "STALE-SUSPECT" if stale else
                    "v1-only: raw state cannot derive it"}


# --- printing ---------------------------------------------------------------

def print_repairs(title, items):
    print("%s (%d)" % (title, len(items)))
    for item in items:
        print("  - [%s] %s — %s (%s)"
              % (item["class"], item["subject"], item["detail"],
                 item["source"]))


def run_derive(home, kit):
    derived, not_run, _clean = derive(home, kit)
    for name in not_run:
        print("NOT-RUN: source %s unreadable" % name)
    print_repairs("DERIVED REPAIRS", derived)
    if len(not_run) == len(SOURCE_NAMES):
        return 2
    return 1 if derived else 0


def run_diff(home, kit, book_path):
    derived, not_run, clean_subjects = derive(home, kit)
    for name in not_run:
        print("NOT-RUN: source %s unreadable" % name)
    book = load_book(book_path)
    if book is None:
        print("NOT-RUN: the Repairman's book (%s) is absent or "
              "unreadable — the derivation stands undiffed"
              % book_path)
        print_repairs("ONLY-V2 (UNDIFFED)", derived)
        return 2
    agreed, only_v1, only_v2 = diff_lists(derived, book,
                                          clean_subjects)
    print("AGREED (%d)" % len(agreed))
    for item in agreed:
        print("  - [%s] %s" % (item["class"], item["subject"]))
    print("ONLY-V1 (%d)" % len(only_v1))
    for item in only_v1:
        print("  - [%s] %s — %s"
              % (item["class"] or "book", item["subject"],
                 item["flag"]))
    print_repairs("ONLY-V2 — the book's misses, to the Repairman's "
                  "next gather", only_v2)
    if only_v1 or only_v2:
        return 1
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="repairdx2")
    parser.add_argument("command", choices=("derive", "diff"))
    parser.add_argument("--book", default=None)
    args = parser.parse_args(argv)
    home = find_home()
    kit = find_kit(home)
    if args.command == "derive":
        return run_derive(home, kit)
    book_path = Path(args.book).expanduser() if args.book \
        else home / "repairs.jsonl"
    return run_diff(home, kit, book_path)


if __name__ == "__main__":
    sys.exit(main())
