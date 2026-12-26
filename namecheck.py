#!/usr/bin/env python3
"""NAMECHECK — the naming bridge, checked (David's ruling,
2026-12-25: his name stays FIRST and his; the field's technical
term rides beside it as the subtitle, in the form
'*Technical name: <term>.*' directly under the README's title
line — NAMES.md is the bridge, this citizen walks it). Every
README in the kit (and any project folder handed to it) is
checked for the bridge line where the bridge says it lives:
within the first lines under the title.

  namecheck.py check [root]   default root: the folder beside
                               this program (the kit, in the
                               kit home; the sandbox, at home —
                               pass the kit path explicitly
                               when running from the sandbox)

Scope: README.md at the root and in its immediate subfolders
(the kit's project folders). A folder with no READMEs answers
NOT-RUN — a check that reads nothing proves nothing.
Exit: 0 = every README bridged, 1 = unbridged READMEs (named),
2 = NOT-RUN / usage.
"""
import os, re, sys

BRIDGE = re.compile(r"\*Technical name: .+\.\*")
TITLE = re.compile(r"^#\s+\S")
WINDOW = 8


def find_readmes(root):
    found = []
    for name in sorted(os.listdir(root)):
        path = os.path.join(root, name)
        if name == "README.md" and os.path.isfile(path):
            found.append(path)
        elif os.path.isdir(path):
            inner = os.path.join(path, "README.md")
            if os.path.isfile(inner):
                found.append(inner)
    return found


def bridged(path):
    with open(path, encoding="utf-8", errors="replace") as handle:
        lines = handle.read().splitlines()
    head = lines[:WINDOW]
    has_title = any(TITLE.match(line) for line in head)
    has_bridge = any(BRIDGE.search(line) for line in head)
    return has_title and has_bridge


def main(argv):
    if argv and argv[0] != "check":
        print("NOT-RUN: usage — namecheck.py check [root]")
        return 2
    root = argv[1] if len(argv) > 1 else os.path.dirname(
        os.path.abspath(__file__))
    if not os.path.isdir(root):
        print(f"NOT-RUN: {root} is not a folder")
        return 2
    readmes = find_readmes(root)
    if not readmes:
        print(f"NOT-RUN: no README.md found under {root}")
        return 2
    failures = []
    for path in readmes:
        if bridged(path):
            print(f"PASS — {os.path.relpath(path, root)}")
        else:
            failures.append(path)
            print(f"FAIL — {os.path.relpath(path, root)}: no "
                  "'*Technical name: ...*' line under the title")
    print(f"{len(readmes) - len(failures)}/{len(readmes)} READMEs "
          "carry the naming bridge")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
