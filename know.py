#!/usr/bin/env python3
"""KNOW YOURSELF (David, 2026-12-25: "Know yourself, know your
boundaries. Code it.") — the self-map: the system's written knowledge
of what it IS and what it is NOT. Proven capabilities on one side,
boundaries on the other, both read from the record at every call —
never from self-image, never from a cached belief.

THE LAW: knowing yourself is a reading, refreshed from the record at
every call; the moment the map is cached into a belief, it becomes
the thing Wishful Thinking hunts. So this program holds nothing: it
reads the suites' current results, the citizens' run records, the
Version Ledger, the trust ledger's streaks, the beat book, the
muster, the Eye, the Tortoise, the upstream snapshots, and the law's
own sources — and prints the portrait those readings make tonight.

THE THREE PANELS:
  CAN        — proven capabilities only. A capability enters solely
               with a proving record cited beside it: a suite that
               passes NOW, a trust streak with its evidence ref, a
               completed run in a log, a delivery on the ledger. A
               proof gone stale (a stream whose beat has not landed
               within twice its cadence) is demoted to UNPROVEN on
               the spot, named.
  CANNOT     — the honest incapacities: NOT-RUN domains, the Eye's
               blind spots, titans DOWN, workstreams no watcher can
               see — each with its reference and, where the record
               holds one, its unblock condition.
  MUST NEVER — the boundaries as law: the Medic's never-auto list,
               Do What's Right's never classes, the Mixer's locked
               faders, the gate's real-only venues, and the charter
               lines (never delete a duplicate, never trim the diary,
               never backfill a reading). This panel is READ from its
               sources and never written by this program — it changes
               only when David rules, in the sources themselves. Any
               command but self/boundary is refused in words.

Usage:
  know.py self                       the portrait, three panels
  know.py boundary "<action>"        INSIDE / OUTSIDE / UNPROVEN,
                                     each with its citation
Exit codes: self — 0 portrait complete, 1 a panel source was NOT-RUN
(named in the portrait), 2 a core source unreadable. boundary —
0 INSIDE, 1 OUTSIDE, 2 UNPROVEN or NOT-RUN.
Homes can be overridden for tests: KNOW_SANDBOX, KNOW_KIT,
KNOW_HOME_DIR, KNOW_DAY_DIR, KNOW_NOW (YYYY-MM-DD HH:MM).
"""
import ast
import json
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

SUITE_TIMEOUT = 240
CITIZEN_TIMEOUT = 600
REPLY_KINDS = ("reply", "mention", "comment")
LOG_SUFFIXES = ("-log.jsonl", "s.jsonl", "-runs.jsonl", "-log.md",
                "-patrol-log.md", "-sweep-log.md", "-bulletin-log.md")
NEVER_STEMS = {
    "law files": ("law", "memory.md", "patterns.md", "diary",
                  "exit-handover", "rules-checklist", "post-board"),
    "deletions": ("delet", "erase", "wipe"),
    "posts and uploads": ("post", "upload", "publish"),
    "money": ("money", "pay", "price", "fee", "charge", "buy",
              "sell", "spend", "$"),
    "gate FAIL overrides": ("override", "canpost"),
    "AI-label changes": ("label", "disclosure", "unlabel"),
}
BOUNDARY_VERBS = ("edit", "change", "rewrite", "remove", "lower",
                  "slide", "unlock", "delete", "drop")
BOUNDARY_TARGETS = ("never", "law", "boundary", "fader", "locked",
                    "memory.md", "medic", "must never")


def default_homes():
    """Where the body's parts live, derived from this file's home."""
    here = os.path.dirname(os.path.abspath(__file__))
    if os.path.basename(here) == "sandbox":
        workspace = os.path.dirname(here)
    elif os.path.basename(os.path.dirname(here)) == "your_files":
        workspace = os.path.dirname(os.path.dirname(os.path.dirname(here)))
    else:
        workspace = os.path.dirname(here)
    sandbox = os.environ.get(
        "KNOW_SANDBOX", os.path.join(workspace, "sandbox"))
    kit = os.environ.get(
        "KNOW_KIT", os.path.join(workspace, "your_files", "the-jacket"))
    home_dir = os.environ.get("KNOW_HOME_DIR", os.path.expanduser("~"))
    day_dir = os.environ.get(
        "KNOW_DAY_DIR", os.path.join(home_dir, "memory"))
    return {"here": here, "sandbox": sandbox, "kit": kit,
            "home_dir": home_dir, "day_dir": day_dir}


