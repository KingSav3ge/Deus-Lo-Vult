# 1180 AI behaviour types, v4

Claude, 2026-12-02, at Ian's request: 30 personality/behaviour types, the generic kingdom tree broken up, combined with the 8x7 descr_strat pairs, M2EX tags, rivals, partners and aggression.

## Layers that now shape each faction

1. **Behaviour type** (this folder): one of 30 decision-tree types in `descr_campaign_ai_db_ex.xml`, layered after the builder's safety rules. Every faction, live or dormant, has one; the generic kingdom tree is gone.
2. **M2EX betrayal tag**: M2EX's own `set_ai_personality <faction> <loyal|steadfast|neutral|opportunist|treacherous|random>` campaign-script command (found in M2EX.exe, not in vanilla). It sets how readily the faction's AI breaks alliances. Written as a generated block at the top of `campaign_script.txt`.
3. **descr_strat economic/military pair** (design-1180-v2, already installed).
4. **Rivals, partners, aggression thresholds and war limits** (design-1180-v2, already installed).

## The 30 types

| Type | Behaviour | M2EX betrayal tag | Factions |
| --- | --- | --- | --- |
| Papal arbiter | Native papal template: protects Catholics, works through allies and excommunication. | steadfast | Papal States |
| Crusader state | Embattled crusader principality: holds castles, presses wars on Muslims, leans on Christian allies, asks for protection when overwhelmed. | loyal | Jerusalem, Antioch, Tripoli |
| Reconquista crown | Expanding crusading crown: prefers Muslim and pagan targets, turns on the excommunicated, half the time spares Catholics. | neutral | Castile, Portugal, Aragon |
| Baltic crusader | Northern crusader or military order: wars on pagans across the Baltic, pressures Orthodox neighbours, rarely attacks Catholics. | neutral | Denmark, Sweden, Teutonic Order (dormant) |
| Jihad sultanate | Unifying jihad sultanate: marches on its most desirable target (its rivals are the Zengids and Jerusalem), prefers wars on Christians and goes all-out once ahead. | opportunist | Ayyubids |
| Reformist caliphate | Reforming caliphate: the strongest preference for war on Christians and the hardest-pressed holy wars of any type. | neutral | Almohads |
| Prestige caliphate | Seat of the caliphate: prestige and diplomacy, courts every Muslim power, fights only to defend. | steadfast | Abbasids |
| Maritime republic | Sea republic: raids and blockades rather than besieges, conquers only at 2.5x strength, quick to make peace, courts friends. | opportunist | Venice, Genoa, Pisa |
| Trade republic | Land trading republic or county: conquers only at 2.2x strength, raids enemies, seeks peace early, courts friendly powers, holds fortified lines. | neutral | Novgorod, Flanders |
| Communal league | League of communes: builds coalitions against its strongest neighbour, leagues with Catholics, conquers only at 2.2x strength. | loyal | Lombard League |
| Expanding commune | Ambitious city commune: subdues weak neighbours nearby when strong, otherwise trades. | opportunist | Florence, Siena |
| Steppe raider | Nomad raiders: raid the most tempting neighbour, hit enemies they can match, counter-raid when attacked. | treacherous | Lithuania, Cumans (dormant), Hejaz (dormant), Berbers (dormant), Apachean (dormant), Chichimeca (dormant), Utes (dormant) |
| Steppe horde | Conquering horde: all-out offensives at only 1.2x strength, marches straight on the most desirable lands, counter-raids. | treacherous | Mongols (dormant), Timurid Empire (dormant), Ilkhanate (dormant) |
| Frontier sultanate | Turkic frontier power: prefers wars on Christians, raids enemies it can match, strikes neighbours distracted elsewhere. | opportunist | Rum, Karaman (dormant) |
| Imperial overlord | Overlord empire: offers protection to small neighbours before conquest and to crushed enemies, all-out offensives at 1.8x. | steadfast | Holy Roman Empire, Russia (formed) (dormant) |
| Embattled empire | Great empire in crisis: defends in depth, prefers vassals to conquests, seeks peace early and often skips chances for new wars. | neutral | Byzantium |
| Ascendant monarchy | Patient, rising crown: strikes rivals that are distracted elsewhere, offers protection to small neighbours, often skips other chances for war. | opportunist | France, Khwarezm (dormant), Persians (dormant), Moscow (dormant), Vladimir (dormant) |
| Dynastic empire | Composite dynastic realm: defends a scattered inheritance in depth, offers protection to small neighbours, all-out offensives only at 2x strength. | steadfast | England, Kalmar Union (dormant), Spain (formed) (dormant) |
| Client survivor | Small realm between giants: courts its strongest neighbour, asks for protection when overwhelmed. | loyal | Navarre, Bosnia, Brittany, Cilicia (dormant) |
| Restive vassal | Unwilling vassal: bides its time and rises against the overlord when it is busy elsewhere. | treacherous | Scotland, Bulgaria (dormant), Barons Alliance (dormant) |
| Imperial fief | Loyal great fief: courts its strongest neighbour as protector, reluctant to attack Catholics, raids only weak tempting targets. | loyal | Bohemia, Toulouse |
| Successor remnant | Remnant of a broken dynasty: leagues with Muslim kin, looks for a protector, never starts wars, holds fortified lines. | loyal | Zengids of Aleppo, Zengids of Mosul |
| Opportunist | Opportunist: strikes neighbours already at war elsewhere, sits still otherwise. | opportunist | Hungary, Serbia, León |
| Golden age kingdom | Rising kingdom in its golden age: prefers wars on Muslim neighbours, leagues with the Orthodox, all-out offensives at 1.4x. | neutral | Georgia |
| Norman sea power | Norman-style power: rich and bold, strikes neighbours distracted elsewhere, takes desirable targets, all-out offensives once ahead. | opportunist | Sicily |
| Highland defender | Highland or hill people: fortified defence, counterattacks only with a clear edge, otherwise raids. | steadfast | Wales, Ireland, Makuria (dormant), Tlaxcalans (dormant) |
| Inward realm | Realm absorbed in civil strife or isolation: avoids foreign wars, defends, makes peace readily. | neutral | Norway, Iceland |
| Divided realm | Fragmented realm of rival princes: usually refuses to fight Catholics or Orthodox, prefers wars on pagans. | neutral | Poland, Kyiv (dormant) |
| Tribute state | Mesoamerican tribute power: raids tempting neighbours and enemies it can match, conquers only at 2x strength. | opportunist | Mayans, Mexica (dormant), Tarascans (dormant) |
| Community | Local community or chiefdom: defends its land, takes nearby rebel land, never starts wars on other powers, raids only. | neutral | 21 American communities and chiefdoms |

