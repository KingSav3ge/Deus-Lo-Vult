# DLV salvaged mechanics audit (2026-12-04)

Read-only audit of the live install: traits (687 traits, 2,211 triggers), ancillaries (709, 1,509 triggers),
buildings event gates, and the campaign script. The tools are `tools/audit.py` and the event-counter scan.
The raw results are in `audit.json`, `unset_counters.txt`, `edb_locked.txt` and `settlement_remap.json`.

## 1. Content locked behind switches nothing turns on (most serious)
DLV's buildings file gates content on event counters that DLV's campaign script set. DLVA kept the gates and
dropped the script that set them, and `descr_events.txt` is now empty. **93 counters are tested but never set.**

| Locked | Lines | Switch |
|---|---|---|
| Knight recruitment (Mailed Knights, faction knights, orders) | 395 recruit lines | knight / banneret / commander / grandcross_present. DLV set these to 1 for everyone; DLVA's script comment says "no global level/rank bypass" and removed them |
| Gunpowder units and buildings | 65 recruit lines, 14 building levels | gunpowder_discovered (a vanilla historic event, no longer in descr_events) |
| Castle military tiers (drill square and up), government tiers, 9 wonders | 13 building levels | mil_level_1-4, gov_level_1-4, wonder (DLV's points system, which also had an "unlock all" choice) |
| Inventions | 4 building levels, 2 recruit lines | first_windmill, first_printing_press, world_is_round, ... |
| Summer farm bonus | 12 effects | kivals_summer / kivals_winter (DLV season toggle) |
| Tokus random economic events (good and bad harvests, markets, mines, harbours, roads) | 98 effects | tokus_* (DLV random events with messages) |
| Mercenary camp offers | 40 recruit lines | merc1-8 (DLV "mercenary trader" yes/no event) |
| Faction "introduction" agent swaps | 145 agent lines | introduction_* (DLV events; today the pre-introduction agent is always used, which is harmless) |
| Royal events (banquet, hunt, tournament, justice, trade fair, holy council, gambler, money lender, draft) | trait and ancillary rewards | *_accepted / *_declined (DLV yes/no events, none installed) |

The engine reads these at recruit and build time, so this explains part of the earlier "factions only have mercenaries" findings.

## 2. Cities lost in the region merge
**84 settlement names** used by **250 triggers** (21 in traits, 229 in ancillaries) are no longer on the map. These include crowns
(crown_kiev, crown_denmark...), Seats of Power, Reconciled to Nobility, pilgrimages (Jedda), relics, and DLV's per-city
scholars and books. Those triggers can never fire.
- 42 resolve automatically: 34 merged into a neighbour (Aarhus -> Viborg, Vienna -> Linz, Adana -> Anazarba...)
  and the rest renamed internally (Bulgar -> Iyrkae...).
- 42 need a historical stand-in by hand: Stockholm (founded 1252), Budapest, Tenochtitlan (1325), Vilnius, Tallinn, Visby, Yerevan,
  Nicosia, Nuremberg and others.

## 3. AI excluded
317 trait triggers and 39 ancillary triggers only work for the player's characters. Some are fine, such as the school minigame
and player event rewards, and some have AI twins (crown_*_11AI). Others leave the AI out of whole systems; careers were
the worst, and careers v2 fixes them.

## 4. Smaller items
- 12 traits nothing gives: Bishop, Cardinal, three priest doctrines, Wrath/Unwrath, BadPrincess, HasAdultress, Immobile,
  H_CapturedFlag, SB. 2 ancillaries nothing gives: Al-Battar, evil_mother-in-law.
- Loseauthority's effect text keys (auth1-8_effects_desc) are missing.
- 14 trigger groups are commented as tuned for 2 turns a year. The aging pass fixed the family lifecycle; the agent
  lifecycles were doubled by Marcus Camillus and look acceptable.
- No broken faction, culture, religion, building or image references were found in traits or ancillaries.

## Proposed order
1. **Batch 1 (staged): switch DLV content back on**, as DLV shipped it: knight ranks, building tiers and wonders, inventions in
   their historical year with their messages (gunpowder 1326, printing press 1450, world is round 1492...), and seasons.
2. **Batch 2: remap the 84 lost cities.** 42 are automatic; I'll propose stand-ins for the other 42.
3. **Batch 3: decide the modern versions.** Options: knight ranks gated by the governor's actual heraldic rank or career
   (fits careers v2), DLV's military and government points progression, Tokus random events and the mercenary camp
   restored with messages, and royal yes/no events.
4. Then the AI-exclusion review, dead traits and text gaps.