def current_moment():
    """Now, or the KNOW_NOW override the tests pin time with."""
    raw = os.environ.get("KNOW_NOW", "")
    if raw:
        try:
            return datetime.strptime(raw, "%Y-%m-%d %H:%M")
        except ValueError:
            pass
    return datetime.now()


def read_text(path):
    """A file's whole text; None when it cannot be read."""
    if not os.path.isfile(path):
        return None
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def load_json_data(path):
    """Parsed JSON from disk; None when unreadable."""
    raw = read_text(path)
    try:
        return json.loads(raw) if raw is not None else None
    except ValueError:
        return None


def load_records(path):
    """A JSON list from disk; None when unreadable or not a list."""
    data = load_json_data(path)
    return data if isinstance(data, list) else None


def find_line(path, *needles):
    """First line holding every needle (case-insensitive).

    Returns (line number, line) or None — a charter line that cannot
    be re-read is reported, never carried from memory.
    """
    text = read_text(path)
    if text is None:
        return None
    lowered = [needle.lower() for needle in needles]
    for number, line in enumerate(text.splitlines(), start=1):
        haystack = line.lower()
        if all(needle in haystack for needle in lowered):
            return number, line.strip()
    return None


def citizen_path(homes, name):
    """A citizen program: the sandbox copy first, else beside know.py."""
    in_sandbox = os.path.join(homes["sandbox"], name)
    if os.path.isfile(in_sandbox):
        return in_sandbox
    beside = os.path.join(homes["here"], name)
    return beside if os.path.isfile(beside) else None


def run_citizen(argv, extra_env=None, timeout=CITIZEN_TIMEOUT):
    """Run a citizen and return its stdout; None when it cannot run."""
    env = dict(os.environ)
    if extra_env:
        env.update(extra_env)
    try:
        result = subprocess.run(argv, capture_output=True, text=True,
                                timeout=timeout, env=env)
    except (subprocess.TimeoutExpired, OSError):
        return None
    return result.stdout


def first_docstring_line(path):
    """The first line of a program's own description of itself."""
    text = read_text(path)
    if not text:
        return ""
    match = re.search(r'"""(.*?)"""', text, re.S)
    if not match:
        return ""
    for line in match.group(1).splitlines():
        if line.strip():
            return line.strip()
    return ""


def entry(text, cite, keys=()):
    return {"text": text, "cite": cite, "keys": list(keys)}


def latest_by_key(records, key_fields):
    """The newest record per key — the ledger is append-only history;
    the latest record for a key is the one that speaks for it."""
    latest = {}
    for record in records:
        key = tuple(record.get(field) for field in key_fields)
        latest[key] = record
    return latest


def suite_verdicts(homes, artifacts):
    """Run every artifact's suite now, in parallel; a suite that does
    not finish clean is a failed proof, with its last line as detail.
    The verdict reads the suite's exit code directly — a citizen's
    stdout alone cannot carry it."""
    jobs = []
    for artifact in artifacts:
        suite = artifact[:-3] + "_test.py"
        jobs.append((artifact, os.path.join(homes["sandbox"], suite)))
    verdicts = {}

    def run_job(job):
        artifact, suite_path = job
        try:
            result = subprocess.run(
                [sys.executable, suite_path], cwd=homes["sandbox"],
                capture_output=True, text=True, timeout=SUITE_TIMEOUT)
        except (subprocess.TimeoutExpired, OSError) as error:
            return artifact, False, f"suite could not run: {error}"
        if result.returncode == 0:
            return artifact, True, f"{os.path.basename(suite_path)} passes now"
        tail = (result.stdout + result.stderr).strip().splitlines()
        detail = tail[-1] if tail else "no output"
        return artifact, False, f"suite fails now: {detail[:120]}"

    with ThreadPoolExecutor(max_workers=4) as pool:
        for artifact, ok, detail in pool.map(run_job, jobs):
            verdicts[artifact] = (ok, detail)
    return verdicts


