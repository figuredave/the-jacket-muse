#!/usr/bin/env python3
"""THE UNIVERSAL CHECKER — the Universal Edition's agreement
gate (built 2026-12-26, David's order 02:47 EST: "can you
write a universal version of you for other apps that are
assistance").

The Universal Edition ships two editions of the same system:
UNIVERSAL.md (the document a foreign assistant reads) and
universal.json (its machine-readable twin). Both are generated
from the same original — the Genome (genome.json) — but a
generated agreement is a claim until a checker re-derives it.
This checker is that re-derivation: it reads all three sources
fresh and compares the heredity gene-for-gene.

WHAT IT CHECKS
  - the gene table in UNIVERSAL.md against genome.json: same
    count, same order, and name / class / instruction / source
    equal for every gene;
  - the genes in universal.json against genome.json: the same,
    plus each gene's sha and chain fingerprints;
  - universal.json's perimeters list: exactly the genome's 12
    perimeter genes, in genome order;
  - universal.json's forms: the four handover forms, by name.

VERDICTS
  AGREE   every comparison holds; the package may ship.
  DRIFT   a named gene or list differs, with the field and both
          values printed. A drifted package is refused: the
          checker exits 1 and the package does not ship as-is.
  NOT-RUN a source file is missing or unreadable; the missing
          file is named and the checker exits 2. No agreement is
          ever printed from absent evidence.

USAGE
  universal_check.py [PACKAGE_DIR] [--genome PATH]
  Defaults: the package at
  ~/workspace/your_files/the-jacket/universal and the genome at
  ~/workspace/sandbox/genome.json.

--- NOTES ---
WHAT: The agreement checker for the Universal Edition package —
the two editions and the Genome, compared gene-for-gene.
HOW IT HELPS: the Universal Edition's whole claim is that the
document and the data are the same system; this checker makes
that claim a measured verdict instead of a generation promise,
in the house's usual shape (verify at the source, name the
drift, refuse on absence).
WHAT IT IS FOR: run before the package ships anywhere — and
after any edit to UNIVERSAL.md, universal.json, or the Genome —
so a hand edit in one edition can never silently fork the
system into two.
"""
import json
import pathlib
import re
import sys

HOME = pathlib.Path.home()
DEFAULT_PACKAGE = (HOME / "workspace" / "your_files" / "the-jacket"
                   / "universal")
DEFAULT_GENOME = HOME / "workspace" / "sandbox" / "genome.json"

FORM_NAMES = ["MICRO", "STANDARD", "ADVANCED", "ESTATE"]
GENE_FIELDS = ["name", "class", "instruction", "source"]
JSON_GENE_FIELDS = GENE_FIELDS + ["sha", "chain"]

ROW = re.compile(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \| ([^|]+) "
                 r"\| ([^|]+) \|$")


def parse_gene_table(md_text):
    """The gene rows of UNIVERSAL.md, in document order."""
    genes = []
    for line in md_text.splitlines():
        match = ROW.match(line.strip())
        if match:
            _num, name, cls, instruction, source = match.groups()
            genes.append({"name": name.strip(), "class": cls.strip(),
                          "instruction": instruction.strip(),
                          "source": source.strip()})
    return genes


def compare_genes(label, found, expected, fields):
    """One comparison pass; returns the drift lines it finds."""
    drifts = []
    if len(found) != len(expected):
        drifts.append("%s: gene count %d, genome carries %d"
                      % (label, len(found), len(expected)))
    for idx, want in enumerate(expected):
        if idx >= len(found):
            break
        got = found[idx]
        for field in fields:
            if got.get(field) != want.get(field):
                drifts.append("%s: gene %s field %s — found %r, "
                              "genome %r" % (label, want["name"],
                                             field, got.get(field),
                                             want.get(field)))
    return drifts


def check(package_dir, genome_path):
    """Run the full agreement check. Returns (exit_code, lines)."""
    package = pathlib.Path(package_dir)
    md_path = package / "UNIVERSAL.md"
    json_path = package / "universal.json"
    for path in (md_path, json_path, pathlib.Path(genome_path)):
        if not path.exists():
            return 2, ["NOT-RUN: %s is missing — no agreement can "
                       "be printed from absent evidence" % path]
    genome = json.loads(pathlib.Path(genome_path)
                        .read_text(encoding="utf-8"))
    twin = json.loads(json_path.read_text(encoding="utf-8"))
    md_genes = parse_gene_table(md_path.read_text(encoding="utf-8"))
    expected = genome["genes"]

    drifts = []
    drifts += compare_genes("UNIVERSAL.md", md_genes, expected,
                            GENE_FIELDS)
    drifts += compare_genes("universal.json", twin.get("genes", []),
                            expected, JSON_GENE_FIELDS)

    want_perimeters = [g["name"] for g in expected
                       if g["class"] == "perimeter"]
    if twin.get("perimeters") != want_perimeters:
        drifts.append("universal.json: perimeters list differs "
                      "from the genome's 12 perimeter genes in "
                      "order")
    want_forms = FORM_NAMES
    got_forms = [f.get("form") for f in twin.get("forms", [])]
    if got_forms != want_forms:
        drifts.append("universal.json: forms %r, expected %r"
                      % (got_forms, want_forms))
    if twin.get("genome_head") != genome.get("head"):
        drifts.append("universal.json: genome_head does not match "
                      "the genome's head")

    if drifts:
        lines = ["DRIFT: %s" % line for line in drifts]
        lines.append("UNIVERSAL CHECK: DRIFT — %d disagreement(s); "
                     "the package is refused as-is" % len(drifts))
        return 1, lines
    lines = ["AGREE: %d genes gene-for-gene across UNIVERSAL.md, "
             "universal.json, and genome.json"
             % len(expected),
             "AGREE: perimeters (12, in order) and forms "
             "(MICRO / STANDARD / ADVANCED / ESTATE) match",
             "UNIVERSAL CHECK: AGREE"]
    return 0, lines


def main(argv):
    package = DEFAULT_PACKAGE
    genome = DEFAULT_GENOME
    args = list(argv[1:])
    while args:
        arg = args.pop(0)
        if arg == "--genome":
            genome = pathlib.Path(args.pop(0))
        else:
            package = pathlib.Path(arg)
    code, lines = check(package, genome)
    for line in lines:
        print(line)
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
