#!/usr/bin/env python3
"""PREREPLY - the pre-reply audit as a standing instrument (patterns.md:6,
David 2026-12-25): before ANY question goes to David, run the audit in its
own order - meta-rules -> registry match -> candidate match -> memory
search -> can I do it myself -> cost check. If the registry predicts the
answer, asking is a failure. This citizen judges DRAFT QUESTIONS only; it
never sends anything.

  prereply.py "<draft question>"
  prereply.py --file draft.txt
  prereply.py selfcheck "<stuck question>"

Audit verdicts:
  ASKING-IS-A-FAILURE - a step found the answer (the entry is cited), or
    the cost check caught the question handing David a step a citizen or
    Muse can do (DO-IT-FOR-ME class, 2026-12-24). Exit 1.
  CLEAR - no step found an answer; asking is legitimate. Exit 0.

SELFCHECK is the SELF-REALIZATION check (two-zoom.md, David 2026-12-25):
before seeking new evidence on a stuck question, re-read Muse's own
recent outputs and the registry for the exhibit already given - stuck
usually means unrecognized, not unknown.
  EXHIBIT-FOUND - the deciding exhibit is quoted, with its citation. Exit 0.
  NOT-FOUND - no exhibit on record; external search is authorized. Exit 1.

A source that cannot be read is reported as UNCHECKED in the trace, never
silently skipped (claimscan's no-guessed-findings law applies here too).
"""
import glob, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")

STOPWORDS = set("""a an the is are was were do does did should would could
can will shall may might i you he she it we they me him her us them my your
his its our their this that these those there here what when where who whom
which why how if then than so such as at by for from in into of on onto or
and but not no yes be been being have has had to too very just about above
after again against all am an any because before below between both each
few more most other some only own same don now out over under until up use
using want wants need needs know knows tell tells ask asks get gets go goes
please new one two first with without within""".split())

# DO-IT-FOR-ME class (David, 2026-12-24): verbs naming a step performed on
# a screen or a clipboard - a citizen or Muse does these, David does not
# get asked to.
DO_VERBS = (r"tap|click|press|copy|paste|open|close|go to|navigate|scroll|"
            r"type|enter|select|send|take a screenshot|screenshot|swipe|"
            r"download|upload|install|check your|look at your")
COST_PATTERNS = [
    re.compile(r"\b(can|could|would|will) you (please )?(" + DO_VERBS + r")\b", re.I),
    re.compile(r"\bplease (" + DO_VERBS + r")\b", re.I),
    re.compile(r"\byou (need to|have to|should|must) (" + DO_VERBS + r")\b", re.I),
    re.compile(r"\bon your (phone|tablet|screen),? (please )?(" + DO_VERBS + r")\b", re.I),
]

