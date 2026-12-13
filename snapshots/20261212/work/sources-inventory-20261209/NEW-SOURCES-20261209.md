# New mod sources, 9 December 2026

Ian added four folders to `Documents\DLVA\Sources` at 11:54-11:55 on 9 December. Everything else in Sources is unchanged (the newest earlier addition is `vanilla_kingdoms_uncompromised`, 2 December). This is a read-only inventory: nothing was extracted, run or installed.

| Folder | What it is | Size | State |
|---|---|---|---|
| `Tsardoms-3.0.15` | Tsardoms Total War 3.0.15, a complete installed mod (Balkans, 1345-1530, M2TWEOP) | 12 GB, 34,122 files | Readable now |
| `data` | Broken Crescent "BCBuff 3.0" data patch, variant A | 90 MB, 216 files | Readable now |
| `data (1)` | BCBuff 3.0 data patch, variant B (adds buildings and faction changes) | 91 MB, 218 files | Readable now |
| `EBII-2.4a` | Europa Barbarorum II 2.4a, the installer only (`EBII.exe` plus 38 `.bin` parts) | 7.3 GB | Not readable without installing |

## Tsardoms Total War 3.0.15

**What it is.** A Balkan and Eastern Mediterranean mod: 1345 summer to 1530, 2 turns a year, 200 regions on a regional map of the Balkans, Anatolia's west coast and Italy. It has 31 factions: Hungary, Croatia, Bosnia, Ragusa, Serbia, Albania, Bulgaria, Wallachia, Moldova, the Tatars, Byzantium, the Kantakouzenos, Achaia, Rhodes, the Ottomans, Aydin, Karaman, Venice, Milan, Genoa, Florence, the Papal States, Naples, Trinacria, Bohemia, Austria, Bavaria, Switzerland, the Timurids, "shadow Serbia" and the rebels. It has 533 unit types and seven cultures (Slavic, southern European, northern European, Mediterranean, Greek, eastern European, middle eastern). It runs on M2TWEOP, not M2EX.

**What it holds:**
- **Units:** 533 types, 3.5 GB of unit models (3,320 files in `_units`, plus some from Fall of Constantinople 2.0), 1,969 unit cards and info pictures, and 3,489 unit sprites. The roster is Balkan-specific: Bulgarian Bolyars, Serbian and Bosnian Vlastela, Croatian and Hungarian banderia, Wallachian Boieri, Albanian nobles, Ragusan patricians, Byzantine Dynatoi, Hospitallers, Sipahi and Kul horse archers, and Hungarian militia.
- **Portraits:** 305 named-character portrait folders (`ui/custom_portraits`), plus culture portrait sets.
- **Art:** 2.1 GB of settlements, 1.3 GB of blockset, 325 MB of campaign-map models, 41 loading screens, menus, banners, faction symbols, ancillary pictures in three sizes, and captain banners.
- **Sound:** 1.1 GB of packed music, sound effects, voice and events (`Music.dat`, `Voice.dat` and others, with an extraction tool).
- **Mechanics (M2TWEOP Lua, about 50,000 lines):** decisions per faction (Byzantium, Kantakouzenos, merchant republics, Turks, generic), factional titles, garrisons, bodyguard ranks, expanded diplomacy, expanded economy, rebel factions, reinforcements control, shield-bearer AI and AI artillery help.
- **Map:** a 200-region Balkan map with region and settlement names.

**What DLVA could take:**
- **Units and models (Builds and Units, Factions):** 12 of its factions exist in DLVA (Hungary, Bosnia, Serbia, Bulgaria, Karaman, Venice, Genoa, Florence, the Papal States, Bohemia, Austria, the Timurids), plus Byzantium as `byzantine_empire`. The Bulgarian, Serbian, Bosnian, Wallachian and Croatian nobles and militia would fill DLVA's thinnest Balkan rosters, as the Second Bulgarian Empire rises in 1185. The kit is mostly 14th-century, so the early-period picks need checking, and the roster suits DLVA's later eras best.
- **Portraits (Factions, Ancillaries and careers):** 305 named portraits. Few match 1180 people, but they make generic portraits for Balkan, Byzantine, Hungarian and Italian characters.
- **Mechanics as ideas only (Mod Features, AI Personalities):** the decisions, titles, garrison and expanded-economy systems are Lua for M2TWEOP. M2EX uses Squirrel, so they would have to be rewritten. They make design references, not drop-in code.
- **Map reference (Map):** Tsardoms divides the Balkans into far more regions than DLVA does, so its settlement names and region layout are a reference for the Balkan terrain and relief pass.
- **Music (Cultures):** Balkan and Byzantine music, after extraction from `Music.dat`.

