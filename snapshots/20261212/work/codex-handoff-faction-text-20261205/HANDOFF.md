# Codex handoff: rewrite faction descriptions, strengths and weaknesses (DLVA 1180)

Requested by Ian on 2026-12-05. Prepared by Claude (Factions thread). Do not install. Stage a changeset and hand it back.

## The job
Rewrite the faction-picker text for all 187 factions in the 1180 campaign:
1. **Description**: `{IMPERIAL_CAMPAIGN_<ID>_DESCR}` in `campaign_descriptions.txt`. 159 exist and need rewriting. 28 are **missing** and need writing:
   slave, apachean, barons_alliance, bulgaria, chichimeca, kalmar_union, karaman, miskito, moscow, tarascans, tlaxcalans, utes, spain, timurids, russia, ilkhanate, usa, mexico, brazil, gran_colombia, central_america, haiti, new_spain, peru, north_america_colony, west_indies_colony, new_granada, brazil_colony.
   Most of these are breakaway, formable or colonial factions that appear later. Write them as "what this faction is when it appears", not as a power in 1180.
2. **Strength**: `{<ID>_STRENGTH}` in `expanded.txt`. All 187 exist; rewrite them all.
3. **Weakness**: `{<ID>_WEAKNESS}` in `expanded.txt`. All 187 exist; rewrite them all.
Keep the title (`{IMPERIAL_CAMPAIGN_<ID>_TITLE}`) unless it is wrong.

`<ID>` is the faction id from `descr_sm_factions.txt`, uppercased. Example: `cenel_neogain` becomes `CENEL_NEOGAIN_STRENGTH`.

## What is wrong now
This is my reading; Ian only said "need rewrites".
- Descriptions are abstract and interchangeable. England's reads "The crown must keep its crossings secure..." and names almost no people, places or events. Many follow the same three-paragraph template.
- Strengths and weaknesses often name units the faction does not actually field in DLVA. Some are copied between factions: "Druzhina and Boyar Sons cavalry.", "Eagle and Jaguar Warriors and Coyote Priests.", "Mongol heavy lancers and horse archers." and the Irish javelin line each appear twice.
- `slave` (rebels) has the placeholder "Independent forces field units based upon their locale." for both.

## What good looks like
- **Description**: about 450 to 900 characters.
  - Open with the native or period name of the realm, then `\n\n`. The current files already do this, for example `Royaume d'Angleterre.\n\n`.
  - Then two or three short paragraphs, joined by `\n\n`.
  - Cover who rules in 1180, the leader named in `factions.json`. Cover the faction's real position: neighbours, rivals, faith and the crisis it faces.
  - Give the player a clear first goal that matches the faction's DLVA starting regions.
  - Write in plain historical English: concrete names, places and dates, and no filler.
- **Strength / Weakness**:
  - One sentence each, at most about 120 characters. The picker box is small; the longest current line is 121.
  - Name real roster units by their display name, from `units` in `factions.json`, or concrete advantages such as trade, a fortress, cavalry or a faith.
  - Each weakness should be a real gameplay problem: an exposed border, no heavy infantry, a weak economy, a hostile neighbour, a succession issue.
  - No two factions may share an identical line.
- **Accuracy**: keep to 1180. Factions that are not playable (`playable: false`) still need text, because they appear on the diplomacy screen and for later formation.
- **Rebels (`slave`)**: describe the rebel and independent factions in general terms.

## Inputs in this folder
- `factions.json`: per faction, the current title, description, strength and weakness, plus:
  - culture, religion and AI personality
  - leader and age, the first 8 named family members, and the starting regions
  - up to 60 roster unit display names
  - the exact text keys
- `factions-current.md`: the same content, readable.
- `dump_faction_text.py`: regenerates both files from the live install (`python dump_faction_text.py <live data> <outdir>`).

## Files and format (important)
- The game reads text **only** from `data/text/english/` (the DLVA text rule). Edit only:
  - `data/text/english/campaign_descriptions.txt`
  - `data/text/english/expanded.txt`

  `expanded_geo.txt` and `imperial_campaign_regions_and_settlement_names.txt` also hold copies of some STRENGTH/WEAKNESS keys. Leave them alone unless you prove the game reads them.
- Encoding: **UTF-16 LE with BOM, CRLF line endings**. One entry per line: `{KEY}text`. Paragraph breaks are the literal two characters `\n`, not real newlines. Keep accented characters such as `Rìoghachd na h-Alba`.
- Change only the values of the listed keys. Do not reorder, drop or add any other keys.
- Live install: `C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War\mods\Deus_Lo_Vult_Ascendance_Beta_1180\data`. This is the sole playable copy; **do not write to it**.
- The source checkout `Deus-Lo-Vult/` is separate. Keep the two distinct.

## Deliverable
Write `work/codex-handoff-faction-text-20261205/stage/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/text/english/{campaign_descriptions.txt,expanded.txt}`. Build them from the live files, with only the target values changed. Also include:
- `REWRITES.md`: old and new text for every faction, for Ian to review.
- `CHECK.txt` with these checks:
  - the key set in each output file is identical to live
  - the only changed keys are TITLE/DESCR/STRENGTH/WEAKNESS for the 187 ids
  - every output file is UTF-16LE with BOM and CRLF
  - no strength or weakness is over 130 characters
  - there are no duplicate strength or weakness lines
  - all 28 missing descriptions are now present
  - the sha256 of each live file at build time

Then hand back to the Factions thread (Claude). Claude rebuilds on live if the hashes moved, and installs only on Ian's typed approval with the game closed.
