#!/usr/bin/env python3
"""Tests for desccheck.py — fixture descriptions in temp files."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "desccheck.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def run(text, *flags):
    handle, path = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(handle, "w") as file:
        file.write(text)
    proc = subprocess.run([sys.executable, TOOL, "check", *flags, path],
                          capture_output=True, text=True)
    os.unlink(path)
    return proc.returncode, proc.stdout


GOOD = ("Tie-Dye Chica is a custom action figure showcase.\n"
        "The figure moves to epic music in this vibe review.\n\n"
        "#custom #actionfigures #toys\n")


def main():
    code, _ = run(GOOD)
    record("clean description passes", code == 0, f"exit {code}")
    code, out = run("#custom #toys\nFigure info follows.\n")
    record("hashtags on top fail", code == 1 and "top" in out)
    code, out = run("Figure info here.\n#earlytag\nMore prose.\n\n"
                    "#bottom\n")
    record("hashtag mid-text fails", code == 1 and "bottom" in out)
    code, out = run("Figure info.\nSee https://example.com/x\n")
    record("link fails", code == 1 and "link" in out)
    code, out = run("Figure info.\nPlease subscribe for more.\n")
    record("subscribe ask fails", code == 1 and "subscribe" in out)
    code, out = run(GOOD, "--ai")
    record("AI without top disclosure fails", code == 1 and
           "disclosure" in out)
    ai_text = "AI Concept: a generated creature showcase.\n\n#ai\n"
    code, _ = run(ai_text, "--ai")
    record("AI with top disclosure passes", code == 0)
    code, out = run(ai_text)
    record("real carrying AI label fails", code == 1)
    code, out = run(GOOD, "--sandbox")
    record("sandbox naming missing fails", code == 1 and
           "Linux sandbox" in out)
    sandbox_text = GOOD.replace("vibe review.",
                                "vibe review from the Linux sandbox.")
    code, _ = run(sandbox_text, "--sandbox")
    record("sandbox naming present passes", code == 0)
    affiliate = ("Figure info.\nAffiliate link: the figure on the "
                 "shelf https://example.com/item\n")
    code, _ = run(affiliate, "--affiliate")
    record("declared affiliate line passes", code == 0)
    code, _ = run(affiliate)
    record("undeclared link fails", code == 1)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
