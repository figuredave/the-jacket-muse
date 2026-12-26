#!/usr/bin/env python3
"""WISHFUL THINKING (David, 2026-12-25) — the hunter of claims that
stand on hope instead of a reading.

David named the failure mode: "Wishful thinking — called it." A claim
is WISHFUL when it asserts a state and its evidence is one of:

  ABSENT   — no reference at all, or the reference points at
             nothing: a missing file, a line that does not carry
             the value it is cited for, a suite that does not exist.
  SELF     — the claimant is its own only witness. A stream
             vouching for itself is the shape the Trust Ledger
             already refuses at its own door: no stream increments
             itself. Anywhere else it stands, it is flagged here.
  STALE    — the evidence is older than the claim's own cadence:
             a patrol called quiet on a log that stopped, a watch
             called current on a sweep that aged out.
  CIRCULAR — the evidence traces back to the claim itself: a
             summary of a summary, a record whose only support is
             another record's restatement of it. The Originals-Only
             law is the standing precedent.

THE TYPE SPECIMEN stands in tonight's own record: the Dog counted
among the standing titans while no test suite for it exists — its
TESTED mark was asserted, not proven. The muster caught it on its
own marks; this hunter catches the SHAPE wherever it stands.

THE LAW: wishful thinking is not lying — it is believing without
reading. The cure is always the same: go read the source, then
re-state. The hunter never edits a claim; it flags the claim where
it stands and names the reading that would settle it.

Usage:
  wishful.py hunt
      sweep the ledgers and day records; flags ranked SELF,
      CIRCULAR, ABSENT, STALE.
  wishful.py check "<claim>" --evidence <ref> [--claimant <name>]
                   [--cadence-hours <n>]
      judge one claim on demand, before it is written anywhere.
Exit codes: hunt — 0 = no flags, 1 = flags stand, 2 = NOT-RUN (a
source could not be read, named). check — 0 = the evidence bears
the claim, 1 = wishful (shape named), 2 = NOT-RUN.
Homes can be overridden for tests: WISHFUL_SANDBOX, WISHFUL_KIT,
WISHFUL_MEMORY, WISHFUL_ROOT.
"""
import json
import os
import re
import sys
import zipfile
from datetime import datetime

try:
    from zoneinfo import ZoneInfo
    LOCAL_ZONE = ZoneInfo("America/New_York")
except ImportError:
    LOCAL_ZONE = None

SHAPE_RANK = {"SELF": 0, "CIRCULAR": 1, "ABSENT": 2, "STALE": 3}
FILE_REF = re.compile(
    r"([A-Za-z0-9_./~\-]+\.(?:md|py|json|jsonl|txt|tsv))"
    r"(?::\s*(?:line\s*)?(\d+))?")
DATE_REF = re.compile(r"20\d\d-\d\d-\d\d")
NUMBER_WORDS = {
    1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
    7: "seven", 8: "eight", 9: "nine", 10: "ten",
}
SUMMARY_WORDS = ("digest", "summary", "summaries")
KIT_ALIASES = {"gate.py": "gatekeeper.py", "dog.py": "patrol.py",
               "rabbit.py": "multiplatform.py"}


def default_homes():
    """Where the body's records live, derived from this file's home."""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here) == "sandbox":
        workspace = os.path.dirname(here)
    elif os.path.basename(os.path.dirname(here)) == "your_files":
        workspace = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    else:
        workspace = os.path.dirname(here)
    sandbox = os.environ.get(
        "WISHFUL_SANDBOX", os.path.join(workspace, "sandbox"))
    kit = os.environ.get(
        "WISHFUL_KIT",
        os.path.join(workspace, "your_files", "the-jacket"))
    memory = os.environ.get(
        "WISHFUL_MEMORY", os.path.join(os.path.expanduser("~"), "memory"))
    root = os.environ.get("WISHFUL_ROOT", workspace)
    return {"here": here, "sandbox": sandbox, "kit": kit,
            "memory": memory, "root": root}


def today_local():
    if LOCAL_ZONE is not None:
        return datetime.now(LOCAL_ZONE).date()
    return datetime.now().date()


