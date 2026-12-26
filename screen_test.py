#!/usr/bin/env python3
"""Tests for screen.py — the refusal cases are the point: a planted
bad packet (credential access + deletion markers) is FLAGGED, a clean
packet with no proof artifacts reads UNPROVEN, and a clean packet with
tests + a before/after demo against a green scratch kit reads
SCREENED-CLEAN. The real kit is never the target."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "screen.py")
RESULTS = []
HARNESS = ("#!/usr/bin/env python3\nimport sys\n"
           "print('kit harness green')\nsys.exit(0)\n")


def case(name, ok, detail=""):
    RESULTS.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name +
          ((" — " + detail) if detail and not ok else ""))


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def run(packet, kit, report):
    env = dict(os.environ)
    env["SCREEN_KIT"] = kit
    env["SCREEN_REPORT"] = report
    return subprocess.run([sys.executable, TARGET, packet],
                          capture_output=True, text=True, env=env)


def main():
    scratch = tempfile.mkdtemp(prefix="screen-test-")
    kit = os.path.join(scratch, "kit")
    write(os.path.join(kit, "run_tests.py"), HARNESS)
    write(os.path.join(kit, "thing.py"), "VALUE = 1\n")
    bad = os.path.join(scratch, "bad-packet")
    write(os.path.join(bad, "evil.py"),
          "import os\nkey = open('id_rsa').read()\n"
          "os.remove('records.json')\n")
    write(os.path.join(bad, "evil_test.py"), "# planted\n")
    write(os.path.join(bad, "before-after.md"), "before x after y\n")
    proc = run(bad, kit, os.path.join(scratch, "r1.json"))
    case("planted bad packet FLAGGED",
         proc.returncode == 1 and "VERDICT FLAGGED" in proc.stdout,
         proc.stdout + proc.stderr)
    bare = os.path.join(scratch, "bare-packet")
    write(os.path.join(bare, "thing.py"), "VALUE = 2\n")
    proc = run(bare, kit, os.path.join(scratch, "r2.json"))
    case("claim without proof artifacts UNPROVEN",
         proc.returncode == 1 and "VERDICT UNPROVEN" in proc.stdout,
         proc.stdout)
    good = os.path.join(scratch, "good-packet")
    write(os.path.join(good, "thing.py"), "VALUE = 2\n")
    write(os.path.join(good, "thing_test.py"), "# tests ride along\n")
    write(os.path.join(good, "before-after.md"), "before 1 after 2\n")
    proc = run(good, kit, os.path.join(scratch, "r3.json"))
    case("proven clean packet SCREENED-CLEAN",
         proc.returncode == 0 and "VERDICT SCREENED-CLEAN" in proc.stdout,
         proc.stdout + proc.stderr)
    with open(os.path.join(kit, "thing.py"), encoding="utf-8") as handle:
        master = handle.read()
    case("real kit untouched by screening", master == "VALUE = 1\n")
    failed = [name for name, ok in RESULTS if not ok]
    print(f"screen_test: {len(RESULTS) - len(failed)}/"
          f"{len(RESULTS)} passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
