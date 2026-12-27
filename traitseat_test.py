#!/usr/bin/env python3
"""Suite for traitseat.py. The founding shapes: a trait
seated in a citizen's code only, a trait showing in its
outputs only (the misread ward shape), a trait in both,
a trait absent, a missing citizen standing UNREAD, and
the citizen's own suite file never counting as its code.
Fixtures stand in a temp home; the live sandbox register
is never touched."""
import json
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


TMP = Path(tempfile.mkdtemp(prefix="traitseat-test-"))
sys.path.insert(0, str(HERE))
import traitseat  # noqa: E402

# citizen one: the trait lives in its code, never in outputs
(TMP / "alpha.py").write_text(
    "# alpha\nOWL_MARKER = True\nprint('alpha runs')\n")
(TMP / "alpha.json").write_text(json.dumps({"runs": 3, "notes": "plain"}))

# citizen two: nothing in the code, the trait in its outputs
(TMP / "beta.py").write_text("# beta\nprint('beta runs')\n")
(TMP / "beta.json").write_text(json.dumps({"finding": "an owl_marker surfaced"}))
(TMP / "beta-findings.jsonl").write_text('{"note": "owl_marker again"}\n')

# citizen three: both seats carry it
(TMP / "gamma.py").write_text("# gamma\nX = 'owl_marker'\n")
(TMP / "gamma.json").write_text(json.dumps({"saw": "owl_marker"}))

# citizen four: neither seat carries it
(TMP / "delta.py").write_text("# delta\nprint('delta')\n")
(TMP / "delta.json").write_text(json.dumps({"saw": "nothing"}))

# citizen five: the marker stands only in its suite file
(TMP / "epsilon.py").write_text("# epsilon\nprint('epsilon')\n")
(TMP / "epsilon_test.py").write_text("# tests owl_marker handling\n")

M = ["owl_marker"]

r = traitseat.seat(TMP, "alpha", "owl-love", M)
check("code only verdict", r["verdict"] == "IN CODE ONLY" and r["code_hits"] >= 1
      and r["output_hits"] == 0)

r = traitseat.seat(TMP, "beta", "owl-love", M)
check("output only verdict", r["verdict"] == "IN OUTPUT ONLY"
      and r["output_hits"] >= 2 and r["code_hits"] == 0)
check("output evidence names the file",
      any("beta" in e for e in r["output_evidence"]))

r = traitseat.seat(TMP, "gamma", "owl-love", M)
check("both verdict", r["verdict"] == "IN BOTH")

r = traitseat.seat(TMP, "delta", "owl-love", M)
check("absent verdict", r["verdict"] == "ABSENT"
      and r["code_hits"] == 0 and r["output_hits"] == 0)

r = traitseat.seat(TMP, "ghost", "owl-love", M)
check("missing citizen UNREAD", r["verdict"] == "UNREAD")

r = traitseat.seat(TMP, "epsilon", "owl-love", M)
check("suite file is not code", r["verdict"] == "ABSENT"
      and r["code_hits"] == 0)

# the CLI books the reading in the temp home register
out = subprocess.run(
    [sys.executable, str(HERE / "traitseat.py"), "seat", "beta",
     "owl-love", "owl_marker", "--home", str(TMP)],
    capture_output=True, text=True)
check("cli seat runs", out.returncode == 0 and "IN OUTPUT ONLY" in out.stdout)
reg = json.loads((TMP / "traitseat.json").read_text())
check("register booked the reading",
      len(reg["readings"]) == 1
      and reg["readings"][0]["citizen"] == "beta")

out = subprocess.run(
    [sys.executable, str(HERE / "traitseat.py"), "list",
     "--home", str(TMP)],
    capture_output=True, text=True)
check("cli list reads back", out.returncode == 0 and "readings: 1" in out.stdout)

print()
if FAILURES:
    print("FAILURES:", len(FAILURES), FAILURES)
    sys.exit(1)
print("FAILURES: 0")
