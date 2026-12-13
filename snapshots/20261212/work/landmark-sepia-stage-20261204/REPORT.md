# Landmark sepia art: review and stage report (2026-12-04)

**Staged only. Nothing was installed, and the Steam mod folder was only read.**
Inputs: `work\art-inbox\landmarks-sepia-review-20261204\` (5 ZIPs, unzipped to `unzipped\01`…`05`).
Stage: `work\landmark-sepia-stage-20261204\` (`data\`, `backup-original\`, `MANIFEST.csv`, `ROLLBACK.md`, `review-sheet.png`, `tools\`).

## 1. Per-batch contract check (dlva-art-return/1)

| Batch | Cards | Result |
|---|---|---|
| 01 | canterbury_cathedral, umayyad_mosque, monks_mound | PASS |
| 02 | kalyan_minaret, great_mosque_kairouan, ani_cathedral, dover_castle | PASS |
| 03 | old_st_peters, colosseum, santiago_cathedral, cologne_shrine, aachen_chapel, durham_cathedral | PASS |
| 04 | pisa_duomo, cappella_palatina, holy_sepulchre, st_sophia_novgorod, st_sophia_kiev, dormition_vladimir | PASS |
| 05 | gelati_monastery, st_catherine_sinai, faras_cathedral, djurdjevi_stupovi, st_demetrios, al_azhar | PASS |

These checks passed for all 25 cards:
- Each card is 1048x828 RGBA, fully opaque (alpha 255/255) and tagged with an embedded "sRGB built-in" ICC profile. None has a frame.
- Each manifest has `format` = `dlva-art-return/1`.
- Every file in `buildings/` is listed in its manifest, and each listed file's sha256 matches.
- Every id is one of the 46 landmark levels in the 6 `building landmark_*` trees of the live EDB.
- No art was supplied for any of the 9 existing wonders.
- No `_icon.png` and no `_<culture>` variants were supplied.
- All 378 manifest culture paths match real live file names. That is 25 levels x 15 European paths, plus 3 mesoamerican paths for monks_mound; batch 01 alone has 48. Every path follows the `#<culture>_<level>.tga`, `construction/#<culture>_<level>.tga` and `#<culture>_<level>_constructed.tga` patterns, and every file exists in the live mod.
- There are **no duplicates** across batches: each id appears exactly once.
- All 25 cards are sepia. The hue median is 19–27° for every card, with 0% of saturated pixels outside the sepia band, and none is in colour.

Supporting notes inside the ZIPs, read as data:
- Batch 04's Pisa and batch 05's Gelati are new renders, not byte-identical recoveries, because of interrupted transfers.
- Old St Peter's and Colosseum were corrected before return, removing a false dome and an arena bridge.
- The Sinai card's mosque dome was replaced.
- The Aragon logo pair is still missing. That is a separate art item.

## 2. Staged ids (25)

canterbury_cathedral, old_st_peters, santiago_cathedral, cologne_shrine, aachen_chapel, durham_cathedral, pisa_duomo, cappella_palatina, holy_sepulchre, st_sophia_novgorod, st_sophia_kiev, dormition_vladimir, gelati_monastery, st_catherine_sinai, faras_cathedral, ani_cathedral, djurdjevi_stupovi, st_demetrios, umayyad_mosque, al_azhar, great_mosque_kairouan, kalyan_minaret, dover_castle, colosseum, monks_mound

The stage holds 378 TGAs. For each of the 5 European cultures and each level there are 3 files: constructed, icon and construction. Mesoamerican monks_mound has 3 more.

How the TGAs were built:
- **Constructed (300x245):** each card was resized with Lanczos to 262x207 and pasted at (19,19) into that culture's live template. The picture window was measured on the northern_european, greek and mesoamerican templates: shadow at 0–9 px, frame at 10–18 px, picture at x 19–280 and y 19–225. The frame and drop-shadow alpha are kept.
- **European icon and construction (78x62):** a centre crop of the card at 78:62, resized. The paper tone was lifted to white to match the existing opaque white-ground icons. The construction file is the same image as the icon.
- **Mesoamerican monks_mound:** the icon is 78x62 and the construction file is 64x51. The subject was cut from the paper with a soft alpha and a dark halo, like the existing files. It looks acceptable.
- **TGA format** matches the live files exactly:
  - Constructed: RLE, bottom-left origin.
  - Icons: uncompressed, bottom-left origin, 1-byte ID field.
  - Mesoamerican: RLE, top-left origin, with the live ID string.
  - Headers were checked against the live files on write.
- `backup-original\data\` holds byte-identical copies of the 378 live files that would be overwritten. `ROLLBACK.md` gives a one-command restore.

## 3. Missing ids (21 of 46)

- **Islamic:** al_qarawiyyin, koutoubia, prophets_mosque, jameh_isfahan, imam_reza_shrine
- **Fortress:** krak_des_chevaliers, kerak_castle, citadel_cairo, aljaferia, prague_castle, wartburg, kaiserpfalz_goslar, citadel_aleppo
- **Ancient:** pyramids_giza, pharos_alexandria, parthenon, persepolis, baalbek, palmyra, karnak
- **Americas:** el_castillo

All landmark_latin and landmark_eastern levels are now covered.

## 4. History checks

- **umayyad_mosque: PARTIAL PASS.**
  - The card shows the prayer-hall facade from the courtyard, with the dome, two medieval square minarets and the treasury/fountain pavilion.
  - Two minarets are present, as required. However, the view looks south at the prayer hall, so both towers stand on the qibla (south) side, at the left and right ends.
  - The left tower reads as the Jesus Minaret (SE). The right one, standing behind the far arcade, reads as the western (SW) minaret, not the **Minaret of the Bride**, which is on the north wall behind the viewer.
  - Acceptable as interpretive game art. For strict accuracy, ask the art chat to redraw from the north-east of the courtyard so the Bride (north) and Jesus (SE) minarets are both in frame.
- **monks_mound: PASS.** A large thatched hall stands on the summit, not a small hut. Terraces, a log stair and a palisade segment are also shown.
- **cologne_shrine: PASS.** It shows the pre-Gothic Old Cathedral (Hildebold Dom): a long Romanesque/Carolingian basilica with apses at both ends and an arcaded atrium. There are no Gothic elements.
- **Not sepia:** none. All 25 cards are sepia.

## 5. Problems and observations

1. **Interiors read poorly at icon size.** Five cards are interior or courtyard views: durham_cathedral, cappella_palatina, faras_cathedral, st_demetrios and al_azhar (courtyard). They are fine at 300x245, but at 78x62 they read as arches rather than buildings. Consider exterior redraws if the icons matter.
2. **Tone drift.** Batches 03–05 are noticeably warmer and darker than batch 01. Mean saturation is about 97–132 for the batch 05 cards against 49–67 for batch 01. This is visible side by side on the review sheet, but they are not off-style.
3. My first ICC check misread the embedded profiles as non-sRGB. On re-check, all 25 are "sRGB built-in", so this is not a real problem.
4. The supplied mesoamerican art covers monks_mound only. el_castillo has no art, and its live files are unchanged.
5. The stage is built on live files as of 2026-12-04. If another thread changes these UI files before install, rebuild with `tools\build.py`. MANIFEST.csv records `live_sha256_before` for this.
