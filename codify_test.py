#!/usr/bin/env python3
"""Tests for codify.py — the codification census, on a miniature
corpus: a tiny registry plus tiny program files in a temp home.
Proves the census verifies its own claims: a CODED entry stands
only when the cited marker is found in the cited program's source;
a missing marker demotes it, and the census exits 1 rather than
reading clean on a stale registry."""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
CODIFY = os.path.join(HERE, "codify.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def run(home, *args):
    proc = subprocess.run([sys.executable, CODIFY, *args, home],
                          capture_output=True, text=True)
    return proc.returncode, proc.stdout


def write_home(entries, programs):
    home = tempfile.mkdtemp(prefix="codify-test-")
    with open(os.path.join(home, "codify.json"), "w") as handle:
        json.dump({"entries": entries}, handle)
    for name, body in programs.items():
        with open(os.path.join(home, name), "w") as handle:
            handle.write(body)
    return home


def entry(entry_id, status, **extra):
    base = {"id": entry_id, "rule": f"rule {entry_id}",
            "source": "fixture:1", "status": status}
    base.update(extra)
    return base


def test_honest_registry_counts():
    entries = [
        entry("alpha", "coded", program="alpha.py", check="def enforce_alpha"),
        entry("beta", "partial", program="alpha.py", gap="checks X, not Y"),
        entry("gamma", "words", why="judgment"),
    ]
    home = write_home(entries, {"alpha.py": "def enforce_alpha():\n    pass\n"})
    code, out = run(home, "census")
    record("honest registry exits 0", code == 0, f"exit {code}")
    record("counts coded 1", "coded    1" in out, out.strip().splitlines()[1])
    record("counts partial 1", "partial  1" in out)
    record("counts words 1", "words    1" in out)


def test_missing_marker_demotes():
    entries = [entry("alpha", "coded", program="alpha.py",
                     check="def enforce_alpha")]
    home = write_home(entries, {"alpha.py": "def something_else():\n    pass\n"})
    code, out = run(home, "census")
    record("missing marker exits 1", code == 1, f"exit {code}")
    record("demotion named", "DEMOTED" in out and "alpha" in out)
    record("demoted counts as partial", "partial  1" in out)


def test_missing_program_demotes_partial():
    entries = [entry("beta", "partial", program="ghost.py", gap="gap")]
    home = write_home(entries, {})
    code, out = run(home, "census")
    record("missing program exits 1", code == 1)
    record("partial demoted to words", "words    1" in out)


def test_check_file_override():
    entries = [entry("delta", "coded", program="delta.py",
                     check_file="delta.json", check='"rule-id-delta"')]
    home = write_home(entries, {"delta.py": "# no marker here\n",
                                "delta.json": '{"id": "rule-id-delta"}'})
    code, out = run(home, "census")
    record("check_file override verifies", code == 0, f"exit {code}: {out}")


def test_list_and_show():
    entries = [entry("gamma", "words", why="external")]
    home = write_home(entries, {})
    code, out = run(home, "list", "words")
    record("list words shows why", code == 0 and "external" in out)
    code, out = run(home, "show", "gamma")
    record("show finds entry", code == 0 and "gamma" in out)
    code, out = run(home, "show", "nope")
    record("show missing is NOT-RUN", code == 2)


def test_missing_registry_not_run():
    home = tempfile.mkdtemp(prefix="codify-empty-")
    code, out = run(home, "census")
    record("missing registry NOT-RUN", code == 2 and "NOT-RUN" in out)


def main():
    test_honest_registry_counts()
    test_missing_marker_demotes()
    test_missing_program_demotes_partial()
    test_check_file_override()
    test_list_and_show()
    test_missing_registry_not_run()
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
