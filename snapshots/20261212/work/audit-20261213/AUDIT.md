# DLVA live install audit, 13 December 2026

Read-only. Nothing in the install was changed. Checked about 01:13 to 01:26Z, after the Ireland/Wales install (00:41Z) and the seas install (00:56Z).

Live hashes: descr_strat 47a7ddc2, win conditions 9bb2b3ae, campaign_script 5d2c8901, EDB 61b29261, EDU 5de1a080, EDCT bfe8d1eb, EDAN 36355d19, sm_factions 2fb0d42a, descr_regions bef23e99, map_regions ac351878, map_features 23ca9560.

**Summary:** no static check found a crash-level fault. The current files have not been launched: the newest log is from 12-12 20:02 local, before both installs. That log's 102 "faction not supplied" errors, 102 personality errors and the win-file stop all come from the settlement-order bug. The live file passes the order check for all 196 factions, so they should be gone, but only a launch can confirm it.

## Crash
None found. Unproven until a new campaign loads, ends a few turns, saves and reloads. map.rwm is absent, so the first load rebuilds the map and will be slow.

## Broken features

| # | Finding | Owner |
|---|---|---|
| 1 | **Top buildings can never be built.** The EDB requires the region tag `metropolis` for huge stone walls, the citadel, the dungeon/execution/torture chain and the university. No region carries it and no script sets it. Armourers, camps and farms+3 have an alternative route, so they're only restricted. | Cultures, Religions, and People (region tags) with Builds and Units |
| 2 | **Nine wonders can never be built**, for the same reason (tags rlondon1, rjerusalem2, rconstantinople3, rbaghdad4, rmekka5, rvenecia6, rparis7, rcordoba8, rmoscow10): Tower of London, Dome of the Rock, Hagia Sophia, House of Wisdom, Kaaba, Doge's Palace, Notre-Dame, Cordoba mosque, Kremlin. | same |
| 3 | **`america` and `desert` tags are also on no region.** Conquistador recruitment, the American order bonuses (30 EDB lines) and Afar camel spearmen never apply. | same |
| 4 | **Six playable factions have no land and no characters:** Wanka, Upemba, Mowachaht, Haida, Musqueam, Upper Xingu. They are marked dead until resurrected but are in the playable list. Not tested what happens when one is picked. Fix: move them to nonplayable until they have land. | Factions |
| 5 | **No mercenaries for hire.** descr_mercenaries.txt is one comment line, so all 950 regions have no pool. | Builds and Units |
| 6 | **Four living factions are missing from the tech script:** Aztalan, Guayabo, Igbo-Ukwu, Ntusi. They have no tech sphere, so they never learn techs. The five landless communities in row 4 (all but Wanka) are missing too. | Mod Features |
| 7 | **Hansa guild points don't reach five towns.** The guild file names Lubeck, Aarhus, Tallinn, Thorn and Stockholm, which aren't settlements on the map. Hamburg, Riga, Stettin, Konigsberg, Oslo and Uppsala still work. | Cultures, Religions, and People |
| 8 | **Eight ancillary triggers look for "Edessa"**, but the live settlement's internal name is Urfa. They can't fire. | Ancillaries, Traits, and Careers |
| 9 | **Sicily's family line is rejected:** descr_strat 18031 says `Guglielmo of_Sicily`; the record is `Guglielmo the_Bad`. William II is cut off from his father. | Factions |
| 10 | **Renamed towns' signature-unit pictures:** dlva_local_names 346-347 use string `.find()`, which fails silently. Needs `.indexof()`. | Factions |

Rows 1 to 3 have been an open question since 12-04. `metropolis` matters most.

## Needs updating (old map or old lists)

| # | Finding | Owner |
|---|---|---|
| 11 | **96 parked regions in the far east still carry American, African and Arctic names** (Metlakatla, Xerente, Luba) in Central Asia, with matching culture and religion. | Factions with The Map |
| 12 | **23 win goals still point at them**, across 15 factions. Playable and alive: Kilwa (2), Cajamarca, Chimor, Norse Greenland. The Ghurids' one may be intended, since they hold 4 of these regions. The rest are landless or later factions. | Mod Features |
| 13 | **Scripts still treat them as their old places:** breakaways (19 regions), formables (8), homelands (7), missions (74). culture_depth, tech and victories list all 96; I did not check how each uses them. | Mod Features |
| 14 | **Upper Xingu's two goal towns** in dlva_community_homelands point at sea tiles from the old map. | Factions |
| 15 | **Stages built on older files:** castles, castle-recruit (needs castles) and armies v3b need a rebuild on strat 47a7ddc2. builds-audit 12-07 is superseded. newfac4 needs its base checked. | The Map; Builds and Units; A.I Personalities; Factions |

## Cosmetic

| # | Finding | Owner |
|---|---|---|
| 16 | 177 of 196 factions have no captain card under their current name; 15 cards still use old names (egypt, hre, moors, turks). What the game shows instead is untested. | Builds and Units |
| 17 | 11 building levels lack an icon for a culture that can build them: port, castle port, corn exchange and market (Native); corn exchange, market, paved roads, castle roads, well, sewers, baths, aqueduct, plumbing (Mesoamerican). | Builds and Units |
| 18 | 17 great-works events have no picture of their own. | Builds and Units |
| 19 | 18 units lack an info picture, nearly all for rebels (Alania and Georgia miss one each). | Builds and Units |
| 20 | Trait level `Pagan_High_Priest` has a description but no name text. | Cultures, Religions, and People |
| 21 | campaign_script tries to kill `Ghazi Qutb_ad-Din`, who isn't in descr_strat. Harmless error line. | Factions |
| 22 | Map: 366 alpine tiles below 300 m, 256 swamp tiles above 1000 m, 14 settlements within 2 tiles of another region. Unchanged since 12-10. | The Map |

## Leftovers (safe to clear once Ian approves)
- `data/world/maps/base/map.rwm.pre-combined1`, 438 MB, not read by the game.
- `CampaignEditor_backups` in the mod folder, 289 MB; crash reports in `reports`, 574 MB.
- 11 saves. All predate today's strat; don't use them for testing.
- A duplicate `Venice` name list beside `venice` in descr_names.txt.

## Checked and clean
- descr_strat: order, regions, units, traits, ancillaries, ages (none over 90), stacked armies, character names.
- Factions: 196 in sm_factions, strat and lists; every playable one has win conditions, picker text and name text; no missing logo files.
- Win file: every region is on the live map, every faction exists.
- Map: all TGA and HGT sizes match 3400 x 1750; 950 cities match 950 settlements; rivers have no crossroads, dead ends or missing mouths.
- EDB, EDU, EDCT, EDAN: braces balance, no duplicate types, no unknown units, traits, ancillaries, cultures or religions.
- Text: all english files are UTF-16 with no broken keys (shortcut.txt differs and has one key).
- Unit cards, ancillary images and strat models: none missing.
- descr_caps_ex keeps `sprite_format xml` and `enable_file_toggles true`; the sd.xml pages all exist.
- Scripts: no `base` or `delete` in code. The last log shows every module loading; the five files installed at 00:56Z have not been loaded yet. raze_settlement.nut also uses `.find()` (lines 325, 1358 to 1367): watch it when a settlement is razed.
- Seas install: all 950 tech coordinates sit on their live city, and all 51,227 reveal points are inside the map.

## Limits
Static checks only. I did not compile the scripts or launch the game. Battle-model texture and sprite gaps (164 and 92 entries) were listed but not traced one by one.

Tools and raw output: `work/audit-20261213/tools` and `out`.
