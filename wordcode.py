#!/usr/bin/env python3
"""WORDS INTO CODE, HIS STYLE — wordcode.py
(built 2026-12-25, David's order: "Write the code for turning words
into code my style.")

The translator. David's statements arrive in every register at once —
literal fact, structural metaphor, operating order, co-present
(patterns.md: ALL REGISTERS ARE ORDERS + its refinement). Tonight's
builds were all briefed by hand from statements like his. This
program codifies that translation method: it takes ONE statement of
his and produces the build brief in the house format — the brief that
reliably becomes code. It does NOT write finished code and never
pretends to: the brief is the product, staging is its only home
until adoption.

Pipeline (each stage visible under `trace`):
  1. LAYERS    — literal / structural metaphor / operating order,
                 each claimed only with its textual evidence quoted;
                 a single-layer statement says so.
  2. MECHANISM — the mechanism named in plain words, checked against
                 the Magnet's graph (connections.json), the program
                 shelf and the registries: EXISTING (a citizen carries
                 it) / EXTENSION (a standing rule carries it, no
                 citizen yet) / NEW (nothing carries it).
  3. NAME      — his name first (the vivid plain name), the field's
                 technical term as subtitle (the NAMES.md bridge).
  4. BRIEF     — the job, the laws it answers to (each with its
                 reference), design points, the tests it must pass
                 (derived from the diary's failure classes that touch
                 its domain — regression-from-failure), and what it
                 must NEVER do. Lands in wordcode-staging/.
  5. REFUSALS  — a statement with no operative layer beyond the
                 literal and no mechanism returns NO BUILD, reading
                 shown. Inventing a build from nothing is the failure
                 this program exists to prevent.

Usage:
  wordcode.py brief <statement...> [--ref file:line]
                                     [--as-of YYYY-MM-DD[ HH:MM]]
  wordcode.py trace <statement...> [--ref file:line]
                                     [--as-of YYYY-MM-DD[ HH:MM]]
Exit codes: 0 = brief staged, 1 = NO BUILD, 2 = NOT-RUN / usage.
Sources default to the sandbox home; each is overridable by env
(WORDCODE_PATTERNS, WORDCODE_MEMORY, WORDCODE_CONNECTIONS,
WORDCODE_INVENTORY, WORDCODE_DIARY, WORDCODE_PROGRAMS,
WORDCODE_STAGING, WORDCODE_VERSIONS, WORDCODE_DAYDIR) so the kit
edition and the tests run anywhere. A missing source is named
NOT-RUN in the brief, never faked.

AS-OF JUDGMENT (the fix of 2026-12-25, David: "You know this works
— write the code to fix it"): the first version judged EXISTING /
EXTENSION / NEW against TODAY'S record, so words spoken before
their build existed were misjudged as "already existing". With
--as-of, the translator reads the record AS OF the moment the words
were spoken (derived from --ref when the reference itself is dated
and --as-of is absent). Existence is read only from datable
records: versions.json first-recorded dates, code-inventory dating,
registry and diary entries by their own dates (a line's own date,
else the date of the section header governing it), and day-file
entries timed to the minute. A record dated only to the day proves
nothing at a timed moment on that same day — its hour is
unprovable — so it is excluded and NAMED in the brief's AS-OF
section, with every postdating record it displaced. Undated lines
are excluded from as-of judgments and counted by name. The disk
shelf and the Magnet's graph carry no dates and cannot be
date-filtered, so in as-of mode they are excluded and named too
(the Tactic Rule: excluded and named, never silently read at
present-day state).
"""
import datetime, json, os, re, sys

USER_HOME = os.path.expanduser("~")
SANDBOX_HOME = os.path.join(USER_HOME, "workspace", "sandbox")


def source_path(env_name, default):
    return os.environ.get(env_name) or default


PATTERNS_PATH = source_path("WORDCODE_PATTERNS",
                            os.path.join(SANDBOX_HOME, "patterns.md"))
MEMORY_PATH = source_path("WORDCODE_MEMORY",
                          os.path.join(USER_HOME, "MEMORY.md"))
CONNECTIONS_PATH = source_path("WORDCODE_CONNECTIONS",
                               os.path.join(SANDBOX_HOME, "connections.json"))
INVENTORY_PATH = source_path("WORDCODE_INVENTORY",
                             os.path.join(SANDBOX_HOME, "code-inventory.md"))
DIARY_PATH = source_path("WORDCODE_DIARY",
                         os.path.join(USER_HOME, "workspace",
                                      "exit-handover.md"))
PROGRAMS_DIR = source_path("WORDCODE_PROGRAMS", SANDBOX_HOME)
STAGING_DIR = source_path("WORDCODE_STAGING",
                          os.path.join(SANDBOX_HOME, "wordcode-staging"))
VERSIONS_PATH = source_path("WORDCODE_VERSIONS",
                            os.path.join(SANDBOX_HOME, "versions.json"))
DAYDIR_PATH = source_path("WORDCODE_DAYDIR",
                          os.path.join(USER_HOME, "memory"))

REGISTRY_SOURCES = (("sandbox/patterns.md", PATTERNS_PATH),
                    ("MEMORY.md", MEMORY_PATH))

STOPWORDS = {"your", "yours", "that", "this", "with", "from", "into",
             "them", "then", "than", "what", "when", "they", "have",
             "been", "were", "will", "would", "about", "there", "their",
             "the", "and", "for", "are", "not", "you", "all", "can",
             "has", "its", "his", "her", "was", "but", "one", "any",
             "every", "out", "over", "under", "per", "via"}

