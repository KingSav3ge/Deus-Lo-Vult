# 1180 AI personality archetypes, v3

Claude, 2026-12-02, at Ian's request ("write new personality choices, to expand beyond what comes stock").

The stock engine has fixed economic/military words in descr_strat, but all real campaign behaviour comes from decision trees in `descr_campaign_ai_db_ex.xml`. Until now every DLVA label used the stock tree. v3 adds nine new behaviour types (`archetypes.py`), each a set of extra rules inside the faction's `asc_*` label, inserted after the builder's safety rules so alliances, protectorates, ceasefires, papal protection, peace-when-weak, opening consolidation and war limits still win. Nothing forces a war.

| Archetype | Behaviour | Factions |
| --- | --- | --- |
| crusader | Prefers wars on Muslim/pagan neighbours, presses those wars, turns on the excommunicated, half the time refuses to attack Catholics | Jerusalem, Antioch, Tripoli, Castile, Portugal, Aragon |
| jihad | Mirror: prefers wars on Catholic/Orthodox neighbours, reluctant against Muslims | Almohads, Ayyubids |
| merchant | Seeks peace early, raids instead of besieging, conquers only at 2.5x strength, courts any friendly power | Venice, Genoa, Pisa, Novgorod, Flanders, Lombard League |
| raider | Raids its most tempting neighbour and enemies it can match; counter-raids in defence | Rum, Lithuania |
| overlord | Offers protectorate to neighbours a third its strength (70% of evaluations) before conquest; offers it to crushed enemies | Holy Roman Empire, Byzantium, France, England |
| client | Courts its strongest neighbour and asks to be its protectorate; asks for protection when overwhelmed | Navarre, Bosnia, Brittany, Scotland, both Zengids, Bohemia |
| opportunist | Strikes neighbours already at war elsewhere; mostly waits otherwise | Hungary, Serbia, Georgia, León, Sicily, Denmark |
| highland | Fortified defence; counterattacks only at 1.5x, otherwise raids | Wales, Ireland, Iceland, Norway |
| community | Never starts wars on other powers; still takes nearby rebel land; raids only | 20 Americas communities |

Unchanged: Papal States (native papal template), "kingdom" factions (Poland, Sweden, Florence, Siena, Abbasids, Mayans), dormant factions, era variants, v2 rivals/partners/thresholds, descr_strat.

Mid-game switching: the public M2EX docudemon reference documents the `link_faction_ai <faction> <label>` command and `FactionAILabel` / `I_FactionAILabel` conditions (see Ascendance_AI/audits/authoring-native-v1/README.md). Not used yet and not verified in the installed executable.

Files: `archetypes.py` (the trees), `archetype-assignments.json`, `build_v3.py` (stages source and installed-epoch databases; never writes to source or install), `check_archetypes.py` (21 offline decision-order checks), `STAGED-RECEIPT.json`.

Checks: check_archetypes.py PASS 21/21 on both staged databases; Ascendance_AI/validate.py PASS; all enum values within the native set. Not verified: engine load, AI behaviour in play, end turn, save/reload.
