# Donor survey, 12-09: Tsardoms 3.0.15 and BCBuff 3.0 (variant B)

This survey is read-only: nothing is staged and the mod is unchanged. It was checked against live EDU d5568dc2 and modeldb 5246bb8d. The tools are `survey.py` and `bc.py`.

## 1. Tsardoms 3.0.15: Balkan roster

**Inventory**

| Item | Count |
|---|---|
| Unit types | 533 |
| modeldb models (all parsed) | 943 |
| Unit cards | 1,050 |
| Info pictures | 936 |
| Sprites (.spr; ~3,500 files with their textures) | 1,136 |

**Method**
- I took the units owned by Tsardoms' Balkan factions and mapped them to DLVA's factions:

  | Tsardoms faction | DLVA faction(s) | Note |
  |---|---|---|
  | Hungary, Croatia | hungary | Croatia was in union with Hungary from 1102 |
  | Bosnia | bosnia | |
  | Serbia | serbia, duklja | |
  | Albania | duklja, byzantine_empire | Arbanon |
  | Bulgaria | bulgaria | |
  | Wallachia | bulgaria, cumans | the Asen Vlachs of 1185 |
  | Moldova | cumans | |
  | Byzantium, Kantakouzenos, Achaia | byzantine_empire | |
  | Ragusa | duklja | |

- Each unit was compared with the nearest live DLVA unit of the same role (category, mounted/foot, spear/melee/missile/gunpowder) that those factions own.

**Results** (full list in `tsardoms_mapping.csv`; assets per unit in `tsardoms_assets.csv`):

| Action | Units | EDU impact |
|---|---|---|
| Replace art only: a close DLVA unit owned only by these factions | 10 | 0 |
| New record: a close match exists, but the DLVA record is shared with other factions, so it needs a faction variant | 35 | +35 |
| New unit: no DLVA unit of that role and strength for the faction | 166 | +166 |
| Skip: duplicate of a better candidate | 76 | 0 |

Taking everything would add 201 records, bringing EDU to 906, and copy about 3.9 GB of meshes and textures. **I don't recommend that.**

**Recommended shortlist: about 30 early- and high-era identity units, EDU 705 to about 735.** All have Tsardoms cards. Unit names are Tsardoms'.
- **Bulgaria** (the Second Empire rises in 1185): Bolyars, Bulgarian Retainers, Bulgarian Pronoiars, Tsars Bodyguard, Bulgarian Spearmen, Bulgarian Bowmen, Bulgarian Swordsmen, Vlach Horsemen, Vlach Warriors.
- **Serbia and Duklja:** Serbian Vlastella Bodyguards, Serbian Spearmen, Serbian Macemen, Serbian Heavy Horse Archers, Dismounted Serbian Knights.
- **Bosnia:** Bosnian Vlastella Bodyguards, Bosnian Cavalry, Bosnian Spearmen, Bosnian Swordsmen.
- **Hungary and Croatia:** Hungarian Swordsmen, Magyar Foot Archers, Croatian Castle Spearmen, Croatian Familiares, Szekely Horse Archers (Hungary).
- **Cumans and Vlachs:** Boieri, Boieri Mici Lancers.
- **Byzantium:** Dynatoi Nobles.
- **Art only, no new record:** Albanian Heavy Archers as the Gasmuli look and Albanian Crossbowmen as the Toxotae look, for byzantine_empire and duklja; Serbian Heavy Spearmen as the Scutatoi Pikemen look for Serbia.

Each pick needs a check of 1180 plausibility against CK3/EU5 references. Tsardoms is set in 1345-1530, and my era flag catches only names with plate, guns or halberds in them; "Late Royal Banderium", for example, is flagged early.

Leave the late kit (halberdiers, hand gunners, arquebusiers, pavise crossbowmen) for DLVA's 1400+ era or skip it.

**What the shortlist needs:**
- **modeldb:** the Tsardoms model entries, plus faction textures for the DLVA owners. Shared meshes stay one record per mesh. Per-faction textures work only where the mesh is the same.
- **Files:** each unit's meshes and textures (about 30-60 files per unit), cards and info pictures. Sprites are optional: missing sprites are harmless, and DLV ships without many.
- **Skeletons:** 105 of the candidates use 22 skeleton or weapon names DLVA lacks (MTW2_*_Non_Shield_*, *_Slash, *_String, MTW2_Pavise_Crossbow_String, MTWM_HR_Lance). Adding skeletons means new animations in the pack. **Recommended:** remap each to the nearest DLVA skeleton, for example MTW2_Non_Shield_Swordsman_Slash to MTW2_Non_Shield_Swordsman. That keeps animations stock.
- **Mounts:** Tsardoms uses 21 mount variants DLVA lacks ("heavy horse lancer", "barded horse brawler", "medium horse charger", and so on). These are stat variants of the base horses. **Recommended:** map each to the DLVA base mount (heavy horse, barded horse, medium horse and so on).
- **EDU:** new records written in DLVA's own stat scale and placed by role inside DLVA's role median ±20%. Tsardoms' stats run on a different scale, so I wouldn't copy them as they are.