# (pattern, short name, vehicle, mechanism in plain words,
#  existence keys, technical subtitle, the job it implies)
VEHICLES = [
    (r"\bzombies?\b", "Zombies", "zombies",
     "dead copies that can still rise and be mistaken for live work",
     ["zombie", "graveyard", "magnet.py"], "risen-risk detection for superseded copies",
     "hunt every dead copy that can still rise and class it by the harm it can do"),
    (r"\bgraveyard\b", "Graveyard", "the graveyard",
     "the census of dead and superseded copies, classed by risk",
     ["graveyard", "magnet.py"], "dead-artifact inventory with successor-keyed risk classes",
     "inventory all dead material and name each piece's live successor or its risk"),
    (r"\bmagnet", "Magnet", "the magnet",
     "scattered pieces drawn together by the mechanism they share",
     ["magnet.py"], "cross-domain pattern-connection graph",
     "draw the pieces that share a mechanism together and show the whole"),
    (r"\bterminator\b|\bt-1000\b", "Terminator", "the Terminator",
     "the whole reforms from its scattered pieces",
     ["magnet.py", "forge"], "self-reassembly from distributed fragments",
     "reform the whole from its pieces when the pieces are scattered"),
    (r"\bconjuring pot\b|\bthe pot\b", "Conjuring Pot", "the conjuring pot",
     "ingredients thrown together brew something none of them was alone",
     ["pot.py"], "combinatorial candidate generation from registered artifacts",
     "brew candidate creations from registered ingredients and stage them for the gauntlet"),
    (r"\bsoldiers?\b|\bcitizens\b", "Citizens", "common-law soldiers",
     "programs that enforce decided cases on future work",
     ["citizen", "post-board"], "policy-enforcing worker programs",
     "enforce the decided cases on every future piece of work"),
    (r"\bcommon law\b|\bcase book\b|\bcase law\b", "Common Law", "common law",
     "every correction a binding precedent, the diary the case book",
     ["precedent"], "precedent-based governance with an append-only casebook",
     "record each correction as a precedent and enforce it like case law"),
    (r"\bjacket\b", "Jacket", "the Jacket",
     "the governance kit that makes any Muse run his system",
     ["jacket"], "AI agent governance & verification toolkit",
     "carry the whole system as a kit any successor can pick up"),
    (r"\bmixer\b|\bfaders?\b", "Mixer", "the mixer board",
     "laws as spectrum faders with locked invariants, not switches",
     ["balance.py", "mixer"], "policy parameter board with locked invariants",
     "hold the tunable settings on faders and lock the invariants"),
    (r"\bwatchdog\b|\bthe dog\b", "Dog", "the Dog",
     "a patrol that barks at unverified or out-of-pace posts",
     ["dog.py"], "compliance watchdog over a verification registry",
     "patrol the registry and bark only at real violations"),
    (r"\bowl\b", "Owl", "the Owl",
     "the served grid tile is the only cover that counts",
     ["owl.py"], "served-surface validation against the display crop",
     "judge every cover on the tile the viewer is actually served"),
    (r"\beagle\b", "Eagle", "the Eagle",
     "the wide patrol over the cover grid",
     ["eagle.py"], "fleet-wide served-surface patrol",
     "patrol the whole grid and queue what fails the served test"),
    (r"\brabbit\b", "Rabbit", "the Rabbit",
     "pace kept across venues, nothing twice in a day",
     ["rabbit.py"], "cross-channel pacing and duplication monitor",
     "keep the pace across venues and bark at same-day repeats"),
    (r"\bhawks?\b", "Hawks", "the Hawks",
     "one patrol per era, each watching its own year",
     ["hawk"], "era-sliced patrol scheduling",
     "run one patrol per era slice so no era goes unwatched"),
    (r"\bskyscraper\b", "Skyscraper", "the Skyscraper",
     "finished work sealed from the mirror, read and flag only",
     ["skyscraper"], "immutability seal on finished artifacts",
     "seal finished work so no mirror or successor can alter it"),
    (r"\bforge\b", "Forge", "the forge",
     "draft code forged from the precedents nearest a break",
     ["forge", "magnet.py"], "precedent-cited draft generation in staging",
     "forge draft fixes from the nearest decided cases, staged only"),
    (r"\bresuscitat\w*", "Resuscitate", "resuscitation",
     "controlled revival of dead work under today's law",
     ["resuscitate.py"], "controlled revival protocol for retired artifacts",
     "revive dead work only through identification, cause of death, drift check and ruling"),
    (r"\bnever-twice bank\b|\bthe bank\b", "Bank", "the Bank",
     "nothing is ever posted, banked or covered twice",
     ["never-twice", "bank"], "content deduplication registry (fingerprinting)",
     "fingerprint everything so no thing ever goes out twice"),
    (r"\bgatekeeper\b|\bthe gate\b", "Gate", "the gate",
     "nothing passes until its readings verify at the source",
     ["gate.py", "gatekeeper"], "fail-closed pre-action verification gate",
     "refuse every action whose verification readings are missing"),
    (r"\bvault\b", "Vault", "the vault",
     "finished work sealed per platform, recorded at sealing",
     ["vault.py"], "per-platform sealed archive of finished work",
     "seal each finished piece in its platform vault with its record"),
    (r"\bmedic\b", "Medic", "the Medic",
     "detect, contain, repair from a whitelist, verify, escalate",
     ["medic.py"], "self-healing runbook executor with escalation",
     "heal the whitelisted breaks itself and escalate the rest"),
    (r"\bconductor\b", "Conductor", "the Conductor",
     "dispatch set by job risk, caution-ward only",
     ["conductor.py"], "risk-based task dispatch",
     "set the handling of every job by its risk class before it runs"),
    (r"\btrust ledger\b", "Trust Ledger", "the trust ledger",
     "trust as a measured streak of verified-clean runs",
     ["trustledger.py"], "evidence-based trust accounting per work stream",
     "count consecutive verified-clean runs per stream and reset on a caught failure"),
    (r"\binner perimeter\b|\bmargin\b", "Margin", "the inner perimeter",
     "an inner line drawn inside every stated limit, work kept inside it",
     ["margin.py"], "safety-margin enforcement inside stated limits",
     "draw the inner line inside every limit and flag work that rides the edge"),
    (r"\bhandover\b|\bbriefer\b", "Briefer", "the handover",
     "the successor starts from the verified record, not from narration",
     ["briefer.py", "diary"], "verified successor briefing from systems of record",
     "build the successor's starting packet from live records, verified"),
    (r"\bredeem\w*\b|\bredemption\b", "Redeem", "redemption",
     "standing earned back by verified proof, the failure kept on record",
     ["redeem.py"], "evidence-based standing restoration protocol",
     "let a failed stream earn its standing back on verified proof alone"),
]

# (phrase, existence keys, what the name implies)
NAME_STRUCTURES = [
    ("master base", ["master base"],
     "his profile, patterns and laws loaded as the base layer of every task"),
    ("professor", ["professor"],
     "explanations complete and plain, point first, nothing half-filled"),
    ("motor mouth", ["motor mouth"],
     "a brevity gate on outgoing chat: results, not chatter"),
    ("eternal autonomy", ["eternal autonomy"],
     "sandbox work runs autonomously; only wrong protocols surface"),
    ("bear-back", ["bear-back", "bears back"],
     "any finding bearing on David becomes a registry upgrade, never a report left sitting"),
    ("spectrum analysis", ["spectrum"],
     "pole, opposite and center cross-referenced, verdict from evidence"),
    ("double purpose", ["double purpose"],
     "a second-purpose field carried on every artifact record"),
    ("courtroom", ["courtroom"],
     "standards of proof tiered and applied to checkers and claims"),
    ("speed ship", ["speed ship"],
     "the sealed package route from the original to the mirror"),
    ("fix yourself", ["fix yourself", "fix your self"],
     "self-repair as a standing locked duty: find the gap, close it, no waiver"),
    ("fix your self", ["fix yourself", "fix your self"],
     "self-repair as a standing locked duty: find the gap, close it, no waiver"),
]

