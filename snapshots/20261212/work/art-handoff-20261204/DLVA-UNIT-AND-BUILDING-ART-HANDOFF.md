# DLVA art request: units and buildings (for the ChatGPT art chat)

Date: 2026-12-04. From: Claude (DLVA modding). For: Ian's ChatGPT art chat.
This request replaces the unit section of the 2026-12-02 logo handoff. The logo list in that handoff still stands.

Deus Lo Vult: Ascendance (DLVA) is a Medieval II: Total War mod on the M2EX engine. The campaign starts in 1180.
**Your part is the artwork. Claude does the engine work:** TGA conversion, frames, icons, culture copies, file paths and the install.

## Files in this pack
| File | What it is |
|---|---|
| `MISSING-BUILDING-ART.csv` | 83 building levels: priority, tree, level id, subject, style and historical notes |
| `MISSING-UNIT-ART.csv` | 144 existing units with no card and/or info picture (47 cards, 143 info pictures) |
| `PLANNED-UNITS.csv` | 18 units being added to the mod (5 historical gaps + 13 technology units) |
| `building-card-samples.png` | Real in-game cards at 2x: the three house styles described below |

The 2026-12-03 pack (`DLVA-art-request-pack-20261203.zip`) still applies. Its `great-works-17.csv`, `landmark-placements-55.csv` and placeholder samples give the settlement, owner and unlock year for every landmark and great work.

## Part 1: Buildings

### Three house styles (see `building-card-samples.png`)
1. **Landmarks and great works: sepia engraving.** Ian's standard (2026-12-03). Fine line engraving in warm sepia on a cream ground, like the installed Canterbury, Umayyad Mosque and Tower of London cards. No colour.
2. **Regular buildings (temples, monasteries, schools): DLV's regular card look.** A muted colour picture with a pencil-hatch overlay, like the Dominican hermitage, Kremlin and Baltic temple cards.
3. **Americas buildings: the Kingdoms Americas look.** A clean colour picture on a warm sand ground, like the Mesoamerican pyramid card. Claude puts these in the beige patterned frame, and their icons get transparent backgrounds.

### What to deliver per building level
- `buildings/<level_id>_card.png`: **1048 x 828 px**, opaque, sRGB, **no frame and no shadow**. This is 4x the 262 x 207 picture area. Claude adds the stone frame and shadow to make the 300 x 245 in-game card.
- `buildings/<level_id>_icon.png` (optional): 312 x 248 px, 4x the 78 x 62 icon. Use a white background for European and Middle Eastern buildings and a transparent one for Americas buildings. If you leave it out, Claude crops the icon from the card.
- One picture per level covers every culture. Add `_<culture>` before `.png` only when a culture really needs a different picture, for example `small_masjid_sh_card_middle_eastern.png`.
- Use the `level_id` exactly as written in the CSV.
- Keep the building centred with some ground around it. The icon is cropped from the middle of the card.
- Show the building **as it stood in 1180**, unless the CSV says to show the finished later work (great works).

### Priorities
1. **Landmarks (22).** These are the 21 landmarks still on stand-in pictures, plus a redraw of the Umayyad Mosque seen from the north-east so the Minaret of the Bride shows. The historical notes are in the CSV. Examples: the Koutoubia minaret was still under construction in 1180; the Prophet's Mosque had no Green Dome yet; the Pharos was still standing with a small mosque on top.
2. **Great works (18).** These are 16 projects plus the two builders' yards, Cathedral Works and Royal Works. The yards should show cranes, scaffolding and dressed stone. Show each project as finished.
3. **New faith buildings (25).** The new temple lines: Shia (7), Ibadi (5), Oriental Orthodox (7), African traditional (3) and Tengrist (3). Each must look clearly different from the Sunni, Orthodox and Baltic pagan buildings these factions used before. Notes:
   - Shia: tiled domes, iwans and shrine features from Iran and Iraq.
   - Ibadi: plain whitewashed mud-brick with low or no minarets, as in the Mzab, Jerba and Oman.
   - Oriental Orthodox: Armenian conical drums, Coptic domes and Ethiopian rock-hewn churches.
   - African traditional: sacred groves and shrine houses.
   - Tengrist: ovoo cairns, prayer flags and balbal stone figures.
