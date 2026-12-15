# DLVA Beta 1180 - missing files and folder gaps (audit, 2026-11-21)

Read-only audit of `mods/Deus_Lo_Vult_Ascendance_Beta_1180` plus the game's own
`system.log.txt` from a DLVA session (England, Nov 17). Nothing in the Steam folder
was changed. "Confirmed" = the game itself logged it; "Likely" = found by comparing
DLVA's files with what they point at.

## 1. Missing from the game install itself (affects every mod)

| What | Evidence | Effect |
|---|---|---|
| `data/sounds/` sound banks (Music, SFX, Voice1-3 `.idx/.dat`) - neither the game's `data` nor DLVA has them | Log: `FAILED to open idx` for both paths, then `SOUND_DB::open failed, continuing without sound` | The game runs with no sound at all |
| `data/fmv/` videos (logos, game_intro, major_intro, england_win/lose...) | Log: bink `Open failed` x6, `can't open video clip` | No intro or faction videos |
| Cursor set (57 cursors: ARROW, ATTACK, MOVE, SELECT...) | Log: `missing/invalid cursor for ...` x57 | Default cursor everywhere |

A Steam "Verify integrity of game files" should restore sounds and fmv. Back up the game's
`data` folder first: M2EX's own files live there.

## 2. Unit cards and info pictures (Likely - the biggest gap)

54 of DLVA's 93 factions have no `ui/units/<faction>` folder; 55 have no
`ui/unit_info/<faction>` folder. These own units:

castile 47, lombard_league 52, byzantine_empire 29, novgorod 31, almohads 41, rum 42,
ayyubids 39, mexica 12, georgia 33, kyiv 31, lithuania 41, teutonic_order 43,
cilicia 30, hejaz 14, leon 4, navarre 4; 38 more factions own one or two units each
(the American communities, cumans, ilkhanate and others). mongols has cards but no
unit_info folder.

Meanwhile 19 card folders are named for factions DLVA no longer has, which looks
like faction renames that skipped the folders:
byzantium -> byzantine_empire, kiev -> kyiv, lit -> lithuania, teutons -> teutonic_order,
hedjaz -> hejaz, kingdom_of_leon -> leon, kingdom_of_navarre -> navarre (pairs are
guesses from the names); also armenia, aztecs, egypt, elo, hre, milan, moors, normans,
rebels, saxons, turks, dlva_innu.

Confirmed in the log (England session only): `#Peasants.tga`, `#Spear_Militia.tga`
and their `_info` pictures missing.

## 3. Campaign start

27 factions start with no settlement and no leader, and the game removes them at once
("has no faction leader... this faction will be toast"): apachean, barons_alliance,
berbers, bulgaria, chichimeca, cilicia, cumans, hejaz, ilkhanate, kalmar_union, karaman,
khwarezm, kyiv, makuria, mexica, miskito, mongols, moscow, persians, russia, spain,
tarascans, teutonic_order, timurids, tlaxcalans, utes, vladimir. If they are meant to
emerge later, they need a script or a dormant setup; as is they never appear.

`descr_mercenaries.txt` and `descr_events.txt` are placeholders (one comment line each):
no mercenary pools, no events.

## 4. Smaller gaps

- Strat map textures for Castile agents (8): assassin, priest, bishop, cardinal,
  ambassador, merchant, spy, princess (`models_strat/textures/*_castile.tga`). Likely.
- Agent portraits (Confirmed; the game falls back to the default culture):
  `ui/<culture>/portraits/portraits/young/` witches, inquisitors, heretics for
  eastern_european, middle_eastern, mesoamerican, greek (some), princesses for mesoamerican.
- Ancillary picture `ui/ancillaries/tokus_santiago1.tga` (Confirmed).
- Text strings (Confirmed): temple_velnias_mongols_name, guild_spearsmiths_guild_name,
  guild_macesmiths_guild_name, guild_axesmiths_guild_name; enumerations
  UA_SHIELD_PIERCING_ATTACK (shared.txt) and BET_WEATHER_PATTERN (battle_ed.txt).
- Sound script errors (Confirmed): export_descr_sounds_prebattle.txt line 156,
  descr_sounds_prebattle.txt line 20, descr_sounds.txt line 256.
- Banners: four test-banner files referenced by descr_banners_new.xml (vanilla also
  references them; probably harmless).
- Two copies of text: `data/text` and `data/text/english` both exist and some files
  differ (names, expanded, imperial_campaign_regions_and_settlement_names). M2EX loads
  the english copies.
- Faction tests in export_descr_ancillaries.txt for hre, byzantium, turks, moors, milan,
  egypt (5,850 log errors). Same renames as section 2.

## 5. Checked and complete

- Every faction's map symbol, rebel symbol and loading-screen logo (279 references).
- All 374 strat models and textures under `DLV_ext/models_strat`.
- Banner meshes and textures, apart from the test banner.

## Not checked from here

- Battle-model meshes and textures named in `battle_models.modeldb` (5,754 files). Many
  are vanilla files inside the game's packs (1-1.7 GB each), which couldn't be read from
  here. M2EX Studio on the PC can do this check once it reads the pack index.
- Which unit cards inside the existing folders are missing; only the folder-level gap
  above was measured.
