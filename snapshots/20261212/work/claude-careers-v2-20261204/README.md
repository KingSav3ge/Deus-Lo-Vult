# DLVA careers v2 (staged 2026-12-04, not installed)

Built on live EDCT aa8f9977 / VnVs 88b9c6d3 (both copies). Staged: EDCT df9b4fb9, VnVs 07b55488.
`tools/apply.py install` rebuilds from whatever is live, backs up, writes a RECEIPT;
`tools/apply.py rollback <backup dir>` restores. Refuses while the game runs.

## What was wrong with DLV's careers
- **Player only.** Careers were only handed out to your lords (CharacterIsLocal / FactionIsLocal). AI lords
  never got one, and DLV's knighthood promotions and career perks need a career, so AI generals
  could never take them.
- **Turn one decided everything.** Starting lords got their career from where they stood on turn one: in a city
  meant Governor, anywhere else meant General.
- **Harsh and moralising.** A Governor got -3 Command, -2 Morale and -1 HP. Both careers got +4 or -4 Piety and Chivalry.
- **Fixed for life.** A career had one level, and no change or growth was possible.

## What changes
| | Before | After |
|---|---|---|
| Who | your lords only | every lord, AI included (your sons still go through school, adoptees through DLV's adoption rules) |
| How chosen | turn-one location | aptitude first: 6+ battles or military skill traits -> General; administrator, trader, builder or taxman traits -> Governor; otherwise a year (4 turns) in the same city -> Governor or castle -> General, and a lord who keeps to the field drifts into soldiering (~10% a turn) |
| Governor | -3 Command, -2 Morale, -1 HP, +4 Piety, +4 Chivalry | -1 Command, -1 Morale, +1 Chivalry (Law, Unrest, Siege Defence, Squalor unchanged) |
| General | +2 Unrest, +2 Squalor, -5% Trading, -1 Farming, -4 Piety, -4 Chivalry | +1 Unrest, +1 Squalor (Command, Morale, Battle Surgery, tax and building penalties unchanged) |
| Growth | none | General -> **Captain of the Host** (6+ battles) -> **Marshal** (16+ battles or 15 years campaigning); Governor -> **Steward** (2+ years governing or good administrator) -> **Chancellor** (great administrator or 5+ years in one place). Each promotion shows a message |
| Change | none | a junior Governor proven in the field (6+ battles, a year's campaigning) may turn General; a General who becomes a Retired General (aging pass) turns Governor |

Ranks: Captain +2 Command; Marshal +2 Command, +2 Morale, +1 Authority; Steward +5% tax;
Chancellor +3 Law, -2 Unrest, +10% tax, cheaper building, +1 Authority.

Checks: tools/validate.py (aging pass), stage vs live: 18 more triggers net (3 replaced), no new structural errors.
Not seen in game.
