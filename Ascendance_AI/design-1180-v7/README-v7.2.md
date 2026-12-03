# AI personalities v7.2 (staged 2026-12-03)

## Why v7.1 did nothing
In the 13:12Z launch log, `[REIGN] module loaded (v7.1)` appears, but no `ready` line follows. The script looked up factions through a root `campaign` table, which M2EX does not have, so every lookup came back empty. The script then decided "not a DLVA campaign" and stood down.

The M2EX API (from the M2EX.exe docs and the shipped raze_settlement.nut):
- The running campaign is the `Campaign` singleton. Get it with `Campaign.current()` and check `isOpen`. It holds factionByName, factionById, factionByOrder and playerFaction(i).
- Game-wide calls live on `game`: factionCount, religionName, localFaction, runScriptCommand, eventCounter, setEventCounter and showHistoricEvent.
- The campaign exposes no turn number.

## What v7.2 changes
- **Faction lookup.** Every lookup goes through `Campaign.current()`. If that fails, the script builds its own name and id index by looping over factionByOrder.
- **Player and religion.** The player faction comes from playerFaction(0), then game.localFaction, then a scan of the index. Religion names come from game.religionName.
- **Turn count.** The script keeps its own turn counter in a saved event counter.
- **Load line.** The start-up line now says whether the campaign was open and how many factions were indexed.
- **Wave-2 factions.** The 64 new realms (Ghurids, the Rus' principalities, Zagwe, Kanem, Mixtec and the rest) now get living personalities. Each inherits the behaviour type, betrayal tag, rivals and partners of the label it borrows, and keeps its own header pair.
- **Rivals and partners.** Rival and partner lists now cover every live faction that carries the named label. For example, the Cumans' rivals now include all the Rus' principalities.

## Checks
- The personality data is unchanged for the 92 existing factions, except that rival and partner lists now include the new realms that share a label.
- Simulation with 156 factions alive: 155 distinct behaviours at once, at most 2 factions behaving exactly alike, and no cavalry personas for factions without horses.
- Static checks pass: no reserved words used as names, nothing used before it is defined, and brackets balance. No real compiler was available.

## What the log should show after install
- `[REIGN] module loaded (v7.2): campaign open, N factions indexed`
- `[REIGN] ready: 156 factions ...`
- then one line per faction.
