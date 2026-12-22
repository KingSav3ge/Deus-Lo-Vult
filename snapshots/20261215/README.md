# DLVA snapshot, 15 December 2026

This is a safety copy of the installed Deus Lo Vult: Ascendance mod after the 15 December installs. It is a record, not an installable build. It sits beside the [12 December snapshot](../20261212/README.md) and replaces nothing.

- `live-mod/`: the text, script, XML and modeldb files of the installed mod, in their install layout.
- `live-script/`: the M2EX modules from `<game>/script`.

What changed since 12 December is described in [docs/LIVE-MOD-STATUS-20261215.md](../../docs/LIVE-MOD-STATUS-20261215.md).

## Left out

- Models, textures, pictures, sounds, saves, packs and the binary map layers. That includes `map_regions.tga`, `map.rwm` and the height maps, whose new land heights come from Victoria 3's heightmap.
- All Europa Barbarorum II art and the text files that configure it: `weather_db.xml`, `descr_water*.txt`, `descr_aerial_map_ground_types.txt` and `globallighting/`. They stay out until the EB team gives permission.
- Vanilla Kingdoms Uncompromised art, and data extracted from Crusader Kings III, Europa Universalis V, Victoria 3 and Imperator.
- The work folders. The 12 December snapshot carries the work notes up to that date.

Five script modules build on ideas first seen in Divide and Conquer: `dlva_ai_watch`, `dlva_ai_rebelpush`, `dlva_ai_warwatch`, `dlva_revival` and `dlva_upgrades`. They are our own Squirrel code, and none of DaC's files, text or art are included.

## Changed on 22 December 2026

The data on regional peoples in this snapshot came from Crusader Kings III and Europa Universalis V. It has been replaced with DLVA's own, from [regional-cultures-v1](../../integration/regional-cultures-v1/README.md). These files therefore no longer match what was installed that day, and their hashes differ from the notes of the time:

- `live-script/modules/dlva_culture_depth.nut` is the new script, whole.
- `live-mod/data/export_descr_buildings.txt` and `live-mod/data/world/maps/base/descr_regions.txt` have new people effects or tags. Nothing else in them changed.
