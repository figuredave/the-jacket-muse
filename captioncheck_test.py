#!/usr/bin/env python3
"""Tests for captioncheck.py — fixture captions in temp files."""
import os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
TOOL = os.path.join(HERE, "captioncheck.py")
RESULTS = []


def record(name, ok, detail=""):
    RESULTS.append((name, ok, detail))


def write_temp(text):
    handle, path = tempfile.mkstemp(suffix=".txt")
    with os.fdopen(handle, "w") as file:
        file.write(text)
    return path


def run(text, *flags, bank=None):
    path = write_temp(text)
    args = [sys.executable, TOOL, "check", *flags]
    bank_path = None
    if bank is not None:
        bank_path = write_temp(bank)
        args += ["--against", bank_path]
    args.append(path)
    proc = subprocess.run(args, capture_output=True, text=True)
    os.unlink(path)
    if bank_path:
        os.unlink(bank_path)
    return proc.returncode, proc.stdout


GOOD = ('"Tie-Dye Chica" — a custom figure from the bench. '
        "Loose, loud, and one of a kind.\n#custom #figures\n")


def main():
    code, _ = run(GOOD)
    record("clean caption passes", code == 0, f"exit {code}")
    code, out = run("#first\nSome info follows.\n")
    record("hashtag first fails", code == 1 and "front" in out)
    code, out = run("Info here. Watch https://example.com now.\n")
    record("link in text fails", code == 1 and "link" in out)
    many = "Info here.\n#one #two #three #four #five #six\n"
    code, out = run(many)
    record("six hashtags fail", code == 1 and "cap is 5" in out)
    long_text = ("One. Two. Three. Four. Five. Six sentences here "
                 "now.\n")
    code, out = run(long_text)
    record("long caption fails", code == 1 and "sentences" in out)
    code, out = run("A generated creature video.\n", "--ai")
    record("AI without disclosure fails", code == 1 and
           "disclosure" in out)
    code, _ = run("AI disclosure: a generated creature video.\n",
                  "--ai")
    record("AI with disclosure passes", code == 0)
    bank = ('"Old Post" — the quick brown fox jumps over the lazy '
            "dog near the river bank today.\n")
    repeat = ('"New Post" — the quick brown fox jumps over the '
              "lazy dog near the river bank today.\n")
    code, out = run(repeat, bank=bank)
    record("repeated wording fails", code == 1 and "repeats" in out)
    fresh = ('"New Post" — an entirely different sentence about '
             "mountain weather and quiet harbors.\n")
    code, _ = run(fresh, bank=bank)
    record("varied wording passes", code == 0)
    failed = [row for row in RESULTS if not row[1]]
    for name, ok, detail in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    print(f"{len(RESULTS) - len(failed)}/{len(RESULTS)} checks")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