4. **Optional distinct art (11).** These levels work now but borrow another building's picture:
   - The Orthodox monastic orders currently use Catholic friary art.
   - The school (scholarium) uses a stand-in.
   - The great synagogue reuses the small one.
   - The North American spirit temples use Mesoamerican pyramids. Mississippian platform mounds or earth lodges would fit better.
5. **Planned tech buildings (7).** These are blast furnace, Three Sisters fields, palisaded council longhouse, chinampas, Andean terraces, qullqa storehouses and the Andean royal road. They are coming with the technology system, and the level ids are provisional. Paint them last.

**Don't paint** walls, castles, barracks, smiths, ports, markets, guilds or the catholic, orthodox and muslim temples. Those come from the base game's art files. Claude copies them for the new african, steppe and Native American cultures.

## Part 2: Units

### What to deliver per unit
- **Unit card:** `units/<dictionary>_card.png`, **192 x 256 px** (4x the in-game 48 x 64). Head and shoulders of one soldier on the standard dark card background.
- **Info picture:** `units/<dictionary>_info.png`, **382 x 560 px** (2x the in-game 191 x 280). A full-figure painting of the unit in a landscape that fits its culture.
- One painting per unit is enough. Claude copies it into every faction that uses the unit. Paint a culture variant only where the equipment really differs.
- Match the period: 1180 to about 1300 for most units. Gunpowder and post-contact units are late.

### Priorities
1. **Cards for existing units (47).** These are the units in `MISSING-UNIT-ART.csv` with `needs_card = yes`. Start with the ones with the highest `faction_count`.
2. **Planned units (18)** in `PLANNED-UNITS.csv`. They need both a card and an info picture.
   - First the five historical units: Schiltron, Hobelars, Teulu, Mesnaderos and Mubarizun.
   - Then the technology units: Hulk, Heavy Mangonel, Early Midfa Gunners, the Woodland, Mesoamerican and Andean units, and the post-contact Americas units.
   - Claude is creating the unit records now. The `dictionary` names are provisional, and Claude will tell you if one changes.
3. **Info pictures for existing units (143).**

**Before you paint** a base-game unit (Conquistadores, E Chivalric Knights, Norman Knights, Stradiots, Royal Banderium, Mongol units or siege engines), ask Claude to check the game's .pack files, which may already have art for them. Skip the 34 `DLVA_Sig_*` signature units, which use their base unit's card.

## Part 3: Returning the art (format `dlva-art-return/1`)
- Send each batch as a ZIP or folder holding the PNGs and one `art-return-manifest.json`.
- Put it in `C:\Users\ian_c\Documents\DLVA\work\art-inbox\<batch-name>\` on Ian's PC, or upload it to the DLVA project.
- Name batches by content and date, for example `landmarks-sepia-06-2026-12-05` or `unit-cards-01-2026-12-05`.

Example manifest:
```json
{
  "format": "dlva-art-return/1",
  "batch": "landmarks-sepia-06-2026-12-05",
  "items": [
    {"file": "buildings/koutoubia_card.png", "kind": "building_card", "id": "koutoubia", "invented": false,
     "basis": "Almohad mosque, minaret rising with scaffolding (finished c.1195)", "sources": [], "notes": ""},
    {"file": "units/Schiltron_card.png", "kind": "unit_card", "id": "Schiltron", "invented": false,
     "basis": "Scottish spearmen, padded jacks and kettle hats, late 13th c.", "sources": [], "notes": ""}
  ]
}
```
- `kind` is one of `building_card`, `building_icon`, `unit_card` or `unit_info`.
- `id` is the level id or the unit dictionary name.
- Add `culture` only for culture-specific art.
- `invented` is `true` when there is no historical evidence for the look.

Claude checks the sizes and ids against the live game files, converts and frames the art, makes the culture copies, and stages an install. Nothing goes into the game until Ian approves it.
