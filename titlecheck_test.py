#!/usr/bin/env python3
"""Tests for titlecheck.py — fixture titles only."""
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "titlecheck.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def run(*args):
    proc = subprocess.run([sys.executable, TOOL, *args],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout


def main():
    code, _ = run("check", '"Tie-Dye Chica" Custom Action Figure '
                           'Showcase')
    record("clean title passes", code == 0, f"exit {code}")
    code, out = run("check", 'Tie-Dye Chica Custom Action Figure')
    record("unquoted front fails", code == 1 and "front" in out)
    code, out = run("check", '"Tie-Dye Chica" Unboxing And Review')
    record("unboxing fails", code == 1 and "unboxing" in out)
    code, out = run("check", '"Tie-Dye Chica" custom action figure')
    record("lowercase fails Title Case", code == 1 and
           "Title Case" in out)
    code, out = run("check", '"Tie-Dye Chica" The "Best" Figure')
    record("casual quotes fail", code == 1 and "quotation" in out)
    code, out = run("check", "--ai", '"Mashup Creature" Custom '
                                   'Figure Showcase')
    record("AI without tail label fails", code == 1 and
           "AI label" in out)
    code, _ = run("check", "--ai", '"Mashup Creature" Custom Figure '
                                 'Showcase | AI Concept')
    record("AI with tail label passes", code == 0)
    code, out = run("check", '"Real Figure" Showcase | AI Custom')
    record("real labeled AI fails", code == 1)
    code, out = run("check", "--mashup", '"Franken Kong" Custom '
                                         'Figure Showcase')
    record("mashup without tail word fails", code == 1 and
           "Mashup" in out)
    code, _ = run("check", "--mashup", '"Franken Kong" Custom '
                                       'Figure Mashup Showcase')
    record("mashup with tail word passes", code == 0)
    code, out = run("check", "--sandbox", '"Tie-Dye Chica" Custom '
                                          'Figure Showcase')
    record("sandbox naming missing fails", code == 1 and
           "Linux sandbox" in out)
    code, _ = run("check", "--sandbox", '"Tie-Dye Chica" Custom '
                                        'Figure Showcase | Linux '
                                        'Sandbox Build')
    record("sandbox naming present passes", code == 0)
    code, _ = run("bogus")
    record("usage is NOT-RUN", code == 2)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
