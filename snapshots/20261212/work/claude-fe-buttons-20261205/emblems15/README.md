# Front-end buttons for the 15 new emblems

- status.json: where each faction's live button came from. 11 are sources-reuse real art (skipped per brief),
  4 pre-existed in the mod (norway, spain, russia, timurids). None was made by our generated stage, so the brief's
  "replace only our generated buttons" rule gives 0 replacements.
- candidates/: all 120 buttons (15 factions x 8) generated from the new emblems, for review; not installable as is.
- compare.png: row 1 live button, row 2 candidate 48, row 3 candidate 24.
- stage/ + install.py: OPTIONAL, only if Ian chooses: timurids (live button is St George, a Muscovite emblem) and
  russia (live button is identical to moscow's). 16 replacements, live-hash check, backup, receipt, --rollback.
