"""THE DECODER'S PROFILE LAYER — one speaker's speech-pattern profile.

David's order (2026-12-26 00:10): "Speak on my mumble-to-speak
patterns — that'd be a good app to understand more, and research and
add to." This is the layer that stands beside the Decoder's
substitution table (decoder.py + decoder.json): the table holds the
proven word-for-word substitutions; this profile holds the HABITS —
the phonetic and structural patterns of one speaker that predict
which garbles to expect before they arrive, and how his messages are
shaped once they do. Every habit is marked PROVEN (a recorded
instance cited, the Decoder's own law) or PATTERN-INFERRED (research
+ his confirmed habits, labeled as inference in the entry itself —
an inference never testifies as an instance).

RESEARCH (Google First, David's rule) — what the design takes:
- Project Euphonia (Google Research): ASR for disordered speech
  fails at 50-90% WER unadapted, but personalization is viable with
  as little as 3-4 minutes of one speaker's recorded speech (layer
  freezing). Take: a SMALL per-speaker sample set, honestly kept,
  beats a large generic one — his day-file quote records are that
  sample set, and each recorded instance is a labeled pair.
  (research.google/blog/responsible-ai-at-google-research-ai-for-social-good)
- On-device personalization (Shor et al., arXiv:2106.10259): 50
  short utterances per speaker cut median WER by 71% and lifted
  task success from 40% to 81%. Take: the sample count needed is
  dozens, not thousands — the profile grows one correction at a
  time and is useful from the first entries.
- Project Relate (Google): a personalized model per speaker, built
  from prompted samples, plus CUSTOM CARDS — the speaker's own
  proper nouns and personal vocabulary, recorded across 3-5 cards
  each. Take: personal vocabulary is a first-class channel. His
  citizen names are his custom cards, which is why the Decoder
  keeps names in their own section, never as garbles.
  (sites.research.google/relate/help)
- Learning from corrections (Yu et al., Microsoft Research,
  ICSLP 2004): a dictation system that learns from the user's own
  corrections gains most from NEW WORDS (lexicon), then from
  learned pronunciations, then from a cache language model. Take:
  his corrections are the training signal, ranked the same way —
  a new name/word learned outweighs a pronunciation refined.
- PhoenixDSR (ICASSP 2026): human listeners adapt to dysarthric
  speech by (i) discovering the speaker's SPECIFIC phoneme
  confusions and (ii) repairing with linguistic context; the system
  form is a speaker-specific confusion matrix used as a Bayesian
  prior over a global one. Take: that is exactly this two-layer
  shape — the profile is the prior (which confusions this speaker
  produces), the table is the learned confusion set, the read is
  the context repair.
- Adapt4Me (arXiv:2603.20112): greedy phoneme/biphone coverage
  profiles a new speaker in minutes, and model UNCERTAINTY is shown
  to the user, never hidden. Take: uncertainty stays explicit —
  the profile marks its inferences as inferences, and the Decoder
  prints UNRESOLVED rather than guessing past a gap.

THE PROFILE (decoder-profile.json, beside this file): sections
phonetic_habits (how his speech reaches text) and structural_habits
(how his messages are built). Integrity, enforced at load: a PROVEN
entry with no recorded instance is refused, naming the entry — the
Decoder's table law, unchanged. A PATTERN-INFERRED entry must carry
its basis and its label; an inferred entry wearing the proven label
is refused the same way.

COMMANDS:
  decoder_profile.py profile          the habits, with their marks
  decoder_profile.py check            integrity + table-gap notes
  decoder_profile.py hints "<text>"   which habits a message shows

Exit codes: 0 = done, 1 = profile refused, 2 = NOT-RUN or usage.
"""

import importlib.util
import json
import re
import sys
from pathlib import Path

HOME = Path(__file__).resolve().parent
PROFILE_PATH = HOME / "decoder-profile.json"
SECTIONS = ("phonetic_habits", "structural_habits")

