# THE MEDIC — Protocols

*Technical name: automated remediation / self-healing runbook executor.*

David's order (2026-12-25): "create self fixing emergency protocols in
code" — widened the same night: "see if you got Auto repair when it
comes to things more." The Medic watches the system's own health
signals. On any failure it runs one protocol, always in this order:

1. **DETECT** — read the signal at its source. An unreadable or missing
   source is NOT-RUN, never assumed healthy.
2. **CONTAIN** — the affected stream is marked HELD in medic-state.json
   (fail closed: a held stream is reported not cleared for use).
3. **REPAIR** — only from the AUTO whitelist below. One attempt per
   repair per incident; a failed verification locks that repair.
4. **VERIFY** — re-run the exact check that failed. The repair counts
   only when the check now passes.
5. **LOG + ESCALATE** — every incident is written to medic-log.jsonl in
   hash-chained format. Anything unfixable, off-whitelist, or
   unverified is escalated to the day's memory file — the morning
   summary is the only channel that reaches David.

## AUTO — implemented, drilled, verified by re-running the check

| Failure class | Check | Repair |
|---|---|---|
| Corrupt/wrong-shape gate.json, last-good backup on record | gate_registry | Restore from the backup the Medic keeps of the last healthy read |
| Corrupt/wrong-shape sandbox state.json | sandbox_state | Rebuild workers from the claims-checklist mirror (queue preserved from backup) |
| Transient checker failure (kit tests, readability, dog crash) | kit_tests, kit_readability, patrol_runner | One re-run; verification is the re-run itself |
| Corrupt or stale the-jacket.zip | kit_zip | Rebuild the zip from the kit folder |
| Missing hub copy or missing sandbox original (tracked pairs) | kit_copies | Restore the missing side from the side that exists |
| Checker config drift (gate-config.json vs recorded baseline) | checker_config | Restore from the baseline copy recorded on the first healthy pass |
| Stale code-inventory count | inventory_index | Rewrite the count line from the filesystem, the source |
| Preventive, every healthy heal | — | Refresh last-good registry backups; record the config baseline |

## AUTO — audited, not implemented (with the reason)

| Candidate class | Reason |
|---|---|
| Other stale caches/indexes | The inventory count was the only derived index with a verifiable source-of-truth reading; the rest are live state, not caches |
| Broken local symlinks | Audit found no symlinks in the system's own paths (only inside Python venv internals, which are not David's system) |
| Patrol state re-seeded from gate records | The dog's log is an append-only record; re-seeding it would rewrite a record — that is NEVER class here, so a crashed patrol is AUTO only as a re-run |

## PROPOSAL-ONLY — repair drafted, never applied

| Failure class | Why |
|---|---|
| Upstream venue snapshot missing or drifted | Touches venue rules; a re-seed is proposed, a human accepts it (`upstream.py accept`) |
| Dog barked (posting/gate problem in the record) | Adjudicating a posting is a ruling, not a repair |
| Config seen for the first time | No baseline exists to restore from; the first healthy pass records one instead |

## NEVER-AUTO — hard-coded refusal list

Law files (MEMORY.md, rules-checklist.md, exit-handover.md,
post-board.md) · deletions of anything · posts and uploads · money ·
overriding a gate FAIL · changing an AI label · rewriting a hash
chain (a broken chain is detected, contained, and escalated — the
record never trims, so the Medic never "fixes" history).

Every write the Medic makes passes one guard that refuses law-file
paths by name. Away from David's system the kit edition reports
NOT-RUN for checks whose sources it cannot find — a checker that
measures nothing never reports healthy.
