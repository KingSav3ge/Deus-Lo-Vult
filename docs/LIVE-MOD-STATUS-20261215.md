# Live mod status, 15 December 2026

This describes the installed mod (`mods/Deus_Lo_Vult_Ascendance_Beta_1180`). Its text and scripts are copied in [snapshots/20261215](../snapshots/20261215/README.md). The older source36 authoring checkpoint described in the main README is a separate record and does not reflect these changes.

## Campaign clock: 2 turns a year

The 1180 campaign now runs at 2 turns a year. Before this change it ran at 4.

- `descr_strat.txt` has `timescale 0.5`, `turns_per_year 2` and `seasons summer winter`. The campaign starts in summer 1180.
- Turn gates written in years were converted to the new clock:
  - 22 dated gates in `campaign_script.txt` (great works and inventions)
  - 94 in `export_descr_ancillaries.txt` (famous people and relics)
  - the waits and cooldowns in the M2EX modules, such as holy wars, elections, tribute, loans and shelters
  
  Events keep their historical years.
- `dlva_01_incidents` now counts time from the turn number. News about a neighbour's town goes to the chronicle only. A turn shows at most 2 news popups, and at most 3 event cards wait at once. This was done to stop the event spam seen in the 15 December test.
- `dlva_tech` doubles its per-turn chances, so inventions still arrive in the same years.
- Some things were deliberately left unchanged:
  - Characters still age once per game year.
  - Trait and ancillary trigger chances, AI army pacing and reign pacing are written per turn, as in DLV and BB.
  - Per-turn event chances stay the same per turn, so those events now happen half as often per year.
- Saves from before the change keep their old clock. A new campaign is needed.

## Map scope: the east crop

The campaign map was cropped at column 3200, so the region map is now 3200 x 1750 instead of 3400 x 1750.

- Everything east of the line was removed, mostly Central Asia, Afghanistan, Baluchistan and the far east of Siberia.
- All of Arabia and the Makran coast as far as Chabahar stay in, as Ian asked.
- 74 regions were removed and 11 more were clipped at the line.
- The six eastern states that lost their land (the Ghaznavids, Soomras, Chaulukyas, Kashmir, Qocho and Naimans) are kept as landless dormant factions. Characters standing past the line were moved or removed.

## The map now has 876 settlements

`descr_strat.txt` now places 876 settlements, down from 950 before the crop.

- `descr_regions.txt` lists the regions to match.
- The first launch after the change rebuilds `map.rwm`.
- Some scripts still name regions that were cut, and those names do nothing until each script's owner removes them. The affected scripts are `dlva_tech`, `dlva_culture_depth`, `dlva_victories`, `dlva_faiths`, `dlva_waymarks` and `dlva_community_homelands`.