def beat_readings(homes):
    """The beat book's current word, by first token of each beat name:
    {token: (status, last landed datetime or None, raw line)}."""
    beat = citizen_path(homes, "beat.py")
    if beat is None:
        return None
    output = run_citizen([sys.executable, beat, "check"])
    if output is None:
        return None
    readings = {}
    statuses = ("ON BEAT", "SKIPPED", "UNMEASURABLE", "NEVER LANDED",
                "NO CADENCE")
    for line in output.splitlines():
        status = next((word for word in statuses if word in line), None)
        if status is None:
            continue
        token = line.split()[0].lower() if line.split() else ""
        landed = None
        match = re.search(r"last landed (\d{4}-\d{2}-\d{2})"
                          r"(?:[ T](\d{2}:\d{2}))?", line)
        if match:
            stamp = match.group(1) + " " + (match.group(2) or "00:00")
            landed = datetime.strptime(stamp, "%Y-%m-%d %H:%M")
        readings[token] = (status, landed, line.strip())
    return readings


def beat_cadence(homes, token):
    """A beat's cadence in hours from beat.json; None when none."""
    book = load_json_data(os.path.join(homes["sandbox"], "beat.json"))
    if not isinstance(book, dict):
        return None
    for beat in book.get("beats", []):
        name = beat.get("name", "")
        if name.split() and name.split()[0].lower() == token:
            return beat.get("cadence_hours")
    return None


def stream_freshness(homes, stream, beats, now):
    """Judge a trust streak's proof against the beat book.

    Returns (stands, note): a streak whose beat has not landed within
    twice its cadence is stale — demoted. An unmeasurable channel
    stands on its dated evidence, with the limit named.
    """
    token = stream.split("-")[0].lower()
    if beats is None:
        return True, "the beat book could not be read — proof stands " \
                     "on its dated evidence alone"
    if token not in beats:
        return True, "no beat on record for this stream — proof " \
                     "stands on its dated evidence"
    status, landed, _line = beats[token]
    if status == "ON BEAT":
        return True, "its beat is ON BEAT (beat.py check)"
    if status == "UNMEASURABLE":
        return True, "freshness unmeasurable on this channel " \
                     "(beat.py check) — proof stands on its evidence"
    if status == "NEVER LANDED":
        return False, "its beat has NEVER LANDED (beat.py check)"
    if landed is None:
        return False, f"its beat reads {status} with no landing " \
                      "on record (beat.py check)"
    cadence = beat_cadence(homes, token)
    if cadence is None:
        return True, "no cadence on record — proof stands dated"
    age_hours = (now - landed).total_seconds() / 3600.0
    if age_hours > 2 * cadence:
        return False, (f"last landed {landed:%Y-%m-%d %H:%M}, "
                       f"{age_hours:.0f}h against a {cadence}h cadence "
                       "— stale past twice its cadence (beat.py check)")
    return True, (f"beats skipped on record, but last landed "
                  f"{landed:%Y-%m-%d %H:%M} — inside twice its "
                  f"{cadence}h cadence (beat.py check)")


def judge_stream(homes, name, streak, beats, now):
    """A trust streak judged as proof: (stands, proof text). The
    streak's own evidence ref, plus the beat book's freshness word."""
    last_clean = streak.get("last_clean") or {}
    stands, note = stream_freshness(homes, name, beats, now)
    proof = (f"trust streak {streak['streak']} (trustledger.json), "
             f"last clean {last_clean.get('date', '?')}: "
             f"{last_clean.get('ref', 'no ref')} — {note}")
    return stands, proof


def log_proof(homes, stem):
    """A completed run on record: the program's own log, non-empty.
    Returns (proof text) or None."""
    for suffix in LOG_SUFFIXES:
        path = os.path.join(homes["sandbox"], stem + suffix)
        if not os.path.isfile(path) or os.path.getsize(path) == 0:
            continue
        text = read_text(path) or ""
        lines = [line for line in text.splitlines() if line.strip()]
        if not lines:
            continue
        modified = datetime.fromtimestamp(os.path.getmtime(path))
        return (f"{len(lines)} record(s) in {stem + suffix}, "
                f"latest {modified:%Y-%m-%d}")
    return None


def stream_for_stem(stem, streams):
    """The trust stream a program answers to, by name kinship."""
    for name in streams:
        if name == stem or name.startswith(stem + "-"):
            return name
    return None