STRONG_MODALS = ["never", "always", "must", "don't", "do not", "no more",
                 "from now on", "whenever", "every time", "unbreakable"]
IMPERATIVE_STARTS = ("stop", "show", "delete", "take", "let", "keep",
                     "check", "verify", "read", "use", "make", "never",
                     "don't", "fix", "write", "bring", "build", "run")
GREETINGS = ("hello", "hi there", "good morning", "good night", "thanks",
             "thank you", "bye", "goodbye", "hey there")

# Diary failure classes: (class name, diary keywords, brief-domain
# keywords, the regression test the class demands)
FAILURE_CLASSES = [
    ("verification at the source",
     ["unverified", "verify", "transcript", "species", "file name", "facts"],
     ["verif", "source", "claim", "fact", "check", "gate", "judge", "audit"],
     "a claim taken from a name, a summary or memory instead of the source is refused; the case is re-derived at the source before anything ships"),
    ("never twice",
     ["duplicate", "twice", "same exact image", "same song", "posted twice"],
     ["twice", "duplicat", "post", "cover", "bank", "pace", "repeat"],
     "the same item presented a second time — same words, image, song or post — is caught and refused, even across venues"),
    ("AI disclosure and separation",
     ["unlabeled", "ai-tainted", "ai content", "ai yes", "disclosure"],
     ["ai", "post", "social", "label", "disclos", "real"],
     "realistic AI reaching a real-only space, or shipping without its label and disclosure line, is refused before it can go live"),
    ("platform rules read first",
     ["banned", "guideline", "rules to everything", "warning"],
     ["venue", "platform", "post", "rules", "social", "reddit", "facebook"],
     "work aimed at a venue whose official rules are not on record is refused until the rules are read and recorded"),
    ("the record carries it",
     ["handover", "omitted", "diary", "skipped"],
     ["record", "ledger", "diary", "handover", "brief", "log", "registry"],
     "a result that exists only in narration, with no entry in the record, is treated as not done"),
    ("judge only what is served",
     ["thumbnail", "grid", "tile", "black band", "cover"],
     ["cover", "tile", "grid", "page", "profile", "served", "image"],
     "judgment passed on the maker's copy instead of the served copy fails; the served surface is the only evidence"),
    ("voice is his or it is not sent",
     ["voice", "narrator", "selfie"],
     ["voice", "audio", "narrat", "commentary"],
     "a substitute voice presented as David's is refused; the exact source is confirmed first"),
    ("checks before reports",
     ["don't trust you", "before running his checks", "reporting progress"],
     ["check", "report", "verif", "audit", "judge", "scan", "patrol"],
     "no result is reported before its own checks have run; a report that outruns its checks is itself the failure"),
]

DOMAIN_NEVER_LINES = [
    (["post", "social", "reddit", "facebook", "threads"],
     "never post AI into a real-only space; never ship realistic AI without its platform label and disclosure line"),
    (["delete", "remove", "erase"],
     "never delete on this brief's authority — retirement and unlisting follow the standing law, not a brief"),
    (["money", "price", "pay", "cost"],
     "never move money; figures are read at the source and reported, never transacted"),
    (["sign-in", "sign in", "login", "password", "account"],
     "never handle credentials outside the vault flow; sign-in starts in the session that last succeeded"),
    (["law", "rule", "precedent", "diary"],
     "never edit a law file or the diary's record — a brief proposes; David's rulings and the diary protocol dispose"),
]


def read_lines(path):
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8", errors="replace") as handle:
        return handle.read().splitlines()


def read_json(path):
    """A whole JSON source parsed, or None when it is absent or
    unreadable — never a guessed empty structure."""
    lines = read_lines(path)
    if lines is None:
        return None
    try:
        return json.loads("\n".join(lines))
    except ValueError:
        return None


def signature_words(text, limit=8):
    words = []
    for word in re.findall(r"[a-z']+", text.lower()):
        if len(word) >= 3 and word not in STOPWORDS and word not in words:
            words.append(word)
    return words[:limit]


def first_match(pattern, text):
    found = re.search(pattern, text)
    return found.group(0) if found else None


# ---------- stage 1: layers ----------

def literal_layer(statement):
    return {"kind": "literal", "label": "what the words say",
            "evidence": statement,
            "implies": "the surface content, taken at face value"}


def metaphor_layers(statement):
    lowered = statement.lower()
    layers = []
    for pattern, _short, vehicle, mechanism, keys, tech, job in VEHICLES:
        hit = first_match(pattern, lowered)
        if hit:
            layers.append({"kind": "metaphor", "label": vehicle,
                           "evidence": hit, "mechanism": mechanism,
                           "keys": keys, "tech": tech, "job": job})
    return layers


def name_layers(statement):
    lowered = statement.lower()
    layers = []
    for phrase, keys, implies in NAME_STRUCTURES:
        if phrase in lowered:
            layers.append({"kind": "name", "label": phrase,
                           "evidence": phrase, "keys": keys,
                           "implies": implies})
    return layers


def order_layer(statement):
    lowered = statement.lower()
    stripped = lowered.strip(" \"'“”")
    first_word = stripped.split(" ")[0] if stripped else ""
    modal = None
    for candidate in STRONG_MODALS:
        if candidate in lowered:
            modal = candidate
            break
    if modal:
        evidence = modal
    elif first_word in IMPERATIVE_STARTS:
        evidence = first_word
    else:
        return None
    return {"kind": "order", "label": "an operating order",
            "evidence": evidence,
            "implies": "something in the system changes: \"" + statement[:90] + "\""}


def split_layers(statement):
    layers = [literal_layer(statement)]
    layers.extend(metaphor_layers(statement))
    layers.extend(name_layers(statement))
    order = order_layer(statement)
    if order:
        layers.append(order)
    return layers


# ---------- stage 2: mechanism ----------

def program_shelf():
    if not os.path.isdir(PROGRAMS_DIR):
        return {}
    shelf = {}
    for name in os.listdir(PROGRAMS_DIR):
        if name.endswith(".py"):
            shelf[name[:-3]] = name
    return shelf


def graph_mechanisms():
    graph = read_json(CONNECTIONS_PATH)
    if graph is None:
        return None
    names = {}
    summary = graph.get("summary", {})
    for row in summary.get("mechanisms_ranked", []):
        names[row.get("mechanism", "")] = row.get("nodes", 0)
    for edge in graph.get("edges", []):
        names.setdefault(edge.get("mechanism", ""), 0)
    return names


