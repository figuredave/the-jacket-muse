#!/usr/bin/env python3
"""WORDS-INTO-CODE TESTS — prove the translator's promises:
a layered statement becomes a brief with every house section; a
metaphor-only statement still yields its mechanism; a single-layer
statement is refused with NO BUILD and stages nothing; a brief cites
a real precedent when one exists and says "none found" when none
does; the proposed name follows the naming law (his name first, the
field's technical term as subtitle). And the as-of promises (the
2026-12-25 fix): a program recorded after the moment does not
count; a citizen on record at the moment with its leg unevidenced
judges EXTENSION, with the postdating records named; a same-day
day-only record proves nothing at a timed moment (hour
unprovable), while a bare date judges the day at its end; undated
registry lines are excluded from as-of judgments and named. All
sources are fixtures in a temp home — the real registries are
never touched; each test gets a fresh staging folder inside the
shared fixture home.
Run: python3 wordcode_test.py — exit 0 only if every check passes.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORDCODE = os.path.join(HERE, "wordcode.py")
ZOMBIE_STATEMENT = ("The zombies in the graveyard turned the code "
                    "finders let them eat")

failures = []
run_counter = [0]


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def build_home(folder):
    """A miniature home: two law lines, one graph, two diary failure
    lines, one program on the shelf (magnet.py), a stub inventory —
    plus the dated corpus for the as-of tests: a ledger (magnet
    recorded 2026-12-25, the medic 2026-12-20), an inventory section
    dated 2026-12-03 carrying the medic's row, and a day file whose
    entries are timed to the minute (the magnet ordered 08:15, the
    medic ordered 09:30, the magnet delivered 19:20)."""
    home = {"patterns": write_file(folder, "patterns.md",
              "# PATTERNS\n"
              "- VERIFY AT SOURCE: every claim re-derives at the source; "
              "a zombie copy in the graveyard is verified against its "
              "live successor before any ruling.\n"
              "- FIX YOURSELF: self-repair is a standing duty; find the "
              "gap and close it, unbreakable by anyone.\n"),
            "memory": write_file(folder, "MEMORY.md",
              "# MEMORY\n- The gate refuses unverified posts.\n"),
            "connections": write_file(folder, "connections.json",
              json.dumps({"summary": {"mechanisms_ranked": [
                  {"mechanism": "verify-at-source", "nodes": 34}]},
                  "edges": [], "nodes": [], "orphans": []})),
            "inventory": write_file(folder, "code-inventory.md",
              "# INVENTORY\n"
              "| magnet.py — the pattern engine |\n"
              "## (x) OLD WORK — built 2026-12-03 night\n"
              "| medic.py — the self-healing runbook executor |\n"),
            "diary": write_file(folder, "exit-handover.md",
              "# DIARY\n"
              "3. An unverified species ID was published from a file "
              "name; the transcript was never read.\n"
              "20. Reporting progress before running his checks — "
              "\"don't trust you\" is the root failure.\n"),
            "versions": write_file(folder, "versions.json",
              json.dumps([
                  {"artifact": "magnet.py", "version": "v1",
                   "venue": "sandbox", "date": "2026-12-25",
                   "status": "live", "evidence": "fixture"},
                  {"artifact": "medic.py", "version": "v1",
                   "venue": "sandbox", "date": "2026-12-20",
                   "status": "live", "evidence": "fixture"}]))}
    programs = os.path.join(folder, "programs")
    os.makedirs(programs)
    write_file(programs, "magnet.py", "# fixture program\n")
    home["programs"] = programs
    daydir = os.path.join(folder, "daydir")
    os.makedirs(daydir)
    write_file(daydir, "2026-12-05.md",
               "- [decision] THE MAGNET (David, 2026-12-05 08:15): "
               "the magnet is ordered and building under the crew.\n"
               "- [event] THE MEDIC (David, 2026-12-05 09:30): "
               "the medic is ordered and building.\n"
               "- [event] MAGNET DELIVERED (2026-12-05 19:20): "
               "the magnet stands.\n")
    home["daydir"] = daydir
    home["folder"] = folder
    return home


def run_wordcode(home, mode, statement, *extra):
    run_counter[0] += 1
    staging = os.path.join(home["folder"], f"staging-{run_counter[0]}")
    env = dict(os.environ)
    env["WORDCODE_PATTERNS"] = home["patterns"]
    env["WORDCODE_MEMORY"] = home["memory"]
    env["WORDCODE_CONNECTIONS"] = home["connections"]
    env["WORDCODE_INVENTORY"] = home["inventory"]
    env["WORDCODE_DIARY"] = home["diary"]
    env["WORDCODE_PROGRAMS"] = home["programs"]
    env["WORDCODE_STAGING"] = staging
    env["WORDCODE_VERSIONS"] = home["versions"]
    env["WORDCODE_DAYDIR"] = home["daydir"]
    result = subprocess.run(
        [sys.executable, WORDCODE, mode, statement, *extra],
        capture_output=True, text=True, env=env)
    staged = sorted(os.listdir(staging)) if os.path.isdir(staging) else []
    return result.returncode, result.stdout, staged


def test_layered_statement_becomes_full_brief(home):
    code, out, staged = run_wordcode(home, "brief", ZOMBIE_STATEMENT)
    sections = ["# BUILD BRIEF", "## THE JOB", "## LAYERS",
                "## MECHANISM VERDICT", "## LAWS IT ANSWERS TO",
                "## DESIGN POINTS", "## TESTS IT MUST PASS",
                "## NEVER", "## STAGING"]
    missing = [name for name in sections if name not in out]
    check("layered statement -> brief with all sections",
          code == 0 and not missing,
          f"exit {code}; missing sections: {missing or 'none'}")
    check("the brief is staged as a file",
          len(staged) == 1 and staged[0].endswith("-brief.md"),
          f"staging holds: {staged}")


def test_metaphor_only_names_its_mechanism(home):
    code, out, _staged = run_wordcode(
        home, "trace", "The graveyard keeps every dead copy we ever made")
    named = "census of dead and superseded copies" in out
    check("metaphor-only statement -> mechanism named",
          code == 0 and named,
          "the graveyard's mechanism (the census of dead copies) is named in the trace")


def test_single_layer_is_refused(home):
    statement = ("Actually some of my very first videos from 4 years "
                 "ago have tags that's about it")
    code, out, staged = run_wordcode(home, "brief", statement)
    check("single-layer statement -> NO BUILD",
          code == 1 and "NO BUILD" in out,
          f"exit {code}; reading shown: {'NO BUILD' in out}")
    check("a refusal stages nothing", staged == [],
          f"staging holds: {staged}")


def test_brief_cites_precedent_or_reports_none(home):
    _code, out, _staged = run_wordcode(home, "brief", ZOMBIE_STATEMENT)
    cited = "patterns.md:2" in out or "patterns.md:3" in out
    check("brief cites a real precedent when one exists", cited,
          "the fixture law line's reference appears in LAWS")
    _code, out, _staged = run_wordcode(
        home, "brief", "Fix the quantum flux capacitor before lunch")
    check("brief with no matching law reports none found",
          "none found" in out,
          "no authority is invented for an unmatched statement")


def test_name_follows_the_naming_law(home):
    _code, out, _staged = run_wordcode(home, "brief", ZOMBIE_STATEMENT)
    lines = out.splitlines()
    headline = lines[0] if lines else ""
    subtitle = lines[1] if len(lines) > 1 else ""
    check("name law: his name first, technical term as subtitle",
          headline.startswith("# BUILD BRIEF — The ")
          and subtitle.startswith("*Technical name: ")
          and subtitle.endswith(".*"),
          f"headline: {headline!r}; subtitle: {subtitle!r}")


def test_trace_shows_every_stage(home):
    _code, out, _staged = run_wordcode(home, "trace", "Fix your self")
    stages = ["STAGE 1 — LAYERS", "STAGE 2 — MECHANISM",
              "STAGE 3 — NAME", "STAGE 4 — BRIEF"]
    missing = [name for name in stages if name not in out]
    check("trace shows each pipeline stage", not missing,
          f"missing stages: {missing or 'none'}")


def test_asof_extension_from_dayfile(home):
    code, out, _staged = run_wordcode(
        home, "brief", ZOMBIE_STATEMENT, "--as-of", "2026-12-05 12:00")
    check("as-of: citizen on record, leg unevidenced -> EXTENSION",
          code == 0 and "EXTENSION" in out and "magnet.py" in out,
          "the day-file entry timed 08:15 puts the magnet on record "
          "at noon; no dated job description is in force, so the "
          "graveyard leg judges EXTENSION, not EXISTING")
    check("as-of: the postdating record is named as excluded",
          "postdates the moment" in out,
          "the 19:20 delivery entry is named in the AS-OF exclusions")
    check("as-of: the brief prints its AS-OF section and moment",
          "## AS-OF" in out and "as of 2026-12-05 12:00" in out,
          "the brief states the moment it judged against")


def test_asof_trace_shows_the_judgment(home):
    _code, out, _staged = run_wordcode(
        home, "trace", ZOMBIE_STATEMENT, "--as-of", "2026-12-05 12:00")
    check("trace shows the as-of judgment",
          "AS-OF: judged against 2026-12-05 12:00" in out,
          "stage 2 reports the moment and the exclusion count")


def test_asof_later_record_does_not_count(home):
    code, out, _staged = run_wordcode(
        home, "brief", "The medic will see you now",
        "--as-of", "2026-12-01")
    check("as-of: a program recorded after the moment does not count",
          code == 0 and "NEW —" in out and "after the moment" in out,
          "the medic's inventory row (2026-12-03) and ledger record "
          "(2026-12-20) both postdate 2026-12-01, so nothing carries "
          "it at the moment and both are named as excluded")


def test_asof_same_day_hour_unprovable(home):
    code, out, _staged = run_wordcode(
        home, "brief", "The medic will see you now",
        "--as-of", "2026-12-03 12:00")
    check("as-of: a same-day day-only record proves nothing timed",
          code == 0 and "NEW —" in out and "hour unprovable" in out,
          "the inventory row is dated 2026-12-03 (day only); at a "
          "timed moment that day it is excluded and named, so the "
          "verdict is NEW")


def test_asof_bare_date_counts_the_day(home):
    code, out, _staged = run_wordcode(
        home, "brief", "The medic will see you now",
        "--as-of", "2026-12-03")
    check("as-of: a bare date judges the record at the day's end",
          code == 0 and "EXISTING" in out,
          "the same 2026-12-03 inventory row counts when the moment "
          "is the day itself, judged at its end")


def test_asof_undated_registry_excluded_and_named(home):
    code, out, _staged = run_wordcode(
        home, "brief", "Fix your self", "--as-of", "2026-12-05 12:00")
    check("as-of: an undated registry entry cannot carry a verdict",
          code == 0 and "NEW —" in out,
          "the fixture FIX YOURSELF line is undated, so at the "
          "moment nothing dated carries the statement")
    check("as-of: undated lines are excluded and named",
          "Undated, excluded" in out and "patterns.md" in out,
          "the AS-OF section counts the undated lines by source")


def main():
    with tempfile.TemporaryDirectory() as folder:
        home = build_home(folder)
        test_layered_statement_becomes_full_brief(home)
        test_metaphor_only_names_its_mechanism(home)
        test_single_layer_is_refused(home)
        test_brief_cites_precedent_or_reports_none(home)
        test_name_follows_the_naming_law(home)
        test_trace_shows_every_stage(home)
        test_asof_extension_from_dayfile(home)
        test_asof_trace_shows_the_judgment(home)
        test_asof_later_record_does_not_count(home)
        test_asof_same_day_hour_unprovable(home)
        test_asof_bare_date_counts_the_day(home)
        test_asof_undated_registry_excluded_and_named(home)
    total = 18
    passed = total - len(failures)
    print(f"wordcode tests: {passed}/{total} checks green"
          if not failures else f"wordcode tests: FAILURES {failures}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