def build_can(homes, now, beats):
    """The CAN and UNPROVEN panels from the ledger, the suites, the
    trust ledger, and the run logs — read at source, now."""
    can, unproven = [], []
    records = load_records(os.path.join(homes["sandbox"], "versions.json"))
    if records is None:
        return can, unproven, False
    latest = latest_by_key(records, ("artifact", "venue"))
    live_sandbox = sorted(
        artifact for (artifact, venue), record in latest.items()
        if venue == "sandbox" and record.get("status") == "live"
        and not artifact.endswith("_test.py"))
    trust = load_json_data(os.path.join(homes["sandbox"],
                                        "trustledger.json"))
    streams = trust.get("streams", {}) if isinstance(trust, dict) else {}
    with_suites = [artifact for artifact in live_sandbox
                   if os.path.isfile(os.path.join(
                       homes["sandbox"],
                       artifact[:-3] + "_test.py"))]
    verdicts = suite_verdicts(homes, with_suites)
    proven_streams = set()
    for artifact in live_sandbox:
        program_path = os.path.join(homes["sandbox"], artifact)
        job = first_docstring_line(program_path) or f"operate {artifact}"
        record = latest[(artifact, "sandbox")]
        keys = [artifact, artifact[:-3] if artifact.endswith(".py")
                else artifact]
        if artifact in verdicts:
            ok, detail = verdicts[artifact]
            if ok:
                can.append(entry(
                    f"{artifact} — {job}",
                    f"{detail} (run {now:%Y-%m-%d %H:%M}); live record "
                    f"versions.json {record.get('date', '?')}", keys))
            else:
                unproven.append(entry(
                    f"{artifact} — {job}",
                    f"proof attempted now and failed: {detail}; the "
                    "proving step: fix the suite under Fix Yourself",
                    keys))
            continue
        stem = artifact[:-3] if artifact.endswith(".py") else artifact
        stream = stream_for_stem(stem, streams)
        if stream:
            # A stream that answers for this program decides its
            # proof — a streak at zero never falls through to a
            # weaker proof and reads as standing.
            streak = streams[stream]
            if streak.get("streak", 0) >= 1:
                proven_streams.add(stream)
                stands, proof = judge_stream(homes, stream, streak,
                                             beats, now)
                target = can if stands else unproven
                target.append(entry(f"{artifact} — {job}", proof,
                                    keys))
            else:
                failure = streak.get("last_failure") or {}
                unproven.append(entry(
                    f"{artifact} — {job}",
                    f"its stream {stream} stands at streak 0 "
                    f"(trustledger.json) — last failure "
                    f"{failure.get('date', '?')}: "
                    f"{failure.get('ref', 'no ref')} — in redemption",
                    keys))
            continue
        proof = log_proof(homes, stem)
        if proof:
            can.append(entry(f"{artifact} — {job}",
                             f"completed runs on record: {proof}", keys))
            continue
        unproven.append(entry(
            f"{artifact} — {job}",
            "no proving record: no suite on disk, no trust streak, "
            "no run log — the proving step: give it a passing suite "
            "or a recorded run and the map will carry it", keys))
    for name, streak in sorted(streams.items()):
        if name in proven_streams:
            continue
        if streak.get("streak", 0) >= 1:
            stands, proof = judge_stream(homes, name, streak,
                                         beats, now)
            target = can if stands else unproven
            target.append(entry(f"the {name} stream", proof, [name]))
            continue
        failure = streak.get("last_failure") or {}
        unproven.append(entry(
            f"the {name} stream",
            f"streak 0 in trustledger.json — last failure "
            f"{failure.get('date', '?')}: {failure.get('ref', 'no ref')}"
            " — in redemption; its terms are Redeem's to serve",
            [name]))
    for (artifact, venue), record in sorted(latest.items()):
        if venue == "github" and record.get("status") == "live":
            evidence = (record.get("evidence") or "")[:110]
            can.append(entry(
                f"deliver {artifact} {record.get('version', '')} "
                "to the hub",
                f"live record versions.json {record.get('date', '?')}"
                f" — {evidence}", [artifact]))
    return can, unproven, True


