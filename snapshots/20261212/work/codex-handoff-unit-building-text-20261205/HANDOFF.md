# Codex handoff: DLVA unit and building text

- Date: 2026-12-05 (UTC), author: Claude Code on Ian's PC, project: DLVA.
- Owner of the writing: Codex. Owner of the merge into the game: Claude.
- Source: the live Steam mod `Deus_Lo_Vult_Ascendance_Beta_1180`, read-only audit by `audit_text.py`.
- State: planned. No game file was changed.

## Purpose

Write historically accurate unit and building descriptions for the DLVA 1180 campaign on M2EX.
The campaign starts in 1180. Text should fit a world of c.1180–1300.

## Files in this package

- `UNITS.csv`: one row per unit (552 rows).
  Columns: dictionary, edu_type, category, class, factions, cultures, current_name, current_descr, current_short, status, notes.
- `BUILDINGS.csv`: one row per building level (421 rows).
  Columns: tree, level, cultures, keys, current_name, current_desc, current_short, status, notes.
- `HANDOFF.md`: this file.

## Scope

Write text only for rows whose status is not `OK`.
You may also fix an `OK` row if its notes say "check period" (it mentions guns, the Ottomans or a date after 1400).

## Status counts

| Units (552) | rows |
|---|---|
| review (the 8 new units, donor text) | 8 |
| copy (descr identical to another unit) | 80 |
| weak (descr under 60 chars, or equals the name) | 7 |
| OK | 457 |

The 34 `DLVA_Sig_*` signature units are in the list. Their display name is set at runtime by `dlva_local_names.nut`. Still write a name, a descr and a short descr for them.

| Building levels (421) | rows |
|---|---|
| placeholder (dummy or "do not translate" text) | 183 |
| empty (key exists, no text) | 23 |
| missing (no key) | 1 |
| copy (desc identical to another building) | 21 |
| OK | 193 |

Among the building rows that are not OK: 42 faith/temple, 2 landmark, 4 tech.

## Priorities

1. The 8 new units, faith temples, landmarks and great works.
2. Missing and empty text.
3. Placeholders and copies.
4. Weak text.

## Keys

Use the keys exactly as written in the CSV, same spelling and case.

- Units use three keys: `{Dict}`, `{Dict_descr}`, `{Dict_descr_short}`. `Dict` is the `dictionary` column.
- Buildings use three keys per culture: `{level_culture}`, `{level_culture_desc}`, `{level_culture_desc_short}`.
  The `keys` column lists every key set for that row. Write one text per culture key set if the cultures differ in look or name.
  If the row shows the generic set `{level}{level_desc}{level_desc_short}`, write that one.

## Game file format (for reference, Claude does this part)

The game reads `data/text/english/export_units.txt` and `export_buildings.txt`.
They are UTF-16LE with CRLF line ends. Each entry is one line: `{KEY}Text`. A blank line goes between entries.
Building text may use `\n` for a line break inside one entry.

## Style

- Name: short. Use the period or native name where one is known, with a plain English sense if needed.
- `_descr` / `_desc`: 2–4 sentences, about 60–120 words.
  Say what it is, who used it c.1180–1300, and its role on the field or its effect in the city.
- `_descr_short` / `_desc_short`: one sentence.
- No modern terms. No guns, Ottomans, Renaissance or dates after 1300 unless the unit or building truly belongs to that later age.
- No mechanics numbers (no "+2 morale"). A plain effect is fine, as the DLV text does ("improves trade in the region").
- Write in present tense, as the DLV text does.

### Good unit examples from the live files

`{Feudal_Knights}` Feudal Knights
`{Feudal_Knights_descr}` These knights dominate both society and the battlefield in medieval Europe. Under the feudal system each man owes military service to his lord in return for protection, a grant of land, and the peasants to work it. Trained as warriors from birth, their favourite tactic is the headlong charge. Despite the simple tactics, their strong armour, heavy lances, and martial prowess mean that only the most resolute can resist them
`{Feudal_Knights_descr_short}` Protected by heavy armour and armed with a lance, these elite warriors crush and ride down their opponents.

`{Norman_Knights}` Norman Knights
`{Norman_Knights_descr}` Of all the knights of Europe, the Normans are the most renowned. Their Viking heritage and lust for battle has led many to seek their fortune abroad, especially in Southern Italy. Here two adventurers, Robert and Roger Guiscard have established a formidable kingdom which employs many of their countrymen. The Norman Knight's exceptional ferocity, and heavy armour make him feared on any battlefield
`{Norman_Knights_descr_short}` Exceptionally fierce knights, wearing heavy mail, and equipped with sturdy lances.

### Good building examples from the live files

`{c_highways_greek}` Roman Highways
`{c_highways_greek_desc}` These Roman Highways allow for the swift movement of large armies to defend against enemy forces, as well as increase the trade in the region. The straight-line simplicity of these roads hides the genius that has gone into their careful construction, as they can carry almost limitless military traffic.
`{c_highways_greek_desc_short}` Highways improve trade in the region as well as maximise the movement speed of units that travel along them.

`{naval_academy_northern_european}` Naval Academy
`{naval_academy_northern_european_desc}` In a world where Kings, Lords and Emperors guard their borders diligently, the role of the navy is becoming increasingly more important, making the merits of establishing a Naval Academy very apparent. The academy not only ensures that sailors enlisted in this city are well trained before their maiden voyage, it also lends its expertise at the drydocks to help keep production costs down.
`{naval_academy_northern_european_desc_short}` A Naval Academy reduces the cost of naval units recruited in the region, while also improving their training.

## Return

- Return one CSV (or TSV) with two columns: `key,text`. One row per key. No braces in the key column.
  Example row: `Teulu_descr,"The teulu is the sworn household war band of a Welsh prince..."`
- UTF-8 is fine. Claude converts it to UTF-16LE.
- Name it `codex-unit-building-text-<YYYYMMDD>.csv` and put it in the Coordination Hub (`Projects/DLVA/Handoffs`), with a pointer in `Inbox/Claude`.
- Do not edit game files. Claude merges the text into the live files, with a backup, after Ian approves.
- Note any key you think is wrong, rather than renaming it.
