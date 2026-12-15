# VKU units, 2026-12-13. STAGED, NOT INSTALLED

110 new units on live EDU 5de1a080, EDB ccd7b348, modeldb 0b728f27, text 9fd5fdcc.
Result: EDU f81df5cb (722 -> 832 records), EDB 715b37e6 (+652 recruit lines), modeldb be213e6a (+153 models), text eff68537, 2,255 art files (570 MB).

Gates: 85 from the start, 3 mid, 20 wait (owner landless in 1180), 2 rebels only.
Mid units use the existing counter dlva_works_reims, set at turn 124 (1211). No script changes.

## Use
- Ownership: owners.csv. Edit it and run install.py --check; EDU, textures, recruit gates and card folders follow.
- `py -3.13 -B install.py --check`, `install.py`, `install.py --rollback` (refuses if a file changed after the install).
- Rebuild art from VKU and the Kingdoms packs: `build.py --art`.

## Checks
- Battle-side checker: 832 records, 1,168 of 1,168 models parsed, 0 new findings (164/92 old look notes unchanged).
- Power of every land unit within 80-120% of the live role median (stage/PARITY.csv).
- Every live EDU, EDB, text line and modeldb model kept; rcg_ count 5118 unchanged; no new line uses `or`.
- install + rollback run on a temp copy (test_install.py): hashes match both ways. Not run on the live mod. Not seen in game.

## Roster parity (stage/ROSTER-PARITY.csv)
Median roster 25 before and after; band 20-30. In band 61 -> 65 factions, below 75 -> 66, above 59 -> 64. Ability band 191 of 195 before and after.
Above the band after identity units: Byzantium 39, Wales 40, Jerusalem 40, Antioch 39, Tripoli 39, Ireland 41, Lithuania 40, Teutonic Order 43 (landless). The live maximum is 47.

## Skipped as duplicates
- NEC Bodyguard: same model and role as NE Bodyguard, the live general for Antioch and Tripoli
- Supreme War Captain: same model and role as the live Aztec Bodyguard general
- War Captain: same model and role as the live Aztec Bodyguard general
- Skythikon: live Skythikoi: same unit, same owner
- Latinkon: live Latinikon: same model, same owner
- J Knights Templar: live Knights Templar: same model, same owners
- A Knights Hospitaller: live Knights Hospitaller: same model, same owners
- Ridire: live Irish unit of the same name (Irish Mounted Bodyguard)
- Byzantine Guard Archers: same role as live Mourtatoi (palace guard archers) and Toxotae
- Afghan Javelinmen: live Afghan Javelinmen Mercs: same model, already owned by the Ghurids
- Bulgarian Brigands: live Bulgarian Brigands Mercs
- Welsh Longbowmen: live Welsh Longbowmen Mercs
- Lettish Crossbowmen: live Letts Crossbowmen: same unit
- Welsh Hunters Mercs: twin of Helwyr: folded in, Ireland added to the Helwyr owners
- Saighdeoir: live Irish unit of the same name (Irish Archers)
- Greek Firethrower: live Siphonatores: same role and owner
- Welsh Spearmen: live Welsh Spearmen Mercs
- Byzantine Infantry: live Castrophilakae: same model, same owner
- Cliathairi: live Irish unit of the same name (Irish Spearmen)
- Ceitherne: the same word and troops as live Irish Kerns
- Mangonel: same engine and crew as live NE Mangonel
- Greek Mangonel: same engine as the live mangonels, only the crew coat differs
- Mercenary Frankish Swordsmen: twin of Frankish Swordsmen: folded in

## Flagged by Factions but kept as distinct
- Teulu Skirmishers (distinct from Teulu)
- Greek Militia Cavalry (distinct from Stratiotae)
- Pronoia Infantry (distinct from Pronoiarii (foot))

## Later-era batch
- Elephants: the VKU crew model and animation are matchlock gunners; an 1180 Ghurid version needs a bow or spear crew model
- Elephants Mercs: same crew as Elephants
- Sabadar Militia: the Sarbadars are 14th century
- Dog Soldiers: Cheyenne society, 18th-19th century
- Koitsenko: Kiowa society, 18th-19th century

## Held
- Hornet Throwers: its nest projectile needs new records in 4 global effect files (projectile, area effects, effect impacts, flaming projectiles)
- Bonnacht: the VKU model entry is missing from every VKU modeldb copy; also the same role as Galloglaich

## Owners moved for balance
- Byzantine Cavalry: both lack missile cavalry; Byzantium keeps Skythikoi and gains Vardariotai (cilicia, duklja)
- L Cavalry Militia: all three lack cavalry; Lithuania is over the band (semigallians, prussians, estonians)
- Knights of Edessa: Joscelin of Courtenay and the Edessan Guard are at Jerusalem in DLVA (jerusalem)
- Baltic Archers: Lithuania is over the band (semigallians, prussians, estonians)
- Helwyr: Factions gave Ireland the twin unit (wales, ireland)
- Welsh Skirmishers: generic; Wales is over the band, so no recruitment line (wales, slave)
- Sodeer Archers: Jerusalem is over the band (antioch, tripoli)
- Maronites of Lebanon: Mount Lebanon lay in Tripoli; Jerusalem is over the band (tripoli)
- SE Town Militia: Byzantium is over the band; Cilicia and Duklja are short (cilicia, duklja, bulgaria)
- Byzantine Spearmen: as Town Militia (cilicia, duklja, bulgaria)
- Dismounted Byzantine Lancers: Cilicia already has this model; Byzantium is over the band (duklja)
- Sudovian Tribesmen: Lithuania is over the band (prussians, slave)
- Giltines Chosen: a Lithuanian goddess; keeps Semigallia and Prussia at the top of the band (lithuania)
- Welsh Militiamen: generic; Wales is over the band, so no recruitment line (wales, slave)
- Ostmen: Norse of Dublin; the short Norse mates take the Thomond and Desmond share (ireland, iceland, norse_greenland)
- Syrian Militia: Jerusalem is over the band (antioch, tripoli)
- Frankish Axemen: Jerusalem is over the band (tripoli, slave)
- Frankish Swordsmen: Jerusalem is over the band (antioch, slave)
- al Ashair: the Ayyubids are over the band (zengids_aleppo)
- Kurdish Auxiliaries: the Ayyubids are over the band (zengids_aleppo, zengids_mosul, sinjar, inalids, ahlatshahs)

## Known limits
- War Canoe: only Haida and Mowachaht can build a port today, so other American factions cannot train it until ports open to them.
- The Order, Grand Master, War Chief and War Leader guards are normal recruits, not general bodyguards, because the live bodyguards stay.
- Stats come from the nearest live unit of the same role, weapon and strength rank; prices from live units of the same strength.
- Credits: units, models and art from Vanilla Kingdoms Uncompromised and the Kingdoms expansions. Permission and credit lines are needed before a public release.