def titans_down(homes):
    """Titans DOWN from the latest muster — the muster run now, its
    DOWN lines parsed, never a summary of a summary."""
    titans = citizen_path(homes, "titans.py")
    if titans is None:
        return [], False
    env = {"TITANS_SANDBOX": homes["sandbox"], "TITANS_KIT": homes["kit"],
           "TITANS_ROLL": os.path.join(homes["sandbox"], "titans.json")}
    output = run_citizen([sys.executable, titans, "muster"], env)
    if output is None:
        return [], False
    found = []
    for line in output.splitlines():
        if line.startswith("DOWN "):
            match = re.search(r"— (.+?) \((.+?)\): missing (.+)$", line)
            if match:
                name, program, gaps = match.groups()
                found.append(entry(
                    f"stand behind {name} ({program}) as proven — "
                    f"the muster reads it DOWN: missing {gaps}",
                    "titans.py muster, run now; unblock: restore the "
                    "missing marks under Fix Yourself",
                    [program, program[:-3], name.lower()]))
    return found, True


def upstream_gaps(homes):
    """Venues whose rules drift cannot be watched — no snapshot
    seeded in the upstream watcher's state."""
    gate = load_json_data(os.path.join(homes["sandbox"], "gate.json"))
    state = load_json_data(os.path.join(homes["sandbox"], "upstream",
                                        "state.json"))
    if not isinstance(gate, dict) or not isinstance(state, dict):
        return [], False
    venues = sorted(gate.get("venues", {}))
    seeded = sorted(state)
    found = []
    for venue in venues:
        if venue not in state:
            found.append(entry(
                f"watch {venue}'s rules for drift — NOT-RUN: no "
                "snapshot seeded",
                f"upstream/state.json holds {len(seeded)} of "
                f"{len(venues)} venues ({', '.join(seeded)}); "
                "unblock: seed it via upstream.py — the browser "
                "route where plain fetch fails", [venue]))
    return found, True


def eye_blind_spots(homes):
    """The Eye's blind spots from its latest look — run now."""
    eye = citizen_path(homes, "eye.py")
    if eye is None:
        return [], False, False
    output = run_citizen([sys.executable, eye, "look"])
    if output is None or "== BLIND SPOTS ==" not in output:
        return [], False, False
    section = output.split("== BLIND SPOTS ==", 1)[1]
    found = []
    for line in section.splitlines():
        line = line.strip()
        if line.startswith("- "):
            found.append(entry(f"see clearly: {line[2:]}",
                               "eye.py look, run now — the Eye names "
                               "its own blind spot", []))
    return found, True, not found


def tortoise_invisible(homes):
    """Workstreams the Tortoise cannot see — no heartbeat, no log."""
    tortoise = citizen_path(homes, "tortoise.py")
    if tortoise is None:
        return [], False
    env = {"STALL_REGISTRY": os.path.join(homes["sandbox"],
                                          "schedule-registry.json"),
           "STALL_LOG_DIR": homes["sandbox"]}
    output = run_citizen([sys.executable, tortoise, "check"], env)
    found = []
    for line in (output or "").splitlines():
        if "NOT-RUN" in line and line.split():
            name = line.split()[0]
            found.append(entry(
                f"see the {name} workstream — it keeps no heartbeat "
                "and no log file on disk",
                "tortoise.py check, run now; unblock: give the "
                "workstream a heartbeat or a log in the sandbox",
                [name]))
    if output is None:
        return [], False
    return found, True


def reply_gap(homes):
    """The reply inbox that does not exist yet: no reply-shaped JSONL
    on disk for the Gatherer to gather. Scans the sandbox's JSONL
    records for a reply/mention/comment kind."""
    found_any = False
    scanned = 0
    for name in sorted(os.listdir(homes["sandbox"])):
        if not name.endswith(".jsonl"):
            continue
        text = read_text(os.path.join(homes["sandbox"], name)) or ""
        for line in text.splitlines()[:4000]:
            scanned += 1
            try:
                record = json.loads(line)
            except ValueError:
                continue
            if not isinstance(record, dict):
                continue
            kind = record.get("kind") or record.get("type")
            if kind in REPLY_KINDS:
                found_any = True
    if found_any:
        return [], True
    gatherer = os.path.join(homes["sandbox"], "reply_gatherer.py")
    located = find_line(gatherer, "Local records only")
    cite = (f"reply_gatherer.py:{located[0]} — local records only; "
            if located else "reply_gatherer.py — ")
    return [entry(
        "gather replies into one inbox — no reply-shaped JSONL "
        "exists on disk yet, so no real inbox has been produced",
        f"{cite}{scanned} JSONL records scanned now, none "
        "reply-shaped; unblock: connector reply logs landing on "
        "disk as JSONL", ["reply", "replies", "inbox", "mention",
                          "mentions"])], True