def load_json(path):
    """Parsed JSON from disk; None when unreadable."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8") as handle:
            return json.load(handle)
    except (OSError, ValueError):
        return None


def read_text(path):
    if not path or not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def resolve_ref(name, homes):
    """Find a referenced file among the body's homes; None if absent."""
    expanded = os.path.expanduser(name)
    candidates = [expanded]
    if not os.path.isabs(expanded):
        for base in (homes["sandbox"], homes["root"], homes["memory"],
                     homes["kit"], homes["here"],
                     os.path.expanduser("~")):
            candidates.append(os.path.join(base, expanded))
            candidates.append(os.path.join(base, os.path.basename(name)))
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def first_file_ref(text):
    """The first file reference (and line, if any) inside a text."""
    if not text:
        return None, None
    match = FILE_REF.search(text)
    if not match:
        return None, None
    line = int(match.group(2)) if match.group(2) else None
    return match.group(1), line


def first_date(text):
    if not text:
        return None
    match = DATE_REF.search(text)
    if not match:
        return None
    try:
        return datetime.strptime(match.group(0), "%Y-%m-%d").date()
    except ValueError:
        return None


def make_flag(shape, claim, where, evidence, settling):
    return {"shape": shape, "claim": claim, "where": where,
            "evidence": evidence or "(no evidence cited)",
            "settling": settling}


def suite_name(program):
    if program.endswith(".py"):
        return program[:-3] + "_test.py"
    return None


def sweep_roll(homes, flags, notes):
    """Standing claims on the titans roll: membership asserts the
    titan is proven; a titan with no suite on record stands on an
    assertion for its TESTED mark — the Dog is the type specimen."""
    roll = load_json(os.path.join(homes["sandbox"], "titans.json"))
    if roll is None:
        roll = load_json(os.path.join(homes["here"], "titans.json"))
    if roll is None:
        notes.append("titans roll: NOT-RUN (titans.json unreadable)")
        return
    for entry in roll:
        program = entry.get("program", "")
        name = entry.get("name", program)
        evidence = entry.get("evidence", "")
        suite = suite_name(program)
        suite_path = (os.path.join(homes["sandbox"], suite)
                      if suite else None)
        claim = f"{name} ({program}) stands on the roll of titans"
        if suite and os.path.isfile(suite_path):
            continue
        if suite and suite in evidence:
            shape_note = (f"its roll evidence cites {suite}, which "
                          f"does not exist")
        else:
            shape_note = (f"no suite on record ({suite} absent), so "
                          f"its TESTED standing is asserted, not proven")
        flags.append(make_flag(
            "ABSENT", claim, "titans.json", evidence,
            f"read the disk: {shape_note}; the settling reading is a "
            f"suite on record, run green — until then the standing "
            f"is a hope"))


def beat_cadences(homes):
    """Patrol cadences from the beat book, keyed by first token."""
    book = load_json(os.path.join(homes["sandbox"], "beat.json"))
    cadences = {}
    if not isinstance(book, dict):
        return cadences
    for beat in book.get("beats", []):
        name = beat.get("name", "")
        hours = beat.get("cadence_hours")
        if name and isinstance(hours, (int, float)):
            cadences[name.split()[0].lower()] = hours
    return cadences


def witness_of(ref):
    """The independent witness a trust ref names, if it names one."""
    match = re.search(r"read by ([A-Za-z][A-Za-z0-9 ]*?)"
                      r"(?:,|\.|$| —| - )", ref)
    if match:
        return match.group(1).strip()
    match = re.search(r"verified\b[^,]{0,60}?\bby ([A-Za-z]"
                      r"[A-Za-z0-9 ]*?)(?:,|\.|$| —| - )", ref)
    if match:
        return match.group(1).strip()
    match = re.search(r"verified (?:real )?against ([A-Za-z0-9_.\-]+\.)"
                      r"(?:json|md|jsonl)", ref)
    if match:
        return match.group(0).split()[-1]
    return None


