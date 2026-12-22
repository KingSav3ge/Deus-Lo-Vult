# DLVA snapshot, 12 December 2026 (evening, local time)

A safety copy of the Deus Lo Vult: Ascendance work from the PC. It is a record, not an installable build, and it replaces nothing elsewhere in this repository.

- `live-mod/`: text, script, XML and modeldb files of the installed mod, in their install layout.
- `live-mod/map-layers.tar.xz`: map layers from `data/world/maps/base` (regions, features, climates, ground types, trade routes, fog, roughness).
- `live-script/`: the M2EX modules from `<game>/script`.
- `work/`: notes, tools, CSVs, reports and staged text from the work folders. Backups are left out.
- `DUPLICATES.tsv`: work files left out because an identical copy is already here.

## Left out

- Models, textures, pictures, sounds, saves and packs.
- All Europa Barbarorum II art and the text files that configure it, until the EB team gives permission.
- Vanilla Kingdoms Uncompromised art. Its scripts, CSVs and reports are included.
- Data extracted from Crusader Kings III, Europa Universalis V, Victoria 3 and Imperator.
- `map_heights.tga` and `map_heights.hgt`, because the new land heights derive from Victoria 3's heightmap.
- Work data files over 3 MB.

## Changed on 22 December 2026

The data on regional peoples in this snapshot came from Crusader Kings III and Europa Universalis V. It has been replaced with DLVA's own, from [regional-cultures-v1](../../integration/regional-cultures-v1/README.md). These files therefore no longer match what was installed that day, and their hashes differ from the notes of the time:

- `live-script/modules/dlva_culture_depth.nut` is the new script, whole.
- `live-mod/data/world/maps/base/descr_regions.txt` and 17 copies of `export_descr_buildings.txt` (one under `live-mod`, the others under `work`) have new people tags or people effects. Nothing else in them changed.
- `work/claude-cultures-religions-20261203/tag-survey.csv` has new people tags; its map positions are as they were.
- Removed from `work/claude-cultures-religions-20261203`: the culture tables, the EU5 audit, the lists of added lines, the reports of the culture depth stages, the old scripts and the tools that built them. `DUPLICATES.tsv` still names some of these.

Hashes in `BASE.json` files are those of the original files.
