# Regional cultures

DLVA's own data for the 77 regional peoples: a character, three customs and four building effects for each, and the people of every settled region in 1180. It replaces the tables that came from Crusader Kings III and Europa Universalis V. The layout follows them; the values are chosen from history.

**Installed 22 December 2026. Not yet run in the game.**

| Path | What it is |
|---|---|
| `data/peoples.csv` | 77 peoples, with a reason for each choice |
| `data/regions.csv` | 903 regions on the live map and 78 off it, each with a people, a reason, a confidence and, where a region was mixed, a second people |
| `data/sources.md` | the works behind them, what was checked and what was not |
| `tools/swap_people_data.py` | writes the data into a live script, `export_descr_buildings.txt` or `descr_regions.txt` and changes nothing else |
| `tools/check_swap.py` | shows that only people data changed and lists regions whose regiment changes |
| `tools/swap_snapshots.py` | used once, to replace the old data in `snapshots/` |
| `script/dlva_culture_depth.nut` | the finished script (`62056476`, built on live `7f67ed41`) |

To change something, edit the CSV files and run the tool on whatever is live:

    py -3.13 -I tools/swap_people_data.py nut     <live dlva_culture_depth.nut> <out> <live descr_regions.txt>
    py -3.13 -I tools/swap_people_data.py edb     <live export_descr_buildings.txt> <out>
    py -3.13 -I tools/swap_people_data.py regions <live descr_regions.txt> <out>

All three must go in together, because the script, the buildings and the map share the tags. Move `map.rwm` aside so the game rebuilds it.

Of the 78 off-map rows, 74 are regions that older maps in `snapshots/` still have, and 4 are wasteland placeholders the live file still tags. Another 99 regions in the live file are not on the map and carry no people tag, so they have no row.