def sweep_trust(homes, flags, notes, today):
    """Trust streaks: every counted clean must carry a ref naming an
    independent checker; a streak resting on a stale last reading
    is a claim the cadence no longer bears."""
    book = load_json(os.path.join(homes["sandbox"], "trustledger.json"))
    if not isinstance(book, dict) or "streams" not in book:
        notes.append("trust ledger: NOT-RUN (trustledger.json unreadable)")
        return
    cadences = beat_cadences(homes)
    for stream, record in sorted(book["streams"].items()):
        streak = record.get("streak", 0)
        if not streak:
            continue
        cleans = [item for item in record.get("history", [])
                  if item.get("kind") == "clean"]
        counted = cleans[-streak:] if cleans else []
        claim = f"stream {stream} holds a trust streak of {streak}"
        if len(counted) < streak:
            flags.append(make_flag(
                "ABSENT", claim, "trustledger.json",
                f"only {len(counted)} clean entries on record",
                "read trustledger.json history: the streak counts "
                "cleans that are not in the book"))
            continue
        for item in counted:
            ref = item.get("ref", "")
            witness = witness_of(ref)
            if not ref.strip():
                flags.append(make_flag(
                    "ABSENT", claim, "trustledger.json", "(blank ref)",
                    "read the ref: a clean with no evidence reference "
                    "is a hope, refused at the ledger's own door"))
            elif witness is None:
                flags.append(make_flag(
                    "ABSENT", claim, "trustledger.json", ref,
                    "read the ref: no independent checker is named "
                    "as witness to this clean"))
            elif stream.split("-")[0] in witness.lower().replace(" ", "-"):
                flags.append(make_flag(
                    "SELF", claim, "trustledger.json", ref,
                    f"read the witness: {witness} is the stream "
                    f"itself — a stream never increments itself"))
        last = record.get("last_clean") or {}
        last_date = first_date(last.get("date", "")) or \
            first_date(last.get("ref", ""))
        token = stream.split("-")[0].lower()
        cadence = cadences.get(token)
        if last_date and cadence:
            age_hours = (today - last_date).days * 24
            if age_hours > cadence + 24:
                flags.append(make_flag(
                    "STALE", claim, "trustledger.json",
                    last.get("ref", ""),
                    f"read the clock: last clean {last_date} is "
                    f"older than the {cadence}h cadence — the "
                    f"streak's present tense is unearned"))


def latest_records(records):
    """Latest record per artifact x venue, in ledger order."""
    latest = {}
    for record in records:
        key = (record.get("artifact"), record.get("venue"))
        latest[key] = record
    return latest


def zip_names(homes):
    zip_path = os.path.join(homes["kit"], "the-jacket.zip")
    if not os.path.isfile(zip_path):
        return None
    try:
        with zipfile.ZipFile(zip_path) as archive:
            return set(archive.namelist())
    except (OSError, zipfile.BadZipFile):
        return None


def versions_live_flags(homes, flags, records):
    """'Live' claims in the Version Ledger, read against the disk,
    the kit, and the zip — the places the claim says the work is."""
    sealed = zip_names(homes)
    latest = latest_records(records)
    for (artifact, venue), record in sorted(latest.items()):
        if record.get("status") != "live" or not artifact:
            continue
        if not artifact.endswith(".py"):
            continue
        claim = f"{artifact} {record.get('version')} is live on {venue}"
        evidence = record.get("evidence", "")
        where = "versions.json"
        if venue == "sandbox":
            if not os.path.isfile(os.path.join(homes["sandbox"], artifact)):
                flags.append(make_flag(
                    "ABSENT", claim, where, evidence,
                    "read the disk: the claimed live program is not "
                    "in the sandbox"))
        elif venue == "kit":
            kit_name = KIT_ALIASES.get(artifact, artifact)
            on_disk = os.path.isfile(os.path.join(homes["kit"], kit_name))
            in_zip = sealed is not None and kit_name in sealed
            if not on_disk or not in_zip:
                missing = "kit folder" if not on_disk else "kit zip"
                flags.append(make_flag(
                    "ABSENT", claim, where, evidence,
                    f"read the {missing}: {kit_name} is not there — "
                    f"the live claim stands on a hope"))
        elif venue == "github":
            if "http" not in evidence and "release" not in evidence:
                flags.append(make_flag(
                    "ABSENT", claim, where, evidence,
                    "read the evidence: no release or page is named "
                    "that a reader could open"))


def versions_stale_flags(flags, records):
    """Two versions of one artifact whose LATEST records both read
    live on one venue: the older claim was never closed by a
    superseding record and stands on an outdated reading. (A
    version whose latest record reads superseded is closed,
    however many live records it held before.)"""
    latest_by_version = {}
    live_order = {}
    for position, record in enumerate(records):
        key = (record.get("artifact"), record.get("venue"),
               record.get("version"))
        latest_by_version[key] = record
        if record.get("status") == "live":
            live_order[key] = position
    standing = {}
    for (artifact, venue, version), record in latest_by_version.items():
        if record.get("status") == "live":
            standing.setdefault((artifact, venue), []).append(
                (live_order[(artifact, venue, version)], version, record))
    for (artifact, venue), group in sorted(standing.items()):
        if len(group) < 2:
            continue
        group.sort()
        current = group[-1][1]
        for _position, version, record in group[:-1]:
            claim = f"{artifact} {version} is live on {venue}"
            flags.append(make_flag(
                "STALE", claim, "versions.json",
                record.get("evidence", ""),
                f"read the ledger in order: {current} went live "
                f"after it on {venue} and no superseding record "
                f"closed the older claim"))


