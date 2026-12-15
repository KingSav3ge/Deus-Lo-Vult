# Heir links: fix for "set as faction heir but is not in the family tree" (launch test, 3 Dec 2026)

STAGED, NOT INSTALLED. Built on harmonize's stage4 descr_strat **f7c3293b** (install that first). Only faction sections change: 30 factions get a heir flag and, for 29 of them, a dead father and mother (or a wife) plus one relative line, so the kinsman sits in the leader's tree. Validator: 0 problems.

| Stage file | Goes to | Base (must be live) |
|---|---|---|
| `stage/data/world/maps/campaign/imperial_campaign/descr_strat.txt` `2b500d42` | mod `data/world/maps/campaign/imperial_campaign/` | `f7c3293b` (harmonize stage4) |
| `stage/data/descr_names.txt` `784021b3` | mod `data/` | `9fb82c39` |
| `stage/data/text/names.txt` `abbdec2c` | mod `data/text/` | `c447502c` |
| `stage/data/text/english/names.txt` `37ddac87` | mod `data/text/english/` | `1a6b39d9` |
| `stage/script/modules/dlva_family_names.nut` `2391aff6` | `<game>/script/modules/` | `17528339` |

If descr_strat moves again before install, rebuild: `apply_royal_families.py --refresh --families tools/FAM-heirs.json --strat <live> ...` (repo branch claude/project-thread-1250qc, heir_links.py).

## What changes
- Linked as brothers (invented or estimated parents, marked in the data): Volga Bulgaria, Zagwe (Harbe and Lalibela, sons of Jan Seyum), Ghana, Cenel nEogain (sons of Muirchertach Mac Lochlainn, d. 1166), Derbent, Khuzestan, Kish, Hormuz, Uyunids, Uyunids of Qatif, Nabhani, Ancona, Fezzan, Gao, Ife, Daju, Tututepec, Zapotecs, Culhuacan, Cholula, Mayapan, Cihuatan, Etowah, Moundville, Santarem.
- Linked as father and son: Hadramawt, Kano, Benin, Soso.
- Hejaz: Daud (already in the tree) is now the heir instead of Qasim of Medina.
- Renamed so the engine keeps names (it gives children their father's surname): Hadramawt's pair become al-Qahtani (the review's own display form); Kano's become Bagauda (the dynasty); generic kinsmen in Cenel nEogain (Niall), Derbent (Ali, a brother), Nabhani (Umar, a brother), Fezzan (Ibrahim al-Taqawi), Tututepec (Nuu Yucudzaa), Zapotecs (Guie Lachi), Mayapan (Ah Mex Cauich), Santarem (Elder/Younger Tapajo).

## Left as they are (the warning is the designed fallback)
The heir there is not kin: Antioch, Jerusalem (Guy), Norway, Sicily, Castile, Georgia, Leon, Sweden, Brittany, Tripoli, Venice, Papal States, Cumans, Ahlatshahs, Qara Khitai, Inalids. The real heirs are children off the map, or the successor was historically an outsider. Also unlinked: Zengids of Aleppo and Chernihiv (cousins whose common ancestors are not in the file), Mixtec (cousins of separate houses), Alania (David Soslan's mother unknown), Greenland, and Novgorod (Vladimir keeps his own tree by Ian's origin rule).

## Name-restore script
At launch it restored 0 of 95 names because it matched on record.label, which the engine leaves empty. It now matches the label, full or displayed name, or first name plus surname, with '_' read as a space, and logs the first record's fields and the first misses, so the next launch shows what the engine exposes. Not compiled here (no Quirrel in the container).
