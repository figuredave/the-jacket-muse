#!/usr/bin/env python3
"""READABILITY PERIMETER (David, 2026-12-25) — checks his published code against
the 3 Laws of Writing Readable Code:
  1. Avoid deep nesting (flag indent depth > 4 levels)
  2. Avoid duplication (flag any 3-line block repeated in one file)
  3. No cryptic naming (flag single-letter or <=2-char function/var names
     outside the conventional set: i, j, x, y, id)
Run: python3 readability.py [file ...]  (default: all project programs)
Exit 0 = all clean, 1 = gaps found. Findings print one line per gap.
Kit edition note: the default paths are the author's own folders. A
default run that finds no files there reports NOT-RUN (exit 2) — a
checker measuring nothing never reports clean. Pass files explicitly
to check code anywhere else.
"""
import re, sys, glob, os
from collections import Counter

OK_SHORT = {"i", "j", "x", "y", "id", "_", "e"}

COMPOUND = None  # set on first use (ast import kept local to check)

def nesting_depth(node, level):
    import ast
    compound = (ast.If, ast.For, ast.While, ast.Try, ast.With,
                ast.AsyncFor, ast.AsyncWith)
    worst = level
    for child in ast.iter_child_nodes(node):
        step = 1 if isinstance(child, compound) else 0
        # An elif is an If nested in the orelse by grammar, but reads flat —
        # it does not add a level a reader must hold in their head.
        if (isinstance(node, ast.If) and isinstance(child, ast.If)
                and len(node.orelse) == 1 and node.orelse[0] is child):
            step = 0
        worst = max(worst, nesting_depth(child, level + step))
    return worst

def law_one_gaps(lines):
    """Law 1: REAL control-flow nesting via the syntax tree, so wrapped
    strings/docstrings/continuation lines never false-flag.
    (Self-fix 2026-12-25: the indent ruler flagged formatting as nesting.)"""
    import ast
    try:
        tree = ast.parse("\n".join(lines))
    except SyntaxError:
        return ["does-not-compile"]
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if nesting_depth(node, 1) > 4:
                return [f"deep-nesting in {node.name} "
                        f"(line {node.lineno})"]
    return []

def check(path):
    gaps = []
    lines = open(path, encoding="utf-8").read().splitlines()
    gaps.extend(law_one_gaps(lines))
    # Law 2: duplicated 3-line blocks (non-blank, non-trivial)
    blocks = Counter()
    norm = [ln.strip() for ln in lines]
    for i in range(len(norm) - 2):
        blk = tuple(norm[i:i+3])
        if all(blk) and sum(len(b) for b in blk) > 30:
            blocks[blk] += 1
    for blk, c in blocks.items():
        if c > 1:
            gaps.append(f"duplicated block x{c}: {blk[0][:50]}")
    # Law 3: cryptic names in defs/assignments
    for n, ln in enumerate(lines, 1):
        for name in re.findall(r"def\s+([A-Za-z_][A-Za-z0-9_]*)", ln):
            if len(name) <= 2 and name not in OK_SHORT:
                gaps.append(f"cryptic def name '{name}' line {n}")
        match = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=[^=]", ln)
        if match and len(match.group(1)) <= 2 and match.group(1) not in OK_SHORT:
            gaps.append(f"cryptic var '{match.group(1)}' line {n}")
    return gaps

def main():
    if sys.argv[1:]:
        files = sys.argv[1:]
    else:
        files = sorted(glob.glob(os.path.expanduser(
            "~/workspace/your_files/the-jacket/projects/*/*.py")))
        files += sorted(glob.glob(os.path.expanduser(
            "~/workspace/your_files/the-jacket/*.py")))
        files += [f for f in sorted(glob.glob(os.path.expanduser(
            "~/workspace/sandbox/*.py"))) if "readability" not in f]
    if not files:
        print("NOT-RUN: no files found at the default paths — "
              "pass the files to check explicitly")
        return 2
    bad = 0
    for f in files:
        found = check(f)
        name = os.path.basename(f)
        if found:
            bad += 1
            print(f"GAP {name}: " + "; ".join(found[:4]))
        else:
            print(f"CLEAN {name}")
    print(f"readability: {len(files)-bad}/{len(files)} clean")
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
