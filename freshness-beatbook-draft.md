# BEAT-BOOK ENTRY — DRAFT (not entered, no cron created)

Proposed by freshness.py's build (2026-12-26), carrying the
self-problem-solving annex's specced-but-unbuilt "sync-audit weekly
re-run cadence" (patterns.md, the annex's SPECCED list; words-hunt.md
spot-check item: Freshness / No Old Scripts). This is a DRAFT for
David's ruling / the parent agent's integration — it is NOT in
beat.json and NO cron exists for it.

```json
{
  "name": "sync-audit (freshness)",
  "cadence_hours": 168,
  "anchor": "<first run's date, set when the entry is approved>",
  "since": "<same as anchor>",
  "evidence": {
    "files": ["freshness-audit-log.md"],
    "marker": "freshness audit",
    "mode": "history"
  },
  "ref": "freshness.py audit — the Updater's survey attested in freshness verdicts (CURRENT / SUPERSEDED / UNPROVEN) over the kit folder vs the sandbox originals. Weekly cadence proposed by the self-problem-solving annex (sync-audit weekly re-run); each run appends one dated 'freshness audit' line to freshness-audit-log.md, so a skipped week is distinguishable from a quiet one."
}
```

Why weekly: supersession rots silently between Cooper resyncs and
kit packagings; a weekly attested survey catches a stale kit edition
or a KIT AHEAD anomaly while it is still one file, not a release.
Faster would bark at ordinary in-flight builds; slower lets an old
script govern a resync — the exact failure the Freshness Rule
(patterns.md:133) exists to kill.
