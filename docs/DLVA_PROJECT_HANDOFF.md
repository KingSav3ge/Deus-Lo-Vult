# DLVA current consolidated handoff

Use branch `dlva/current` and `CURRENT-BUILD.json` as the working source contract. The active 391-file native data set matches the published world-map V3 archive from commit `ede21662659ffbc1c99af6525df7245969a09404` exactly. This branch is a source consolidation; no coast, province, actor, ownership or physical layer was redesigned during consolidation.

The native build already contains systems integration from `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8`: 12 religions, seven generated TGAs, the 42 user-approved proportional repairs, 19 guilds and 310 accepted triggers. Do not reapply older V8 raster overlays or run the pinned V8 migration against this newer region set.

Current counts are 4080 × 2040 tiles, 1874 definitions, 1844 towns, 627 ports, 93 actors, 547 assigned towns and 109 AI profiles. The registry remains 0.2.0 with 351 research records and 33 formation designs. New regional cores remain unowned editing identities; research dates and modern locator names do not establish campaign ownership or town foundations.

## Workstreams

| Workstream | Owner / handoff |
| --- | --- |
| AI personalities | [Personality chat](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57); versioned profiles, mappings and rationale |
| Map regions | [Region chat](https://chatgpt.com/s/cx_6ae34faf93588191bea0348703c9f68e), active [map fixes](https://chatgpt.com/s/cx_6ae3b0dd70f48191b70e004bf2c117e0); native layers, crosswalk and source baseline |
| Historical registry | [Registry chat](https://chatgpt.com/share/6ae35068-be4c-83e9-a516-ea6891a90785); dated identities, sources and succession |
| Systems / QA | Current workspace; dependency checks, engine adapter and runtime evidence |

Chats do not auto-synchronize. Identify the baseline commit and submit versioned native files or commits. [Branch audit](../reports/consolidation/branch-audit.json) records every inspected branch and its disposition. [Earlier main handoff](../reference-only/consolidation/previous-main-handoff.md) retains the broader feature backlog and historical context; its V8 baseline claims do not describe this newer map.

## Runtime target and next integration

The intended mod root is `C:\Users\ian_c\Desktop\Build M2EX DLVA\Medieval II Total War EX\mods\dlv_ascendance`. Rocc's local files are a disposable structural template, authorized for clearing/renaming/refilling. They are absent from all inspected branches, so no runtime bootstrap integration is claimed. Preserve necessary M2EX layout after inspection and replace template-specific systems with DLVA definitions and scripts.

Next gates are receiving that template, checking the exact M2EX build, wiring verified engine APIs, completing dependency-held military/character/event content, and running campaign start, movement, port, religion/guild UI, end-turn and save/reload tests. Foreign CK3 doctrine files are references only. The donor's unresolved unit/mount/trait/script alternatives are not accepted by bulk overwrite.

Major content support ends at 1780, minimal events at January 1, 1800, with intended continued play afterward. The 1180 fixture and distant 9999 technical endpoint are not final historical bookmarks or evidence of unlimited engine calendars.

## Verification and delivery

Use `python tools/verify_current.py --archive` in a hydrated checkout, or omit `--archive` in the extracted current ZIP. Source V3 checks and provenance remain under `validation/world-redraw-v3/`, with the current consolidation result at `reports/current-build-validation.json`. The method archive remains under `regional-maps/world-redraw-review/`. No successful Windows editor or game runtime test is claimed.
