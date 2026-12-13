# DLVA art handoff: faction logos (for the ChatGPT art chat)

Date: 2026-12-02. From: Claude (DLVA modding). For: Ian's ChatGPT art chat.

## Background
Deus Lo Vult: Ascendance (DLVA) is a Medieval II: Total War mod running on the M2EX engine. The campaign starts in 1180.
Each faction needs two logos:
- a **big logo**, used on the faction list and diplomacy screens
- a **small logo**, used on the campaign map

58 factions have no logo of their own. They either borrow a neighbour's logo or use a recolored stand-in.
Claude does the engine side: sprite sheets, sprite definitions, faction pointers and install.
Your job is the artwork only.

## What to deliver (per faction)
1. **Big logo master**: 544 x 608 px PNG with a transparent background, saved as `<faction>_big.png`.
   - This is 8x the in-game size of 68 x 76.
   - Keep the art inside a centered shield area of about 70% of the width.
   - Claude adds the dark ring and downscales it.
2. **Small logo master**: 256 x 256 px PNG with a transparent background, saved as `<faction>_small.png`.
   - This is 8x the in-game size of 32 x 32.
   - Use one simple shield that stays readable at 32 px, with no fine text or thin lines.
3. Use the **lowercase faction id** from the tables below as the file name, for example `aragon_big.png` and `aragon_small.png`.

**Style** (see `style-reference-4x.png`):
- Painted, slightly glossy medieval heraldry, lit from the top left, with a thin gold or silver shield rim.
- The single-shield Kingdoms style (Tlaxcalans, Mexica) is the easiest to match and is preferred.
- DLV's style puts a badge shield and an arms banner side by side (England, Hungary). That is optional.
- Use flat, strong colors that read at 32 px.

**Accuracy:** use arms or emblems that fit the faction around 1180–1300. Where nothing heraldic existed, use a motif that fits the culture.
- Avoid modern national flags. Avoid religious text in Arabic script unless it is historically attested for that dynasty.
- The "starting idea" column below is unverified. Please research it and correct it.
- Mark any invented design as **invented**.

Each new logo must also look distinct from its neighbours' logos, since those are what the factions borrow now.

## Priority 1: playable factions that currently look like a neighbour
| id | Faction | Borrows now | Starting idea (verify) |
|---|---|---|---|
| aragon | Crown of Aragon | Spain/Castile logo | gold field with four red pallets |
| sweden | Sweden | Denmark | 12th–13th c. royal arms (lion or three crowns: check the period) |
| serbia | Serbia (Nemanjić) | Byzantium | Nemanjić double-headed eagle |
| bohemia | Bohemia | Holy Roman Empire | silver double-tailed lion on red (or the earlier eagle) |
| genoa | Republic of Genoa | Venice | red cross on white; keep it distinct from England |
| persians | Persians | Turks (Rum) | Persianate dynastic emblem: research which dynasty this faction represents |
| abbasids | Abbasid Caliphate | Egypt (Ayyubids) | Abbasid black banner motif |
| moscow | Moscow | Kyiv/Russia | Muscovite rider (St George) or princely tamga |

## Priority 2: other factions borrowing a neighbour's logo
| id | Faction | Borrows now |
|---|---|---|
| wales | Wales | England |
| barons_alliance | Barons' Alliance (England) | England |
| spain | Spain (formed/dormant) | Spain/Castile |
| leon | León | Spain/Castile |
| navarre | Navarre | Spain/Castile |
| kalmar_union | Kalmar Union (formed/dormant) | Denmark |
| bulgaria | Bulgaria | Byzantium |
| makuria | Makuria (Nubian Christian kingdom) | Byzantium |
| karaman | Karamanids | Turks (Rum) |
| ilkhanate | Ilkhanate (formed/dormant) | Turks (Rum) |
| zengids_aleppo | Zengids of Aleppo | Turks (Rum) |
| zengids_mosul | Zengids of Mosul | Turks (Rum) |
| berbers | Berbers | Moors (Almohads) |
| cumans | Cumans | Mongols |
| timurids | Timurids (formed/dormant) | Mongols |
| vladimir | Vladimir-Suzdal | Kyiv/Russia |
| russia | Russia (formed/dormant) | Novgorod |
| miskito | Miskito | Mayans |
| bosnia | Bosnia | Hungary |
| brittany | Brittany | France |
| toulouse | Toulouse | France |
| florence | Florence | Venice |
| pisa | Pisa | Venice |
| siena | Siena | Venice |
| tripoli | County of Tripoli | Jerusalem |