def versions_circular_flags(flags, records):
    """A live claim whose only cited support is a summary artifact —
    a digest, a summary, a build report — is a summary of a summary:
    the claim rests on a restatement, not on the work."""
    for record in records:
        if record.get("status") != "live":
            continue
        evidence = (record.get("evidence") or "").lower()
        if not any(word in evidence for word in SUMMARY_WORDS):
            continue
        if "http" in evidence or ".py" in evidence:
            continue
        claim = (f"{record.get('artifact')} {record.get('version')} "
                 f"is live on {record.get('venue')}")
        flags.append(make_flag(
            "CIRCULAR", claim, "versions.json",
            record.get("evidence", ""),
            "read the original: the cited support is a summary of "
            "the record, not the record — settle it at the artifact "
            "itself"))


def sweep_versions(homes, flags, notes):
    records = load_json(os.path.join(homes["sandbox"], "versions.json"))
    if not isinstance(records, list):
        notes.append("version ledger: NOT-RUN (versions.json unreadable)")
        return
    versions_live_flags(homes, flags, records)
    versions_stale_flags(flags, records)
    versions_circular_flags(flags, records)


def line_carries_value(line_text, value):
    if str(value) in line_text:
        return True
    word = NUMBER_WORDS.get(value)
    return bool(word and re.search(rf"\b{word}\b", line_text.lower()))


def sweep_margin(homes, flags, notes):
    """Margin practice values: each cites a line in the record as
    its basis. The cited line must exist and carry the value."""
    book = load_json(os.path.join(homes["sandbox"], "margin.json"))
    if not isinstance(book, dict) or "limits" not in book:
        notes.append("margin book: NOT-RUN (margin.json unreadable)")
        return
    for limit in book["limits"]:
        practice = limit.get("practice")
        if not practice:
            continue
        basis = practice.get("basis", "")
        value = practice.get("value")
        name = limit.get("name", "?")
        claim = f"margin practice for {name} is {value}"
        ref_name, ref_line = first_file_ref(basis)
        path = resolve_ref(ref_name, homes) if ref_name else None
        if path is None:
            flags.append(make_flag(
                "ABSENT", claim, "margin.json", basis,
                "read the basis: the cited source does not resolve "
                "to a file in the record"))
            continue
        text = read_text(path)
        lines = text.splitlines() if text else []
        if ref_line and ref_line > len(lines):
            flags.append(make_flag(
                "ABSENT", claim, "margin.json", basis,
                f"read the basis: {ref_name} has {len(lines)} lines; "
                f"line {ref_line} does not exist"))
        elif ref_line and not line_carries_value(lines[ref_line - 1], value):
            flags.append(make_flag(
                "ABSENT", claim, "margin.json", basis,
                f"read the basis line: {ref_name}:{ref_line} does "
                f"not carry the value {value} it is cited for"))


def sweep_state(homes, flags, notes):
    """The sandbox state and its human mirror: pointers must land
    on real files, and the two books must be in step."""
    state = load_json(os.path.join(homes["sandbox"], "state.json"))
    if not isinstance(state, dict):
        notes.append("sandbox state: NOT-RUN (state.json unreadable)")
        return
    pointers = state.get("pointers", {})
    for key, target in sorted(pointers.items()):
        if not isinstance(target, str) or "." not in target:
            continue
        ref_name, _line = first_file_ref(target)
        if ref_name and resolve_ref(ref_name, homes) is None:
            flags.append(make_flag(
                "ABSENT", f"state pointer {key} lands on {ref_name}",
                "state.json", target,
                "read the pointer: the file it names is not in "
                "the record"))
    checklist = pointers.get("claims_checklist", "")
    checklist_path = resolve_ref(checklist, homes) if checklist else None
    updated = first_date(state.get("updated", ""))
    if checklist_path and updated:
        mirror_date = datetime.fromtimestamp(
            os.path.getmtime(checklist_path)).date()
        if abs((updated - mirror_date).days) > 1:
            flags.append(make_flag(
                "STALE", "state.json and the claims checklist are "
                "in step", "state.json",
                f"state updated {updated}; checklist modified "
                f"{mirror_date}",
                "read both books: the mirror and the state have "
                "drifted apart by more than a day"))