**Notes:**
- `Unconfirmed 709116.crdownload` (16 MB) in the mod root is an unfinished browser download. It is probably part of an update, and nothing uses it.
- The mod's own exe, DLLs and the `Tsardoms-3.0 DONT USE.bat` stay untouched.
- Tsardoms reuses models from Fall of Constantinople 2.0 and other mods. Credit the original authors for anything DLVA takes. Releasing DLVA publicly needs the usual community permission check.

## BCBuff 3.0 data patches (`data` and `data (1)`)

**What they are.** Two data-only patches for Broken Crescent "Buff and Shine". The credits name BCBuff 2.2's developers, WeekendGeneral and vsivak, on top of Broken Crescent 2.4. The campaign script calls itself "BCBUFF 3.0". The older full BCBuff install is already in Sources as `BCBuff` (June 2026). Both patches have the same 1174 start, 29 factions and 196 regions as that install. Broken Crescent covers the Middle East, Anatolia, the Caucasus, Persia and northern India. Its factions sit in reused vanilla slots: `aztecs` is the Chauhan Rajputs, `denmark` the Nabhanids of Oman, `byzantium` the Romans.

**Compared with the existing `BCBuff` folder:**
- **Both patches** change the campaign AI db and the campaign db, about 1,800 lines of the campaign script, unit stats and unit text. Both add a new `map.rwm`, a new custom battle and a stray `Ground and Climates.txt` file.
- **Variant A (`data`):** small strat changes (31 lines). In the units it changes 83 lines, setting AI recruit priority to 1.
- **Variant B (`data (1)`):** sets AI recruit priority to 15 and changes 1,097 unit lines. It also changes about 3,800 lines of buildings, 45 lines of regions, 548 lines of strat and 12 lines of factions. It is the larger rebalance.
- **Campaign script 3.0 sections:**
  - starting events
  - vsivak's scripts (including heir-select cheat prevention)
  - captain and governor scripts
  - faction introductions
  - difficulty and economy modifiers
  - a money-for-AI script for 16 named factions (Ayyubids, Armenia, Georgia, Makuria, Kipchaks, Abbasids, Seljuks, Khwarazm, Chauhans, Zengids, Bahrain, Eldiguzids, Salghurids, Bavandids, Vladimir, Mongols)
  - "faction is player" switches

**What DLVA could take:**
- **AI economy (AI Personalities, Mod Features):** the per-faction AI money script and the difficulty modifiers. DLVA's AI treasury and the economy balance work tonight are on the same problem.
- **Governor and captain scripts and heir cheat prevention (Mod Features, Ancillaries and careers):** DLV-style campaign-script mechanics. They can be compared with DLVA's offices and crown modules.
- **Unit balance (Builds and Units):** variant B's stats for Middle Eastern, Caucasian and Indian units, many of which DLVA's merged roster also has, inherited from BC through DLV.
- **Faction introductions (Factions):** the 1174 faction texts are written in DLV's style. They match DLVA's 1180 factions, such as the Chauhans, Nabhanids, Bavandids, Salghurids and Eldiguzids, and could seed or check DLVA's picker descriptions.

Their map is BC's, not DLVA's, so the map files are reference only.

## Europa Barbarorum II 2.4a

**What it is.** The installer for EBII 2.4a, an ancient-era mod set from 272 BC on the Rome-to-India stage. It is an Inno Setup 6 installer split into 38 parts of 200 MB. I can't read its contents without installing it, and I did not run the installer.

**Possible value for DLVA:** low for a 1180 campaign. It holds ancient units, while the steppe, Indian, Arabian and African models and its terrain and settlement art might be adaptable, and some systems (government buildings, regional recruitment) are design references. EBII's team has a strict reuse policy, so any EBII asset in DLVA would need their permission before a public release.

**To inspect it:** install it into a separate folder, not the Steam game folder, for example a copy at `D:\DLVA-sources\EBII`, after the 5-turn test. Ian has to run the installer himself.

