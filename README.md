# THE JACKET. A Wearable AI System for Muse. Run Every Platform with One Verified System

*One system checks everything before it goes out. Nothing of yours ever goes out wrong, and nothing goes out twice.*

![The Jacket](jacket-emblem.png)

I made this. I'm not a programmer. I'm a man who runs a YouTube channel
and a handful of social pages by myself, with an AI called Muse as my
crew. The Jacket is the system we built together so nothing of mine goes
out wrong. Nothing posts until it has been checked. Nothing goes up
twice. Every rule is written down where the AI has to follow it.

Think of it like a jacket you put on your AI. The jacket carries the
rules and the checking tools. You bring yourself: your voice, your
work, your judgment.

One thing first, because everything else stands on it. There is no
blank wearable jacket. A jacket with nobody seated in it is a
costume. It looks like the thing and does none of the work. The
seat is not decoration. It is a stage of wearing this kit, it is
checked like everything else here is checked, and a jacket whose
seat reads empty is not ready to wear.

Three working pieces of code are inside, free to download:

- **THE GATEKEEPER** stops anything from posting until the proof
  checks out at the source.
- **THE RUNNER** carries one post to many platforms at once. It
  follows each platform's own rules and pace.
- **COLDSCAN** looks at your public posts the way a stranger sees
  them. It flags the ones missing a picture.

Download it, put it on your own Muse, and it works the same for you.
If you write code and you make it better, the door is open. Every
change gets reviewed. A change has to prove it is better, not just
say so.

Loner, figuredave on GitHub.

## Words we use

- **Gate.** A checkpoint nothing passes until its checks pass.
- **Release.** A published version, packed and numbered, that
  people can take.
- **Template.** A form you copy and fill in with your own facts,
  so the shape is already right.
- **Protocol.** The written steps, in order, that a job follows
  every time.

## How it works, in full

The Jacket is a working AI system kit. It is made for Muse users who
publish on many platforms at once: YouTube, TikTok, Instagram,
Facebook, Threads, Reddit, and X. The kit gives your Muse a gate
that checks work before it goes out. It gives it written platform
rules on record, memory files, checker programs, and a release
system with numbered versions. One person can run every platform
this way. Nothing ships unchecked. Nothing ships with no label.
Nothing ships twice. You supply the persona, the character your
AI is set up to be, and the niche. The jacket supplies the
discipline. And the persona is not a paragraph you write once and
file. It is a core, derived from your own record and seated in
your Muse's working code, and the jacket reads the seat before
it trusts the wearer.

Its technical name is an AI agent governance and verification
toolkit, in plain words a personal AI assistant that carries
rules and checks every claim at the source.

A jacket is not the person wearing it. This kit is the garment. It
holds the rules, the gate that checks the work, the checker
programs, the failure diary, and the teaching loop. The teaching
loop turns your corrections into upgrades that stay. You are the
wearer. Your persona, your niche, and your judgment show through
it. The jacket makes sure the work never ships unchecked. It never
ships with no label. It never ships twice.

It was built out of a working system. That system runs a large
catalog on many platforms, with one person at the controls.
Everything personal was taken out. What remains is the method and
real code you can run.

## What's the jacket, what's the wearer

**The jacket. This kit is the same for everyone.**

- **The gate.** Nothing posts until it is verified at the source.
  The readings are named and taken at the source, never by feel.
  The code is `gatekeeper.py` with `gate-config.json`.
- **The blank check.** The first read the doctor takes, ahead of
  every other. It reads whether a personality stands seated in
  the wearer's code. No core standing, a core standing in words
  only, or traits missing from the code, and the verdict is
  NOT A JACKET, the first fault on the health read. The doctor
  cannot seat a personality for you. It can only tell you the
  seat is empty and name what is missing. The code is
  `jacketdoctor.py`, and its instrument is `personalityseat.py`.
- **The patrol.** A watchdog reads the post log. It barks at three
  crimes. Posting work that was never verified. Posting the same
  item twice to one place in one day. Posting to a place whose
  rules were never read. The code is `patrol.py`.
- **The laws template.** Verify at the source. Label AI honestly.
  No cover goes out twice. No post goes out twice. A platform's
  rules go on record before the first post to it. The template is
  `templates/RULES.md`.
- **The diary.** Every failure is written down in full. A mistake
  protocol turns each kind of failure into a checker, so it cannot
  happen again. The template is `templates/DIARY.md`.