## 2. BCBuff 3.0 variant B: Near East and Caucasus balance

**Matching**
- BC uses its own unit names. Only 3 of its 485 units carry a DLVA name, and those 3 are covered in `bcbuff_balance.csv`.
- **Khan's Guard** and **Naffatun** fit DLVA's role median ±20%; I would take them. **Mongol Bodyguard** falls outside, so not that one.
- The real comparison is by faction. I mapped 23 BC factions to DLVA ones, for example Kingdom of Armenia to cilicia, Kypchaks to cumans, Eldiguzids to persians and Imamate of Oman to nabhani.
- Five BC factions have no DLVA counterpart: the Seljuks of Iraq, the Ghaznavids, Sindh, the Paramaras and the Chauhans. India is off-map.

**Comparison** (`bcbuff_roles.csv`): for each faction and role, I compared how strong each mod makes that faction against its own mod's median for the role, giving 111 pairs:

| Verdict | Pairs | Meaning |
|---|---|---|
| Keep | 57 | BC agrees within 10 points, or the arm is a DLVA playstyle strength |
| Adjust toward BC | 47 | Move halfway toward BC's rating, capped at DLVA's role median ±20% |
| Cap at median | 7 | Playstyle weakness |

Patterns where BC differs:
- BC rates horse archers much stronger for the Byzantines, Rum, Ayyubids, Georgia, Vladimir, Ghurids and the Mongols. Its horse-archer median is low, so take this half-way at most.
- BC rates Jerusalem's and Cilicia's foot missiles stronger.
- BC rates Arabian and Ghurid spear and melee foot weaker: Nabhani, Hamdanids, Khwarezm and Ghurids.

**Caveat:** 183 of the 198 DLVA units these moves would touch are shared records. Changing one changes every owner. **Recommended:**
- apply the moves only to the 15 single-owner units;
- treat the rest as input for the next roster-parity pass, rather than editing shared records or adding variants.

The proposed levers per unit are in `bcbuff_units.csv` (armour or skill and morale points).

## 3. Credits and licence

**Tsardoms Total War 3.0.15** (M2TWEOP)
- The install has no credits or licence file; the in-game credits panel is an image only.
- About a third of its unit models sit under `unit_models/Fall_of_Constantinople_2.0`, so they come from the Fall of Constantinople 2.0 mod.
- **Credit:** the Tsardoms Total War team (TWC) and the Fall of Constantinople 2.0 authors.
- **Permission:** before any public release, ask the Tsardoms team for permission and confirm the original model authors. This is the community norm; the terms are not stated in the files.

**Broken Crescent / BCBuff 3.0** (from `data (1)/data/text/credits.txt`)
- **BCBuff 2.2:** WeekendGeneral and vsivak.
- **Special thanks:** Rolling_Wave's HUB, MIKE GOLF (BC Portrait Mod), Prince of Judah, Dearmad and Pnutmaster (Blood, Broads & Bastards), the XAI team, Byzantineboy, and the Rus 2 Total War team (models).
- **Broken Crescent 2.4:** Ahiga, Strelac, GrandViZ, Kinniken, Yelu Dashi, AlphaDelta, Miraj, Wudang Clown, Byzantineboy. Skinning and modelling are by Strelac, Yelu Dashi, AlphaDelta and Byzantineboy.
- No licence text. A stat rebalance uses only numbers, so credit is enough. Any BC art or models would need the BC team's permission.

## Decisions for Ian (recommendations)

1. **Tsardoms:** take the ~30-unit shortlist, not the full 201. Remap skeletons and mounts to DLVA's own. This is staged after the 5-turn test.
2. **BCBuff:** take Khan's Guard and Naffatun, apply role moves only to single-owner units, and feed the rest into the next parity pass.
3. **Credits:** add both teams to DLVA's credits now. Ask for permission before any public release.