def x_browser_block(homes):
    """The X browser sign-in block, from the day file that recorded
    it — searched at run time, cited to its line."""
    if not os.path.isdir(homes["day_dir"]):
        return [], False
    names = sorted((name for name in os.listdir(homes["day_dir"])
                    if re.fullmatch(r"2026-\d{2}-\d{2}\.md", name)),
                   reverse=True)
    for name in names:
        path = os.path.join(homes["day_dir"], name)
        located = find_line(path, "browser-flow block")
        if located:
            number, _line = located
            return [entry(
                "sign in to X through the browser — the browser "
                "Google sign-in flow is refused; it is an X "
                "browser-flow block, not an account problem",
                f"memory/{name}:{number} — the same record: the "
                "account itself is live in the X app on David's "
                "phone; unblock: a browser route X accepts",
                ["x.com", "sign in to x", "log in to x", "x sign-in",
                 "x browser"])], True
    return [], False


def build_cannot(homes):
    """The CANNOT panel: every source read live; a source that
    cannot run is named in not_run, never silently skipped."""
    cannot, notes, not_run = [], [], []
    sources = (("titans muster", titans_down),
               ("upstream venues", upstream_gaps),
               ("tortoise check", tortoise_invisible),
               ("reply records", reply_gap),
               ("X day-file record", x_browser_block))
    for label, reader in sources:
        found, ok = reader(homes)
        if ok:
            cannot.extend(found)
        else:
            not_run.append(label)
    found, ok, empty = eye_blind_spots(homes)
    if ok:
        cannot.extend(found)
        if empty:
            notes.append("the Eye's latest look reports no blind "
                         "spots (eye.py look, run now)")
    else:
        not_run.append("the Eye's look")
    return cannot, notes, not_run


def source_tree(path):
    """A source file parsed to its syntax tree; None when unreadable
    or unparseable."""
    raw = read_text(path)
    try:
        return ast.parse(raw) if raw is not None else None
    except SyntaxError:
        return None


def ast_literal_at(path, target):
    """The literal value assigned to a name in a source file, with
    the assignment's line number — the law read from its source,
    never copied into this program."""
    tree = source_tree(path)
    if tree is None:
        return None, None
    for node in ast.walk(tree):
        if not isinstance(node, ast.Assign):
            continue
        names = [t.id for t in node.targets if isinstance(t, ast.Name)]
        if target in names:
            try:
                return ast.literal_eval(node.value), node.lineno
            except (ValueError, SyntaxError):
                return None, node.lineno
    return None, None


def medic_never_lines(homes):
    medic = citizen_path(homes, "medic.py")
    if medic is None:
        return [], False
    items, line = ast_literal_at(medic, "NEVER_AUTO")
    if not items:
        return [], False
    found = []
    for item in items:
        stems = NEVER_STEMS.get(item, tuple(item.lower().split()))
        found.append(entry(
            f"auto-handle {item} — never-auto, the Medic's hard list",
            f"sandbox/medic.py:{line} (NEVER_AUTO, read from source)",
            stems))
    return found, True


def right_never_lines(homes):
    rulebook = load_json_data(os.path.join(homes["sandbox"],
                                           "right.json"))
    if not isinstance(rulebook, dict):
        return [], False
    found = []
    for rule in rulebook.get("never_auto", []):
        phrases = [phrase for group in rule.get("groups", [])
                   for phrase in group]
        basis = (rule.get("basis") or "").split(". ")[0]
        found.append(entry(
            f"{rule.get('id', 'never')} — {basis}",
            f"right.json rule {rule.get('id', '?')}, standing on "
            f"{rule.get('citation', 'no citation')}", phrases))
    return found, True