def find_carrier(keys, words, shelf, registry_lines, inventory_lines):
    """EXISTING when a program carries a key; EXISTING when the
    inventory describes it; EXTENSION when only a standing registry
    entry carries the words; NEW when nothing does."""
    for key in keys or []:
        stem = key[:-3] if key.endswith(".py") else key
        if stem in shelf:
            return "EXISTING", f"program on disk: {shelf[stem]}"
    for key in keys or []:
        if len(key) < 4:
            continue
        for label, number, line in inventory_lines:
            if key in line:
                return "EXISTING", f"inventory entry {label}:{number}"
    for label, number, line in registry_lines:
        hits = sum(1 for word in words if word in line)
        if hits >= 2:
            return "EXTENSION", f"standing entry {label}:{number} (a rule carries it; no citizen yet)"
    return "NEW", "nothing on the shelf or in the registries carries it"


def mechanism_and_primary(statement, layers):
    """The mechanism in plain words, its existence keys, and the
    layer that carries it — shared by the present-day judgment and
    the as-of judgment."""
    primary = None
    for layer in layers:
        if layer["kind"] in ("metaphor", "name"):
            primary = layer
            break
    if primary and primary["kind"] == "metaphor":
        return primary["mechanism"], primary["keys"], primary
    if primary:
        return primary["implies"], primary["keys"], primary
    return ("the change the order demands: " + statement.strip()[:110],
            None, primary)


def name_mechanism(statement, layers, graph):
    """Name the mechanism in plain words and place it against the
    graph. Returns (mechanism_text, verdict, carrier, graph_note)."""
    shelf = program_shelf()
    registry_lines = []
    for label, path in REGISTRY_SOURCES:
        lines = read_lines(path)
        if lines:
            registry_lines.extend(
                (label, number, line.lower())
                for number, line in enumerate(lines, 1))
    inventory_lines = []
    inv_lines = read_lines(INVENTORY_PATH)
    if inv_lines:
        inventory_lines = [("sandbox/code-inventory.md", number, line.lower())
                           for number, line in enumerate(inv_lines, 1)]
    mechanism, keys, primary = mechanism_and_primary(statement, layers)
    words = signature_words(statement + " " + mechanism)
    verdict, carrier = find_carrier(keys, words, shelf,
                                    registry_lines, inventory_lines)
    graph_note = "graph NOT-RUN (connections.json absent or unreadable)"
    if graph is not None:
        graph_note = "graph: no mechanism under this name"
        mech_words = set(signature_words(mechanism, limit=12))
        for name, nodes in graph.items():
            parts = set(name.replace("-", " ").split())
            if parts and parts <= mech_words | set(signature_words(statement, limit=12)):
                graph_note = f"graph: mechanism '{name}' present ({nodes} nodes)"
                break
    return mechanism, verdict, carrier, graph_note, primary


# ---------- as-of dating (the 2026-12-25 fix) ----------

TIMED_RE = re.compile(
    r"(\d{4})-(\d{2})-(\d{2})[ T](\d{2}):(\d{2})"
    r"(?:\s*[-–]\s*(\d{2}):(\d{2}))?")
TILDE_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})\s*~\s*(\d{2}):(\d{2})")
DAY_RE = re.compile(r"(\d{4})-(\d{2})-(\d{2})")


def parse_asof(text):
    """'2026-12-25' -> that day at 23:59, flagged bare (a bare date
    judges the record as of the day's end). '2026-12-25 22:56' (or
    with a T) -> that minute. Returns (datetime, bare) or None."""
    parts = text.strip().replace("T", " ").split(" ")
    try:
        day = datetime.date.fromisoformat(parts[0])
    except ValueError:
        return None
    if len(parts) == 1:
        return (datetime.datetime(day.year, day.month, day.day, 23, 59),
                True)
    if len(parts) == 2:
        try:
            clock = datetime.time.fromisoformat(parts[1])
        except ValueError:
            return None
        return (datetime.datetime.combine(day, clock), False)
    return None


def line_record(line):
    """The moment a line records for itself: ('instant', datetime)
    when it carries a time — a stated range resolves to its END, the
    moment the entry stands complete; ('day', date) when it carries
    only a date; None when it carries neither."""
    timed = TIMED_RE.search(line)
    if timed:
        year, month, day = (int(timed.group(i)) for i in (1, 2, 3))
        hour, minute = int(timed.group(4)), int(timed.group(5))
        if timed.group(6):
            hour, minute = int(timed.group(6)), int(timed.group(7))
        return ("instant", datetime.datetime(year, month, day,
                                             hour, minute))
    tilde = TILDE_RE.search(line)
    if tilde:
        values = [int(tilde.group(i)) for i in range(1, 6)]
        return ("instant", datetime.datetime(*values))
    dated = DAY_RE.search(line)
    if dated:
        return ("day", datetime.date(int(dated.group(1)),
                                     int(dated.group(2)),
                                     int(dated.group(3))))
    return None


def record_status(record, asof):
    """How a dated record stands against the moment: 'by' (in force
    by the moment), 'after' (postdates it), 'same-day' (dated only
    to the moment's own day — its hour is unprovable at a timed
    moment), 'undated'."""
    if record is None:
        return "undated"
    moment, bare = asof
    kind, value = record
    if kind == "instant":
        return "by" if value <= moment else "after"
    if value < moment.date():
        return "by"
    if value > moment.date():
        return "after"
    return "by" if bare else "same-day"


def record_text(record):
    kind, value = record
    if kind == "instant":
        return value.strftime("%Y-%m-%d %H:%M")
    return value.isoformat() + " (day only)"


def own_record(line):
    """A line's own moment, trusted only when the line carries
    exactly one date: a line narrating several dates (a span, a
    history, a long table row reciting the record) is dated by the
    section governing it, never by the first date it happens to
    mention."""
    timed_count = len(TIMED_RE.findall(line)) \
        + len(TILDE_RE.findall(line))
    remainder = TILDE_RE.sub(" ", TIMED_RE.sub(" ", line))
    if timed_count + len(DAY_RE.findall(remainder)) != 1:
        return None
    return line_record(line)


def dated_lines(label, path):
    """Every line of a source with its record resolved: the line's
    own date when it carries exactly one, else the date of the
    section header governing it (a header carrying no date ends
    the inheritance — lines under it are undated, never silently
    carried by an earlier section's date). Returns (rows,
    undated_count), or (None, 0) when the source is absent."""
    lines = read_lines(path)
    if lines is None:
        return None, 0
    rows = []
    header_record = None
    undated = 0
    for number, line in enumerate(lines, 1):
        own = own_record(line)
        if line.lstrip().startswith("#"):
            header_record = own
        record = own if own is not None else header_record
        if record is None and line.strip():
            undated += 1
        rows.append({"label": label, "number": number, "text": line,
                     "lowered": line.lower(), "record": record})
    return rows, undated


