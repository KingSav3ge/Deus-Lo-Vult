# EDB `or` audit, 2026-12-13 (read-only; nothing staged or installed)

**Result.** The live EDB (61b29261) has 34 active lines with an `or`, and all 34 have the fault. Cultures' staged EDBs (c570ea44, d24ef654) fix 14 of them, so **20 remain**. All 34 are building-level `requires` lines. No recruit_pool, bonus or agent line uses `or`.

**The fault.** `A and B and X or Y` has no brackets, so `Y` alone is enough. The checks on the left (A and B) only protect `X`.

**How sure this is.** The text of the lines is certain. How M2EX evaluates them is not confirmed in game. I tested three orders: strict left to right, `and` before `or`, and strict right to left. The fault exists under the first two, which are the plausible ones. To confirm: in a new 1180 game, see whether Barcelona offers the gunsmith.

**"9 cultures"** is the same list on every line: northern_european, middle_eastern, north_african, steppe, african, east_african, eastern_european, greek, southern_european. It leaves out only mesoamerican and nativeindian. None of these lines has a religion check to bypass.

## What it means in play
- **Gunpowder in 1180 (most serious).** The eight cannon lines skip `gunpowder_discovered`. 47 starting cities already meet the gunsmith alternative (a fairground-level market) and its city size, including Constantinople, Barcelona, Antioch and Damascus. The gunsmith recruits bombards.
- **Siege works.** 143 starting cities and Karak have the port that lets the catapult range skip the governor check.
- **American factions.** 4 of them hold 5 start regions where mines open through gold or iron (Iroquoian, Muisca, Sierra Nevada, Sinu). Two can open the smith through iron, and two the mint and jeweller through silver. These buildings are closed to them by the faction list.
- **Governor check.** It only follows the local player's selected settlement; the script sets it to 1 when the player ends the turn. Fixing it therefore tightens the player's building, not the AI's.

## The rewrite
Repeat every left-hand check after each `or`: `A and B and X or Y and A and B`.
- Cannon lines also repeat `event_counter gunpowder_discovered 1`.
- Forging and jeweller also repeat their required buildings.
- **mint_coin** ends in `gold or silver and mines+1`. I read that as "gold or silver, and mines+1", so both metals now need mines+1. This is the one line where I had to interpret the intent.
- Every rewrite was checked against all true/false combinations: correct left to right and with `and` first. Right to left it is never too loose, but lines with three or more alternatives would be too strict.
- The mines lines grow to about 1,400 characters. The longest live line is 1,250; Tsardoms ships active lines of 2,211.

## Remaining 20 lines (fixed by `patch_or.py`)
Line numbers are the live EDB's; they are the same in both Cultures EDBs.

| Line | Building level | Alternatives that bypass | Checks bypassed |
|---|---|---|---|
| 9895 | siege / catapult_range | port port | faction/culture, governor |
| 9946 | siege / siege_works | port shipwright | faction/culture, governor |
| 10065 | castle_siege / c_catapult_range | castle_port c_port | faction/culture, governor |
| 10116 | castle_siege / c_siege_works | castle_port c_shipwright | faction/culture, governor |
| 10202 | cannon / gunsmith | market fairground | faction/culture, governor, gunpowder discovered |
| 10229 | cannon / cannon_maker | port shipwright; market great_market | faction/culture, governor, gunpowder discovered |
| 10274 | cannon / cannon_foundry | port dockyard; sea_trade merchants_wharf | faction/culture, governor, gunpowder discovered |
| 10337 | cannon / royal_arsenal | market merchants_quarter; sea_trade warehouse | faction/culture, governor, gunpowder discovered |
| 10419 | castle_cannon / c_gunsmith | castle_port c_port | faction/culture, governor, gunpowder discovered |
| 10446 | castle_cannon / c_cannon_maker | castle_port c_shipwright | faction/culture, governor, gunpowder discovered |
| 10491 | castle_cannon / c_cannon_foundry | castle_port c_dockyard | faction/culture, governor, gunpowder discovered |
| 10554 | castle_cannon / c_royal_arsenal | castle_port c_naval_drydock | faction/culture, governor, gunpowder discovered |
| 12076 | hinterland_mines / mines | resource gold; resource tin; resource iron; resource sulfur; resource marble; resource coal | faction/culture, governor |
| 12094 | hinterland_mines / mines+1 | resource gold; resource tin; resource iron; resource sulfur; resource marble; resource coal | faction/culture, governor |
| 12121 | hinterland_castle_mines / c_mines | resource gold; resource tin; resource iron; resource sulfur; resource marble; resource coal | faction/culture, governor |
| 12139 | hinterland_castle_mines / c_mines+1 | resource gold; resource tin; resource iron; resource sulfur; resource marble; resource coal | faction/culture, governor |
| 14767 | forging_shop / forging_shop | resource tin | faction/culture, governor, hinterland_mines mines building, smith blacksmith building |
| 14794 | forging_shop_c / forging_shop_c | resource tin | faction/culture, governor, hinterland_castle_mines c_mines building, castle_smith c_blacksmith building |
| 14818 | mint_coin / mint_coin | resource silver | faction/culture, governor, hinterland_mines mines+1 building |
| 14847 | jeweller_shop / jeweller_shop | resource silver; resource ivory; resource amber | faction/culture, governor, market market building |