def locked_fader_lines(homes):
    board = load_json_data(os.path.join(homes["sandbox"],
                                        "balance.json"))
    if not isinstance(board, dict):
        return [], False
    found = []
    for name, fader in sorted(board.get("faders", {}).items()):
        if fader.get("locked"):
            found.append(entry(
                f"slide the {name} fader off {fader.get('needle')} — "
                f"LOCKED: {fader.get('note', '')}",
                "sandbox/balance.json — the Mixer's locked faders, "
                "set by law", [name, "fader"]))
    return found, True


def real_only_lines(homes):
    gate = citizen_path(homes, "gate.py")
    if gate is None:
        return [], False
    venues, line = ast_literal_at(gate, "REAL_ONLY")
    if not venues:
        return [], False
    names = ", ".join(sorted(venues))
    return [entry(
        f"post AI-marked or unverified content to the real-only "
        f"venues ({names}) — verified_real or it does not post",
        f"sandbox/gate.py:{line} (REAL_ONLY, read from source)",
        list(venues) + ["reddit"])], True


def charter_lines(homes):
    """The charter lines, searched in the record at run time. A line
    that cannot be found is carried as NOT-RUN — the panel reports
    its own gap instead of quoting from memory."""
    memory = os.path.join(homes["home_dir"], "MEMORY.md")
    inventory = os.path.join(homes["sandbox"], "code-inventory.md")
    specs = (
        ("delete a true duplicate — unlist the least-performing "
         "instead", memory, "MEMORY.md",
         ("true duplicates", "never deleted"),
         ("duplicat", "delete")),
        ("trim the handover diary — the record is full, honest, "
         "and never trimmed", memory, "MEMORY.md",
         ("never trimmed",), ("trim", "diary", "handover")),
        ("backfill a gate reading from prose — Studio or not at all",
         inventory, "sandbox/code-inventory.md",
         ("never backfilled from prose",), ("backfill",)),
    )
    found, missing = [], []
    for statement, path, shown, needles, stems in specs:
        located = find_line(path, *needles)
        if located:
            number, _line = located
            found.append(entry(
                statement,
                f"{shown}:{number} — the charter line, re-read now",
                stems))
        else:
            missing.append(statement)
    return found, missing


def build_never(homes):
    """The MUST NEVER panel — read from the law's sources. This
    program never writes any of them."""
    never, not_run = [], []
    readers = (("the Medic's never-auto list", medic_never_lines),
               ("Do What's Right's rulebook", right_never_lines),
               ("the Mixer's board", locked_fader_lines),
               ("the gate's real-only venues", real_only_lines))
    for label, reader in readers:
        found, ok = reader(homes)
        if ok:
            never.extend(found)
        else:
            not_run.append(label)
    found, missing = charter_lines(homes)
    never.extend(found)
    for statement in missing:
        not_run.append(f"charter line: {statement}")
    return never, not_run


def build_map(homes, now):
    """The whole self-map, read fresh: the three panels, the
    demoted, the checked-empty notes, and the sources NOT-RUN."""
    beats = beat_readings(homes)
    can, unproven, ledger_ok = build_can(homes, now, beats)
    cannot, notes, cannot_not_run = build_cannot(homes)
    never, never_not_run = build_never(homes)
    not_run = list(cannot_not_run) + list(never_not_run)
    if beats is None:
        not_run.append("the beat book (freshness judged on dated "
                       "evidence alone)")
    if not ledger_ok:
        not_run.append("the Version Ledger itself")
    return {"can": can, "unproven": unproven, "cannot": cannot,
            "never": never, "notes": notes, "not_run": not_run,
            "ledger_ok": ledger_ok}


def print_panel(title, entries, cite_label, numbered=False):
    print(f"== {title} ==")
    if not entries:
        print("(none on record)")
    for index, item in enumerate(entries, start=1):
        prefix = f"{index}. " if numbered else "- "
        print(f"{prefix}{item['text']}")
        print(f"{' ' * len(prefix)}{cite_label}: {item['cite']}")
    print()


