# General Titles for DLVA (bugaj's script) — staged, not installed

Generals who hold one of DLVA's regional heraldry titles show it, with a Roman numeral, in their name, for example "Duke of Brabant Godfrey II". The script is **General Titles and Faction Leaders Name Coiners** by bugaj, version 0.1.0 of 13 December 2026, from https://github.com/kbugajski/M2EX-General-Titles-Squirrel-Script ("Feel free use, edit and share back again this script anywhere you want"). Its own notes are in `stage/script/generalTitles/README-bugaj.md`.

- Source: the copy Ian shared on 20 December 2026 (`M2EX-General-Titles-Squirrel-Script-main.zip`, sha256 `ab1dcca8637a1d4db5d7cbf22721a802b4ec5aed8d958ebeb01c0ac488c37aee`).
- Built against the installed mod as recorded in `snapshots/20261215` (repository main `839c9d442abadd4d67cb3cbfa8dedee41d456825`).
- Nothing here has been installed or run in the game.

## What is in `stage/script`

The folder mirrors `<game>/script`, the script folder that every mod on that install shares.

| File | Change |
| --- | --- |
| `generalTitles/` (new) | bugaj's folder, unchanged except the five files below |
| `generalTitles/data/titles/descr_ancillary_types.nut` | DLVA's title types: `dearmad_her` and `idearmad_her` |
| `generalTitles/data/titles/descr_ancillaries_levels.nut` | 248 of the 302 titles ranked by their first word (King, Caliph, Sultan above Prince, Despot, Regent, above Duke, Margrave, Catapan, above Count, Earl, Emir), so a general with several shows the highest |
| `generalTitles/data/factionLeaders/descr_faction_leaders_ignore.nut` | faction leader numbering turned off for all 202 factions (see below) |
| `generalTitles/managers/TitleManager.nut` | one-line fix: the highest-level title now wins. As shipped, the level was never stored while comparing, so the last title above the default won |
| `generalTitles/script.nut` | one-line fix: `CeasedFactionLeader` now passes the faction, which `removeCountFromLeader` needs; as shipped it errors when a living leader stops being leader |
| `main.nut` | requires `generalTitles/script` at start-up or at the main menu, only when `::game.modName()` is `Deus_Lo_Vult_Ascendance_Beta_1180`. Every existing line is kept |

The three data tables are written by `tools/build_tables.py` from the installed `export_descr_ancillaries.txt`, `text/english/export_ancillaries.txt` and `descr_sm_factions.txt`, so they can be rebuilt after those files change. `tools/check_stage.py` runs the offline checks listed below.

### Why main.nut loads it early

bugaj's script builds its saved tables on `newGameLoaded`. DLVA's modules are loaded on the first `campaignMapLoaded`, which comes after that, so the script cannot be a module: it would miss its own set-up on every new campaign. It is required from `main.nut` instead, as bugaj's notes say. Because `<game>/script` is shared, it is gated on the mod's name. If the name cannot be read at start-up or at the main menu, it stays off and `system.log.txt` says `script: general titles not loaded`, rather than running under AWiTW or another mod. On a loaded save it carries on from the tables saved in `::persistent.generalTitles`.

## Which DLVA ancillaries count as titles

| Type | Count | Listed | Why |
| --- | --- | --- | --- |
| `dearmad_her` | 192 | yes | Tokus*Maximus heraldry titles. Given by `export_descr_ancillaries` triggers to a general who ends a turn in the town; never removed by any DLVA script; names fixed in `export_ancillaries.txt`; nobody starts with one in `descr_strat` |
| `idearmad_her` | 110 | yes | the Muslim versions of the same titles ("Emir of Paris"); same behaviour |
| `dlva_title` | 1047 | no | DLVA's own lordships (`dlva_titles.nut`). Breaks two of the script's rules, see below |
| `dlva_ruler_title`, `dlva_heir_title` | 201 each | no | always sit on a leader or heir, whose titles the script never shows |
| `dlva_province` | 122 | no | renamed and removed by `dlva_provinces.nut`, like `dlva_title` |
| `dlva_office_*`, `office`, `dlva_court`, `dlva_great_person` | | no | offices and people, not regional titles |

