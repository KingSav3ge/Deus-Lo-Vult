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

## Decisions waiting on Ian

1. Accept, change or reject the three amendments.
2. One voice: 24 bodies say "you", 41 are third person.
3. One spelling convention: two Americas groups use US spelling, the rest British.
4. Whether the 12 existing descriptions should name 1180 and get claim tables like the other 53.
5. Romanise or keep ě, ř, Þ, þ, š, ž and similar; none has been seen rendering in game.

## Still blocked

- Destination keys for all 65 rows depend on the Factions internal-identifier
  and display-name migration. Three observed keys name a different polity from
  the text they would carry (SPAIN/Castile, RUSSIA/Novgorod, TIMURIDS/Georgia).
- Novgorod and Mosul change ruler inside June 1180; a named in-game leader
  needs an opening-phase decision. The bodies avoid naming one.
- The reviewer did not reopen the drafts' cited sources. "No error found" is
  not whole-entry certification.
- No editor load, compilation, campaign start or in-game display was observed.