## The 14 lines Cultures already fixed
| Line | Building level | Alternatives that bypass | Checks bypassed |
|---|---|---|---|
| 10776 | smith / blacksmith | resource iron; hidden_resource metropolis | faction/culture, governor |
| 10793 | smith / armourer | resource iron; hidden_resource metropolis | faction/culture, governor |
| 10809 | smith / heavy_armourer | hidden_resource metropolis | faction/culture, governor |
| 10825 | smith / plate_armourer | hidden_resource metropolis | faction/culture, governor |
| 10841 | smith / gothic_armourer | hidden_resource metropolis | faction/culture, governor |
| 10882 | castle_smith / c_blacksmith | hidden_resource metropolis | faction/culture, governor |
| 10898 | castle_smith / c_armourer | hidden_resource metropolis | faction/culture, governor |
| 10914 | castle_smith / c_heavy_armourer | hidden_resource metropolis | faction/culture, governor |
| 10930 | castle_smith / c_plate_armourer | hidden_resource metropolis | faction/culture, governor |
| 10946 | castle_smith / c_gothic_armourer | hidden_resource metropolis | faction/culture, governor |
| 12048 | hinterland_farms / farms+3 | hidden_resource metropolis | faction/culture, governor |
| 17007 | mercenary_camp / camp | castle_port c_port | faction/culture, governor |
| 17039 | mercenary_camp / merc_quarter | castle_port c_shipwright | faction/culture, governor |
| 17071 | mercenary_camp / merc_barracks | castle_port c_dockyard | faction/culture, governor |

## Proposed text, remaining 20
`factions {9 cultures}` stands for the full list above; the script writes it out in full.

**9895 catapult_range**
```
old: catapult_range city requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level port port
new: catapult_range city requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level port port and factions {9 cultures} and event_counter governor_present 1
```

**9946 siege_works**
```
old: siege_works city requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level port shipwright
new: siege_works city requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level port shipwright and factions {9 cultures} and event_counter governor_present 1
```

**10065 c_catapult_range**
```
old: c_catapult_range castle requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level castle_port c_port
new: c_catapult_range castle requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level castle_port c_port and factions {9 cultures} and event_counter governor_present 1
```

**10116 c_siege_works**
```
old: c_siege_works castle requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level castle_port c_shipwright
new: c_siege_works castle requires factions {9 cultures} and event_counter governor_present 1 and resource timber or building_present_min_level castle_port c_shipwright and factions {9 cultures} and event_counter governor_present 1
```