def sweep_watch(homes, flags, notes, today):
    """Jacket-watch: its totals against the star claims standing in
    the curated record, and its own last sweep against the clock."""
    watch = load_json(os.path.join(homes["sandbox"], "jacket-watch.json"))
    if not isinstance(watch, dict) or "repos" not in watch:
        notes.append("jacket watch: NOT-RUN (jacket-watch.json unreadable)")
        return
    total_stars = sum(repo.get("stars", 0)
                      for repo in watch["repos"].values())
    memory_text = read_text(os.path.join(homes["root"], "MEMORY.md"))
    if memory_text:
        for match in re.finditer(r"(\d+) stars?\b", memory_text):
            claimed = int(match.group(1))
            if claimed != total_stars:
                flags.append(make_flag(
                    "ABSENT",
                    f"the hub stands at {claimed} star(s) "
                    f"(MEMORY.md)", "MEMORY.md",
                    "jacket-watch.json totals",
                    f"read the watch: its repos total {total_stars} "
                    f"star(s) — the standing claim is not the "
                    f"watch's reading"))
    swept = first_date(watch.get("updated", ""))
    if swept and (today - swept).days > 1:
        flags.append(make_flag(
            "STALE", "jacket-watch is current", "jacket-watch.json",
            f"last sweep recorded {swept}",
            "read the clock: the watch has not swept within its "
            "daily cadence, so its totals are an old reading"))


PROOF_WORDS = ("test", "suite", "passing", "passes", "passed",
               "proven", "verified")


def sweep_dayfiles(homes, flags, notes):
    """Day-file proof claims about roll titans: a titan tied in
    prose to tests, a suite, or proof while no suite for it exists
    anywhere is the specimen's shape, in prose. Loose co-occurrence
    (a titan named anywhere on a long line that also says
    'standing') is NOT a claim — the first real hunt flagged seven
    such lines and the hunter corrected its own net rather than
    report noise."""
    roll = load_json(os.path.join(homes["sandbox"], "titans.json"))
    if not isinstance(roll, list):
        return
    suiteless = []
    for entry in roll:
        suite = suite_name(entry.get("program", ""))
        if suite and not os.path.isfile(
                os.path.join(homes["sandbox"], suite)):
            suiteless.append(entry)
    if not suiteless:
        return
    for name in sorted(os.listdir(homes["memory"])):
        if not re.fullmatch(r"\d{4}-\d\d-\d\d\.md", name):
            continue
        text = read_text(os.path.join(homes["memory"], name))
        if not text:
            continue
        for number, line in enumerate(text.splitlines(), start=1):
            flags.extend(dayfile_line_flags(
                line, f"memory/{name}:{number}", suiteless))


GAP_WORDS = ("no test suite", "down on tested", "not operational",
             "no suite on record", "asserted, not proven")


def dayfile_line_flags(line, where, suiteless):
    """A proof claim about a suiteless titan on one line: the
    program named (dog.py, never the display name — 'Dog Man' is
    a figure, not the Dog) within 80 characters of a proof word.
    A line REPORTING the gap (naming the missing suite) is the
    cure being recorded, not a claim, and is never flagged."""
    found = []
    lowered = line.lower()
    if any(gap in lowered for gap in GAP_WORDS):
        return found
    proof_at = [match.start() for word in PROOF_WORDS
                for match in re.finditer(rf"\b{word}", lowered)]
    if not proof_at:
        return found
    for entry in suiteless:
        program = entry.get("program", "")
        mentions = [match.start()
                    for match in re.finditer(re.escape(program), lowered)]
        near = any(abs(at - spot) <= 80
                   for at in mentions for spot in proof_at)
        if near:
            found.append(make_flag(
                "ABSENT",
                f"{entry.get('name')} written as proven",
                where, line.strip()[:160],
                "read the disk: no suite on record for "
                f"{program} — the proof is asserted, "
                f"not proven"))
    return found


def run_hunt(homes, today=None):
    today = today or today_local()
    flags, notes = [], []
    sweep_roll(homes, flags, notes)
    sweep_trust(homes, flags, notes, today)
    sweep_versions(homes, flags, notes)
    sweep_margin(homes, flags, notes)
    sweep_state(homes, flags, notes)
    sweep_watch(homes, flags, notes, today)
    sweep_dayfiles(homes, flags, notes)
    flags.sort(key=lambda flag: SHAPE_RANK[flag["shape"]])
    return flags, notes


