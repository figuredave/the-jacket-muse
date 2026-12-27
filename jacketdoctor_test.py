#!/usr/bin/env python3
"""Suite for jacketdoctor.py — the wearer repair kit.
Checks, in fixture homes: the install check books a failed
genome organ by name; the ladder restores a broken organ
from its preserved copy in the bin and the suite passes;
a fault no rung can fix goes home as a named fault with
the trail home in the note; quarantine ends a broken
organ's form with its record whole in the bin, and safe
mode then reads the genome BROKEN by name; safe mode
reads HOLDING when the genome stands whole; the health
read shows holes as holes and names unseated readings."""

import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import jacketdoctor as doc

CHECKS = 0
FAILURES = []


def ok(cond, name):
    global CHECKS
    CHECKS += 1
    if not cond:
        FAILURES.append(name)
        print(f"FAIL {name}")


def borrow(name):
    """A fixture borrows the body's own standing organ:
    beside the suite where it stands there, else in the
    body the suite is proving itself in (the working
    directory) — at a transplant's arrival that body is
    the recipient home, where the organ stands live."""
    p = os.path.join(HERE, name)
    if not os.path.exists(p):
        p = os.path.join(os.getcwd(), name)
    return p


def write(home, name, text):
    with open(os.path.join(home, name), "w") as fh:
        fh.write(text)


def stack_entry(name, unbased=False, rests_on=None):
    return {"code": name, "file": name + ".py", "layer": 0,
            "name": name, "registers": [], "rested_on_by": [],
            "rests_on": rests_on or [], "unbased": unbased}


def base_home():
    tmp = tempfile.mkdtemp(prefix="jacketdoctor-test-")
    home = os.path.join(tmp, "home")
    os.makedirs(home)
    for f in ["bin.py", "codestacker.py"]:
        shutil.copy(borrow(f), os.path.join(home, f))
    write(home, "alpha.py", "VALUE = 'good'\n")
    write(home, "alpha_test.py",
          "import sys\nsys.exit(0)\n")
    return home


def genome_file(home, members):
    rows = {n: {"class": c, "working_dependents": 0,
                "test_dependents": 1, "layer": 0,
                "file": n + ".py"} for n, c in members.items()}
    write(home, "minigenome.json", json.dumps(
        {"rows": rows, "genome_size": len(rows),
         "classes": {}, "genome_share_of_edges": 0.5}))


VALUE_SUITE = ("import beta\n"
               "import sys\n"
               "sys.exit(0 if beta.VALUE == 'good' else 1)\n")


