# BB 4.36 systems port (2026-12-05)

Ian asked for "all of them": every DLV BB 4.36 campaign system DLVA's DLV-6.0-based script missed.

Stage: `stage/` (build: `py -3.13 tools/build_realm.py`, install: `py -3.13 tools/install_realm.py [--dry]`, rollback: `--rollback backup-realm-…`).

- `<game>/script/modules/dlva_realm.nut` (new): the whole port, one Quirrel module, a "Realm" button under Technology.
- `data/export_descr_buildings.txt`: 10 wall/castle levels get player-only defence-spending lines (`is_the_ai 0` and `dlva_defense_3..5`).

| BB system | DLVA port |
|---|---|
| settlement_cost / field_cost | per turn: 0/100/200/500/1000/2000 by settlement level; armies in enemy land 500, besieging 1000 (2000 in enemy land); spies/assassins 500, diplomats/priests/princesses 300 in enemy land |
| inflation | treasury 50k doubles, 100k triples those costs |
| economy + financial events | score -5..5; agriculture 5%, markets/harbours/mines/roads 10% a turn each way, 6 turns (roads 4), switch DLVA's never-set `tokus_*_event_*` EDB counters |
| INVESTOR / SELLING / TOTALLOSS | 10,000 shares (+1,000 fee), max 10, interest (econ+5)*2 % a turn, sell at 9,000, 5% (10% in boom/depression) total loss a turn |
| ASK_LOAN / PAYING | 10,000 (1,000 fee), max 10, needs bank / merchants' guild / Templar house, same interest, repay 11,000 each |
| gov_points / mil_points, GOV/MIL_LEVEL | diff-scored each turn (upgrades +8, captures 1-10 by size, destroyed faction +15, crusade target +10, battles won +3, governors, low defence spending, rich treasury); levels 100/300/600/1000 drive gov_level_1..4 / mil_level_1..4 for the player only (CFG.gateTiers). Seeded 25 per settlement, cap 290 |
| defence spending menu | levels 1-5 on the screen; cost by unit points and level; 1 gives +3 gov a turn and -10% troops, 3-5 add free upkeep, slots, +10..30% troops |
| factionsize / unitlimit | capacity = sum 5*(level+1) + start margin; usage = BB unit points; over the limit freezes recruit pools |
| excommunication (xcom) | military-order units of excommunicated Catholics disband (not the Teutonic Order faction) |
| crusade mercs | mercenaries hired while crusading disband 4 turns after the crusade ends |
| rebels besiege capitals | player towns (level 2+) under 70% order: 25% a turn, 12-turn cooldown, rebels spawn and besiege |
| garrison script | capital (6 units) and 1180 homeland (4 units) militia when besieged, 10-turn cooldown, any faction |
| capital change | 10,000 when the court moves and the old capital is still held |
| Black Death / dark ages | 1346-1349: 30% of Old World ports plagued, neighbours' standing -0.4, 32 turns of reduced troop capacity, then half of warring AI neighbours make peace |
| trusted allies | allies with standing > 0.4 share sight around their towns |
| AI money | every 40 turns AI under 20,000 gets 4,000 a settlement (max 40,000); rebels below 0 get 10,000 |

Not ported: BB's per-faction AI recruitment pools and BB's own building tree (DLVA keeps its EDB); BB's yes/no popups (replaced by the screen).