def print_hunt(flags, notes):
    for note in notes:
        print(f"NOT-RUN — {note}")
    if not flags:
        print("NO WISHFUL CLAIMS FOUND — every standing claim swept "
              "carries a reading that bears it")
        return
    print(f"WISHFUL THINKING — {len(flags)} claim(s) standing on "
          f"hope, ranked SELF / CIRCULAR / ABSENT / STALE:")
    for flag in flags:
        print(f"[{flag['shape']}] {flag['claim']}")
        print(f"    where: {flag['where']}")
        print(f"    evidence cited: {flag['evidence']}")
        print(f"    settling reading: {flag['settling']}")


def normalize(text):
    return re.sub(r"\s+", " ", text.lower()).strip()


def judge_claim(claim, evidence, claimant="", cadence_hours=48,
                homes=None, today=None):
    """Judge one claim: returns a flag dict, or None when the
    evidence bears the claim. The four shapes, in rank order."""
    homes = homes or default_homes()
    today = today or today_local()
    if not evidence or not evidence.strip():
        return make_flag(
            "ABSENT", claim, "(on demand)", None,
            "read the source: no evidence was cited at all — the "
            "claim is a hope until a reading is named")
    witness = witness_of(evidence)
    if claimant and witness and \
            claimant.lower() in witness.lower():
        return make_flag(
            "SELF", claim, "(on demand)", evidence,
            f"read the witness: {witness} is the claimant itself — "
            f"a claim never witnesses itself")
    ref_name, _line = first_file_ref(evidence)
    path = resolve_ref(ref_name, homes) if ref_name else None
    if ref_name and path is None:
        return make_flag(
            "ABSENT", claim, "(on demand)", evidence,
            f"read the citation: {ref_name} is not in the record")
    if claimant and path and \
            os.path.basename(path) == claimant:
        return make_flag(
            "SELF", claim, "(on demand)", evidence,
            "read the citation: the only witness named is the "
            "claimant's own file")
    if path:
        text = read_text(path)
        base = os.path.basename(path).lower()
        if text and normalize(claim) in normalize(text):
            return make_flag(
                "CIRCULAR", claim, "(on demand)", evidence,
                "read the citation: the evidence restates the claim "
                "itself — a summary of the claim is not a reading "
                "of the source")
        if any(word in base for word in SUMMARY_WORDS):
            return make_flag(
                "CIRCULAR", claim, "(on demand)", evidence,
                "read the citation: the evidence is a summary "
                "artifact — settle the claim at the original it "
                "summarizes")
    cited = first_date(evidence)
    if path and cited is None:
        cited = datetime.fromtimestamp(os.path.getmtime(path)).date()
    if cited:
        age_hours = (today - cited).days * 24
        if age_hours > cadence_hours:
            return make_flag(
                "STALE", claim, "(on demand)", evidence,
                f"read the clock: the evidence is dated {cited}, "
                f"older than the {cadence_hours}h cadence the "
                f"claim speaks in")
    return None


def run_check(arguments):
    if not arguments:
        print("NOT-RUN: check needs a claim in quotes")
        return 2
    claim = arguments[0]
    evidence = ""
    claimant = ""
    cadence = 48
    index = 1
    while index < len(arguments):
        word = arguments[index]
        if word == "--evidence" and index + 1 < len(arguments):
            evidence = arguments[index + 1]
            index += 2
        elif word == "--claimant" and index + 1 < len(arguments):
            claimant = arguments[index + 1]
            index += 2
        elif word == "--cadence-hours" and index + 1 < len(arguments):
            cadence = int(arguments[index + 1])
            index += 2
        else:
            index += 1
    flag = judge_claim(claim, evidence, claimant, cadence)
    if flag is None:
        print(f"BEARS IT — the evidence cited reads as a source for: "
              f"{claim}")
        return 0
    print(f"WISHFUL [{flag['shape']}] — {claim}")
    print(f"    evidence cited: {flag['evidence']}")
    print(f"    settling reading: {flag['settling']}")
    return 1


def main():
    if len(sys.argv) < 2:
        print("NOT-RUN: usage — wishful.py hunt | check \"<claim>\" "
              "--evidence <ref>")
        return 2
    command = sys.argv[1]
    if command == "hunt":
        flags, notes = run_hunt(default_homes())
        print_hunt(flags, notes)
        if notes:
            return 2
        return 1 if flags else 0
    if command == "check":
        return run_check(sys.argv[2:])
    print(f"NOT-RUN: unknown command {command!r} — hunt | check")
    return 2


if __name__ == "__main__":
    sys.exit(main())