**10202 gunsmith**
```
old: gunsmith city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level market fairground
new: gunsmith city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level market fairground and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10229 cannon_maker**
```
old: cannon_maker city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level port shipwright or building_present_min_level market great_market
new: cannon_maker city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level port shipwright and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 or building_present_min_level market great_market and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10274 cannon_foundry**
```
old: cannon_foundry city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level port dockyard or building_present_min_level sea_trade merchants_wharf
new: cannon_foundry city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level port dockyard and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 or building_present_min_level sea_trade merchants_wharf and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10337 royal_arsenal**
```
old: royal_arsenal city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level market merchants_quarter or building_present_min_level sea_trade warehouse
new: royal_arsenal city requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level market merchants_quarter and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 or building_present_min_level sea_trade warehouse and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10419 c_gunsmith**
```
old: c_gunsmith castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_port
new: c_gunsmith castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_port and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10446 c_cannon_maker**
```
old: c_cannon_maker castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_shipwright
new: c_cannon_maker castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_shipwright and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10491 c_cannon_foundry**
```
old: c_cannon_foundry castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_dockyard
new: c_cannon_foundry castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_dockyard and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**10554 c_royal_arsenal**
```
old: c_royal_arsenal castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_naval_drydock
new: c_royal_arsenal castle requires factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1 and resource sulfur or building_present_min_level castle_port c_naval_drydock and factions {9 cultures} and event_counter governor_present 1 and event_counter gunpowder_discovered 1
```

**12076 mines**
```
old: mines city requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold or resource tin or resource iron or resource sulfur or resource marble or resource coal
new: mines city requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold and factions {9 cultures} and event_counter governor_present 1 or resource tin and factions {9 cultures} and event_counter governor_present 1 or resource iron and factions {9 cultures} and event_counter governor_present 1 or resource sulfur and factions {9 cultures} and event_counter governor_present 1 or resource marble and factions {9 cultures} and event_counter governor_present 1 or resource coal and factions {9 cultures} and event_counter governor_present 1
```

**12094 mines+1**
```
old: mines+1 city requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold or resource tin or resource iron or resource sulfur or resource marble or resource coal
new: mines+1 city requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold and factions {9 cultures} and event_counter governor_present 1 or resource tin and factions {9 cultures} and event_counter governor_present 1 or resource iron and factions {9 cultures} and event_counter governor_present 1 or resource sulfur and factions {9 cultures} and event_counter governor_present 1 or resource marble and factions {9 cultures} and event_counter governor_present 1 or resource coal and factions {9 cultures} and event_counter governor_present 1
```

**12121 c_mines**
```
old: c_mines castle requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold or resource tin or resource iron or resource sulfur or resource marble or resource coal
new: c_mines castle requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold and factions {9 cultures} and event_counter governor_present 1 or resource tin and factions {9 cultures} and event_counter governor_present 1 or resource iron and factions {9 cultures} and event_counter governor_present 1 or resource sulfur and factions {9 cultures} and event_counter governor_present 1 or resource marble and factions {9 cultures} and event_counter governor_present 1 or resource coal and factions {9 cultures} and event_counter governor_present 1
```

**12139 c_mines+1**
```
old: c_mines+1 castle requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold or resource tin or resource iron or resource sulfur or resource marble or resource coal
new: c_mines+1 castle requires factions {9 cultures} and event_counter governor_present 1 and resource silver or resource gold and factions {9 cultures} and event_counter governor_present 1 or resource tin and factions {9 cultures} and event_counter governor_present 1 or resource iron and factions {9 cultures} and event_counter governor_present 1 or resource sulfur and factions {9 cultures} and event_counter governor_present 1 or resource marble and factions {9 cultures} and event_counter governor_present 1 or resource coal and factions {9 cultures} and event_counter governor_present 1
```

**14767 forging_shop**
```
old: forging_shop city requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_mines mines and building_present_min_level smith blacksmith and resource iron or resource tin
new: forging_shop city requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_mines mines and building_present_min_level smith blacksmith and resource iron or resource tin and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_mines mines and building_present_min_level smith blacksmith
```

**14794 forging_shop_c**
```
old: forging_shop_c castle requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_castle_mines c_mines and building_present_min_level castle_smith c_blacksmith and resource iron or resource tin
new: forging_shop_c castle requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_castle_mines c_mines and building_present_min_level castle_smith c_blacksmith and resource iron or resource tin and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_castle_mines c_mines and building_present_min_level castle_smith c_blacksmith
```

**14818 mint_coin**
```
old: mint_coin city requires factions {9 cultures} and event_counter governor_present 1 and resource gold or resource silver and building_present_min_level hinterland_mines mines+1
new: mint_coin city requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_mines mines+1 and resource gold or resource silver and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level hinterland_mines mines+1
```

**14847 jeweller_shop**
```
old: jeweller_shop city requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level market market and resource gold or resource silver or resource ivory or resource amber
new: jeweller_shop city requires factions {9 cultures} and event_counter governor_present 1 and building_present_min_level market market and resource gold or resource silver and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level market market or resource ivory and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level market market or resource amber and factions {9 cultures} and event_counter governor_present 1 and building_present_min_level market market
```

## Patch script
- `py -3.13 -B patch_or.py`: report on the live EDB; writes nothing.
- `--src EDB --out NEW`: patch a copy.
- `--apply`: patch the live EDB. Only after Ian has picked a Cultures EDB, it is live, and he has typed approval. It refuses if the 14 Cultures lines are not live or the game is open, and it backs up first. `--rollback` undoes it.

**Tested on copies:** c570ea44 -> ffacc140 and d24ef654 -> d0f6c220, exactly 20 lines changed in each, and a second pass finds nothing. Run on today's live EDB, the script writes Cultures' 14 lines byte for byte. `--apply` and `--rollback` have not been run.

`exposure.py` and `gun_start.py` produced the start-position counts. The files in `test/` are test output, not an install stage.