def keywords(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    seen, out = set(), []
    for word in words:
        if len(word) >= 3 and word not in STOPWORDS and word not in seen:
            seen.add(word)
            out.append(word)
    return out

def blocks_of(text):
    """Split markdown into (start_line, block_text) on blank lines."""
    blocks, current, start = [], [], 1
    for number, line in enumerate(text.splitlines(), 1):
        if line.strip():
            if not current:
                start = number
            current.append(line)
        elif current:
            blocks.append((start, "\n".join(current)))
            current = []
    if current:
        blocks.append((start, "\n".join(current)))
    return blocks

def score_block(kws, block):
    low = " " + re.sub(r"[^a-z0-9]+", " ", block.lower()) + " "
    return [kw for kw in kws if " " + kw + " " in low or " " + kw in low and low.rstrip().endswith(kw)]

def read_text(path):
    try:
        return open(path, encoding="utf-8", errors="replace").read(), None
    except OSError as error:
        return None, f"{path}: {error}"

def search_units(kws, path, minimum, by_block):
    """Best matching unit (blank-line block or single line) in a file."""
    text, problem = read_text(path)
    if problem:
        return ("UNCHECKED", problem, [])
    if by_block:
        units = blocks_of(text)
    else:
        units = [(number, line) for number, line in enumerate(text.splitlines(), 1)]
    best = None
    for start, unit in units:
        matched = score_block(kws, unit)
        if len(matched) >= minimum and (best is None or len(matched) > len(best[2])):
            hits = [line.strip() for line in unit.splitlines() if score_block(kws, line)][:3]
            quote = " / ".join(hits) if hits else unit.strip()
            best = (f"{path}:{start}", quote[:200], matched)
    return best

def search_blocks(kws, path, minimum):
    return search_units(kws, path, minimum, True)

def search_lines(kws, path, minimum):
    return search_units(kws, path, minimum, False)

def distinctive_keywords(text):
    """Capitalized names in the question (Piccolo, Google) - the rarest
    keywords, worth double when ranking competing exhibits."""
    found = re.findall(r"[A-Z][a-z0-9]+", text)
    return {word.lower() for word in found if word.lower() not in STOPWORDS}

def best_of(paths, finder, kws, minimum, rank=None):
    """Run a finder over paths; return (best_hit, unchecked_notes)."""
    rank = rank or (lambda result: len(result[2]))
    best, unchecked = None, []
    for path in paths:
        result = finder(kws, path, minimum)
        if result and result[0] == "UNCHECKED":
            unchecked.append(result[1])
        elif result and (best is None or rank(result) > rank(best)):
            best = result
    return best, unchecked

def default_sources():
    return {
        "registry": [os.path.join(HERE, "patterns.md"),
                     os.path.join(HERE, "post-board.md"),
                     os.path.join(HERE, "spectrum-list.md")],
        "codify": os.path.join(HERE, "codify.json"),
        "right": os.path.join(HERE, "right.json"),
        "memory": [os.path.join(HOME, "MEMORY.md")] +
                  sorted(glob.glob(os.path.join(HOME, "memory", "topics", "*.md"))),
        "inventory": os.path.join(HERE, "code-inventory.md"),
        "own_outputs": sorted(glob.glob(os.path.join(HOME, "memory", "202*.md"))) +
                       sorted(glob.glob(os.path.join(HERE, "*-log.md"))) +
                       sorted(glob.glob(os.path.join(HERE, "*-report.md"))) +
                       [os.path.join(HERE, "patterns.md"),
                        os.path.join(HOME, "MEMORY.md"),
                        os.path.join(HOME, "workspace", "exit-handover.md")],
    }

def json_entries(path):
    """Flatten a rule-set JSON into (entry_id, searchable_text) pairs."""
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as error:
        return ("UNCHECKED", f"{path}: {error}")
    entries = []
    def walk(node, label):
        if isinstance(node, dict):
            entry_id = node.get("id")
            if entry_id:
                text = " ".join(str(value) for key, value in node.items()
                                if key not in ("id", "about", "note")
                                and isinstance(value, (str, list)))
                if text.strip():
                    entries.append((str(entry_id), text))
            for key, value in node.items():
                if isinstance(value, (dict, list)):
                    walk(value, str(entry_id or label))
        elif isinstance(node, list):
            for item in node:
                walk(item, label)
    walk(data, os.path.basename(path))
    return entries

def audit(question, sources=None):
    """Run the five audit steps in order. Returns (verdict, trace_lines)."""
    sources = sources or default_sources()
    kws = keywords(question)
    trace, found = [], None

    def note(step, result):
        trace.append(f"STEP {step}: {result}")

    # 1. registry match - patterns.md + the standing registries
    hit, unchecked = best_of(sources["registry"], search_blocks, kws, 2)
    for item in unchecked:
        note("1 registry match", item)
    if hit:
        note("1 registry match", f"FOUND at {hit[0]} - \"{hit[1]}\" (matched: {', '.join(hit[2])})")
        found = ("registry", hit)
    else:
        note("1 registry match", "no entry answers it")

    # 2. candidate match - codify.json / right.json rule sets
    hit = None
    for key in ("codify", "right"):
        entries = json_entries(sources[key])
        if entries and entries[0] == "UNCHECKED":
            note("2 candidate match", entries[1])
            continue
        for entry_id, text in entries:
            matched = score_block(kws, text)
            if len(matched) >= 2 and (hit is None or len(matched) > len(hit[3])):
                hit = (sources[key], entry_id, text.strip()[:160], matched)
    if hit:
        note("2 candidate match", f"FOUND rule '{hit[1]}' in {os.path.basename(hit[0])} - \"{hit[2]}\" (matched: {', '.join(hit[3])})")
        found = found or ("candidate", hit)
    else:
        note("2 candidate match", "no rule answers it")

    # 3. memory search - MEMORY.md + topic files
    hit, unchecked = best_of(sources["memory"], search_lines, kws, 2)
    for item in unchecked:
        note("3 memory search", item)
    if hit:
        note("3 memory search", f"FOUND at {hit[0]} - \"{hit[1]}\" (matched: {', '.join(hit[2])})")
        found = found or ("memory", hit)
    else:
        note("3 memory search", "no memory entry answers it")

    # 4. self-capability - a citizen in code-inventory.md answers it
    result, unchecked = best_of([sources["inventory"]], search_lines, kws, 2)
    for item in unchecked:
        note("4 self-capability", item)
    if result:
        program = re.search(r"([a-z0-9_]+\.py)", result[1])
        name = program.group(1) if program else "a citizen"
        note("4 self-capability", f"FOUND citizen {name} at {result[0]} - \"{result[1]}\" (matched: {', '.join(result[2])})")
        found = found or ("citizen", result)
    else:
        note("4 self-capability", "no citizen answers it")

    # 5. cost check - DO-IT-FOR-ME class
    cost = next((pattern.pattern for pattern in COST_PATTERNS if pattern.search(question)), None)
    if cost:
        note("5 cost check", "FLAGGED - the draft hands David a step a citizen/Muse can do (DO-IT-FOR-ME, 2026-12-24)")
    else:
        note("5 cost check", "no do-it-for-me step handed to David")

    if found:
        verdict = f"ASKING-IS-A-FAILURE - the {found[0]} step already holds the answer (see trace); asking would make David repeat what is on record"
    elif cost:
        verdict = "ASKING-IS-A-FAILURE - cost check: the step belongs to a citizen/Muse, not to David (DO-IT-FOR-ME)"
    else:
        verdict = "CLEAR - no step found an answer on record; asking is legitimate"
    return verdict, trace

def selfcheck(question, sources=None):
    """Search Muse's own outputs first for the deciding exhibit."""
    sources = sources or default_sources()
    kws = keywords(question)
    minimum = max(2, (2 * len(kws) + 2) // 3)  # two-thirds of the keywords
    names = distinctive_keywords(question)
    def rank(result):
        hits = sum(result[1].lower().count(kw) for kw in result[2])
        return 10 * len(result[2]) + 20 * len(names & set(result[2])) + hits
    best, unchecked = best_of(sources["own_outputs"], search_blocks, kws, minimum, rank)
    lines = [f"SELFCHECK - {len(sources['own_outputs'])} own-output sources, keywords: {', '.join(kws)}"]
    lines += [f"UNCHECKED: {item}" for item in unchecked]
    if best:
        citation, quote, matched = best
        lines.append(f"EXHIBIT-FOUND at {citation} (matched: {', '.join(matched)})")
        lines.append(f"EXHIBIT: \"{quote}\"")
        lines.append("The exhibit was already on record - recognition, not new evidence, settles it (two-zoom.md SELF-REALIZATION).")
        return 0, lines
    lines.append("NOT-FOUND - no exhibit in my own outputs or the registry; external search is authorized.")
    return 1, lines

def read_draft(argv):
    if "--file" in argv:
        return open(argv[argv.index("--file") + 1], encoding="utf-8").read().strip()
    parts = [arg for arg in argv if not arg.startswith("--")]
    return " ".join(parts).strip()

def main(argv):
    mode_selfcheck = bool(argv and argv[0] == "selfcheck")
    question = read_draft(argv[1:] if mode_selfcheck else argv)
    if not question:
        print(__doc__)
        return 2
    if mode_selfcheck:
        code, lines = selfcheck(question)
        for line in lines:
            print(line)
        return code
    verdict, trace = audit(question)
    print("PREREPLY AUDIT - draft question judged only; nothing sent")
    for line in trace:
        print("  " + line)
    print("VERDICT:", verdict)
    return 1 if verdict.startswith("ASKING") else 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