## Priority 3: recolored stand-ins
These factions show an emblem Claude made by recoloring another logo. They work in game, but proper art is better.

| id | Faction | Stand-in now |
|---|---|---|
| khwarezm | Khwarazmian Empire | Turks crescent, turquoise |
| hejaz | Hejaz (Sharifs of Mecca) | Egypt logo, red |
| norway | Norway | Denmark logo, red |
| iceland | Iceland | same as Norway |
| utes | Utes | Apachean hand, blue (shared with Plains) |
| cahokia, caddo_communities, upper_mississippi_communities | Mississippian peoples | "Mississippian" (red Tarascan shield) |
| iroquoian_communities, mikmaq_communities, abenaki_communities, cree_communities, ancestral_anishinaabe_communities, ottawa_valley_communities, ancestral_innu_communities | Northeastern Woodlands | "Woodlands" (green Tlaxcalan bird) |
| ancestral_wichita_communities, ancestral_pawnee_communities, ancestral_pueblo_communities, northern_plains_communities | Plains and Southwest | "Plains" (blue hand) |
| taino_chiefdoms, timucua_communities, cundiboyacense_communities, sierra_nevada_communities, sinu_san_jorge_chiefdoms, marajoara_chiefdoms | Caribbean and northern South America | "Southlands" (purple Mayan shield) |

For the native peoples, avoid European heraldry. Use motifs from each culture's own material record, for example:
- Mississippian: hand-and-eye, cross-in-circle or falcon dancer
- Pueblo: pottery designs
- Taíno: zemí figures
- Marajoara: pottery patterns

One logo per culture group is fine if per-faction art is too much. Please say which ids each logo covers.

## Other art with no source found
These are lower priority, and the specs need checking with Claude first.
- **Mesoamerican agent portraits**: witch, heretic, inquisitor and princess. The game currently falls back to the default culture's portraits. Ask Claude for the exact portrait size and folder before painting.
- **andronicus.CAS**: a 3D character model that needs re-rigging. This is not 2D art, so skip it.

## Files that go with this handoff
- `style-reference-4x.png`: current logos at 4x and at actual size (big and small).
- `/mnt/project-files/playtest-fixes-20261202/faction-logos/preview/faction-logos-preview.png`: all 93 factions' current logos on one sheet.

## Unit cards and unit info pictures (added 2026-12-04)
On 2026-12-04 Claude copied every card and info picture that already existed somewhere in the mod into the factions missing them (4,705 files). 144 units still have no art anywhere in the loose mod files. They are listed in `MISSING-UNIT-ART.csv`, with the EDU type, category, cultures and factions for each.
- 47 units need a **unit card**. 143 units need an **info picture**.
- Do the cards first, starting with the units that many factions use (`faction_count`). The heavy and light cavalry rows come first in the file.
- **Unit card master:** 192 x 256 px PNG, which is 4x the in-game 48 x 64. It shows a head-and-shoulders portrait of one soldier on the standard dark card background. Name it `<dictionary>_card.png`.
- **Info picture master:** 382 x 560 px PNG, which is 2x the in-game 191 x 280. It shows a full-figure painting of the unit in a landscape that fits its culture. Name it `<dictionary>_info.png`.
- One painting per unit is enough. Claude copies it into each faction folder that needs it. Paint a separate version for a culture only where the equipment really differs.
- Before you paint a vanilla unit (Conquistadores, E Chivalric Knights, Norman Knights, Stradiots, Royal Banderium, Mongol units, the siege engines), ask Claude to check the game's .pack files. Those units may already have art there that can be extracted.
- Skip the 34 `DLVA_Sig_*` signature units. The names script points them at their base unit's card.
- Match the period: 1180 to about 1300 for most units. Late units (gunpowder, Conquistadores) are low priority.

## Returning the art
Put the PNGs in `C:\Users\ian_c\Documents\DLVA\work\art-inbox\` on Ian's PC, or upload them to the DLVA project. Claude will then:
1. pack them onto the DLVA logo pages
2. point each faction at its new logo
3. stage the install for Ian's approval

For unit art, Claude converts the masters to TGA (48 x 64 cards, 191 x 280 info pictures) and copies them into `data\ui\units\<faction>\` and `data\ui\unit_info\<faction>\`.
