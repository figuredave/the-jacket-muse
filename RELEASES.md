# RELEASES — The Release Ledger

Your system does not get built in a day, and it does not have to be. It
ships the way software ships: **in named, versioned releases.** Each
release is a list of pieces — a checker, a rule, a template, a habit —
that went live together on a date. This file is the ledger of those
releases.

## The governing rule

> **Anything that misses its release window is NOT dropped and NOT
> forgotten. It rolls forward into the next release, by name, until it
> ships.**

A piece can be late. A piece can be late three releases in a row. What a
piece can never be is silently deleted from the list because its window
closed. If a piece is ever truly abandoned, that decision gets its own
line here, with a reason and a date — the same honesty as everything
else in this kit. "We stopped meaning to do that" is a decision.
"We forgot" is a failure.

This rule is what makes the whole system survivable: you will always
have more ideas than one release can hold, and the pressure to quietly
drop the overflow is how systems end up as three good weeks and a
guilty conscience. The ledger removes the guilt and keeps the list.

## How to run a release

1. **Name the version.** v0.1, v0.2, ... Minor versions for ordinary
   shipments; v1.0 the day the whole jacket runs end-to-end without you
   pushing it.
2. **List the pieces before the window opens.** A release is a promise
   made of names, not a summary written afterward.
3. **At the window's close, mark every piece honestly:** `shipped`,
   or `rolled → v[next]`. Nothing stays unmarked.
4. **Rolled pieces keep their original entry.** The next release lists
   them again, marked `carried from v[previous]`, so the ledger shows
   how long a piece has been waiting. Age is information, not shame.

## The ledger

### v0.1 — [RELEASE NAME, e.g. "The Gate Stands Up"] — window: [DATES]

| Piece | Status |
|---|---|
| Persona file filled in (templates/PERSONA.md) | shipped / rolled → v0.2 |
| Laws written (templates/RULES.md) | shipped / rolled → v0.2 |
| Venue rules read + dates recorded for every platform | shipped / rolled → v0.2 |
| Gatekeeper configured and self-test passing | shipped / rolled → v0.2 |
| First item run through the gate end-to-end | shipped / rolled → v0.2 |
| Patrol running on a schedule | shipped / rolled → v0.2 |
| Diary started; first entry written | shipped / rolled → v0.2 |

### v0.2 — [RELEASE NAME] — window: [DATES]

| Piece | Status |
|---|---|
| [PIECE] | carried from v0.1 / new |
| [PIECE] | |

### v0.3 — [RELEASE NAME] — window: [DATES]

| Piece | Status |
|---|---|
| [PIECE] | |

[ADD A SECTION PER RELEASE. NEVER DELETE A SECTION — A RELEASE THAT
SHIPPED NOTHING STILL GETS ITS SECTION, WITH EVERY PIECE MARKED ROLLED.
THE EMPTY RELEASE IS THE LEDGER PROVING IT WORKS.]

## Additions after v0.1 (2026-12-25)

- **multiplatform.py** — the multi-platform runner: one piece of content,
  several platforms at once, same concepts everywhere. Calls the
  gatekeeper's own verdict per venue, adds each venue's format rules
  (hashtag caps, link policy, AI disclosure line) when they're in the
  config, enforces the pace gap between venues, and records every post
  through the gate. Smoke-tested 5/5 against the gatekeeper; the kit
  suite still passes 14/14.
- **CONTRIBUTING.md** — the joining law: owner approves every change,
  good faith only (no malice), and proof earns the yes.