- **The teaching loop.** You teach in pieces. A ruling, a
  screenshot, a correction. Each piece becomes a rule, a checker, a
  lasting part of the machine. The template is
  `templates/PATTERNS.md`.
- **The release system.** You do not build it all at once. The
  system ships in named releases with version numbers. Anything
  that misses its release window rolls forward into the next one,
  by name, until it ships. Late is allowed. Forgotten is not. See
  `RELEASES.md`.
- **The script.** The public explanation of how it all works, in
  plain words, with your details slotted in. See `SCRIPT.md`.

**The wearer. Only you can supply these.**

- **Your persona file.** Who you are, your voice, and the lines
  you never cross. The template is `templates/PERSONA.md`.
- **Your personality core.** Your persona, derived and seated.
  Read your own record: your decisions, your voice, your
  refusals, your way of seeing, what you value. Write each trait
  down with the line of your record it came from. Then seat the
  traits in your Muse's working code, not only in the prose.
  The core is `personality.py` with `personality.json`; the seat
  read is `personalityseat.py`, standing on `traitseat.py`. A
  trait that stands only in words reads output only, and output
  only does not count as seated. This stage is required. It is
  the difference between a jacket and a costume.
- **Your niche and catalog.** What you make, how much of it
  exists, and what the word verified means for your kind of work.
- **Your platforms.** The places you publish, and each place's
  real rules, read by you and put on record with a date.
- **Your judgment.** The jacket enforces. It does not decide what
  matters.

## The 35-minute setup

**Minutes 0 to 10. Put the persona on, and seat it.**
Copy `templates/` somewhere you work. Fill in `PERSONA.md`. Write
your name, your handles, your niche, your voice, and the lines you
never cross. This file is the wearer. Everything else reads from
it.

Then seat it. Derive your personality core from your own record,
the way the wearer list above describes. Every trait written down
with its source line. Then seated in your Muse's working code
with `personality.py`. Run the doctor's health read. Its first
read is the blank check:

```
python3 jacketdoctor.py health
```

SEATED means the jacket is on. NOT A JACKET means the seat is
empty, or the personality stands in words only, and the read
names which. Fix the seat before anything else. An unseated
jacket is a costume, and no later stage makes a costume work.

**Minutes 10 to 20. Write your laws, and read the venues.**
Edit `templates/RULES.md` until every law is one you actually
hold. Then read each platform's official rules once, and record
the date for each one:

```
python3 gatekeeper.py venue youtube 2026-01-15
```

No date on record means no posting to that venue. The gate
enforces it.

**Minutes 20 to 30. Tune the gate.**
Open `gate-config.json`. The `checks` list is what the word
verified means for your work. Each check is a named reading taken
at the original source. It is a specific value read off the
platform itself. It is never a yes or no that someone remembers.
The shipped example uses two:

- `source_platform_flag`. The platform's own content origin
  setting on the item. The pass value is `real`.
- `description_review`. The item's caption and description, read
  in full. The pass value is `clean`.

Rename them, add more, change the pass values. Keep the shape. An
item counts as verified only when every required reading reads its
pass value. Run the self test to watch the gate work end to end:

```
python3 run_tests.py
```

**Minutes 30 to 35. Run your first item through.**
```
python3 gatekeeper.py add my-first-video "My First Video"
python3 gatekeeper.py canpost my-first-video youtube   # FAIL — unverified
python3 gatekeeper.py set my-first-video source_platform_flag real
python3 gatekeeper.py set my-first-video description_review clean
python3 gatekeeper.py canpost my-first-video youtube   # PASS
python3 gatekeeper.py posted my-first-video youtube 2026-01-15 https://example.com/post
python3 patrol.py                                       # quiet = clean
```

Then start the diary in `templates/DIARY.md` and the patterns
registry in `templates/PATTERNS.md`. They feel like overhead on
day one. By day thirty they are the whole advantage.

## The release system

You will not build this whole jacket in a weekend. You are not
supposed to. It ships in versions. v0.1, v0.2, one named release
at a time. Each release is a short list of pieces that go live
together. The rule that makes it work stands in `RELEASES.md`:
**anything that misses its release window is not dropped and not
forgotten. It rolls forward into the next release, by name, until
it ships.** Deadlines move. The list does not shrink in the dark.
That one habit is the difference between a system that grows and
a pile of good intentions.

