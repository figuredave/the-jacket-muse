#!/usr/bin/env python3
"""Suite for universal_check.py — THE UNIVERSAL CHECKER.

Fixtures are copies of the real package in scratch dirs, tampered
one way at a time, so each drift class is proven against the real
46 genes: a changed word in the document, a dropped gene in the
twin, a swapped order, a wrong perimeters list, and a missing
file. The untampered real package must read AGREE.
"""
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import universal_check as uc  # noqa: E402

REAL_PACKAGE = uc.DEFAULT_PACKAGE
GENOME = uc.DEFAULT_GENOME
RESULTS = []
FIXTURE_SEQ = [0]


def record(name, ok, detail=""):
    RESULTS.append((name, ok))
    print("%s: %s%s" % ("ok" if ok else "FAIL", name,
                        (" — " + detail) if detail else ""))


def fresh_package(tmp):
    FIXTURE_SEQ[0] += 1
    pkg = pathlib.Path(tmp) / ("universal-%d" % FIXTURE_SEQ[0])
    pkg.mkdir()
    for name in ("UNIVERSAL.md", "universal.json"):
        shutil.copy(REAL_PACKAGE / name, pkg / name)
    return pkg


def tamper_document(tmp, transform):
    """A fresh package whose UNIVERSAL.md text passed transform."""
    pkg = fresh_package(tmp)
    doc_path = pkg / "UNIVERSAL.md"
    text = doc_path.read_text(encoding="utf-8")
    doc_path.write_text(transform(text), encoding="utf-8")
    return pkg


def tamper_twin(tmp, transform):
    """A fresh package whose universal.json data passed transform."""
    pkg = fresh_package(tmp)
    twin_path = pkg / "universal.json"
    twin = json.loads(twin_path.read_text(encoding="utf-8"))
    twin_path.write_text(json.dumps(transform(twin)),
                         encoding="utf-8")
    return pkg


def swap_first_gene_rows(text):
    lines = text.splitlines()
    rows = [i for i, line in enumerate(lines)
            if uc.ROW.match(line.strip())]
    lines[rows[0]], lines[rows[1]] = lines[rows[1]], lines[rows[0]]
    return "\n".join(lines) + "\n"


def run_cli(package):
    proc = subprocess.run(
        [sys.executable, str(HERE / "universal_check.py"),
         str(package), "--genome", str(GENOME)],
        capture_output=True, text=True)
    return proc.returncode, proc.stdout


def main():
    # 1. The real package agrees, at function level and CLI level.
    code, lines = uc.check(REAL_PACKAGE, GENOME)
    record("real package AGREE (function)", code == 0,
           lines[-1] if lines else "")
    code, out = run_cli(REAL_PACKAGE)
    record("real package AGREE (CLI exit 0)",
           code == 0 and "UNIVERSAL CHECK: AGREE" in out)

    with tempfile.TemporaryDirectory() as tmp:
        # 2. One word changed in the document's gene table.
        pkg = tamper_document(
            tmp, lambda text: text.replace(
                "Immediate Halt on \"stop\".",
                "Immediate Halt on \"halt\".", 1))
        code, lines = uc.check(pkg, GENOME)
        record("tampered instruction -> DRIFT naming the gene",
               code == 1 and any("p01-immediate-halt" in line
                                 for line in lines))

        # 3. A gene dropped from the twin.
        pkg = tamper_twin(
            tmp, lambda twin: {**twin,
                               "genes": twin["genes"][:-1]})
        code, lines = uc.check(pkg, GENOME)
        record("dropped gene in twin -> DRIFT (count)",
               code == 1 and any("gene count" in line
                                 for line in lines))

        # 4. Two gene rows swapped in the document.
        pkg = tamper_document(tmp, swap_first_gene_rows)
        code, lines = uc.check(pkg, GENOME)
        record("swapped gene order -> DRIFT",
               code == 1 and len(lines) > 1)

        # 5. The perimeters list tampered in the twin.
        pkg = tamper_twin(
            tmp, lambda twin: {**twin,
                               "perimeters": twin["perimeters"][:-1]})
        code, lines = uc.check(pkg, GENOME)
        record("perimeters list short -> DRIFT",
               code == 1 and any("perimeters" in line
                                 for line in lines))

        # 6. A missing source file is NOT-RUN, never AGREE.
        pkg = fresh_package(tmp)
        (pkg / "universal.json").unlink()
        code, out = run_cli(pkg)
        record("missing twin -> NOT-RUN exit 2",
               code == 2 and "NOT-RUN" in out)

    failed = [name for name, ok in RESULTS if not ok]
    print("universal_check_test: %d/%d ALL PASS"
          % (len(RESULTS) - len(failed), len(RESULTS))
          if not failed else
          "universal_check_test: FAILURES: %s" % failed)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
