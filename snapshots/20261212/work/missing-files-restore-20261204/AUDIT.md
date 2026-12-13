# DLVA missing-files audit (2026-12-04)

Compared the live mod (`mods/Deus_Lo_Vult_Ascendance_Beta_1180/data`, 38,708 files) against
DLV 6.0, DLV BB 4.35, DLV BB 4.36 (in `Documents\DLVA\Sources`), the clean M2EX distribution
(`Sources\M2EX`), the live base `data` folder and the last `system.log.txt`.

How M2EX loads files: mod folder first, then base `data`, then the base packs. A file
missing from the mod is not an error by itself; it falls back to the vanilla or M2EX version.
It only matters when DLVA needs DLV's version, or when an old copy in the mod hides a newer M2EX one.

## Staged here (additions only, safe): 134 files
| Group | Files | Why |
|---|---|---|
| Event pictures | 122 | DLV eventpics (seasons, trusted ally, defence, Jerusalem lost...) absent from live; log shows `cardinal_promoted.tga` falling back to placeholder |
| Unit cards | (removed 2026-12-05) | left to Builds and Units, which installs its own unit-card stage |
| Building pictures | 12 | Middle-eastern temple/pyramid levels the live EDB uses |

Install: `python apply.py install` (game closed). Rollback: `python apply.py rollback installed-<time>.json`.

## Found, not staged (needs a decision or another owner)
1. **Front-end menu layout is DLV 2009 and hides M2EX's.** Live `menu/mtw2.lnt` (DLV 6.0, 2009) and
   `menu/mtw2_pieces.txt` (DLV 2007) shadow the M2EX ones in base `data/menu` (2026-12-03). M2EX's add
   army-mode / large-battle, display-mode, dynamic lights and fires, and key-clear controls, which
   therefore can't appear. Old DLV `_m2_border.tga` and `_m2_lobby_panels.tga` (different size) also
   shadow M2EX's new ones while M2EX's `_m2_border_cb`, `choose_conditions` and `options_extended`
   panels are live, a mixed set. Owner: M2EX Capabilities (M2EX update). Needs an in-game test.
2. **HUD sprite files.** Live uses new `ui/strategy.sd.xml` + `shared.sd.xml` with `stratpage_dlva_01` /
   `sharedpage_dlva_01` atlases (2026-12-04). DLV's binary `.sd` files and `stratpage_05-07` were
   dropped on purpose for M2EX. Not restored; HUD fix is with M2EX Capabilities.
3. **Front-end faction buttons.** 1,352 of 1,496 `menu/symbols/fe_buttons_24|48/symbol*_<faction>*.tga`
   paths for the 187 live factions are missing; DLV only has the vanilla 21. Needs new art. Owner: Factions.
4. **Unit cards.** 867 card/info paths for live units are absent from the mod (some come from the
   base packs). Only the 53 above exist in DLV. Owner: Builds and Units (placeholder unit pictures).
5. **Portraits.** Log: no young witch / inquisitor / heretic / princess portraits for middle_eastern,
   mesoamerican, greek, eastern_european. Not in any DLV source. Owner: Cultures.
6. **DLV music.** DLV's 85 music tracks (`data/sounds/music`, 136 MB) and its `descr_sounds_music.txt`
   are not in live; DLVA plays vanilla music. Ian said yes (2026-12-05): staged in
   `work\dlv-music-restore-20261205` (85 tracks + DLV `descr_sounds_music.txt` with two track names
   corrected to the files DLV actually shipped). Neither DLV's nor M2EX's music file had a `music_type`
   for greek, steppe, african or nativeindian; the staged file now adds greek, steppe and african blocks
   built from 32 ROCSS tracks (Mediterranean, Crusades, Arabic) plus DLV's eastern tracks, and puts
   nativeindian on the mesoamerican block. 118 files, 180 MB; every referenced track resolves.
7. **DLV config files not carried over** (vanilla/M2EX versions load instead): `descr_event_images.txt`,
   `descr_missions.txt`, `descr_diplomacy.xml`, `descr_campaign_ai_db.xml` (live uses `_ex`),
   `descr_formations_ai.txt`, `descr_ui_colour_db.txt`, `descr_standards.txt`, unit-voice
   `export_descr_sounds_units_voice.txt`, `descr_walls*`, `weather_db.xml`. Each changes behaviour and
   belongs to an owner thread; listed for review, not staged.
8. Not needed: the whole DLV `world/` (DLVA has its own map), DLV editor/tool files, backups and
   "Kopie von" copies, M2EX distribution files (all already in base `data`).
