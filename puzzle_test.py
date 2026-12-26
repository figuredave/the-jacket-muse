"""Tests for THE PUZZLE (puzzle.py) on a miniature estate.

Run: python3 puzzle_test.py
Exit 0 = all checks pass, 1 = a check failed.
"""
import json
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PUZZLE = os.path.join(HERE, "puzzle.py")
FAILURES = []


def check(name, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + name +
          (f" — {detail}" if detail and not condition else ""))
    if not condition:
        FAILURES.append(name)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def ensure(*dirs):
    for folder in dirs:
        os.makedirs(folder, exist_ok=True)


def run(home, sandbox, kit, projects, *args):
    env = dict(os.environ, PUZZLE_HOME=home, PUZZLE_SANDBOX_DIR=sandbox,
               PUZZLE_KIT_DIR=kit, PUZZLE_PROJECTS_DIR=projects)
    return subprocess.run([sys.executable, PUZZLE, *args],
                          capture_output=True, text=True, env=env)


ALPHA = '''"""Alpha — the zephyr ledger quill writer."""
import json

import beta


def main():
    with open("data.json", "w") as handle:
        json.dump({"a": 1}, handle)
    return beta.read()


if __name__ == "__main__":
    main()
'''

BETA = '''"""Beta — the reader of the shared data file."""
import json


def read():
    with open("data.json") as handle:
        return json.load(handle)
'''

GAMMA = '''"""Gamma — the zephyr ledger quill orphan."""
VALUE = 1
'''

DELTA = '''"""Delta — appends line records to the shared data file."""
import json

import beta


def add(record):
    with open("data.json", "a") as handle:
        handle.write(json.dumps(record) + "\\n")
    return beta.read()
'''

ETA = '''"""Eta — writes toward the mirror without the mirror."""
import os


def push(payload):
    with open("cooper-link/sealed-package", "w") as handle:
        handle.write(payload)
'''

THETA = '''"""Theta — hung on readings, wired to the vault."""
import json

import vaultkeep


def read():
    with open("vaults.json") as handle:
        return json.load(handle)
'''

GATEKEEP = '''"""Gatekeep — keeper of the readings."""
VALUE = 1
'''

VAULTKEEP = '''"""Vaultkeep — keeper of the vault."""
VALUE = 1
'''

SPINE = {
    "vertebrae": [
        {"id": "readings", "keeper": "gatekeep.py",
         "files": ["{sandbox}/readings.json"]},
        {"id": "vault", "keeper": "vaultkeep.py",
         "files": ["{sandbox}/vaults.json"]},
    ],
    "organs": [{"program": "theta.py", "vertebra": "readings"}],
    "floating": [],
}

ADAPTER = {
    "boundaries": [
        {"id": "delta-feed",
         "side_a": "delta.py output feed",
         "side_b": "the shared data file",
         "crosses": "line records",
         "translation": "an adapter reshapes delta.py lines",
         "fields_a": ["record", "reading"],
         "homes": {"record": "record", "reading": None},
         "loss": "The reading field thins away in translation.",
         "reference": "fixture reference"},
    ]
}

INVENTORY = """# fixture inventory

| alpha.py | kit beta.py |
- delta.py — the line-record appender
- gamma.py — mentioned by the record, wired to nothing
"""


def build_estate(root):
    sandbox = os.path.join(root, "sb")
    kit = os.path.join(root, "kit")
    projects = os.path.join(root, "projects")
    write(os.path.join(sandbox, "alpha.py"), ALPHA)
    write(os.path.join(sandbox, "beta.py"), BETA)
    write(os.path.join(kit, "beta.py"), BETA)
    write(os.path.join(sandbox, "gamma.py"), GAMMA)
    write(os.path.join(sandbox, "delta.py"), DELTA)
    write(os.path.join(sandbox, "eta.py"), ETA)
    write(os.path.join(sandbox, "theta.py"), THETA)
    write(os.path.join(sandbox, "gatekeep.py"), GATEKEEP)
    write(os.path.join(sandbox, "vaultkeep.py"), VAULTKEEP)
    write(os.path.join(sandbox, "data.json"), "{}\n")
    write(os.path.join(sandbox, "readings.json"), "{}\n")
    write(os.path.join(sandbox, "vaults.json"), "{}\n")
    write(os.path.join(sandbox, "playground", "foreign.py"),
          '"""Third-party experiment."""\nVALUE = 1\n')
    write(os.path.join(sandbox, "code-inventory.md"), INVENTORY)
    write(os.path.join(sandbox, "spine.json"), json.dumps(SPINE))
    write(os.path.join(sandbox, "adapter.json"), json.dumps(ADAPTER))
    write(os.path.join(sandbox, "connections.json"),
          json.dumps({"nodes": [], "edges": [], "orphans": []}))
    write(os.path.join(sandbox, "versions.json"), json.dumps(
        [{"artifact": "alpha.py", "version": "v1", "venue": "sandbox",
          "status": "live", "evidence": "fixture"}]))
    ensure(kit, projects)
    return sandbox, kit, projects