# Fallback verb set for the hint scan when the Decoder itself is not
# beside this program; the Decoder's own VERBS win when it is.
LOCAL_VERBS = frozenset("""
make fix write build check go put treat is are was were do does have
has say said tell want need keep get take run runs set show find
""".split())


class ProfileRefused(Exception):
    """A profile entry failed integrity; the entry is named."""


def load_profile(path=PROFILE_PATH):
    """Load and integrity-check the profile. The marks are the law:
    PROVEN requires a recorded instance; PATTERN-INFERRED requires
    its basis and may not wear the proven label."""
    if not path.exists():
        return None
    profile = json.loads(path.read_text(encoding="utf-8"))
    for section in SECTIONS:
        for entry in profile.get(section, []):
            name = entry.get("habit", "?")
            status = entry.get("status")
            if status == "proven" and not entry.get("evidence"):
                raise ProfileRefused(
                    f"{section} entry '{name}' is marked PROVEN with no"
                    " recorded instance — refused")
            if status == "pattern-inferred" and not entry.get("basis"):
                raise ProfileRefused(
                    f"{section} entry '{name}' is PATTERN-INFERRED with"
                    " no basis stated — refused")
            if status not in ("proven", "pattern-inferred"):
                raise ProfileRefused(
                    f"{section} entry '{name}' carries unknown status"
                    f" '{status}' — refused")
    return profile


def all_habits(profile):
    """Every habit entry, section-tagged, in file order."""
    out = []
    for section in SECTIONS:
        for entry in profile.get(section, []):
            out.append((section, entry))
    return out