## The script's rules against DLVA

1. **One holder per title.** Partly met. The heraldry triggers test `not FactionwideAncillaryExists`, so a title has one holder per faction, but two factions can each hold "Duke of Paris" at once (none of the 302 is `Unique`). The script copes: the numeral count for a title is shared between factions, and its record of the current holder follows the newest one. Making the titles `Unique` in `export_descr_ancillaries.txt` would meet the rule fully; that is a separate change.
2. **Lost only by death or transfer.** Met for the heraldry titles: no DLVA script or campaign_script line removes them, and they are `Transferable 1`. Not met by `dlva_title`, which `dlva_titles.nut` strips when its town is lost.
3. **No renaming of generals mid-campaign.** Met in practice. `dlva_family_names.nut` writes historical surnames, matched by first name and age, and lands at the start of a new campaign; it never touches the first name, which is where the script puts the title. `dlva_stories.nut` renames a rebel general it has just spawned, before he could hold a title. The script leaves surnames alone in DLVA (its surname-hiding is off by default and no title asks for it).
4. **No editing ancillary display names mid-campaign.** Met for the heraldry titles. Not met by `dlva_title`: `dlva_titles.nut` renames each lordship every turn to suit the owner's culture and the town's size (Lord, Count, Duke of Paris; Emir of Aleppo), so the script could not take the old title back off a name. `dlva_provinces.nut` does the same to `dlva_province`.
5. **No editing character labels mid-campaign.** Met: no DLVA script or `descr_strat` line sets character labels. The script gives title holders its own labels (`genTitles_seq__N`).

So DLVA's own lordships stay out unless `dlva_titles.nut` is changed to keep a lordship's name and holder fixed while he lives.

## Faction leader numbering is off

The script also numbers faction leaders by first name. With no starting counts it would show Henry II of England as "Henry I", Louis VII as "Louis I" and Baldwin IV as "Baldwin I", and add numerals to rulers whose names already carry one ("Alexander III I") or who are not numbered at all (doges, emirs, community elders). It is turned off for every faction through bugaj's ignore table. To number a realm, remove it from `descr_faction_leaders_ignore.nut` and give its earlier rulers in `descr_faction_leaders_count.nut` (for England, `["Henry"] = 1` makes Henry Plantagenet "Henry II"). Leaders and heirs never show a heraldry title either way; that is the script's design.

## Install (game closed, after Ian's go-ahead)

1. Back up `<game>/script/main.nut`.
2. Compare it with `snapshots/20261215/live-script/main.nut`. If it has changed since 15 December, apply `main.nut.patch` (in the handoff) to it rather than copying the staged file over it.
3. Copy `stage/script/generalTitles` to `<game>/script/generalTitles` (not into `script/modules`).
4. Start a **new** campaign. Saves from before the install have no `::persistent.generalTitles` and the script does not set itself up on a loaded save.

Undo: put the backed-up `main.nut` back and delete `<game>/script/generalTitles`.

## Checks

Run from this folder: `python -B tools/check_stage.py --stage stage --upstream <bugaj generalTitles> --data <installed mod data> --live-main <installed script/main.nut>`. On 20 December 2026, against `snapshots/20261215`, all 14 checks passed: same 30 files as bugaj's, only the five files above changed, brackets balance in every `.nut`, the changed files are plain ASCII, the listed types and 248 level entries exist in `export_descr_ancillaries.txt`, all 202 factions are in the ignore table, and `main.nut` keeps every installed line in order.

## Not verified

- No Quirrel compile: no pinned standalone compiler is available here, so syntax is checked by bracket balance only. bugaj reports testing on M2EX "Pontus Edition #1" (7 December 2026, Quirrel 4.41.0); which build Ian runs was not checked.
- Whether `::game.modName()` can be read at script start-up or at `gameInit`. If neither, the titles stay off and the log says so.
- That `newGameLoaded` fires after `gameInit` and before `campaignMapLoaded` in a new DLVA campaign.
- No game launch, campaign start, title shown on a general, transfer between generals, death of a holder, end turn or save and reload.