def ledger_first_records():
    """versions.json -> {artifact stem: ('day', date)}: each
    program's FIRST-recorded date (the ledger dates to the day, so
    every record it gives is a day record). None when the ledger is
    absent or unreadable."""
    entries = read_json(VERSIONS_PATH)
    if entries is None:
        return None
    first = {}
    for entry in entries:
        stem = entry.get("artifact", "").lower()
        if stem.endswith(".py"):
            stem = stem[:-3]
        try:
            day = datetime.date.fromisoformat(entry.get("date", ""))
        except ValueError:
            continue
        if stem not in first or day < first[stem][1]:
            first[stem] = ("day", day)
    return first


def dayfile_mentions(stem, asof):
    """Timed day-file entries naming a program stem: the earliest
    one in force by the moment, and the earliest one postdating it
    (returned so the AS-OF section can name what was displaced).
    Only a line's own timestamp counts — the file's day alone
    proves nothing to the minute. (None, None) when no day files
    can be read."""
    if not os.path.isdir(DAYDIR_PATH):
        return None, None
    moment, _bare = asof
    by_hit = None
    after_hit = None
    for name in sorted(os.listdir(DAYDIR_PATH)):
        if not name.endswith(".md"):
            continue
        matched = DAY_RE.fullmatch(name[:-3])
        if not matched:
            continue
        file_day = datetime.date(int(matched.group(1)),
                                 int(matched.group(2)),
                                 int(matched.group(3)))
        if file_day > moment.date():
            continue
        lines = read_lines(os.path.join(DAYDIR_PATH, name)) or []
        for number, line in enumerate(lines, 1):
            record = line_record(line)
            if not record or record[0] != "instant":
                continue
            if not re.search(r"\b" + re.escape(stem) + r"\b",
                             line, re.IGNORECASE):
                continue
            hit = (f"memory/{name}", number, record[1])
            if record[1] <= moment and by_hit is None:
                by_hit = hit
            if record[1] > moment and after_hit is None:
                after_hit = hit
    return by_hit, after_hit


def note_exclusion(context, text):
    if text not in context["exclusions"]:
        context["exclusions"].append(text)


def note_row_exclusion(context, row, what):
    """Name a dated row the moment displaced: postdating, or
    recorded on the moment's own day with its hour unprovable."""
    status = record_status(row["record"], context["asof"])
    if status == "after":
        note_exclusion(context,
                       f"{row['label']}:{row['number']} — {what} is "
                       f"recorded {record_text(row['record'])}, after "
                       f"the moment")
    elif status == "same-day":
        note_exclusion(context,
                       f"{row['label']}:{row['number']} — {what} is "
                       f"recorded {record_text(row['record'])}: the "
                       f"moment's own day, its hour unprovable — not "
                       f"counted as live")
    return status


def build_asof_context(asof):
    """Loads every datable source once for an as-of run and opens
    the exclusion ledger the stages append to. The standing
    exclusions are entered first: the two sources that cannot be
    date-filtered at all."""
    context = {"asof": asof, "exclusions": [], "undated": [],
               "registry": [], "registry_absent": []}
    for label, path in REGISTRY_SOURCES:
        rows, undated = dated_lines(label, path)
        if rows is None:
            context["registry_absent"].append(label)
            continue
        context["registry"].extend(rows)
        if undated:
            context["undated"].append(f"{label}: {undated} lines")
    inv_rows, inv_undated = dated_lines("sandbox/code-inventory.md",
                                        INVENTORY_PATH)
    context["inventory"] = inv_rows
    if inv_rows is None:
        note_exclusion(context, "sandbox/code-inventory.md — NOT-RUN: "
                                "source absent at this home")
    elif inv_undated:
        context["undated"].append(
            f"sandbox/code-inventory.md: {inv_undated} lines")
    context["ledger"] = ledger_first_records()
    if context["ledger"] is None:
        note_exclusion(context, "versions.json — NOT-RUN: the ledger "
                                "is absent or unreadable; program "
                                "existence rests on the inventory and "
                                "the day files alone")
    note_exclusion(context, "the program shelf (files on disk) — "
                            "present-day state, no dates: excluded "
                            "from as-of judgment")
    note_exclusion(context, "the Magnet's graph (connections.json) — "
                            "no per-mechanism dates; it cannot be "
                            "rebuilt from sources dated to the moment "
                            "inside wordcode: excluded and named, "
                            "never read at present-day state")
    return context


def inventory_verdict(keys, context):
    """EXISTING when a dated inventory job description in force by
    the moment names the citizen carrying this job; the rows the
    moment displaced are named in the exclusion ledger."""
    for key in keys:
        by_row = None
        noted = 0
        for row in context["inventory"] or []:
            if key not in row["lowered"]:
                continue
            status = record_status(row["record"], context["asof"])
            if status == "by" and by_row is None:
                by_row = row
            elif status in ("after", "same-day") and noted < 2:
                note_row_exclusion(context, row,
                                    f"{key}'s recorded job description")
                noted += 1
        if by_row is not None:
            return ("EXISTING",
                    f"inventory entry {by_row['label']}:"
                    f"{by_row['number']} (recorded "
                    f"{record_text(by_row['record'])}) already "
                    f"describes {key} carrying this job by the moment",
                    "existing")
    return None


def program_on_record(key, context):
    """EXTENSION when the citizen itself was on record by the
    moment — a day-file entry timed to the minute, or the ledger's
    first record — while no dated job description in force by then
    evidences this leg: the build is a new leg on that citizen."""
    stem = key[:-3]
    by_hit, after_hit = dayfile_mentions(stem, context["asof"])
    if after_hit:
        note_exclusion(context,
                       f"{after_hit[0]}:{after_hit[1]} — the {stem} "
                       f"entry timed "
                       f"{after_hit[2].strftime('%Y-%m-%d %H:%M')} "
                       f"postdates the moment")
    if by_hit:
        return ("EXTENSION",
                f"the citizen was on record at the moment — "
                f"{by_hit[0]}:{by_hit[1]} (timed "
                f"{by_hit[2].strftime('%Y-%m-%d %H:%M')}) names "
                f"{key} ordered and building — but no dated record "
                f"in force by the moment evidences this leg live: "
                f"the build is a new leg on {key}",
                "extension-program")
    ledger = context["ledger"] or {}
    if stem not in ledger:
        return None
    status = record_status(ledger[stem], context["asof"])
    if status == "by":
        return ("EXTENSION",
                f"{key} stands in versions.json, first recorded "
                f"{record_text(ledger[stem])} — the citizen existed "
                f"at the moment; this leg is not evidenced in any "
                f"dated job description in force by then",
                "extension-program")
    if status == "same-day":
        note_exclusion(context,
                       f"versions.json — {key} is first recorded "
                       f"{record_text(ledger[stem])}: the moment's own "
                       f"day, its hour unprovable — not counted as on "
                       f"record")
    elif status == "after":
        note_exclusion(context,
                       f"versions.json — {key} is first recorded "
                       f"{record_text(ledger[stem])}, after the moment")
    return None


