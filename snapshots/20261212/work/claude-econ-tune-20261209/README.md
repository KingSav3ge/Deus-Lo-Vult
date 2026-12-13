# Grain and realm tuning after the 12-08 launch (2026-12-09)

Built on live grain b4767d89 and live realm 838ae4e3. Both are backed up to backup\ at install. Rollback: rollback.bat.

| File | Change |
| --- | --- |
| dlva_grain.nut (v4) | Each town learns its own normal harvest per season over its first year, then a shortage needs two harvests well below that normal in four seasons, or a NEW famine (threat rising to 2+). AI towns take a shortage at 13% per season. Old v3 save records are migrated in place. |
| dlva_realm.nut | Sector events (markets/mines/harbours/farms/roads): none in the first 8 turns, half the chance per turn (4 turns a year), at most one per turn. |

Expected: no grain shortages in the first year; later, a few towns a season instead of a quarter of the map.

Not changed: England's treasury growth. The engine's own AI finance line shows faction 0 income about 35,000 a turn against 10,000 upkeep, plus protectorate tribute from its clients (one paid 7,681 in a turn). That is base economy and vassal tribute, not these scripts, so inflation at 50,000 triggers on turn 3.