def load_decoder():
    """The Decoder module when it stands beside this program."""
    path = HOME / "decoder.py"
    if not path.exists():
        return None
    spec = importlib.util.spec_from_file_location("decoder", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def table_garble_set(table):
    """The garbles and names the Decoder's table already covers."""
    covered = set()
    if table is None:
        return covered
    for entry in table.get("substitutions", []):
        if entry.get("status") == "live":
            covered.add(entry["garble"].lower())
    for entry in table.get("names", []):
        if entry.get("status") == "live":
            covered.add(entry["phrase"].lower())
    return covered


def phonetic_examples(profile):
    """The substitution examples — the only examples the table-gap
    check applies to. Structural examples illustrate shapes, not
    garbles, and are never charged against the table."""
    for entry in profile.get("phonetic_habits", []):
        yield from entry.get("examples", [])


def table_gaps(profile, table):
    """Phonetic examples whose in_table mark disagrees with the
    Decoder's table as it stands — the two layers contradicting each
    other. A disagreement is a note, never a refusal."""
    covered = table_garble_set(table)
    gaps = []
    for example in phonetic_examples(profile):
        raw = example["raw"].lower()
        if example.get("in_table") is False and raw in covered:
            gaps.append((example, "marked not-in-table but the table covers it"))
        elif example.get("in_table") is True and raw not in covered:
            gaps.append((example, "marked in-table but the table does not cover it"))
    return gaps


def known_table_gaps(profile, table):
    """Recorded substitutions the table has NOT caught yet — the
    profile standing ahead of the table. Named, never silently
    absorbed: the catch route is the Decoder's own learn command,
    run by whoever owns the table, with the recorded instance."""
    covered = table_garble_set(table)
    return [example for example in phonetic_examples(profile)
            if example.get("in_table") is False
            and example["raw"].lower() not in covered]


def message_hints(raw, profile, table):
    """Which profile habits a raw message exhibits. Deterministic
    shape checks only — the same shapes the habits describe — each
    hint carrying the observation that fired it."""
    hints = []
    tokens = raw.split()
    lowered = raw.lower()
    verbs = LOCAL_VERBS
    decoder = load_decoder()
    if decoder is not None:
        verbs = decoder.VERBS
    cores = {re.sub(r"[^a-z']", "", t.lower()) for t in tokens}
    has_verb = bool(cores & verbs)
    habit_ids = {entry["habit"] for _, entry in all_habits(profile)}

    def add(habit, why):
        if habit in habit_ids:
            hints.append((habit, why))

    if len(tokens) <= 5 and not has_verb:
        add("name-first-fragment", f"{len(tokens)} tokens, no verb — a naming shape")
    elif len(tokens) <= 5:
        add("short-burst-full-order", f"{len(tokens)} tokens — a burst, read as a whole order")
    if tokens and re.sub(r"[^a-z]", "", tokens[-1].lower()) == "coded":
        add("suffix-compression", "ends in 'coded' — the build pipeline in one suffix")
    marks = sum(raw.count(mark) for mark in ",.;:")
    if len(tokens) > 12 and marks * 8 < len(tokens):
        add("stacked-followups",
            f"{len(tokens)} tokens, {marks} punctuation marks — chained fragments")
    if table is not None:
        for entry in table.get("substitutions", []):
            if entry.get("status") != "live":
                continue
            garble = entry["garble"].lower()
            if garble in lowered:
                add("sound-alike-name-rendering",
                    f"carries the proven garble '{entry['garble']}' -> '{entry['reading']}'")
                break
    return hints


def require_profile():
    """The loaded profile, or None with the NOT-RUN line printed —
    the one shape all three commands share."""
    profile = load_profile()
    if profile is None:
        print("NOT-RUN: decoder-profile.json is not beside decoder_profile.py")
    return profile


def cmd_profile(profile):
    print(profile.get("speaker", ""))
    for section, entry in all_habits(profile):
        mark = "PROVEN" if entry["status"] == "proven" else "PATTERN-INFERRED"
        print(f"\n[{mark}] {entry['habit']} ({section})")
        print(f"  {entry['description']}")
        if entry["status"] == "proven":
            print(f"  evidence: {', '.join(entry['evidence'])}")
        else:
            print(f"  basis: {entry['basis']}")
        for example in entry.get("examples", []):
            print(f"  example: \"{example['raw']}\" -> {example['read']}")
    return 0


def cmd_check(profile):
    proven = sum(1 for _, e in all_habits(profile) if e["status"] == "proven")
    inferred = sum(1 for _, e in all_habits(profile) if e["status"] == "pattern-inferred")
    print(f"profile integrity: OK — {proven} proven (all cited), {inferred} pattern-inferred (all labeled)")
    decoder = load_decoder()
    if decoder is None:
        print("table check: NOT-RUN — decoder.py is not beside this program")
        return 0
    table = decoder.load_table()
    for example, why in table_gaps(profile, table):
        print(f"TABLE NOTE: \"{example['raw']}\" -> {example['read']}: {why}")
    for example in known_table_gaps(profile, table):
        print(f"TABLE GAP (recorded, not yet in the Decoder's table): "
              f"\"{example['raw']}\" -> {example['read']} — the catch route is "
              "decoder.py learn, run with its recorded instance as evidence")
    return 0


def cmd_hints(profile, raw):
    decoder = load_decoder()
    table = decoder.load_table() if decoder is not None else None
    hints = message_hints(raw, profile, table)
    print(f"HINTS for: \"{raw}\"")
    if not hints:
        print("  no profile habit fires — read at face value")
    for habit, why in hints:
        print(f"  {habit}: {why}")
    return 0


def main(argv):
    if not argv:
        print(__doc__.split("COMMANDS:")[1].split("Exit codes:")[0].strip())
        return 2
    command, rest = argv[0], argv[1:]
    shapes = {"profile": 0, "check": 0, "hints": 1}
    if command not in shapes or len(rest) != shapes[command]:
        print("usage: decoder_profile.py profile | check | hints \"<text>\"")
        return 2
    try:
        profile = require_profile()
        if profile is None:
            return 2
        if command == "profile":
            return cmd_profile(profile)
        if command == "check":
            return cmd_check(profile)
        return cmd_hints(profile, rest[0])
    except ProfileRefused as refused:
        print(f"PROFILE REFUSED: {refused}")
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