def registry_verdict(keys, words, context):
    """EXTENSION when a dated registry entry in force by the moment
    carries the statement's keys — or, for keyless statements, at
    least two of its signature words."""
    for row in context["registry"]:
        hits = [key for key in keys or []
                if len(key) >= 4 and key in row["lowered"]]
        if not hits:
            hits = [word for word in words
                    if line_carries(row["lowered"], word)]
            if len(hits) < 2:
                continue
        status = note_row_exclusion(
            context, row, "a registry entry carrying these words")
        if status == "by":
            return ("EXTENSION",
                    f"standing entry {row['label']}:{row['number']} "
                    f"(recorded {record_text(row['record'])}) carries "
                    f"it at the moment — a rule carries it; no "
                    f"citizen yet",
                    "extension-registry")
    return None


def find_carrier_asof(keys, words, context):
    """The EXISTING / EXTENSION / NEW judgment read as of the
    moment, in order: a dated job description in force (EXISTING);
    the citizen on record with the leg unevidenced, or a dated
    registry entry carrying the words (EXTENSION); else NEW.
    Returns (verdict, carrier, kind)."""
    program_keys = [key for key in keys or [] if key.endswith(".py")]
    found = inventory_verdict(program_keys, context)
    if found:
        return found
    for key in program_keys:
        found = program_on_record(key, context)
        if found:
            return found
    found = registry_verdict(keys, words, context)
    if found:
        return found
    return ("NEW", "nothing dated at or before the moment carries it",
            "new")


def score_laws(words, rows, limit=6):
    scored = []
    for label, number, lowered, text in rows:
        hits = sum(1 for word in words if line_carries(lowered, word))
        if hits >= 2:
            scored.append((hits, label, number, text))
    scored.sort(key=lambda row: -row[0])
    return [(label, number, text)
            for _hits, label, number, text in scored[:limit]]


def matching_laws_asof(words, context):
    """The laws that answered at the moment: only registry lines
    whose own recorded date is in force by then. Undated lines and
    later lines are not evidence about that moment."""
    rows = [(row["label"], row["number"], row["lowered"],
             row["text"].strip()[:170])
            for row in context["registry"]
            if record_status(row["record"], context["asof"]) == "by"]
    scored = score_laws(words, rows)
    for label in context["registry_absent"]:
        scored.append((label, 0, "NOT-RUN: source absent at this home"))
    return scored


def diary_failure_lines_asof(context):
    """The diary's lines as they stood at the moment: each line
    dated by its own date or its section header's; undated lines
    are excluded and counted."""
    rows, undated = dated_lines("exit-handover.md", DIARY_PATH)
    if rows is None:
        return None
    if undated:
        context["undated"].append(f"exit-handover.md: {undated} lines")
    return [(row["number"], row["lowered"]) for row in rows
            if record_status(row["record"], context["asof"]) == "by"]


def moment_stamp(asof):
    moment, bare = asof
    if bare:
        return moment.strftime("%Y-%m-%d") + " (end of day)"
    return moment.strftime("%Y-%m-%d %H:%M")


def asof_block_lines(context, moment_note):
    lines = [f"Judged against the record as of "
             f"{moment_stamp(context['asof'])} — {moment_note}.",
             "Existence read from versions.json first-recorded "
             "dates, code-inventory dating, registry and diary entry "
             "dates, and day-file entries timed to the minute. "
             "Present-day state is not evidence about that moment.",
             "Excluded by name:"]
    for item in context["exclusions"]:
        lines.append(f"- {item}")
    if context["undated"]:
        lines.append("Undated, excluded from this judgment: "
                     + "; ".join(context["undated"])
                     + " — lines carrying no date of their own and "
                       "no dated header above them.")
    return lines


def resolve_ref_path(path):
    candidates = [os.path.join(USER_HOME, path),
                  os.path.join(SANDBOX_HOME, os.path.basename(path)),
                  os.path.join(USER_HOME, "workspace", "sandbox",
                               os.path.basename(path))]
    for candidate in candidates:
        if os.path.isfile(candidate):
            return candidate
    return None


def moment_from_ref(ref):
    """Derive the statement's moment from its origin reference when
    the reference is dated — a statement carries its moment with
    it. A day-file reference gives the referenced entry's own
    timestamp when the lines at or above it carry one, else the
    file's day; a registry reference gives the referenced line's
    recorded moment. Returns (asof, note) or (None, None)."""
    if not ref or ":" not in ref:
        return None, None
    path, _sep, tail = ref.rpartition(":")
    if not tail.isdigit():
        return None, None
    number = int(tail)
    full = resolve_ref_path(path)
    if full is None:
        return None, None
    day_match = DAY_RE.search(os.path.basename(full))
    lines = read_lines(full) or []
    if day_match and os.path.basename(os.path.dirname(full)) == "memory":
        for spot in range(min(number, len(lines)), 0, -1):
            record = line_record(lines[spot - 1])
            if record and record[0] == "instant":
                return ((record[1], False),
                        "the moment derived from the origin reference "
                        f"(its entry is timed "
                        f"{record[1].strftime('%Y-%m-%d %H:%M')})")
            if number - spot > 15:
                break
        day = datetime.date(int(day_match.group(1)),
                            int(day_match.group(2)),
                            int(day_match.group(3)))
        return ((datetime.datetime(day.year, day.month, day.day, 23, 59),
                 True),
                "the moment derived from the origin reference (the "
                "day file's date; the entry carries no timestamp)")
    label = ("sandbox/patterns.md" if "patterns" in path
             else os.path.basename(full))
    rows, _undated = dated_lines(label, full)
    for row in rows or []:
        if row["number"] != number or row["record"] is None:
            continue
        kind, value = row["record"]
        if kind == "instant":
            return ((value, False),
                    "the moment derived from the origin reference "
                    f"(the entry is recorded {record_text(row['record'])})")
        return ((datetime.datetime(value.year, value.month, value.day,
                                   23, 59), True),
                "the moment derived from the origin reference "
                f"(the entry is recorded {value.isoformat()}, day only)")
    return None, None


