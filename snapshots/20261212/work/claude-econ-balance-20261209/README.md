# Economy balance after the 12-09 launch (Mod Features)

## Measured (12-08 21:45 log, engine `[ai.finance] === est income` lines, turn 1)
All 28 logged realms earn 1,600-2,000 florins per town per turn at 4 turns a year. Gross income is 3 to 9 times army upkeep:

| Realm | Towns | Income | Upkeep | Ratio |
|---|---|---|---|---|
| Byzantium | 53 | 86,532 | 14,850 | 5.8 |
| Almohads | 32 | 60,345 | 6,812 | 8.9 |
| Holy Roman Empire | 36 | 57,721 | 10,699 | 5.4 |
| Ayyubids | 26 | 53,465 | 8,816 | 6.1 |
| England | 22 | 35,040 | 10,179 | 3.4 |
| Hungary | 13 | 22,847 | 2,433 | 9.4 |

England's actual treasury gain was about 12,000 a turn after other costs, excluding the vassal tribute (fixed separately, strat 8e4508c1).

## Target
A major realm should net roughly 4,000 to 6,000 a turn at the start, about 16,000 to 24,000 a year. That lets it build steadily without reaching the 50,000 inflation line within a year.

## Staged
- descr_settlement_mechanics.xml cuts income by about a quarter. Taxes go 0.9 -> 0.7 (castles also 0.7), trade 1.0 -> 0.75 (castles 0.5 -> 0.4), farms 0.75 -> 0.6, and mining 1.0 -> 0.75. Costs, order and growth are unchanged.
- campaign_script.txt loses the 12-07 TOKUS-ECONOMY block. dlva_realm's sector events already drive the same tokus_* counters, and the log shows them firing, so the two systems fought over the counters.

## Risk
One-town realms already run near or below upkeep (Sligo earned 1,253 against 1,919 upkeep). They lose another quarter of their income, and the AI disbands units when in debt. If the next test shows small realms collapsing, raise taxes back to 0.8 first.

Build: `py -3.13 tools/build_balance.py`. Install (game closed): `py -3.13 tools/install_balance.py [--dry]`. Rollback: `--rollback backup-balance-*`.
