#!/home/hatch/workspace/tools/venv/bin/python
"""Suite for codestacker.py — THE CODE STACKER: the stack
is built from evidence in each code's own source (sibling
imports, subprocess calls by name, standing registers
named); a code with no evidenced base stands UNBASED,
never floating unmarked; the hold check barks CYCLE,
BASE-GONE and UNSTACKED by name; the stacking verb seats
a new code on its base and refuses a seat that would
close a cycle, writing nothing."""
import json
import os
import pathlib
import sys
import tempfile

SB = pathlib.Path(__file__).parent
tmp = pathlib.Path(tempfile.mkdtemp())
os.environ["CODESTACK_DIR"] = str(tmp)
os.environ["CODESTACK_FILE"] = str(tmp / "codestack.json")
os.environ["CODESTACK_NAMES"] = str(tmp / "no-names.md")
sys.path.insert(0, str(SB))
import codestacker as cs

fails = []


def expect(name, cond):
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        fails.append(name)


def write(name, text):
    (tmp / name).write_text(text)


write("reg.json", "{}\n")
write("base.py", 'import json\nREG = "reg.json"\n')
write("mid.py", "import base\n")
write("caller.py",
      "import subprocess\nsubprocess.run(['python3', 'mid.py'])\n")
write("floater.py", "import json\nprint(json.dumps({}))\n")
write("ringa.py", "import ringb\n")
write("ringb.py", "import ringa\n")
write("codify.json", json.dumps({"entries": [
    {"id": "ghost", "program": "ghost.py", "status": "coded"}]}))

rc = cs.run_build(tmp)
reg = cs.load_register(tmp)
entries = reg["entries"]
expect("build seats every code standing in the home",
       rc == 0 and set(entries) == {"base", "mid", "caller",
                                    "floater", "ringa", "ringb"})
expect("a register alone is a base, layer 0, not UNBASED",
       entries["base"]["registers"] == ["reg.json"]
       and entries["base"]["unbased"] is False
       and entries["base"]["layer"] == 0)
expect("an import is a base, one layer up",
       entries["mid"]["rests_on"] == ["base"]
       and entries["mid"]["layer"] == 1
       and entries["base"]["rested_on_by"] == ["mid"])
expect("a subprocess call by name is a base",
       entries["caller"]["rests_on"] == ["mid"])
expect("a code with no evidenced base stands UNBASED",
       entries["floater"]["unbased"] is True
       and entries["floater"]["rests_on"] == [])
_, cycles = cs.compute_layers(entries)
expect("the ring stands named as a cycle",
       any(set(c) == {"ringa", "ringb"} for c in cycles))

barks = cs.hold_barks(tmp, reg)
expect("the hold check barks the cycle by name",
       any(b.startswith("CYCLE:") and "ringa" in b for b in barks))
expect("the hold check barks a census code with no seat UNSTACKED",
       any(b.startswith("UNSTACKED:") and "ghost.py" in b for b in barks))
expect("the hold check does not bark a seated base",
       not any("BASE-GONE" in b for b in barks))

write("newcode.py", "import base\n")
rc = cs.run_stack(tmp, "newcode.py")
reg = cs.load_register(tmp)
expect("the stacking verb seats a new code on its base",
       rc == 0 and reg["entries"]["newcode"]["rests_on"] == ["base"]
       and "newcode" in reg["entries"]["base"]["rested_on_by"])

tmp2 = pathlib.Path(tempfile.mkdtemp())
(tmp2 / "a.py").write_text("import b\n")
(tmp2 / "b.py").write_text("import json\n")
os.environ["CODESTACK_DIR"] = str(tmp2)
os.environ["CODESTACK_FILE"] = str(tmp2 / "codestack.json")
cs.run_build(tmp2)
(tmp2 / "b.py").write_text("import a\n")
rc = cs.run_stack(tmp2, "b.py")
reg2 = cs.load_register(tmp2)
expect("a seat that would close a cycle is refused, nothing written",
       rc == 1 and reg2["entries"]["b"]["rests_on"] == [])

tmp3 = pathlib.Path(tempfile.mkdtemp())
(tmp3 / "one.py").write_text('REG = "r.json"\n')
(tmp3 / "r.json").write_text("{}\n")
(tmp3 / "two.py").write_text("import one\n")
os.environ["CODESTACK_DIR"] = str(tmp3)
os.environ["CODESTACK_FILE"] = str(tmp3 / "codestack.json")
cs.run_build(tmp3)
expect("a clean stack holds with no barks",
       cs.run_check(tmp3) == 0)
expect("the picture reads without error",
       cs.run_read(tmp3, False) == 0)
os.environ["CODESTACK_FILE"] = str(tmp / "no-stack.json")
expect("a missing stack answers NOT-RUN, never an invented one",
       cs.run_check(tmp) == 2)

print("FAILURES:", len(fails))
sys.exit(1 if fails else 0)