def build_complete_estate(root):
    sandbox = os.path.join(root, "sandbox2")
    kit = os.path.join(root, "kit2")
    projects = os.path.join(root, "projects2")
    write(os.path.join(sandbox, "one.py"),
          '"""One — wired to two and to the registries."""\n'
          "import two\n"
          'FILES = ("spine.json", "adapter.json", "connections.json",\n'
          '         "versions.json")\nVALUE = two.VALUE\n')
    write(os.path.join(sandbox, "two.py"),
          '"""Two."""\nimport one\nVALUE = 1\n')
    write(os.path.join(sandbox, "code-inventory.md"),
          "# fixture\n- one.py — wired\n- two.py — wired\n")
    write(os.path.join(sandbox, "spine.json"), json.dumps(
        {"vertebrae": [], "organs": [], "floating": []}))
    write(os.path.join(sandbox, "adapter.json"),
          json.dumps({"boundaries": []}))
    write(os.path.join(sandbox, "connections.json"),
          json.dumps({"nodes": [], "edges": [], "orphans": []}))
    write(os.path.join(sandbox, "versions.json"), "[]")
    ensure(kit, projects)
    return sandbox, kit, projects


def main():
    with tempfile.TemporaryDirectory() as root:
        sandbox, kit, projects = build_estate(root)
        result = run(sandbox, sandbox, kit, projects, "check")
        out = result.stdout
        check("check exits 1 on a broken picture",
              result.returncode == 1, out)
        check("orphan found: gamma is UNPLACED",
              "UNPLACED sandbox:gamma.py" in out, out)
        check("orphan carries candidates",
              "candidate:" in out and "zephyr" in out, out)
        check("foreign piece excluded, never unplaced",
              "FOREIGN" in out and "graveyard census" in out
              and "foreign.py" not in out, out)
        check("separation crossing flagged MISPLACED (eta)",
              "MISPLACED sandbox:eta.py" in out
              and "sandbox-to-cooper-mirror" in out, out)
        check("spine-denied piece flagged MISPLACED (theta)",
              "MISPLACED sandbox:theta.py" in out
              and "readings" in out, out)
        check("verdict is CONTRADICTED while misplaced stand",
              "PICTURE: CONTRADICTED" in out, out)

        result = run(sandbox, sandbox, kit, projects, "place", "gamma.py")
        check("place prints the worklist with candidates",
              result.returncode == 0
              and "PLACEMENT WORKLIST" in result.stdout
              and "candidate:" in result.stdout, result.stdout)

        result = run(sandbox, sandbox, kit, projects, "fit", "alpha.py")
        check("a fitting piece passes edge by edge",
              result.returncode == 0
              and "FITS — every edge checked matches" in result.stdout
              and "data.json: both sides treat it as single-json"
              in result.stdout, result.stdout)

        result = run(sandbox, sandbox, kit, projects, "fit", "delta.py")
        check("a mismatching edge indicts the piece, not the neighbor",
              result.returncode == 1
              and "DOES NOT FIT" in result.stdout
              and "this piece treats it as jsonl" in result.stdout
              and "wrongly built" in result.stdout, result.stdout)
        check("a standing forcing is reported as evidence",
              "FORCING standing for this piece" in result.stdout
              and "delta-feed" in result.stdout, result.stdout)

        result = run(sandbox, sandbox, kit, projects, "fit", "gamma.py")
        check("fit on an orphan routes to UNPLACED",
              result.returncode == 1
              and "UNPLACED" in result.stdout, result.stdout)

        result = run(sandbox, sandbox, kit, projects, "fit", "nosuch.py")
        check("fit on a missing piece is NOT-RUN",
              result.returncode == 2, result.stdout)

        sandbox2, kit2, projects2 = build_complete_estate(root)
        result = run(sandbox2, sandbox2, kit2, projects2, "check")
        check("a whole estate reads COMPLETE",
              result.returncode == 0
              and "PICTURE: COMPLETE" in result.stdout, result.stdout)

        empty = os.path.join(root, "empty")
        os.makedirs(empty)
        result = run(empty, empty, kit, projects, "check")
        check("a bare folder answers NOT-RUN, never a fake picture",
              result.returncode == 2
              and "NOT-RUN" in result.stdout, result.stdout)

    print("FAILURES: " + str(len(FAILURES)))
    return 1 if FAILURES else 0


if __name__ == "__main__":
    sys.exit(main())
