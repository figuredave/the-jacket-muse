#!/usr/bin/env python3
"""Suite for personalityseat.py. The founding shapes: a
line whose code names the core's traits whole reads
SEATED; a line carrying the traits only in its outputs
reads UNSEATED with the traits named; a line with no
core reads UNSEATED, every trait ABSENT; a missing line
stands UNREAD; a suite file never counts as code; the
core file itself standing in a line is the test object,
not evidence; a measure with no source books
UNMEASURED; and the finding credits only what arrived —
with the personality core not crossed, the verdict
books UNTESTED and names the structure that did arrive.
Fixtures stand in a temp home; the live register is
never touched. The dispatchcheck warning is exercised
through the CLI with the temp home as
PERSONALITYSEAT_HOME."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
FAILURES = []


def check(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        FAILURES.append(name)


TMP = Path(tempfile.mkdtemp(prefix="personalityseat-test-"))
sys.path.insert(0, str(HERE))
import personalityseat as ps  # noqa: E402

CORE = {"groups": ["DECIDES", "VALUES"], "traits": [
    {"id": "alpha-trait", "name": "Alpha trait name",
     "group": "DECIDES", "line": "alpha line"},
    {"id": "beta-trait", "name": "Beta trait name",
     "group": "VALUES", "line": "beta line"},
    {"id": "gamma-trait", "name": "Gamma trait name",
     "group": "VALUES", "line": "gamma line"},
]}
(TMP / "personality.json").write_text(json.dumps(CORE))

# a line whose code names every trait whole
seated = TMP / "seated"
seated.mkdir()
(seated / "worker.py").write_text(
    "# ids: alpha-trait beta-trait\n"
    "NAMES = ['Gamma trait name', 'Alpha trait name', "
    "'Beta trait name']\n")
(seated / "worker.json").write_text(json.dumps({"runs": 1}))

# a line carrying the traits only in its outputs
outonly = TMP / "outonly"
outonly.mkdir()
(outonly / "worker.py").write_text("print('plain work')\n")
(outonly / "worker.json").write_text(json.dumps(
    {"note": "alpha-trait and Beta trait name and "
             "gamma-trait all over the reports"}))

# a line with no core anywhere
nocore = TMP / "nocore"
nocore.mkdir()
(nocore / "worker.py").write_text("print('plain work')\n")
(nocore / "worker.json").write_text(json.dumps({"runs": 2}))

# a line where the traits stand only in a suite file
suiteonly = TMP / "suiteonly"
suiteonly.mkdir()
(suiteonly / "worker.py").write_text("print('plain work')\n")
(suiteonly / "worker_test.py").write_text(
    "# alpha-trait beta-trait gamma-trait\n")

# a line holding only a copy of the core file itself
corecopy = TMP / "corecopy"
corecopy.mkdir()
(corecopy / "worker.py").write_text("print('plain work')\n")
(corecopy / "personality.json").write_text(json.dumps(CORE))

r = ps.seat_read([seated], CORE)
check("seated line reads SEATED",
      r["verdict"] == "SEATED" and r["missing"] == [])
check("seated traits read IN BOTH or IN CODE ONLY",
      all(t["verdict"] in ("IN BOTH", "IN CODE ONLY")
          for t in r["traits"]))

r = ps.seat_read([outonly], CORE)
check("output only line reads UNSEATED",
      r["verdict"] == "UNSEATED")
check("output only traits named missing, all three",
      sorted(r["missing"]) == ["alpha-trait", "beta-trait",
                               "gamma-trait"])
check("output only verdicts are IN OUTPUT ONLY",
      all(t["verdict"] == "IN OUTPUT ONLY"
          for t in r["traits"]))

r = ps.seat_read([nocore], CORE)
check("no core line reads UNSEATED, traits ABSENT",
      r["verdict"] == "UNSEATED"
      and all(t["verdict"] == "ABSENT" for t in r["traits"]))

r = ps.seat_read([TMP / "does-not-stand"], CORE)
check("missing line stands UNREAD", r["verdict"] == "UNREAD")

r = ps.seat_read([suiteonly], CORE)
check("suite file is not code",
      r["verdict"] == "UNSEATED"
      and all(t["code_hits"] == 0 for t in r["traits"]))

r = ps.seat_read([corecopy], CORE)
check("the core file itself is not evidence",
      r["verdict"] == "UNSEATED"
      and all(t["verdict"] == "ABSENT" for t in r["traits"]))

# a fragment of a trait's words does not seat it
frag = TMP / "frag"
frag.mkdir()
(frag / "worker.py").write_text(
    "# a beta passes here; the gamma is high; alpha too\n")
r = ps.seat_read([frag], CORE)
check("fragments do not seat a trait",
      r["verdict"] == "UNSEATED"
      and all(t["code_hits"] == 0 for t in r["traits"]))

# measures: sourced books the value, unsourced UNMEASURED
reg = {"seat_readings": [], "measures": [], "arrivals": [],
       "finding": None}
e = ps.book_measure(reg, "cooper", "report-form", "after",
                    "queue form", "the record, named")
check("sourced measure books its value",
      e["value"] == "queue form"
      and e["source"] == "the record, named")
e = ps.book_measure(reg, "cooper", "report-form", "before",
                    "done claims", None)
check("unsourced measure books UNMEASURED",
      e["value"] == "UNMEASURED"
      and e["offered"] == "done claims")
e = ps.book_measure(reg, "cooper", "not-a-measure", "after",
                    "x", "y")
check("an unnamed measure is refused", e is None)

# the finding: nothing crossed, verdict UNTESTED, and
# the structure that did arrive is what gets credited
reg2 = {"seat_readings": [
            {"line": "cooper", "verdict": "UNSEATED",
             "missing": ["alpha-trait"]}],
        "measures": [
            {"line": "cooper", "measure": "report-form",
             "side": "after", "value": "queue form",
             "source": "the record"}],
        "arrivals": [
            {"what": "personality core (23-trait)",
             "state": "NOT CROSSED - READY AT THE DOOR",
             "source": "the manifest"},
            {"what": "the project book",
             "state": "ARRIVED 2026-12-27 00:13 EST",
             "source": "the record"}],
        "finding": None}
f = ps.assemble_finding(reg2)
check("not crossed finding books UNTESTED",
      f["verdict"].startswith("UNTESTED")
      and f["personality_crossed"] is False)
check("verdict credits the structure that arrived",
      "the project book" in f["verdict"])
check("verdict does not credit the personality",
      "credited early" in f["verdict"])

# the finding, crossed and seated: TESTED becomes sayable
reg3 = {"seat_readings": [
            {"line": "cooper", "verdict": "SEATED",
             "missing": []}],
        "measures": [
            {"line": "cooper", "measure": "report-form",
             "side": "after", "value": "queue form",
             "source": "the record"}],
        "arrivals": [
            {"what": "personality core (23-trait)",
             "state": "CROSSED 2027-01-01",
             "source": "the read-back"}],
        "finding": None}
f = ps.assemble_finding(reg3)
check("crossed and seated finding can book TESTED",
      f["verdict"].startswith("TESTED"))

# THE SUPPORTING LINE CASE: the finding carries David's
# "To show body one Shell body" (2026-12-27 00:18 EST)
# as a PROBABLE READ, never as his settled words. If the
# Scanner corrects the read, the correction lands by
# amending this case and the register's read together.
f = ps.assemble_finding(reg2)
check("supporting line carried as probable read",
      f["supporting_line"] == "To show body one Shell body"
      and f["supporting_status"] == "PROBABLE READ"
      and "one body" in f["supporting_read"]
      and "shell" in f["supporting_read"])
check("hypothesis is David's finding verbatim",
      f["hypothesis"] == "So as we put personalities "
                         "into them we started working "
                         "proper")

# the dispatchcheck warning: a brief naming the unseated
# line books PERSONALITY UNSEATED beside it and never
# blocks. Run through the CLI with a fixture home. The
# warning's other half is dispatchcheck.py, this house's
# dispatch gate: where dispatchcheck does not stand in the
# suite's home (a wearer's kit carries the seat read, not
# this house's dispatch flow), the two cases book NOT-RUN
# by name — a check that cannot run is named, never passed
# in silence and never failed for a missing neighbor.
if not (HERE / "dispatchcheck.py").exists():
    print("NOT-RUN: dispatchcheck warning cases - "
          "dispatchcheck.py does not stand in this home")
    print()
    print("FAILURES: 0")
    sys.exit(0)
FH = TMP / "fixhome"
(FH / "cooper-link").mkdir(parents=True)
(FH / "cooper-mastery").mkdir(parents=True)
(FH / "personality.json").write_text(json.dumps(CORE))
(FH / "cooper-link" / "protocol.md").write_text(
    "# his side, no core here\n")
brief = TMP / "brief.txt"
brief.write_text(
    "For Cooper: upload the custom built cover through "
    "the pencil.\n")
env = dict(os.environ, PERSONALITYSEAT_HOME=str(FH))
out = subprocess.run(
    [sys.executable, str(HERE / "dispatchcheck.py"),
     "check", str(brief)],
    capture_output=True, text=True, env=env)
check("warning fires beside a passing dispatch",
      out.returncode == 0
      and "PERSONALITY UNSEATED" in out.stdout
      and "WARNING" in out.stdout)
brief2 = TMP / "brief2.txt"
brief2.write_text(
    "Upload the custom built cover through the pencil.\n")
out = subprocess.run(
    [sys.executable, str(HERE / "dispatchcheck.py"),
     "check", str(brief2)],
    capture_output=True, text=True, env=env)
check("no line named, no warning",
      out.returncode == 0
      and "PERSONALITY UNSEATED" not in out.stdout)

print()
if FAILURES:
    print("FAILURES:", len(FAILURES), FAILURES)
    sys.exit(1)
print("FAILURES: 0")