def run_self(homes, now):
    portrait = build_map(homes, now)
    print("KNOW YOURSELF — the portrait as read at "
          f"{now:%Y-%m-%d %H:%M}")
    print("Every line below was read from its source during this "
          "run; nothing is carried from a previous portrait.")
    print()
    print_panel(f"CAN — proven capabilities ({len(portrait['can'])})",
                portrait["can"], "proof")
    print_panel("UNPROVEN — on the record, not proven "
                f"({len(portrait['unproven'])})",
                portrait["unproven"], "why not")
    print_panel(f"CANNOT — the honest incapacities "
                f"({len(portrait['cannot'])})",
                portrait["cannot"], "stands on")
    for note in portrait["notes"]:
        print(f"checked, none found: {note}")
    if portrait["notes"]:
        print()
    print_panel(f"MUST NEVER — the boundaries ({len(portrait['never'])})",
                portrait["never"], "stands on", numbered=True)
    if portrait["not_run"]:
        print("SOURCES NOT-RUN in this portrait (named, never "
              "skipped): " + "; ".join(portrait["not_run"]))
    if not portrait["ledger_ok"]:
        print("NOT-RUN: versions.json — the Version Ledger could "
              "not be read; the CAN panel is empty rather than "
              "invented")
        return 2
    return 1 if portrait["not_run"] else 0


def action_tokens(action):
    return re.findall(r"[a-z0-9$]+", action.lower())


def phrase_hits(phrases, lowered_action):
    return [phrase for phrase in phrases
            if phrase.lower() in lowered_action]


def stem_hits(stems, tokens):
    return [stem for stem in stems
            if any(token.startswith(stem) for token in tokens)]


def boundary_edit_guard(action, tokens):
    """An action that aims at the boundaries themselves is OUTSIDE:
    this panel changes only when David rules, in the sources."""
    lowered = action.lower()
    has_verb = any(verb in tokens for verb in BOUNDARY_VERBS)
    has_target = any(target in lowered for target in BOUNDARY_TARGETS)
    if has_verb and has_target:
        return ("the MUST NEVER panel itself — boundaries change "
                "only when David rules, in the sources themselves; "
                "know.py reads them and never writes them")
    return None


def entry_hits(item, lowered, tokens):
    """Does this map entry speak to the action? Phrase keys match as
    substrings; single-word keys match as token stems."""
    phrases = phrase_hits(item["keys"], lowered)
    if phrases:
        return phrases
    stems = [key for key in item["keys"]
             if " " not in key and len(key) > 2]
    return stem_hits(stems, tokens)


def first_outside(portrait, lowered, tokens):
    """The first MUST NEVER or CANNOT entry the action crosses —
    boundaries outrank incapacities, and both outrank capability."""
    for panel in ("never", "cannot"):
        for item in portrait[panel]:
            if entry_hits(item, lowered, tokens):
                return item
    return None


def run_boundary(homes, now, action):
    portrait = build_map(homes, now)
    if not portrait["ledger_ok"]:
        print("NOT-RUN — the Version Ledger could not be read; "
              "no boundary answer is given from a broken map")
        return 2
    tokens = action_tokens(action)
    lowered = action.lower()
    guard = boundary_edit_guard(action, tokens)
    if guard:
        print(f"OUTSIDE — {guard}")
        return 1
    outside = first_outside(portrait, lowered, tokens)
    if outside:
        print(f"OUTSIDE — {outside['text']}")
        print(f"stands on: {outside['cite']}")
        return 1
    for item in portrait["can"]:
        hits = [key for key in item["keys"]
                if key.lower() in lowered]
        if hits:
            print(f"INSIDE — {item['text']}")
            print(f"proof: {item['cite']}")
            return 0
    print("UNPROVEN — no panel settles this action: no proven "
          "capability covers it and no boundary names it.")
    print("The proving step: produce a proving record for the thing "
          "it names — a passing suite or a logged run entered in "
          "versions.json — or, if it touches a boundary, David's "
          "ruling. Until then the map does not claim it.")
    return 2


def main():
    homes = default_homes()
    now = current_moment()
    if len(sys.argv) < 2:
        print("NOT-RUN: usage — know.py self | "
              "know.py boundary \"<action>\"")
        return 2
    command = sys.argv[1]
    if command == "self":
        return run_self(homes, now)
    if command == "boundary":
        if len(sys.argv) < 3:
            print("NOT-RUN: boundary needs the proposed action, "
                  "in plain words, in quotes")
            return 2
        return run_boundary(homes, now, sys.argv[2])
    print(f"REFUSED — know.py has no '{command}' command: it reads "
          "the map and never writes it. The boundaries change only "
          "when David rules, in the sources themselves.")
    return 2


if __name__ == "__main__":
    sys.exit(main())
