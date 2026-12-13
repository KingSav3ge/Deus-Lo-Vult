# EBII kit for DLVA minor peoples: shortlist (12-09)

This is a work folder only; nothing goes into the mod before Ian's 5-turn test and his typed approval. All EB art is in `holding-needs-EB-permission/` (20 models, 175 files, 292 MB, listed one per row in `FILES.csv`). Every item there is **needs-EB-permission**. Using it in Ian's private build is fine, but a public release needs the EB team's permission first.

**Survey (full list in `ebii_kit.csv`).** I looked at 196 EBII models in the camel, elephant, horse, steppe, Indian, Arabian, South Arabian, African, Berber and Caucasian folders. EBII is set in 272 BC to AD 14, so most of this kit is Hellenistic or Scythian and wrong for 1180. I kept only plain tribal and light kit, where the look changed little over a thousand years.

## Shortlist

| EB model | Use in DLVA as | DLVA factions | 1180 check |
|---|---|---|---|
| bedouin_camelry + mount_n_arabiancamel | Bedouin camel archers | hejaz, uyunids, uyunids_qatif, nabhani, hamdanids, hadramawt (also Beja rebels, Kanem Tubu) | **Pass.** Camel-riding archers with no armour; Bedouin camel troops are attested throughout the period. The new camel mesh is better than DLVA's single camel |
| bedouin_cavalry | Bedouin javelin horse | same Arabian set | **Pass.** Plain robes and a javelin |
| bedouin_archer | Bedouin foot archers | same Arabian set | **Pass**, with a check that no Hellenistic helmets appear in the texture variants |
| bedouin_axeman | Tribal axemen | hejaz, nabhani, hadramawt | **Pass** |
| arabian_slinger | Yemeni slingers | hamdanids, hadramawt | **Pass.** Slings stayed in use in South Arabia |
| sabaean_highlanders_early | Yemeni highland tribesmen | hamdanids, hadramawt | **Check.** Some ancient Sabaean shield designs; may need a texture retouch |
| sabaean_communal_levy | Yemeni tribal levy | hamdanids, hadramawt | **Pass** (tribal levy, javelins) |
| sabean_archer | Yemeni archers | hamdanids, hadramawt | **Check**, as for the highlanders |
| ethiopian_archer | Nubian and Ethiopian archers | makuria, daju, zagwe, damot, shewa | **Pass.** Nubian archery was famous into the Middle Ages, and the kit is plain cloth |
| ethiopian_spearman | Ethiopian spearmen | zagwe, damot, shewa, makuria | **Pass** |
| ethiopian_skirmisher | Highland javelinmen | zagwe, damot, shewa | **Pass** |
| garamantes_cavalry | Saharan light horse | fezzan, kanem | **Check.** Garamantes are ancient Fezzan, but the kit is generic Saharan; Kanem's horsemen were heavier by 1180, so use it for light horse only |
| garamantes_infantry | Saharan javelinmen | fezzan, kanem | **Pass** |
| gaetulian_cavalry | Berber javelin horse | berbers, fezzan | **Pass.** Berber light horse barely changed |
| maures_infantry | Berber javelinmen | berbers | **Pass** |
| alan_riders | Alan horse archers | alania | **Check.** Sarmatian look; medieval Alans were their descendants, but swap any ancient helmets |
| sarmatian_horse_archer | Kipchak horse archers | cumans, volga_bulgaria (mercenaries) | **Check.** Generic steppe archer; compare with DLVA's Cuman Horse Archers and keep only if it looks better |
| turan_riders | Turkmen tribal horse archers | cumans, alania, derbent | **Check**, as above |
| circassian | Circassian (Zikh) foot | alania, derbent | **Pass.** Light javelin infantry of the north Caucasus |

## Left out
- **Elephants** (4 mounts, 3 crews): no minor people on the 1180 map used war elephants. The Ghurids (Tarain, 1191) did, but they're a major power and India is off-map. Keep this as a later option.
- **Indian kit** (21 models): India is off-map.
- **Nabataean, Hellenistic, Scythian noble, cataphract and Numidian noble kit**: ancient and wrong for 1180.
- **Chariots**: wrong period.
- **Armenian and Kartvelian**: these are for major factions (Cilicia, Georgia), so outside the minor-peoples brief.

## What adding a shortlisted unit needs (later, staged after the test)
- **modeldb:** one entry per model, written in DLVA's own order. I'd keep our Python writer for this; see "Tool test" below.
- **Skeletons:** every EB model points at EB's own animation sets (EB_Bowman_Primary, EB_HR_Javelin, EB_Overhand_Spear, fs_camel_new and so on). DLVA doesn't have those, and adding them means EB's animation packs, which also need permission. **Recommended:** remap each to the vanilla MTW2 equivalent (EB_Bowman_Primary to MTW2_Bowman_Primary, EB_HR_Javelin to MTW2_HR_Javelin, fs_camel_new to fs_camel). The meshes use the standard bone set, so they animate.
- **Mounts:** north_arabian_camel needs one new descr_mount entry (class camel, on model mount_n_arabiancamel). The horse units reuse DLVA's existing ponies.
- **EDU:** new records written on DLVA's own stat scale and kept inside the role median ±20%. That's about 19 records (705 to about 724), or fewer if some only replace art on existing Bedouin, Berber and Nubian units.
- **Cards and info pictures:** included in the holding folder (19 of each). They're in EB's card style and may need reframing to DLVA's card frame.

## Tool test (XmlToModeldb v0.72)
- I wrote DLVA's live modeldb (5246bb8d, 996 models) out as 996 XML files and rebuilt it with EB's tool. The test is in `roundtrip/`; rerun it with `roundtrip.py export` and then `roundtrip.py compare`.
- The result has the same header and the same 996 models in the same order, and parses cleanly. **986 models are identical once number formatting is normalised. 10 differ: the tool always writes scale 1.0**, so DLVA's 10 armoured and fast horse mounts lose their 1.12 scale. Only the first model keeps 1.12.
- The file is not byte-identical: it has different whitespace and line endings (5.75 MB against 5.53 MB). The game reads both the same way.
- **Verdict:** usable, but only with a one-line post-fix for those 10 scales. DLVA's Python reader and writer stay the safer build path.
- Practical notes:
  - The tool opens a log window and never exits on its own.
  - The `unit_models` output folder must exist before you run it.
  - Every XML needs `<SkipFilesCheck>true</SkipFilesCheck>` unless the files sit beside it.