## Files

| File | What it is |
|---|---|
| `SCRIPT.md` | The public script. How the system works, the 10 point manifesto, and the Threads chain and long form editions, with [SLOTS] for your details |
| `RELEASES.md` | The release ledger, a book where entries are added and never erased. Late pieces roll forward by name |
| `README.md` | This file |
| `templates/PERSONA.md` | Who you are. The wearer |
| `templates/RULES.md` | The laws template |
| `templates/MEMORY.md` | The long term memory skeleton, kept short and current |
| `templates/DIARY.md` | The honest failure diary and the mistake protocol |
| `templates/PATTERNS.md` | The teachings registry skeleton |
| `gatekeeper.py` | The gate that checks work before it goes out. Python, standard library only |
| `gate-config.json` | What verified means, and your venues |
| `patrol.py` | The watchdog. Python, standard library only |
| `run_tests.py` | The end to end self test for the gate and the patrol |
| `personality.py` | The personality core: your traits as data, each with its source line, and the grade that reads work against them |
| `personalityseat.py` | The seat read: whether the core stands seated in a line's code, in its outputs only, in both, or absent |
| `traitseat.py` | The trait seat instrument the seat read stands on |
| `jacketdoctor.py` | The repair kit: the blank check first, then the install check, the health read, and the repair ladder |
| `minigenome.py` | The genome read: which organs the whole house rests on, classed by the knockout rule |
| `codestacker.py` | The code stack: what every program rests on, and what rests on it |
| `speechengine.py` | The speech engine: learns how one speaker's speech actually arrives, from that speaker's own corpus |

## The one idea, if you keep nothing else

**Verify at the source. Write it down. Turn every correction into
a checker.** A system that does those three things gets smarter
every day. A system that does not is just a faster way to repeat
yourself.

## The projects. Pieces of this system, standing on their own pages

Each one does one job from the system. Each one is written so any
creator can run it alone. Any Muse can run it alone too.

- [Grid Judge](https://github.com/figuredave/grid-judge) sees the exact thumbnail tile phones serve. It passes or fails the cover before you post.
- [Never-Twice Bank](https://github.com/figuredave/never-twice-bank) is a content bank that refuses duplicates by record. Nothing goes out the same twice.
- [Proof Pack Builder](https://github.com/figuredave/proof-pack-builder) packs the screenshot proof behind a claim. Each pack is stamped with its address and time.
- [Profile Doctor](https://github.com/figuredave/profile-doctor) reads your public profile pages with cold eyes. It flags what a stranger cannot see.
- [Receipt Checker](https://github.com/figuredave/receipt-checker) checks a listing's claims against the source record. Money does not move on an unbacked claim.
- [Marketplace Runner](https://github.com/figuredave/marketplace-runner) takes one product to every marketplace. Each venue's own rules set the pace.
- [Town Crier](https://github.com/figuredave/town-crier) fits one announcement to every platform. It spaces the posts like a person would.
- [Listing Coldscan](https://github.com/figuredave/listing-coldscan) is the cold eye for sale listings. It flags the gaps a stranger bounces off.
- [Served-Page Checker](https://github.com/figuredave/served-page-checker) reads the page the public is actually served. It never trusts the settings copy.
- [Handover Diary](https://github.com/figuredave/handover-diary) is the never-trimmed honest record. A replacement inherits it and starts from the record.
- [The Cosplay](https://github.com/figuredave/the-cosplay) judges a draft against its owner's recorded catches. It is my logic in a jacket.

## The editions. The Jacket cut for one lane each

- [Handover Edition](https://github.com/figuredave/the-jacket-handover) hands the work to a fresh worker. The new worker inherits everything and loses nothing.
- [Ego, Boundaries, Empathy Edition](https://github.com/figuredave/the-jacket-ego-boundaries-empathy) teaches three understandings. You run them on yourself first.
- [Business Edition](https://github.com/figuredave/the-jacket-business) runs several businesses as one system. Every front keeps its own venue's rules.
- [Mini Training Jacket Maker](https://github.com/figuredave/the-jacket-mini) cuts a mini training jacket from your own answers. No answers, no jacket.
- [Universal Agent Edition](https://github.com/figuredave/the-jacket-universal-agents) is the system of laws for an AI agent. It is written for the agent who wears it.