## M2EX findings (from strings in the installed M2EX.exe, 2026-12-02)

- New engine command `set_ai_personality` (betrayal disposition) and descr_strat option `random_persona_weights` (5 weights): used here.
- `link_faction_ai <faction> <label>` exists: can switch a faction's behaviour type mid-game from script. Not used yet.
- The Squirrel script API exposes the campaign AI: writable building and troop personas mid-game, faction-wide construction, recruitment and agent biases, regional policy mix (military, financial, cultural, growth centres), and per-target stance (invade priority, want ally, offer protectorate...) during the `calculateLtgd` hook. This is how genuinely new "tags" can be made without changing the engine. Not used yet.
- The troop-persona name table in the exe also lists names beyond the documented seven (heinrich, subotai, richard, doge, robert, knud, roger, alfonso, wyvadslaw, vlad, saladin, tzar, arslan, tahar). Whether descr_strat accepts them is untested.

## Files and checks

`behaviour_types.py`, `type-assignments.json`, `build_v4.py` (stages the AI database and the campaign_script block; never writes to source or install), `check_types.py` (38 offline decision-order checks, one or more per type plus safety rules), `betrayal-tags.json`, `STAGED-RECEIPT.json`.

check_types.py PASS 38/38 on both staged databases; validate.py PASS; every label, target and tagged faction exists in the installed roster. Not verified: engine load, M2EX accepting each set_ai_personality line, AI behaviour in play, save/reload.
