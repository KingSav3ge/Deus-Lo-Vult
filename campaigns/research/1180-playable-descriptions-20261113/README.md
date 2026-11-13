# Summer 1180 playable-faction descriptions: assembled and reviewed

Inactive research source. Nothing here is loaded by the game, and no native
`data/` file, faction identifier, display name or localization key is changed.

Baseline read: `main` at `cde69128bc8901c61a4f41e60672cd47dbb0aed2`.

## What this is

Codex's stop handoff left the 65 playable descriptions as 53 new researched
drafts in five regional files plus 12 existing descriptions, unassembled. This
packet joins them into one set in the order of the 65-row source contract,
reviews them, and records what still blocks binding them to localization keys.

| File | Content |
| --- | --- |
| `ASSEMBLED-DESCRIPTIONS.json` | All 65 descriptions with body, leadership summary, sources, claims, uncertainties and per-body checks. Bodies are unchanged from the drafts. |
| `EVIDENCE-REVIEW.json` | Claude's review: method, limits, a verdict per description and ten cross-cutting findings. |
| `PROPOSED-AMENDMENTS.json` | Three proposed wording changes (Wales, Siena, Denmark). Not applied; Ian decides. |
| `KEY-BINDING-REVIEW.json` | 24 rows with one observed current key, 41 with none. Destination keys stay null. |
| `PREVIEW-current-key-fragment.INACTIVE.txt` | UTF-8 preview of the 24 bodies under their observed current keys, with native `\n` paragraph marks. Not a native file. |
| `MECHANICAL-VALIDATION.json` | Structural checks from the assembly tool: PASS, 0 problems. |
| `inputs/` | The 15 draft files exactly as Codex saved them (hashes match the stop handoff's local-snapshot inventory). The 198,916-byte native text capture is referenced by hash only. |
| `tools/` | `assemble_descriptions.py` and its seven tests. |

## Reproduce

```text
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/assemble_descriptions.py --inputs campaigns/research/1180-playable-descriptions-20261113/inputs --output-new <new-directory>
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/test_assemble_descriptions.py
```

The tool refuses an existing output directory and a changed pinned input.
Run on Linux with Python 3.13; not run on Windows.

## Version 3 (current): third person

Ian revised the voice ruling on 2026-11-12 at 20:43 Halifax: the player plays
as the nation, so descriptions are third person. The other four rulings stand
(amendments accepted, British spelling, 1180 named and claim tables for the 12
older descriptions, romanised). `EDITS-V3.json` records every edit and
`tools/build_v3.py` applies them to the unchanged version 1 set.

| File | Content |
| --- | --- |
| `EDITS-V3.json` | 3 amendments, 11 year references, 71 third-person edits across 41 descriptions, 14 spelling pairs, 17 romanisations, 12 claim tables. |
| `v3/DESCRIPTIONS-V3.json` | The 65 descriptions. **Use this.** |
| `v3/DESCRIPTIONS-V3-READING-COPY.md` | The 65 bodies as plain reading text. |
| `v3/CHANGES-V1-TO-V3.json` | Before and after for every body: 56 changed, 9 unchanged. |
| `v3/VALIDATION-V3.json` | PASS: every body has three paragraphs, is ASCII only, is third person (no "you/your", no sentence opening with a bare instruction), names 1180, has no listed US spelling and has a claim table. |

```text
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/build_v3.py --packet campaigns/research/1180-playable-descriptions-20261113 --output-new <new-directory>
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/test_build_v3.py
```

The third-person rule also converted 17 drafts that had no "you" but gave one
direct instruction ("Preserve agreement among the communes, ..."). The
instruction check is a word list, so a final human read is still worthwhile.
The limits listed under version 2 for claim tables, Oxford commas and display
labels apply unchanged.

## Version 2 (superseded: addressed the player)

Kept for the record only. Do not bind or ship version 2.


Ian ruled on 2026-11-12 (Halifax): accept the three amendments; address the
player; British spelling; name 1180 and add claim tables for the 12 older
descriptions; romanise special characters. `EDITS-V2.json` records every edit
and `tools/build_v2.py` applies them to the unchanged version 1 set.

| File | Content |
| --- | --- |
| `EDITS-V2.json` | 3 amendments, 11 year references, 41 voice edits, 14 spelling pairs, 17 romanisations, 12 claim tables. |
| `v2/DESCRIPTIONS-V2.json` | The 65 descriptions after the edits. Use this, not version 1. |
| `v2/DESCRIPTIONS-V2-READING-COPY.md` | The 65 bodies as plain reading text. |
| `v2/CHANGES-V1-TO-V2.json` | Before and after for every body: 60 changed, 5 unchanged. |
| `v2/VALIDATION-V2.json` | PASS: every body has three paragraphs, is ASCII only, addresses the player, names 1180, has no listed US spelling and has a claim table. |

```text
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/build_v2.py --packet campaigns/research/1180-playable-descriptions-20261113 --output-new <new-directory>
python -I -B campaigns/research/1180-playable-descriptions-20261113/tools/test_build_v2.py
```

Limits of version 2:

- The 12 new claim tables cite each description's existing catalogue source,
  but those pages could not be reopened from Claude's session (network
  allowlist). France, Castile and Flanders dates were corroborated from search
  excerpts only. Treat the 12 tables as reviewer-authored, not source-verified.
- Voice edits add "you/your" to the guidance paragraph; they do not rewrite
  the historical paragraphs.
- Oxford commas in two Americas groups were left as written; only spelling
  was changed.
- Display labels outside the bodies (for example "Taíno", "Zenú") belong to
  the Factions naming work and are untouched.

## Still blocked

- Destination keys for all 65 rows depend on the Factions internal-identifier
  and display-name migration. Three observed keys name a different polity from
  the text they would carry (SPAIN/Castile, RUSSIA/Novgorod, TIMURIDS/Georgia).
- Novgorod and Mosul change ruler inside June 1180; a named in-game leader
  needs an opening-phase decision. The bodies avoid naming one.
- The reviewer did not reopen the drafts' cited sources. "No error found" is
  not whole-entry certification.
- No editor load, compilation, campaign start or in-game display was observed.
