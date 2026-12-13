# Aging follow-ups (staged 2026-12-03, not installed)

## Evidence from your 2026-12-03 08:52 launch (system.log)
- The aging traits loaded with no errors. The only messages are the engine's generic
  "additional affects" warning on triggers that remove trait points, which 148 existing DLV triggers
  also produce.
- The game loads `text\english\export_VnVs.txt` ahead of `text\export_VnVs.txt`.

## Patch A, `vnv` (recommended): faith trait names
The faiths install (22:47 on 12-02) added 21 text keys (Head of the Faith, Anathema, Favoured, Blessed,
Holy Warrior...) to `text\export_VnVs.txt` only. The english copy the game reads first lacks them, so
those traits probably show raw keys. The fix copies text\ over english\ after checking english\ has
nothing text\ lacks. The aging text is in both copies already.
Result: both copies 6a910156 (live english\ is 4b38019f). EDCT is untouched.

## Patch B, `career` (optional, changes balance): career paths for starting lords
DLV's Activate_Career triggers give your own starting lords a career at their first turn end:
a lord in a city becomes **Governor** (-3 Command, -2 Morale, +2 Law, -1 Unrest, +2 Siege Defence,
+4 Piety, +4 Chivalry); a lord in a castle or the field becomes **General** (+1 Command, +1 Morale,
worse at governing). These triggers never fire, because they need the hidden PresentAtGameStart trait
and nothing gives it. Patch B gives it on the first two turns. AI lords are unaffected (the DLV triggers
are player-only). This also feeds retirement, which is likelier for non-generals.
Caution: a king who starts in his capital city would become a Governor with -3 Command.
Result (A+B): EDCT c23de855, both VnVs fec7c5b3.

## Install
`python tools\apply.py install vnv` or `install vnv career`. Rebuilds from live, backs up,
writes a RECEIPT. `rollback <backup dir>` restores. Refuses while the game runs.