## Routing (sent through the coordinator; nothing staged)
| Owner thread | What to look at |
|---|---|
| Builds and Units | Tsardoms' Balkan roster, models, cards and sprites (Bulgarian, Serbian, Bosnian, Croatian, Wallachian and Albanian), and variant B's BC unit balance |
| Factions, rosters and details | Tsardoms' rosters for the 12 shared factions, its 305 portraits, and the BC 3.0 faction introductions for DLVA's Near East and India factions |
| AI Personalities | The BCBuff 3.0 AI money script, its difficulty modifiers and recruit priorities, and Tsardoms' strat AI config, shield-bearer AI and artillery AI |
| Mod Features | Tsardoms' decisions, titles, garrisons and expanded economy (ideas, Lua), and BCBuff's governor and captain scripts and heir cheat prevention |
| The Map | Tsardoms' 200-region Balkan map and names as a reference for the Balkan sweep |
| Cultures, religions and people | Tsardoms' Balkan and Byzantine music (needs extraction from `Music.dat`) |
| Ancillaries, traits and careers | Tsardoms' ancillary pictures in three sizes, and the BC governor and captain traits |

---

# Recheck, 9 December 16:30 UTC

Changes since this morning's inventory:

1. **EBII is now installed, in `Sources\ebii`** (22 GB, 43,499 files, installed 12:11-12:20 local).
   - The installer also put `documentation\` (EB's modding tools), `unins000.exe` and `unins000.dat` straight into the Sources root.
   - The 7.3 GB installer in `EBII-2.4a` is still there and can be archived to D: when Ian wants the space back.
2. **The two BCBuff 3.0 patches moved into the BCBuff folder.** Their content is unchanged (the unit-file checksums match).
   - Variant A is now `BCBuff\data\data`.
   - Variant B is now `BCBuff\data (1)`.
   - Both sit one folder too deep for the game to read, so the BCBuff install is unchanged. That doesn't matter for a source library.
3. Tsardoms and everything else are unchanged.

## Europa Barbarorum II 2.35 / 2.4a (installed)

**What it is.** A 272 BC to AD 14 campaign at 4 turns a year, with 30 factions. They run from Rome, Carthage and the Hellenistic kingdoms to the Parthians, Saka, Sauromatae, Gandhara, Saba, the Nabataeans, Numidia, the Getai, the Gauls, Germans and Iberians. It has 456 unit types, 199 regions and seven cultures. It runs on M2TWEOP with launch scripts, a recruitment viewer and a windowed-mode switcher. Its changelog runs through 2018 (v2.35).

**What it holds:**
- 12 GB of unit models (4,553 files) with modeldb XML sources (695 files)
- 2,408 unit sprites
- about 17,000 UI files: unit cards, portraits and building pictures
- 1.8 GB of settlements and 1.6 GB of blockset
- terrain, vegetation, `weather_db.xml`, EB2 water and wonders
- 2.4 GB of sound in packed `music.dat`, `voice.dat` and `sfx.dat`, plus unpacked music folders
- 28 loading screens and 34 campaign movies
- a very large trait and ancillary system with region-label variants
- `descr_recruitment.xml` for regional recruitment

**`documentation\tools`:** EB's open modding tools, as source code and scripts. They include the CUF font and strings.bin builders, EBC, XmlToModeldb (which builds `battle_models.modeldb` from XML), installer scripts and build scripts.

**What DLVA could take:**
- **Units: little.** The troops are ancient. Some steppe, Indian, Arabian and African kit (Saka and Sarmatian cavalry, Gandharan and Sabaean infantry, camels, elephants) could be re-dressed for minor peoples, but each would need a period check, as with Tsardoms.
- **Terrain, vegetation, weather, water and battle-map art: the most reusable part.** It isn't tied to an era. That goes to the Map and Builds and Units threads.
- **Sounds:** ambient music and the voice mods. DLVA's period music should come from Tsardoms, ROCSS and DLV first.
- **Systems as ideas:**
  - regional recruitment through `descr_recruitment.xml`
  - government buildings
  - traits that change by region
  - EB's reform scripts, already noted from Rome Gold
- **Tools:** XmlToModeldb and the strings.bin and font builders could help Builds and Units and the text work.

**Permissions.** The EB team's reuse policy is strict, so DLVA should take only tools and ideas until permission is asked for. A public release can't include EBII assets without it.

## Routing (recheck)
| Owner thread | What to look at |
|---|---|
| Builds and Units | XmlToModeldb and modeldb XML; EBII camel and elephant models and steppe and Indian kit, only for minor peoples and after a period check |
| The Map | EBII terrain, vegetation, `weather_db.xml`, EB2 water and battle-map lighting and fog files |
| Mod Features | `descr_recruitment.xml` regional recruitment and government buildings (ideas) |
| Ancillaries, traits and careers | EBII's region-label trait and ancillary system (ideas) |
| Cultures | EBII ambient music and voice mods, below Tsardoms, ROCSS and DLV |
| BCBuff work (Factions, AI, Mod Features) | The patches now live at `BCBuff\data\data` and `BCBuff\data (1)`. Update any paths taken from this morning's routing. |
