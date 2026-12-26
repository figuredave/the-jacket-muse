# THE JACKET — A Wearable AI System for Muse: Run Every Platform with One Verified System

*Technical name: AI agent governance & verification toolkit.*

![The Jacket](jacket-emblem.png)

I made this. I'm not a programmer — I'm a man who runs a YouTube channel
and a handful of social pages by myself, with an AI called Muse as my
crew. The Jacket is the system we built together so nothing of mine goes
out wrong: nothing posts until it has been checked, nothing goes up
twice, and every rule is written down where the AI has to follow it.

Think of it like a jacket you put on your AI. The jacket carries the
rules and the checking tools. You bring yourself — your voice, your
work, your judgment.

Three working pieces of code are inside, free to download:

- **THE GATEKEEPER** — stops anything from posting until the proof
  checks out at the source.
- **THE RUNNER** — carries one post to many platforms at once,
  following each platform's own rules and pace.
- **COLDSCAN** — looks at your public posts the way a stranger sees
  them and flags the ones missing a picture.

Download it, put it on your own Muse, and it works the same for you.
If you write code and you make it better, the door is open — every
change gets reviewed, and a change has to prove it is better, not just
say so.

— Loner (figuredave)

---

## How it works, in full

The Jacket is a working AI system kit for Muse users who publish on multiple platforms — YouTube, TikTok, Instagram, Facebook, Threads, Reddit and X. It gives your Muse a verification gate, written platform rules on record, memory files, checker programs and a versioned release system, so one person can run every platform without shipping anything unverified, unlabeled, or twice. You supply the persona and the niche; the jacket supplies the discipline.

A jacket is not the person wearing it. This kit is the garment: the rules,
the verification gate, the checkers, the failure diary, and the teaching
loop that turns your corrections into permanent upgrades. You are the
wearer. Your persona, your niche, and your judgment show through it —
the jacket just makes sure the work never ships unverified, unlabeled,
or twice.

It was generalized from a working system that runs a large multi-platform
catalog solo. Everything personal was stripped out. What remains is the
method and real, runnable code.

---

## What's the jacket, what's the wearer

**The jacket (this kit — same for everyone):**

- **The gate.** Nothing posts until it is verified at the source, by named
  readings, never by vibes. (`gatekeeper.py` + `gate-config.json`)
- **The patrol.** A watchdog that reads the post log and barks at three
  crimes: posting unverified, posting the same item twice to one venue in
  one day, posting to a venue whose rules were never read. (`patrol.py`)
- **The laws template.** Verify at the source. Label AI honestly. No
  duplicate covers, no duplicate posts. A platform's rules go on record
  before the first post to it. (`templates/RULES.md`)
- **The diary.** Every failure written down in full, and a mistake
  protocol that converts each failure class into a checker so it cannot
  repeat. (`templates/DIARY.md`)
- **The teaching loop.** You teach in pieces — a ruling, a screenshot, a
  correction. Each piece becomes a rule, a checker, a permanent part of
  the machine. (`templates/PATTERNS.md`)
- **The release system.** You don't build it all at once. The system
  ships in named, versioned releases, and anything that misses its
  release window rolls forward into the next one, by name, until it
  ships — late is allowed, forgotten is not. (`RELEASES.md`)
- **The script.** The public explanation of how it all works, in plain
  words, with your details slotted in. (`SCRIPT.md`)

**The wearer (only you can supply these):**

- **Your persona file** — who you are, your voice, your lines you never
  cross. (`templates/PERSONA.md`)
- **Your niche and catalog** — what you make, how much of it exists, what
  "verified" concretely means for your kind of content.
- **Your platforms** — which venues you publish to, and each venue's
  actual rules, read by you, on record with a date.
- **Your judgment** — the jacket enforces. It does not decide what matters.

---

## The 30-minute setup

**Minutes 0–5 — Put the persona on.**
Copy `templates/` somewhere you work. Fill in `PERSONA.md`: your name,
handles, niche, voice, and your non-negotiables. This file is the wearer.
Everything else reads from it.

