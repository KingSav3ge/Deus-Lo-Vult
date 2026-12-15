# CK3 men-at-arms gaps: how DLVA should cover them (proposal, 2026-12-04)
Source: Documents\DLVA\work\ck3-reference\ck3_maa_vs_dlva_units.csv (55 gaps). CK3 numbers are a different scale: we copy the
role and terrain idea, not the stats, and write our own text. The EDU sits at 544 types and its real ceiling is unproven, so the default is
**A = local name on an existing unit** (no new record, via dlva_local_names.nut). **B = new signature record** only after a launch proves the EDU cap.

| CK3 type | Role, terrain | DLVA factions (1180) | Plan | Base unit |
|---|---|---|---|---|
| Metsänvartija (forest wardens) | archers, forest/taiga | estonians, semigallians, prussians, perm, lithuania | A, DONE in batch 3 (Metsavahid, Mezsargi, Sambian Forest Wardens); add Lithuanian "Girios sargai" | Baltic Hunters |
| Sahel Horsemen | light cav, drylands | manden, djenne, ghana, gao, soso, kanem | A, DONE for manden (Mande Horsemen); extend to ghana/gao/soso | Arab Cavalry / Desert Cavalry |
| Guinean Uplanders | skirmishers, hills/forest | manden, ife, benin | A, DONE for manden (Mande Uplanders) | Sudanese Javelinmen |
| Sarawit | heavy inf, mountains | zagwe, damot | A: Zagwe/Damot "Sarawit" | Dismounted Arab Cavalry or Nubian Spearmen |
| Horn warriors | skirmishers, mountains | zagwe, shewa, makuria (Beja) | A | Abbysini Tribesmen |
| Abudrar | mountain skirmishers | hamdanids, hadramawt, nabhani (Yemeni) | A | Yemani Javelinmen |
| Mubarizun (champions) | heavy inf | ayyubids/egypt, abbasids, hejaz | A | Muslim Swordsmen |
| Mulathamun (veiled riders) | light cav, desert | berbers, almohads, kanem | A | Desert Cavalry |
| Ayyar (city brotherhoods) | militia | Persianate and Iraqi cities | A, partly DONE in batch 2 (Ayyaran-i <city>) | Saracen Militia |
| Konni (light horse) | light cav, plains | hungary, serbia, bulgaria, poland, pomerania | A ("Konjanici", "Konni") | Hungarian Nobles? check rosters / Merchant Cavalry Militia |
| Zbrojnosh | heavy inf, hills | bohemia, poland | A | Dismounted Feudal Knights or Sergeant Spearmen |
| Schiltron | pikemen, hills | scotland | A, or B later with Scots pike stats | Highland Pikemen if present, else Spear Militia |
| Kataphraktoi | super-heavy cav, plains | byzantine_empire | already covered in spirit by Kataphractoi model units; A rename only if missing on the roster |  |
| Akritai, Skoutatoi, Ballistrai | border skirmishers, spear line, crossbows | byzantine_empire | A where DLVA has Acritae / Byzantine Infantry / Vardariotai crossbows |  |
| Ayrudzi | Armenian cavalry, hills | cilicia | A (Cilicia already has "Nakharars Lancers") | Byzantine Lancers |
| Hobelars, Teulu | light cav, hills/forest | ireland/scotland, wales | A | Border/Hobilar-like light cav on roster |
| Shomer | Jewish guards | no Jewish faction in 1180 | skip |  |
| Landsknechts, Caballeros, Chasseurs, Palatini | late medieval / Roman revival | out of period for 1180 | later-era unlocks only |  |
| Indian, Burmese, Chinese, Japanese types (Khandayat, Lenkas, Palace Guards, Shenbigong, Samurai, Tiefutu, ...) | - | off map | skip |  |
| Siege types (Onagers, Cloud Ladders, Mobile Towers, Torch-Bearers) | - | engine has its own siege set | skip |  |

Next step (stage-only): one names patch for the remaining A rows, built on whatever .nut is live, with the same rebuild tooling as batches 1-3.
