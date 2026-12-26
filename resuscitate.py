#!/usr/bin/env python3
"""PROJECT RESUSCITATE (David, 2026-12-25: "Let's go") — the graveyard's
controlled door. The Magnet finds the zombies; this program decides
which dead things deserve a heartbeat, under law. A revival is a
protocol, not a hunch — every step reads at the source, and a failed
step stops the revival with the reason recorded:

  1. IDENTIFY        what the artifact was, from its own record
                     (docstring / README / ledger), never its file
                     name alone.
  2. CAUSE OF DEATH  superseded (the ledger names the successor),
                     broken (it is run in a temp copy and the failure
                     captured), or abandoned (no death record exists —
                     stated as such).
  3. PRECEDENT DRIFT every standing ruling recorded AFTER its death
                     that touches its domain: does the dead design
                     break today's law? Each conflict cited.
  4. REBUILD+RETEST  in a staging ward, at TWO standards, both
                     recorded in the ruling: the DEATH-DATE standard
                     (its own era test — does it still do what it did
                     when it died?) and TODAY's standard (it runs, its
                     tests pass — written fresh if none — the
                     readability perimeter is CLEAN, boundary probes
                     draw no traceback). The live system is untouched.
  5. RULING          REVIVED (staged copy promoted to its live home,
                     version recorded in the ledger, zombie copies
                     listed for sealing), MUSEUM (with --museum:
                     revived into the isolated museum home to be
                     studied — explicitly NOT production, ledger
                     status "museum", recorded distinctly), or STAYS
                     DEAD (reason on record — a second attempt on a
                     ruled-dead artifact REFUSES unless the ruling is
                     cited and new evidence is named). NOT-RUN when a
                     step's source is unreadable.

  The dual standard and the MUSEUM verdict are research upgrades
  (2026-12-25, from the worldwide coding-tactics research — Software
  Heritage / EaaSI: preservation is not revival; an artifact can come
  back as an exhibit instead of a worker).

Usage:
  resuscitate.py examine <path>            steps 1-3, report only
  resuscitate.py attempt <path> [--reconsider "<new evidence>"] [--museum]
  resuscitate.py ward                      graveyard census
Exit codes: 0 = revived / report ran, 1 = stays dead / refused,
2 = NOT-RUN / usage. (Same convention as versions.py.)

Standalone honesty: beside a city layout (a sandbox under a
workspace) the full protocol runs. Anywhere else, the steps whose
sources are missing answer NOT-RUN with the reason — never a
guessed verdict.
"""
import ast
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
STOPWORDS = set(
    "the and for with that this from are was were has have had not but "
    "all any can its our you your they them then than into over under "
    "only also when what which while tool program script runs run".split())
RULING_MARKER = re.compile(
    r"\b(never|banned|ban|refus\w*|no longer|must not|prohibit\w*|"
    r"superseded|forbidden|do not|don't|removed|deleted)\b", re.I)
DEAD_STATUSES = {"superseded", "removed"}


def build_layout():
    """Resolve the city layout from this file's home. ROOT is set only
    when the script sits in a sandbox; tests point RESUSCITATE_ROOT at
    a miniature city instead."""
    root = os.environ.get("RESUSCITATE_ROOT")
    if not root and os.path.basename(HERE) == "sandbox":
        root = os.path.dirname(os.path.dirname(HERE))
    layout = {"root": root, "here": HERE}
    if root:
        sandbox = os.path.join(root, "workspace", "sandbox")
        layout.update({
            "sandbox": sandbox,
            "ward_dir": os.path.join(sandbox, "resuscitate-ward"),
            "museum_dir": os.path.join(sandbox, "resuscitate-museum"),
            "log_path": os.path.join(sandbox, "resuscitate-log.jsonl"),
            "ledger_path": os.path.join(sandbox, "versions.json"),
            "versions_py": os.path.join(sandbox, "versions.py"),
            "live_home": sandbox,
            "day_glob": os.path.join(root, "memory", "20*.md"),
            "registries": [
                os.path.join(sandbox, "patterns.md"),
                os.path.join(sandbox, "spectrum-list.md"),
                os.path.join(sandbox, "post-board.md"),
                os.path.join(root, "MEMORY.md"),
                os.path.join(root, "workspace", "exit-handover.md"),
            ] + glob.glob(os.path.join(
                root, "workspace", "goals", "*", "hidden_files",
                "rules-checklist.md")),
            "graveyard_roots": [
                os.path.join(sandbox, "quarantine"),
                os.path.join(sandbox, "playground"),
                os.path.join(sandbox, "magnet-forge"),
            ] + glob.glob(os.path.join(sandbox, "*backup*")),
        })
    return layout


