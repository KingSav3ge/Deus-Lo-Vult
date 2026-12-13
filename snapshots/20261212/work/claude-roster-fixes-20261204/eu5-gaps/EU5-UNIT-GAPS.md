# EU5 medieval units with no DLVA match by name: checked against live EDU 861bd21b and the local names (2026-12-04)
Source: Documents\DLVA\work\eu5-reference\eu5_units_vs_dlva.csv. Reference only: convert roles, not EU5 numbers.

## Already in DLVA under another name (no work needed)
| EU5 | DLVA |
|---|---|
| Akritai | Acritae, Mounted Acritae ("Akritai Kaballarioi"), byzantine_empire |
| Almogavars | Almughavars (Almogàvers / Almogávares for aragon, castile, leon, navarre, portugal; DLVA aragon Almughavars) |
| Mesnaderos | Mailed Knights / Mailed Foot Knights named Mesnaderos (castile, leon) and Mainaders (aragon) |
| Caballería de Cuantía | Merchant Cavalry Militia named Caballeros Villanos (castile) |
| Milicia Concejil | castile/leon town militias (Ballesteros del Concejo etc.) |
| Sometent | Catalans (EDU type) and aragon town militias |
| Farfanes | Christian Guard (almohads: Rum al-Makhzan) |
| Teulu | wales Mailed Knights "Teulu", foot "Teulu ar Draed", bodyguard "Teulu'r Tywysog" |
| Hobelars | Hobilars (england, barons_alliance, wales) |
| Gallowglass | Galloglaich (ireland, thomond, desmond, cenel_neogain) + Galloglaich Mercs. Later than 1180; keep it late |
| Caterans | Highland Rabble "Ceatharn" (scotland), Irish Kerns "Ceithearn" |
| Schiltron | Heavy Pike Militia "Schiltron Speirmen" (scotland), Highland/Scots pikes |
| Zenata Cavalry | berbers "Zenata Horsemen" / "Zenata Skirmish Riders", almohads "Zanata Gharnata" |
| Champions | "Mubarizun" (ayyubids, abbasids; staged CK3 names patch 5193d145) |
| Chieftains | generic role; covered by the native and tribal bodyguards ("Chief's Guard") |
| Canoe (navy) | Americas ships already relabelled "Canoe" |

## Real gaps (for later roster work)
| EU5 | Factions | Suggested fix |
|---|---|---|
| Byzantine Cataphracts | byzantine_empire | The Kataphractoi model exists but only cilicia's Sepuhhractoi uses it. Add byzantine_empire to that unit (ownership, EDB line, texture) under a local name such as "Kataphraktoi", or a signature record once the EDU cap is proven |
| Masmuda Atlas infantry | almohads (Masmuda are the Almohad core) | local name on Berber Spearmen or Andalusian Infantry, e.g. "Masmuda" (no new record) |
| Thaghri (frontier infantry) | almohads in al-Andalus | local name on Andalusian Infantry, e.g. "Ahl al-Thughur" |
| Mandekalu / Sofa infantry | manden (batch 3), ghana, gao | Mande local names are in batch 3; add a "Mandekalu" name on Spear Militia for manden. Sofa is a later term, so skip it |
| Farari cavalry / infantry | kanem (Sahel heavy horse) | local names on Kanem's heavy cavalry and spearmen |
| Tornadizos | Granada only (after 1238) | out of period, skip |
| Birlinn, Long Fada (navy) | Norse-Gaels, Isles, Ireland | relabel the Irish/Scots galley for ireland, thomond, scotland if they own one |
| Ghurab, Galeota, Barbary fusta (navy) | almohads, Maghreb | local names on war galley or lanternas |
| Mtepe (navy) | kilwa | local name on dhow/baghlah |
| Early Legionaries | Rome only | skip |
Supply and auxiliary units (A'Urughs, Halqah, Camp Followers) have no M2TW equivalent.