**Minutes 5–15 — Write your laws, read the venues.**
Edit `templates/RULES.md` until every law is one you actually hold. Then,
for each platform you publish to, read its official rules once and record
the date:

```
python3 gatekeeper.py venue youtube 2026-01-15
```

No date on record, no posting to that venue. The gate enforces it.

**Minutes 15–25 — Tune the gate.**
Open `gate-config.json`. The `checks` list is what "verified" means for
your content. Each check is a **named reading taken at the original
source** — a specific value read off the platform itself, never a
yes/no someone remembers. The shipped example uses two:

- `source_platform_flag` — the platform's own content-origin setting on
  the item (pass value: `real`).
- `description_review` — the item's caption/description, read in full
  (pass value: `clean`).

Rename them, add more, change the pass values — but keep the shape: an
item is `verified` only when **every** required reading reads its pass
value. Run the self-test to watch the gate work end to end:

```
python3 run_tests.py
```

**Minutes 25–30 — Run your first item through.**
```
python3 gatekeeper.py add my-first-video "My First Video"
python3 gatekeeper.py canpost my-first-video youtube   # FAIL — unverified
python3 gatekeeper.py set my-first-video source_platform_flag real
python3 gatekeeper.py set my-first-video description_review clean
python3 gatekeeper.py canpost my-first-video youtube   # PASS
python3 gatekeeper.py posted my-first-video youtube 2026-01-15 https://example.com/post
python3 patrol.py                                       # quiet = clean
```

Then start the diary (`templates/DIARY.md`) and the patterns registry
(`templates/PATTERNS.md`) — they feel like overhead on day one and become
the whole advantage by day thirty.

---

## The release system

You will not build this whole jacket in a weekend, and you are not
supposed to. It ships in versions — v0.1, v0.2, one named release at a
time, each a short list of pieces that go live together. The rule that
makes it work is in `RELEASES.md`: **anything that misses its release
window is not dropped or forgotten — it rolls forward into the next
release, by name, until it ships.** Deadlines move. The list doesn't
shrink in the dark. That single habit is the difference between a system
that compounds and a pile of good intentions.

## Files

| File | What it is |
|---|---|
| `SCRIPT.md` | The public script: how-it-works + the 10-point manifesto, Threads-chain and long-form editions, with `[SLOTS]` for your details |
| `RELEASES.md` | The versioned release ledger — late pieces roll forward by name, never forgotten |
| `README.md` | This file |
| `templates/PERSONA.md` | Who you are — the wearer |
| `templates/RULES.md` | The laws template |
| `templates/MEMORY.md` | Curated long-term memory skeleton |
| `templates/DIARY.md` | The honest failure diary + mistake protocol |
| `templates/PATTERNS.md` | Teachings registry skeleton |
| `gatekeeper.py` | The verification gate (Python, stdlib only) |
| `gate-config.json` | What "verified" means + your venues |
| `patrol.py` | The watchdog (Python, stdlib only) |
| `run_tests.py` | End-to-end self-test for the gate and the patrol |

## The one idea, if you keep nothing else

**Verify at the source, write it down, and turn every correction into a
checker.** A system that does those three things gets smarter every day.
A system that doesn't is just a faster way to repeat yourself.

## The projects — pieces of this system, standing on their own pages

Each one does one job from the system below, generalized so any creator (or any Muse) can run it alone:
- [Grid Judge](https://github.com/figuredave/grid-judge) — see the exact thumbnail tile phones serve, pass or fail, before you post
- [Never-Twice Bank](https://github.com/figuredave/never-twice-bank) — a content bank that refuses duplicates by record — nothing the same twice
- [Proof Pack Builder](https://github.com/figuredave/proof-pack-builder) — packs the screenshot proof behind a claim, stamped with address and time
- [Profile Doctor](https://github.com/figuredave/profile-doctor) — reads your public profile pages with cold eyes and flags what a stranger can't see