def main():
    # HOME 1 — install, restore, send home, health, safe mode
    home = base_home()
    genome_file(home, {"alpha": "ESSENTIAL", "beta": "QUASI-ESSENTIAL"})
    write(home, "codestack.json", json.dumps({"entries": {
        "alpha": stack_entry("alpha"),
        "beta": stack_entry("beta"),
        "gamma": stack_entry("gamma", unbased=True)}}))
    write(home, "gamma.py", "VALUE = 'leaf'\n")
    # the preserved good beta stands in the bin before install
    staging = os.path.join(home, "staging")
    os.makedirs(staging)
    write(staging, "beta.py", "VALUE = 'good'\n")
    r = subprocess.run([sys.executable, os.path.join(home, "bin.py"),
                        "put", os.path.join(staging, "beta.py"),
                        "--why", "fixture master copy of beta"],
                       capture_output=True, text=True)
    ok(r.returncode == 0, "the fixture master copy stands in the bin")
    # the living beta is the broken one
    write(home, "beta.py", "VALUE = 'broken'\n")
    write(home, "beta_test.py", VALUE_SUITE)

    rc = doc.install(home)
    reg = doc.load_reg(home)
    ok(rc == 1, "install refuses a clean bill on a failed organ")
    ok(reg["install"]["rows"]["beta"]["smoke"] == "FAIL",
       "the failed organ books by name with its state")
    ok(reg["install"]["rows"]["alpha"]["smoke"] == "PASS",
       "the sound organ books PASS")

    rc = doc.repair(home, "install:beta")
    reg = doc.load_reg(home)
    rep = reg["repairs"][-1]
    ok(rc == 0 and rep["outcome"] == "RESOLVED AT RUNG 3",
       "the ladder restores the broken organ from the bin copy")
    ok(open(os.path.join(home, "beta.py")).read() == "VALUE = 'good'\n",
       "the restored organ is the preserved copy, byte for byte")
    aside = os.path.join(home, "jacketdoctor-ward", "aside")
    ok(os.path.isdir(aside) and os.listdir(aside),
       "the broken file stands aside, booked, not vanished")

    reg = doc.load_reg(home)
    reg["trail_home"] = ("The Jacket, built by The Fixture "
                         "Keeper - the trail home: "
                         "example.invalid/keeper")
    doc.save_reg(home, reg)
    rc = doc.repair(home, "unbased:gamma")
    reg = doc.load_reg(home)
    rep = reg["repairs"][-1]
    ok(rc == 1 and rep["outcome"] == "SENT HOME AT RUNG 6",
       "a fault no rung can fix is sent home, not smoothed")
    note = open(os.path.join(home, "jacketdoctor-sendhome.md")).read()
    ok("unbased:gamma" in note and "example.invalid/keeper" in note,
       "the send-home note names the fault and carries the "
       "home's own trail home, read from its data")

    rc = doc.health(home)
    reg = doc.load_reg(home)
    ok(rc == 0, "the health read runs")
    ok("gamma" in reg["health"]["holes"]["no_suite"]["names"],
       "the health read shows the suite hole as a hole")
    ok(any(u["reading"].startswith("gamma")
           for u in reg["health"]["unseated"]),
       "the health read names the unseated reading")

    rc, verdict = doc.safe_mode(home)
    ok(rc == 0 and verdict["state"] == "HOLDING",
       "safe mode holds when the genome stands whole")

    # HOME 2 — quarantine, and safe mode reading the loss
    home2 = base_home()
    genome_file(home2, {"alpha": "ESSENTIAL", "delta": "QUASI-ESSENTIAL"})
    write(home2, "codestack.json", json.dumps({"entries": {
        "alpha": stack_entry("alpha"),
        "delta": stack_entry("delta")}}))
    write(home2, "delta.py", "VALUE = 'broken'\n")
    write(home2, "delta_test.py",
          "import delta\nimport sys\n"
          "sys.exit(0 if delta.VALUE == 'good' else 1)\n")
    rc = doc.install(home2)
    ok(rc == 1, "install books the second broken organ")
    rc = doc.repair(home2, "install:delta")
    reg2 = doc.load_reg(home2)
    rep2 = reg2["repairs"][-1]
    ok(rep2["outcome"].startswith("CONTAINED AT RUNG 4"),
       "with no preserved copy, the ladder quarantines the organ")
    ok(not os.path.exists(os.path.join(home2, "delta.py")),
       "the quarantined organ's living form ends")
    r = subprocess.run([sys.executable, os.path.join(home2, "bin.py"),
                        "find", "delta.py"],
                       capture_output=True, text=True)
    ok(r.returncode == 0 and "delta" in r.stdout,
       "the quarantined organ's record stands whole in the bin")
    rung5 = [x for x in rep2["rungs"] if x["rung"] == 5]
    ok(rung5 and "BROKEN" in rung5[0]["result"]
       and "delta" in rung5[0]["result"],
       "safe mode after quarantine names the genome's loss plainly")

    # THE BLANK CHECK — David's ruling, 2026-12-27 00:29 EST:
    # there's no such thing as a blank wearable jacket.
    fixture_core = {"about": "fixture personality core",
                    "traits": [
                        {"id": "fixture-holds-the-line",
                         "name": "Fixture Holds The Line"},
                        {"id": "fixture-names-the-source",
                         "name": "Fixture Names The Source"}]}
    trait_words = ("fixture-holds-the-line Fixture Holds The Line "
                   "fixture-names-the-source "
                   "Fixture Names The Source")

    # HOME 3 — no personality core stands at all
    home3 = base_home()
    genome_file(home3, {"alpha": "ESSENTIAL"})
    write(home3, "codestack.json", json.dumps({"entries": {
        "alpha": stack_entry("alpha")}}))
    blank3 = doc.blank_check(home3)
    ok(blank3["state"] == "NOT A JACKET" and blank3["seat"] == "EMPTY",
       "a house with no personality core books NOT A JACKET")
    book3 = doc.fault_book(home3)
    ok(book3 and book3[0]["fault"] == "blank-jacket",
       "the blank fault stands first in the fault book, ahead "
       "of every organ fault")
    rc = doc.health(home3)
    reg3 = doc.load_reg(home3)
    ok(reg3["health"]["blank_check"]["state"] == "NOT A JACKET",
       "the health read books the blank check at its head")
    rc = doc.repair(home3, "blank-jacket")
    reg3 = doc.load_reg(home3)
    ok(rc == 1 and reg3["repairs"][-1]["outcome"]
       == "SENT HOME AT RUNG 6",
       "the doctor cannot seat a personality; the blank fault "
       "walks the ladder home")

    # HOME 4 — the personality stands as words only
    home4 = base_home()
    genome_file(home4, {"alpha": "ESSENTIAL"})
    write(home4, "codestack.json", json.dumps({"entries": {
        "alpha": stack_entry("alpha")}}))
    write(home4, "personality.json", json.dumps(fixture_core))
    for f in ["personalityseat.py", "traitseat.py"]:
        shutil.copy(borrow(f), os.path.join(home4, f))
    write(home4, "wearer-notes.md", trait_words + "\n")
    blank4 = doc.blank_check(home4)
    ok(blank4["state"] == "NOT A JACKET"
       and blank4["seat"] == "OUTPUT ONLY",
       "a personality present as words, in no code, books "
       "NOT A JACKET the same")
    ok(sorted(blank4["output_only"]) == ["fixture-holds-the-line",
                                         "fixture-names-the-source"],
       "the output-only traits are named by the blank check")

    # HOME 5 — the personality stands seated in code
    home5 = base_home()
    genome_file(home5, {"alpha": "ESSENTIAL"})
    write(home5, "codestack.json", json.dumps({"entries": {
        "alpha": stack_entry("alpha")}}))
    write(home5, "personality.json", json.dumps(fixture_core))
    for f in ["personalityseat.py", "traitseat.py"]:
        shutil.copy(borrow(f), os.path.join(home5, f))
    write(home5, "wearer.py", "TRAITS = " + repr(trait_words) + "\n")
    blank5 = doc.blank_check(home5)
    ok(blank5["state"] == "SEATED",
       "a personality seated in the house's code passes the "
       "blank check")
    ok(all(f["fault"] != "blank-jacket"
           for f in doc.fault_book(home5)),
       "no blank fault stands in a seated house's fault book")

    print(f"CHECKS: {CHECKS}, FAILURES: {len(FAILURES)}")
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