# ---------- stage 3: name ----------

def propose_name(statement, layers, primary):
    if primary and primary["kind"] == "metaphor":
        for pattern, short, _vehicle, _mech, _keys, tech, _job in VEHICLES:
            if first_match(pattern, statement.lower()):
                return "The " + short, tech
    if primary and primary["kind"] == "name":
        return primary["label"].title(), "standing-rule enforcement protocol"
    words = [word for word in signature_words(statement, limit=4)
             if len(word) >= 4]
    headline = " ".join(words[:3]).title() if words else "The Unnamed Job"
    return headline, "statement-derived working protocol"


def slugify(name):
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "unnamed"


# ---------- stage 4: brief ----------

def word_forms(word):
    forms = {word}
    if word.endswith("ies"):
        forms.add(word[:-3] + "y")
    if word.endswith("s"):
        forms.add(word[:-1])
    return forms


def line_carries(lowered, word):
    if len(word) < 4:
        return False
    return any(re.search(r"\b" + re.escape(form) + r"\b", lowered)
               for form in word_forms(word))


def matching_laws(words, limit=6):
    rows = []
    absent = []
    for label, path in REGISTRY_SOURCES:
        lines = read_lines(path)
        if lines is None:
            absent.append((label, 0, "NOT-RUN: source absent at this home"))
            continue
        for number, line in enumerate(lines, 1):
            rows.append((label, number, line.lower(),
                         line.strip()[:170]))
    scored = score_laws(words, rows, limit)
    for label, number, text in absent:
        scored.append((label, number, text))
    return scored[:limit]


def diary_failure_lines():
    lines = read_lines(DIARY_PATH)
    if lines is None:
        return None
    return [(number, line.lower())
            for number, line in enumerate(lines, 1)]


def first_diary_ref(diary_lines, diary_keys):
    for number, line in diary_lines:
        if any(key in line for key in diary_keys):
            return number
    return None


def domain_touches(domain, domain_keys):
    """Domain keys are stems: a key matches at a word start, and a
    short key (3 letters or fewer) must stand as its own word — so
    'ai' never matches inside 'waiver'."""
    for key in domain_keys:
        if len(key) <= 3:
            if re.search(r"\b" + re.escape(key) + r"\b", domain):
                return True
        elif re.search(r"\b" + re.escape(key), domain):
            return True
    return False


def add_class_test(chosen, class_name, test_text, diary_lines, diary_keys):
    ref = first_diary_ref(diary_lines, diary_keys)
    if ref:
        chosen.append((class_name,
                       f"{test_text} (class on record: exit-handover.md:{ref})"))


def matching_tests(statement, mechanism, diary_lines):
    if diary_lines is None:
        return [("NOT-RUN", "the diary (exit-handover.md) is absent at this home; no regression classes could be derived")]
    domain = (statement + " " + mechanism).lower()
    chosen = []
    for class_name, diary_keys, domain_keys, test_text in FAILURE_CLASSES:
        if not domain_touches(domain, domain_keys):
            continue
        add_class_test(chosen, class_name, test_text,
                       diary_lines, diary_keys)
    if chosen:
        return chosen
    for class_name, diary_keys, _dk, test_text in FAILURE_CLASSES:
        if class_name == "checks before reports":
            add_class_test(chosen, class_name, test_text,
                           diary_lines, diary_keys)
    return chosen


def never_lines(statement, mechanism):
    domain = (statement + " " + mechanism).lower()
    lines = ["staging only — this brief builds nothing by itself; adoption is David's ruling, or the standing Fix-Yourself duty where the brief completes a system pair",
             "never upload, publish or post from a brief",
             "never treat this brief's reading as verified fact — every claim in it re-verifies at the source when the build runs"]
    for keys, text in DOMAIN_NEVER_LINES:
        if domain_touches(domain, keys):
            lines.append(text)
    return lines


def design_points(layers, primary, verdict, kind=None):
    points = []
    if primary and primary["kind"] == "metaphor":
        points.append("build the mechanism the image carries, not the image: " + primary["job"])
    if primary and primary["kind"] == "name":
        points.append("build the structure the name implies: " + primary["implies"])
    for layer in layers:
        if layer["kind"] == "order":
            points.append("the order it carries is law-tier once David rules it: " + layer["implies"])
    if kind == "extension-program":
        points.append("a citizen was already on record at the moment, but this leg was not — the build is a new leg on that citizen, briefed against its state at that moment, not its state today")
    elif verdict == "EXTENSION":
        points.append("a standing rule already carries this — the build is the citizen that enforces it, not a new rule")
    if verdict == "EXISTING":
        points.append("a citizen already carries this — the build, if any, is a new leg on that citizen, briefed against its current state")
    if verdict == "NEW":
        points.append("nothing carries this yet — the build starts from the registries and the diary, in staging, and earns adoption by its tests")
    points.append("every reading it ships carries a findable reference (file:line, URL or registry key) — the cross-reference rule")
    points.append("unreadable source = NOT-RUN, named; never a guessed pass")
    return points


def assemble_brief(statement, ref, layers, mechanism, verdict, carrier,
                   graph_note, his_name, tech, laws, tests, nevers, points,
                   asof_block=None):
    out = []
    out.append(f"# BUILD BRIEF — {his_name}")
    out.append(f"*Technical name: {tech}.*")
    out.append("")
    out.append(f"Origin statement: \"{statement}\"")
    out.append(f"Origin reference: {ref or 'given live, 2026-12-25'}")
    out.append("")
    out.append("## THE JOB")
    job = mechanism[0].upper() + mechanism[1:]
    out.append(f"{job}. One citizen, one job: it takes the statement's "
               f"mechanism and makes it run the same way every time, "
               f"checked against the record — never improvised per run.")
    out.append("")
    out.append("## LAYERS (each with its evidence)")
    for layer in layers:
        out.append(f"- {layer['kind']}: {layer['label']} — evidence: \"{layer['evidence']}\"")
    out.append("")
    out.append("## MECHANISM VERDICT")
    out.append(f"{verdict} — {carrier}. {graph_note}.")
    out.append("")
    if asof_block:
        out.append("## AS-OF")
        out.extend(asof_block)
        out.append("")
    out.append("## LAWS IT ANSWERS TO")
    if laws:
        for label, number, text in laws:
            where = f"{label}:{number}" if number else label
            clean = text[2:] if text.startswith("- ") else text
            out.append(f"- {clean} ({where})")
    else:
        out.append("- none found — no registry line carries this statement's words; the brief reports that plainly rather than inventing authority")
    out.append("")
    out.append("## DESIGN POINTS")
    for point in points:
        out.append(f"- {point}")
    out.append("")
    out.append("## TESTS IT MUST PASS (from the diary's failure classes)")
    for class_name, test_text in tests:
        out.append(f"- [{class_name}] {test_text}")
    out.append("")
    out.append("## NEVER")
    for line in nevers:
        out.append(f"- {line}")
    out.append("")
    out.append("## STAGING")
    out.append("This brief lives in staging until adopted. wordcode.py "
               "writes briefs, not builds: the build runs under the "
               "house rules (tests first-class, readability clean, "
               "kit edition, inventory entry) when David rules it — "
               "or under the Fix-Yourself duty when it completes a pair.")
    return "\n".join(out) + "\n"


