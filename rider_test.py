#!/usr/bin/env python3
"""RIDER TESTS — prove the audit separates COMPLETE / INCOMPLETE /
NO RIDER, attach is a pure insertion (removing the block restores
the original file byte for byte, and the code body is untouched),
an incomplete rider is refused with the file left alone, a draft
leaves fields the record cannot fill standing TO BE RULED instead
of inventing, and a second attach is refused. Fixtures live in a
scratch folder; the real city is never touched.
Run: python3 rider_test.py — exit 0 only if every check passes.
"""
import ast
import os
import py_compile
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rider

failures = []


def check(label, condition, evidence):
    mark = "ok" if condition else "FAIL"
    print(f"[{mark}] {label} — {evidence}")
    if not condition:
        failures.append(label)


BASE_PROGRAM = (
    "#!/usr/bin/env python3\n"
    '"""FIXTURE CITIZEN — a miniature program for rider tests.\n'
    "Second line of the docstring, so a rider has room to ride.\n"
    '"""\n'
    "import sys\n"
    "\n"
    "ANSWER = 42\n"
    "\n"
    "\n"
    "def main():\n"
    "    return ANSWER\n"
    "\n"
    "\n"
    'if __name__ == "__main__":\n'
    "    sys.exit(main())\n"
)

FULL_FIELDS = {
    "STAKE": "the fixture's one true answer, and the tests that trust it",
    "NEVER": "never let the answer be guessed at instead of read",
    "COST OF FAILURE": "on record in this fixture: a wrong answer "
                       "shipped as fact",
}

SINGLE_LINE = (
    '"""One-line docstring program."""\n'
    "VALUE = 1\n"
)


def write_file(folder, name, text):
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def read_file(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def rider_file_text(fields):
    lines = ["# evidence notes ride along, ignored by attach"]
    for field in rider.FIELDS:
        if field in fields:
            lines.append(field + ": " + fields[field])
    return "\n".join(lines) + "\n"


def run_cli(arguments):
    proc = subprocess.run(
        [sys.executable, os.path.join(HERE, "rider.py")] + arguments,
        capture_output=True, text=True)
    return proc.returncode, proc.stdout + proc.stderr


def main():
    scratch = tempfile.mkdtemp(prefix="rider-tests-")

    verdict, missing = rider.classify_text(BASE_PROGRAM)
    check("bare program reads NO RIDER", verdict == "NO RIDER",
          f"verdict={verdict}")

    base_path = write_file(scratch, "fixture.py", BASE_PROGRAM)
    done, message = rider.attach_rider(base_path, dict(FULL_FIELDS))
    attached_text = read_file(base_path)
    check("complete rider attaches", done, message)
    check("attached program classifies COMPLETE",
          rider.classify_text(attached_text)[0] == "COMPLETE",
          rider.classify_text(attached_text)[0])
    check("insertion is purely additive — block removed, bytes restored",
          rider.remove_block(attached_text) == BASE_PROGRAM,
          "remove_block(attached) == original")
    tree = ast.parse(attached_text)
    docstring = ast.get_docstring(tree)
    check("rider rides inside the docstring, first line unchanged",
          "THE RIDER" in docstring
          and docstring.splitlines()[0].startswith("FIXTURE CITIZEN"),
          docstring.splitlines()[0])
    compiled = py_compile.compile(base_path, doraise=True)
    check("attached program still compiles", bool(compiled),
          str(compiled))

    again, refusal = rider.attach_rider(base_path, dict(FULL_FIELDS))
    check("a second rider is refused", not again, refusal)
    check("refused second attach changed nothing",
          read_file(base_path) == attached_text, "bytes identical")

    partial = dict(FULL_FIELDS)
    partial["COST OF FAILURE"] = rider.UNRULED
    other_path = write_file(scratch, "partial.py", BASE_PROGRAM)
    done2, message2 = rider.attach_rider(other_path, partial)
    check("a TO BE RULED field refuses the attach", not done2, message2)
    check("refused attach leaves the file byte-identical",
          read_file(other_path) == BASE_PROGRAM, "untouched")

    short = {field: FULL_FIELDS[field]
             for field in ("STAKE", "NEVER")}
    third_path = write_file(scratch, "short.py", BASE_PROGRAM)
    done3, message3 = rider.attach_rider(third_path, short)
    check("a missing field refuses the attach", not done3, message3)

    verdict2, missing2 = rider.classify_text(attached_text.replace(
        FULL_FIELDS["NEVER"], ""))
    check("a rider with an emptied field reads INCOMPLETE",
          verdict2 == "INCOMPLETE" and "NEVER" in missing2,
          f"{verdict2} missing={missing2}")

    single_path = write_file(scratch, "single.py", SINGLE_LINE)
    done4, message4 = rider.attach_rider(single_path, dict(FULL_FIELDS))
    check("single-line docstring refuses with its reason",
          not done4 and "single-line" in message4, message4)

    audit_dir = os.path.join(scratch, "audit")
    os.makedirs(audit_dir)
    write_file(audit_dir, "complete.py", attached_text)
    write_file(audit_dir, "incomplete.py",
               BASE_PROGRAM.replace(
                   "Second line of the docstring",
                   "--- THE RIDER ---\nSTAKE: only a stake\n"
                   "--- END RIDER ---\nSecond line of the docstring"))
    write_file(audit_dir, "bare.py", BASE_PROGRAM)
    code, output = run_cli(["audit", audit_dir])
    check("audit counts one of each class",
          "3 programs — 1 complete, 1 incomplete, 1 with no rider"
          in output, output.strip().splitlines()[-1])
    check("audit exits 1 while gaps stand", code == 1, f"exit={code}")

    phantom = write_file(
        scratch, "zzphantom.py",
        '"""ZXQWV UKJHG — fdsap lorem quixotica plumbum.\n'
        "Nothing in the record knows this program.\n"
        '"""\nVALUE = 0\n')
    code2, output2 = run_cli(["draft", phantom])
    check("draft of an unknown program leaves every field TO BE RULED",
          code2 == 0 and output2.count(rider.UNRULED) >= 3,
          f"TO BE RULED x{output2.count(rider.UNRULED)}")

    code3, output3 = run_cli(["show", base_path])
    check("show prints the carried rider",
          code3 == 0 and FULL_FIELDS["STAKE"] in output3,
          output3.strip().splitlines()[1][:60])

    total = 15
    print(f"rider tests: {total - len(failures)}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