LAYOUT = build_layout()


def today_stamp():
    return date.today().isoformat()


def read_text(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    except OSError:
        return None


def module_docstring(py_path):
    try:
        tree = ast.parse(read_text(py_path) or "")
    except SyntaxError:
        return None
    return ast.get_docstring(tree)


def main_py_of(directory):
    named = os.path.join(
        directory, os.path.basename(directory.rstrip("/")) + ".py")
    if os.path.isfile(named):
        return named
    candidates = sorted(glob.glob(os.path.join(directory, "*.py")))
    return candidates[0] if candidates else None


def identify(path):
    """Step 1. Identity from the artifact's own record: a module
    docstring, a README, or failing both, the ledger. Never the file
    name alone — a name with no record behind it is NOT-RUN."""
    if not os.path.exists(path):
        return None, "path does not exist: " + path
    if os.path.isdir(path):
        readme = read_text(os.path.join(path, "README.md"))
        if readme:
            lines = [line.strip() for line in readme.splitlines()
                     if line.strip()]
            title = lines[0].lstrip("# ").strip()
            return {"name": os.path.basename(path.rstrip("/")),
                    "title": title,
                    "purpose": " ".join(lines[1:3])[:300],
                    "source": "README.md in the artifact"}, None
        inner = main_py_of(path)
        if inner:
            return identify(inner)
        return None, "directory holds no README and no Python module"
    doc = module_docstring(path)
    if doc:
        lines = [line.strip() for line in doc.splitlines() if line.strip()]
        return {"name": os.path.splitext(os.path.basename(path))[0],
                "title": lines[0][:160],
                "purpose": " ".join(lines[1:])[:300],
                "source": "module docstring"}, None
    return None, "no docstring or README on record for " + path


def load_ledger():
    ledger_path = LAYOUT.get("ledger_path")
    if not ledger_path or not os.path.isfile(ledger_path):
        return None
    try:
        return json.loads(read_text(ledger_path) or "[]")
    except json.JSONDecodeError:
        return None


def ledger_records_for(name):
    entries = load_ledger()
    if entries is None:
        return None
    return [entry for entry in entries if entry.get("artifact") == name]


def ledger_live_version(name):
    records = ledger_records_for(name)
    if not records:
        return None
    live = [entry for entry in records if entry.get("status") == "live"]
    return live[-1]["version"] if live else None


def run_probe(arguments, cwd):
    try:
        proc = subprocess.run(arguments, cwd=cwd, capture_output=True,
                              text=True, timeout=30,
                              stdin=subprocess.DEVNULL)
        return proc.returncode, proc.stdout, proc.stderr
    except subprocess.TimeoutExpired:
        return None, "", "TIMEOUT after 30s"
    except OSError as problem:
        return None, "", str(problem)


def find_test_file(path):
    if os.path.isfile(path):
        folder = os.path.dirname(path)
        stem = os.path.splitext(os.path.basename(path))[0]
        options = [os.path.join(folder, stem + "_test.py"),
                   os.path.join(folder, "test_" + stem + ".py")]
    else:
        options = sorted(glob.glob(os.path.join(path, "*_test.py")) +
                         glob.glob(os.path.join(path, "test_*.py")))
    for option in options:
        if os.path.isfile(option):
            return option
    return None


@contextmanager
def temp_staged_copy(path):
    """A staged temp copy of the artifact as a context manager: yields
    the staged path (None when the copy failed) and always removes the
    staging root on exit."""
    staging = tempfile.mkdtemp(prefix="resuscitate-stage-")
    try:
        yield stage_copy(path, staging)
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def probe_broken(path):
    """Run the artifact (or its test) in a temp copy. Broken means a
    traceback or a failing test — a usage message is not a failure."""
    with temp_staged_copy(path) as staged:
        if staged is None:
            return None, "could not stage a temp copy"
        test_file = find_test_file(staged)
        if test_file:
            code, out, err = run_probe([sys.executable, test_file],
                                       os.path.dirname(test_file))
            if code is None:
                return None, "test run did not complete: " + err.strip()
            if code != 0:
                tail = (err.strip() or out.strip()).splitlines()
                return True, "test fails: " + (tail[-1] if tail else "?")
            return False, "its test passes"
        target = staged if os.path.isfile(staged) else main_py_of(staged)
        if target is None:
            return None, "no runnable module found to probe"
        try:
            compile(read_text(target) or "", target, "exec")
        except SyntaxError as problem:
            return True, "does not compile: " + str(problem)
        code, out, err = run_probe([sys.executable, target],
                                   os.path.dirname(target))
        if "Traceback" in err:
            tail = err.strip().splitlines()
            return True, "crashes on a plain run: " + tail[-1]
        return False, "plain run draws no traceback"


def stage_copy(path, staging_root):
    os.makedirs(staging_root, exist_ok=True)
    name = os.path.basename(path.rstrip("/"))
    target = os.path.join(staging_root, name)
    try:
        if os.path.isdir(path):
            shutil.copytree(path, target,
                            ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy2(path, target)
            test_file = find_test_file(path)
            if test_file:
                shutil.copy2(test_file, os.path.join(
                    staging_root, os.path.basename(test_file)))
        return target
    except OSError:
        return None


def find_death(path, identity):
    """Step 2. The ledger speaks first (superseded, successor named);
    then the probe (broken, failure captured); else it was abandoned —
    no death record, stated as such."""
    records = ledger_records_for(identity["name"])
    death_date = None
    if records:
        closing = [entry for entry in records
                   if entry.get("status") in DEAD_STATUSES]
        if closing:
            last = closing[-1]
            death_date = last.get("date")
            successor = ledger_live_version(identity["name"])
            detail = ("ledger: " + last["status"] + " on "
                      + str(death_date) + " — " + last.get("evidence", ""))
            if successor:
                detail += " | successor live: " + successor
            return {"cause": "superseded", "detail": detail,
                    "death_date": death_date}, None
    broken, evidence = probe_broken(path)
    if broken is None:
        return None, evidence
    if death_date is None:
        stamp = datetime.fromtimestamp(os.path.getmtime(path))
        death_date = stamp.date().isoformat()
    if broken:
        return {"cause": "broken",
                "detail": "probe in a temp copy: " + evidence,
                "death_date": death_date}, None
    return {"cause": "abandoned",
            "detail": "no death record in the ledger; probe: " + evidence,
            "death_date": death_date}, None


def keywords_for(identity):
    """Keywords come from the name and the title line only. The long
    purpose text is full of common words (posted, video, rules) that
    match every ruling ever written — a drift search keyed on them
    cries wolf hundreds of times and the real conflicts drown."""
    words = set()
    for chunk in (identity["name"], identity["title"]):
        for word in re.findall(r"[a-z][a-z0-9]+", chunk.lower()):
            if len(word) > 2 and word not in STOPWORDS:
                words.add(word)
    return words


def line_conflicts(line, keywords, name_words):
    if not RULING_MARKER.search(line):
        return False
    found = {word for word in re.findall(r"[a-z][a-z0-9]+", line.lower())
             if word in keywords}
    return bool(found & name_words) or len(found) >= 2


def gather_drift_sources(death_date):
    """(label, text) pairs to search: day files dated AFTER the death,
    plus the standing registries as today's text. Also returns notes
    for sources that could not be read."""
    pairs, notes = [], []
    day_files = sorted(glob.glob(LAYOUT["day_glob"]))
    if not day_files:
        notes.append("no day files found — dated drift NOT-RUN")
    for day_path in day_files:
        stamp = os.path.basename(day_path)[:10]
        if death_date and stamp <= death_date:
            continue
        text = read_text(day_path)
        if text is not None:
            pairs.append(("memory/" + os.path.basename(day_path), text))
    for registry in LAYOUT["registries"]:
        if os.path.isfile(registry):
            text = read_text(registry)
            if text is not None:
                label = os.path.relpath(registry, LAYOUT["root"])
                pairs.append((label + " (standing text)", text))
    return pairs, notes


def distinctive_keywords(pairs, keywords):
    """A keyword that appears in lines all over the corpus (david,
    order, built) cannot mark one artifact's domain. Only words rare
    enough to be distinctive — 25 lines or fewer — may accuse."""
    counts = {word: 0 for word in keywords}
    for label, text in pairs:
        for line in text.splitlines():
            found = set(re.findall(r"[a-z][a-z0-9]+", line.lower()))
            for word in keywords & found:
                counts[word] += 1
    return {word for word, tally in counts.items() if tally <= 25}


def collect_hits(pairs, keywords, name_words):
    hits = []
    for label, text in pairs:
        for number, line in enumerate(text.splitlines(), 1):
            if line_conflicts(line, keywords, name_words):
                hits.append({"source": label, "line": number,
                             "text": line.strip()[:200]})
    return hits


def find_drift(identity, death_date):
    """Step 3. Dated sources (day files) are searched only AFTER the
    death date; the standing registries are searched as today's text
    and cited as such. A source that cannot be read is NOT-RUN."""
    if not LAYOUT.get("root"):
        return None, "no city layout beside this copy — drift unreadable"
    keywords = keywords_for(identity)
    name_words = {word for word in
                  re.findall(r"[a-z][a-z0-9]+", identity["name"].lower())
                  if len(word) > 2}
    pairs, notes = gather_drift_sources(death_date)
    sharp = distinctive_keywords(pairs, keywords)
    hits = collect_hits(pairs, sharp, name_words & sharp)
    return {"conflicts": hits, "notes": notes}, None


def write_fresh_smoke_test(target, staging_root):
    smoke_path = os.path.join(staging_root, "resuscitate_smoke_test.py")
    body = (
        "import subprocess, sys\n"
        "target = " + repr(target) + "\n"
        "compile(open(target, encoding='utf-8').read(), target, 'exec')\n"
        "proc = subprocess.run([sys.executable, target], capture_output=True,\n"
        "                      text=True, timeout=30)\n"
        "assert 'Traceback' not in proc.stderr, proc.stderr[-400:]\n"
        "print('smoke ok')\n")
    with open(smoke_path, "w", encoding="utf-8") as handle:
        handle.write(body)
    return smoke_path


def gauntlet(staged):
    """Step 4, on the staged copy only: runs, tests pass, readability
    CLEAN, boundary probes draw no traceback."""
    checks = []
    target = staged if os.path.isfile(staged) else main_py_of(staged)
    if target is None:
        return None, "no module in the staged copy to test"
    try:
        compile(read_text(target) or "", target, "exec")
        checks.append(("compiles", True, ""))
    except SyntaxError as problem:
        checks.append(("compiles", False, str(problem)))
        return checks, None
    test_file = find_test_file(staged)
    fresh = False
    if not test_file:
        test_file = write_fresh_smoke_test(target, os.path.dirname(staged))
        fresh = True
    code, out, err = run_probe([sys.executable, test_file],
                               os.path.dirname(test_file))
    label = "fresh smoke test" if fresh else "its test"
    if code is None:
        return None, label + " did not complete: " + err.strip()
    tail = (err.strip() or out.strip()).splitlines()
    checks.append((label, code == 0, tail[-1] if tail and code else ""))
    readability = None
    for option in (os.path.join(LAYOUT.get("sandbox", ""), "readability.py"),
                   os.path.join(HERE, "readability.py")):
        if option and os.path.isfile(option):
            readability = option
            break
    if readability is None:
        return None, "readability checker not found — gauntlet NOT-RUN"
    code, out, err = run_probe([sys.executable, readability, target],
                               os.path.dirname(target))
    checks.append(("readability", code == 0,
                   "" if code == 0 else (out.strip().splitlines() or [""])[0]))
    for probe_args in (["nonexistent-path-zzz"], ["--help"]):
        code, out, err = run_probe([sys.executable, target] + probe_args,
                                   os.path.dirname(target))
        checks.append(("boundary probe " + " ".join(probe_args),
                       "Traceback" not in err,
                       "" if "Traceback" not in err
                       else err.strip().splitlines()[-1]))
    return checks, None


def death_standard_check(path):
    """The DEATH-DATE standard: does the artifact still do what it did
    when it died? The measure is its OWN era test — the test file that
    sits beside the original — run against a fresh temp copy of the
    original. Returns a (label, passed, detail) check row, or None
    when there is no era test to run (stated, never faked)."""
    era_test = find_test_file(path)
    if not era_test:
        return None
    with temp_staged_copy(path) as staged:
        if staged is None:
            return None
        staged_test = find_test_file(staged)
        if staged_test is None:
            return None
        code, out, err = run_probe([sys.executable, staged_test],
                                   os.path.dirname(staged_test))
        if code is None:
            return None
        tail = (err.strip() or out.strip()).splitlines()
        detail = "" if code == 0 else (tail[-1] if tail else "")
        return ("death-date standard (its own era test)", code == 0, detail)


def log_event(payload):
    log_path = LAYOUT.get("log_path")
    if not log_path:
        return
    entry = json.dumps(payload, sort_keys=True)
    try:
        sys.path.insert(0, HERE)
        import chainlog
        chainlog.append_entry(log_path, entry)
        return
    except Exception:
        pass
    with open(log_path, "a", encoding="utf-8") as handle:
        handle.write(entry + "\n")


def past_ruling(name):
    log_path = LAYOUT.get("log_path")
    if not log_path or not os.path.isfile(log_path):
        return None
    ruling = None
    for line in (read_text(log_path) or "").splitlines():
        try:
            record = json.loads(line)
            payload = json.loads(record.get("entry", "{}"))
        except (json.JSONDecodeError, AttributeError):
            try:
                payload = json.loads(line)
            except json.JSONDecodeError:
                continue
        if payload.get("artifact") == name and payload.get("ruling"):
            ruling = payload
    return ruling


def zombie_copies(name, keep_path):
    found = []
    stem = name + ".py"
    for root in LAYOUT.get("graveyard_roots", []):
        for hit in glob.glob(os.path.join(root, "**", stem), recursive=True):
            if os.path.abspath(hit) != os.path.abspath(keep_path):
                found.append(hit)
    return found


def examine(path):
    """Steps 1-3. Returns (report dict, exit code)."""
    identity, problem = identify(path)
    if identity is None:
        return {"step": "identify", "not_run": problem}, 2
    death, problem = find_death(path, identity)
    if death is None:
        return {"identity": identity, "step": "cause of death",
                "not_run": problem}, 2
    drift, problem = find_drift(identity, death["death_date"])
    if drift is None:
        return {"identity": identity, "death": death,
                "step": "precedent drift", "not_run": problem}, 2
    return {"identity": identity, "death": death, "drift": drift}, 0


def print_report(report):
    identity = report.get("identity")
    if identity:
        print("IDENTITY: " + identity["title"])
        print("  purpose: " + (identity["purpose"] or "(none recorded)"))
        print("  identity source: " + identity["source"])
    death = report.get("death")
    if death:
        print("CAUSE OF DEATH: " + death["cause"]
              + " (died " + str(death["death_date"]) + ")")
        print("  " + death["detail"])
    drift = report.get("drift")
    if drift is not None:
        print("PRECEDENT DRIFT: " + str(len(drift["conflicts"]))
              + " conflict(s)")
        for hit in drift["conflicts"]:
            print("  " + hit["source"] + ":" + str(hit["line"])
                  + " — " + hit["text"])
        for note in drift["notes"]:
            print("  note: " + note)
    if report.get("not_run"):
        print("NOT-RUN at " + report.get("step", "?") + ": "
              + report["not_run"])


def record_ruling(identity, ruling, reason, extra=None):
    payload = {"artifact": identity["name"], "ruling": ruling,
               "reason": reason, "date": today_stamp(),
               "tool": "resuscitate.py"}
    if extra:
        payload.update(extra)
    log_event(payload)
    return payload


def rule_dead(identity, reason, extra=None):
    """Record a STAYS DEAD ruling, announce it, and hand back the
    attempt's exit code — the one shape every death ruling takes."""
    record_ruling(identity, "STAYS DEAD", reason, extra)
    print("RULING: STAYS DEAD — " + reason)
    return 1


def attempt(path, reconsider, museum=False):
    report, code = examine(path)
    print_report(report)
    if code == 2:
        if report.get("identity"):
            record_ruling(report["identity"], "NOT-RUN",
                          report["not_run"])
        return 2
    identity = report["identity"]
    prior = past_ruling(identity["name"])
    if prior and prior["ruling"] == "STAYS DEAD" and not reconsider:
        print("REFUSED: already ruled STAYS DEAD on " + prior["date"]
              + " — " + prior["reason"])
        print("  a new attempt must cite that ruling and name new "
              "evidence (--reconsider \"<evidence>\")")
        return 1
    if reconsider:
        print("RECONSIDERED under the earlier ruling; new evidence: "
              + reconsider)
    death, drift = report["death"], report["drift"]
    if drift["conflicts"]:
        hit = drift["conflicts"][0]
        reason = ("precedent drift: " + hit["source"] + ":"
                  + str(hit["line"]) + " — " + hit["text"])
        return rule_dead(identity, reason)
    if death["cause"] == "broken":
        return rule_dead(identity, death["detail"])
    ward_dir = LAYOUT["ward_dir"]
    os.makedirs(ward_dir, exist_ok=True)
    staging = os.path.join(
        ward_dir, identity["name"] + "-" + today_stamp())
    staged = stage_copy(path, staging)
    if staged is None:
        record_ruling(identity, "NOT-RUN", "could not stage the ward copy")
        print("NOT-RUN: could not stage the ward copy")
        return 2
    checks, problem = gauntlet(staged)
    if checks is None:
        record_ruling(identity, "NOT-RUN", problem)
        print("NOT-RUN: " + problem)
        return 2
    era = death_standard_check(path)
    if era is not None:
        checks = [era] + checks
    for label, passed, detail in checks:
        print("  gauntlet " + label + ": " + ("PASS" if passed else
              "FAIL " + detail))
    standards = dual_standard_summary(era, checks)
    print("  standards: " + standards["death_date"] + " · "
          + standards["today"])
    failed = [check for check in checks if not check[1]]
    if failed:
        reason = "gauntlet: " + failed[0][0] + " — " + failed[0][2]
        return rule_dead(identity, reason, {"standards": standards})
    return promote(path, staged, identity, museum=museum,
                   standards=standards)


def dual_standard_summary(era, checks):
    """Both standards, as the ruling records them: the death-date
    verdict from the era check, today's verdict from the gauntlet
    proper (every check after the era row)."""
    if era is None:
        death_line = "death-date standard NOT-RUN (no era test on record)"
    else:
        death_line = "death-date standard " + ("PASS" if era[1] else "FAIL")
    today_rows = checks[1:] if era is not None else checks
    today_line = "today's standard " + (
        "PASS" if all(row[1] for row in today_rows) else "FAIL")
    return {"death_date": death_line, "today": today_line}


def promote(path, staged, identity, museum=False, standards=None):
    name = os.path.basename(path.rstrip("/"))
    if museum:
        home = LAYOUT["museum_dir"]
        os.makedirs(home, exist_ok=True)
        ruling, status, venue = "MUSEUM", "museum", "museum"
        verb = "placed in the museum (study only — NOT production)"
    else:
        home = LAYOUT["live_home"]
        ruling, status, venue = "REVIVED", "live", "sandbox"
        verb = "promoted to"
    destination = os.path.join(home, name)
    zombies = zombie_copies(identity["name"], path)
    if os.path.abspath(destination) == os.path.abspath(path):
        note = "already in its " + ("museum" if museum else "live") + " home"
    elif os.path.exists(destination):
        reason = ("museum" if museum else "live home") \
            + " already holds a different " + name
        return rule_dead(identity, reason, {"standards": standards})
    else:
        if os.path.isdir(staged):
            shutil.copytree(staged, destination)
        else:
            shutil.copy2(staged, destination)
        note = verb + " " + destination
    version = ("museum-" if museum else "revived-") + today_stamp()
    ledger_note = record_in_ledger(identity["name"], version, note,
                                   status=status, venue=venue)
    extra = {"version": version, "zombies_for_sealing": zombies,
             "ledger": ledger_note, "standards": standards}
    record_ruling(identity, ruling, note, extra)
    print("RULING: " + ruling + " — " + note + "; version " + version
          + " (" + ledger_note + ")")
    for zombie in zombies:
        print("  zombie copy listed for sealing: " + zombie)
    return 0


def record_in_ledger(name, version, note, status="live", venue="sandbox"):
    versions_py = LAYOUT.get("versions_py")
    if not versions_py or not os.path.isfile(versions_py):
        return "ledger NOT-RUN (versions.py not found)"
    code, out, err = run_probe(
        [sys.executable, versions_py, "add", name, version, venue,
         status, "revived by resuscitate.py: " + note], HERE)
    if code == 0:
        return "recorded in the version ledger"
    return "ledger write failed: " + (err.strip() or out.strip())[:120]


def ward_candidates():
    candidates = []
    for root in LAYOUT.get("graveyard_roots", []):
        if not os.path.isdir(root):
            continue
        for entry in sorted(os.listdir(root)):
            full = os.path.join(root, entry)
            if "__pycache__" in full or "venv" in entry:
                continue
            if os.path.isdir(full) and glob.glob(
                    os.path.join(full, "**", "*.py"), recursive=True):
                candidates.append(full)
            elif entry.endswith(".py"):
                candidates.append(full)
    return candidates


def do_ward():
    if not LAYOUT.get("root"):
        print("NOT-RUN: no city layout beside this copy — "
              "no graveyard on record here")
        return 2
    candidates = ward_candidates()
    print("GRAVEYARD CENSUS: " + str(len(candidates)) + " candidate(s)")
    for candidate in candidates:
        stem = os.path.splitext(os.path.basename(candidate.rstrip("/")))[0]
        live = ledger_live_version(stem)
        suffix = " | ledger live: " + live if live else ""
        print("  " + candidate + suffix)
    return 0


def main(arguments):
    if not arguments:
        print("NOT-RUN: usage — examine|attempt|ward (see docstring)")
        return 2
    command = arguments[0]
    if command == "ward":
        return do_ward()
    if command == "examine" and len(arguments) == 2:
        report, code = examine(arguments[1])
        print_report(report)
        return code
    if command == "attempt" and len(arguments) >= 2:
        reconsider = None
        if "--reconsider" in arguments:
            spot = arguments.index("--reconsider")
            if spot + 1 < len(arguments):
                reconsider = arguments[spot + 1]
        return attempt(arguments[1], reconsider,
                       museum="--museum" in arguments)
    print("NOT-RUN: usage — examine|attempt|ward (see docstring)")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
