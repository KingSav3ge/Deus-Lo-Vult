# DLVA AI assessment and v7.1 refinement (2026-12-03)

Evidence: the playtest log (system.log.txt, 2026-12-02 10:28 Halifax) and the installed AI files.

## What works
- All 93 factions line up across descr_strat, the AI database, the campaign_script tags and the reigns script data. Every faction has a valid asc_ label, a betrayal tag and a personality entry. No header pair disagrees with the script data.
- AI database: 143 labels, no duplicates, valid XML, and every target_faction exists. The log shows no AI database warnings.
- The fixed reigns script now compiles and loads: `script: mod loaded [modules.dlva_ai_reigns]` at 10:28:33.

## Problems found
1. **The reigns script loaded but never started.** M2EX requires modules inside the first campaignMapLoaded event, after it has fired. The script only started on that event (or the first FactionTurnStart), so no personality was ever applied. The log has no `[REIGN]` line. The other shipped modules start themselves at load.
   Fix (v7.1): the script starts itself at load, logs `module loaded (v7.1)` and a `ready:` summary line, and catches start-up errors into the log instead of failing silently.
2. **The betrayal tags reach only 30 of 92 factions.** The log shows set_ai_personality applied to engine faction ids 0-30 only. Those are England, France, the HRE, Castile, Venice, Sicily, the Lombard League, Scotland, Byzantium, Novgorod, the Almohads, Rum, the Ayyubids, Denmark, Portugal, Poland, Hungary, the Papacy, Mexica, the Mongols, Georgia, Flanders, Kyiv, Ireland, Lithuania, the Teutons, Jerusalem, Cilicia, Hejaz and Norway. The other 62 tags are silently ignored. This is an engine limit.
   Fix (v7.1): for factions with an id above 30, the script emulates the disposition in its war planning. Treacherous factions are 35% more eager to attack a neighbour they are at peace with, and opportunists 15%. Loyal factions are 40% less eager and steadfast ones 20% less. Partners are exempt.

## Unchanged
Personality data is identical to the installed v7 script. Only code changed.

## Still not verified
Real Quirrel compile of the new lines (only static checks ran here), attitude writes, event counter persistence, and AI behaviour over turns.
After installing, start a new campaign and play at least two turns. The log should show `[REIGN] module loaded (v7.1)`, then `[REIGN] ready: ...`, then one line per faction.