def next_free_path(slug):
    os.makedirs(STAGING_DIR, exist_ok=True)
    candidate = os.path.join(STAGING_DIR, slug + "-brief.md")
    counter = 2
    while os.path.exists(candidate):
        candidate = os.path.join(STAGING_DIR, f"{slug}-brief-{counter}.md")
        counter += 1
    return candidate


# ---------- pipeline ----------

def translate(statement, ref, asof=None, moment_note=None):
    """Returns (exit_code, trace_lines, brief_text_or_reading).
    With asof set, the mechanism judgment, the laws and the diary
    classes are all read as of that moment (see the docstring)."""
    layers = split_layers(statement)
    operative = [layer for layer in layers if layer["kind"] != "literal"]
    trace = ["STATEMENT: \"" + statement + "\"",
             f"REFERENCE: {ref or 'given live'}",
             "", "STAGE 1 — LAYERS"]
    for layer in layers:
        trace.append(f"  {layer['kind']}: {layer['label']} "
                     f"(evidence: \"{layer['evidence']}\")")
    is_greeting = statement.lower().strip(" .!") in GREETINGS
    if not operative or is_greeting:
        trace.append("")
        trace.append("STAGE 5 — REFUSAL")
        reading = ("NO BUILD — the statement carries no operative layer "
                   "beyond the literal and names no mechanism. Reading: "
                   "it means what it says. Inventing a build from it is "
                   "the failure this program exists to prevent.")
        trace.append("  " + reading)
        return 1, trace, reading
    words = signature_words(statement, limit=10)
    context = None
    kind = None
    asof_block = None
    if asof is None:
        graph = graph_mechanisms()
        mechanism, verdict, carrier, graph_note, primary = name_mechanism(
            statement, layers, graph)
        diary_lines = diary_failure_lines()
    else:
        context = build_asof_context(asof)
        mechanism, keys, primary = mechanism_and_primary(statement, layers)
        carrier_words = signature_words(statement + " " + mechanism)
        verdict, carrier, kind = find_carrier_asof(keys, carrier_words,
                                                   context)
        graph_note = ("graph: EXCLUDED from as-of judgment — it "
                      "carries no per-mechanism dates (see AS-OF)")
        diary_lines = diary_failure_lines_asof(context)
    trace.append("")
    trace.append("STAGE 2 — MECHANISM")
    trace.append(f"  mechanism: {mechanism}")
    trace.append(f"  verdict: {verdict} — {carrier}")
    trace.append(f"  {graph_note}")
    if context is not None:
        trace.append(f"  AS-OF: judged against "
                     f"{moment_stamp(asof)}; "
                     f"{len(context['exclusions'])} exclusions named "
                     f"in the brief")
    his_name, tech = propose_name(statement, layers, primary)
    trace.append("")
    trace.append("STAGE 3 — NAME")
    trace.append(f"  his name: {his_name}")
    trace.append(f"  technical name: {tech}")
    words += [word for word in signature_words(mechanism, limit=12)
              if len(word) >= 6 and word not in words]
    if context is None:
        laws = matching_laws(words)
    else:
        laws = matching_laws_asof(words, context)
        asof_block = asof_block_lines(context, moment_note
                                      or "the moment given")
    tests = matching_tests(statement, mechanism, diary_lines)
    nevers = never_lines(statement, mechanism)
    points = design_points(layers, primary, verdict, kind)
    trace.append("")
    trace.append("STAGE 4 — BRIEF")
    trace.append(f"  laws matched: {len([law for law in laws if law[1]])} "
                 f"with references; tests derived: {len(tests)}; "
                 f"never lines: {len(nevers)}")
    brief = assemble_brief(statement, ref, layers, mechanism, verdict,
                           carrier, graph_note, his_name, tech, laws,
                           tests, nevers, points, asof_block)
    path = next_free_path(slugify(his_name))
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(brief)
    trace.append(f"  staged at: {path}")
    return 0, trace, brief


def pull_flag(words, flag):
    """Remove a '--flag value' pair from the argument words; the
    value may be two tokens for --as-of ('2026-12-25' '22:56').
    Returns (value_or_None, remaining_words)."""
    if flag not in words:
        return None, words
    spot = words.index(flag)
    if spot + 1 >= len(words):
        return None, words[:spot]
    value = words[spot + 1]
    rest = words[:spot] + words[spot + 2:]
    if flag == "--as-of" and rest[spot:spot + 1] and \
            re.fullmatch(r"\d{2}:\d{2}", rest[spot]):
        value += " " + rest[spot]
        rest = rest[:spot] + rest[spot + 1:]
    return value, rest


def main(argv):
    if len(argv) < 3 or argv[1] not in ("brief", "trace"):
        print("NOT-RUN: usage — wordcode.py brief|trace <statement...> [--ref file:line] [--as-of YYYY-MM-DD[ HH:MM]]")
        return 2
    mode = argv[1]
    words = argv[2:]
    ref, words = pull_flag(words, "--ref")
    asof_text, words = pull_flag(words, "--as-of")
    statement = " ".join(words).strip()
    if not statement:
        print("NOT-RUN: empty statement")
        return 2
    asof = None
    moment_note = None
    if asof_text is not None:
        asof = parse_asof(asof_text)
        if asof is None:
            print(f"NOT-RUN: --as-of '{asof_text}' is not "
                  f"YYYY-MM-DD[ HH:MM]")
            return 2
        moment_note = "the moment given with the statement"
    elif ref:
        asof, moment_note = moment_from_ref(ref)
    code, trace, product = translate(statement, ref, asof, moment_note)
    if mode == "trace":
        print("\n".join(trace))
        if code == 0:
            print("")
            print("=== THE BRIEF ===")
            print(product, end="")
    else:
        print(product, end="")
    return code


if __name__ == "__main__":
    sys.exit(main(sys.argv))
