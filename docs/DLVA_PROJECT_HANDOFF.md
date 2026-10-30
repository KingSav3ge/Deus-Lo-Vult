# DLVA current consolidated handoff

Use verified integration branch `main` and `CURRENT-BUILD.json` as the working source contract; recheck live branches for later tasks. The earlier `dlva/current` consolidation branch is absent from the live branch listing. The active 391-file native data set matches the published world-map V3 archive from commit `ede21662659ffbc1c99af6525df7245969a09404` except for the two declared runtime map rasters documented in [RUNTIME_VALIDATION.md](RUNTIME_VALIDATION.md). Original V3 metadata are archived under reference-only/runtime-map-baseline. Coast, height, ownership and actor identities are unchanged.

The native build already contains systems integration from `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8`: 12 religions, seven generated TGAs, the 42 user-approved proportional repairs, 19 guilds and 310 accepted triggers. Do not reapply older V8 raster overlays or run the pinned V8 migration against this newer region set.

Current counts are 4080 × 2040 tiles, 1874 definitions, 1844 towns, 625 ports, 93 actors, 547 assigned towns and 109 AI profiles. Registry 0.3.0 contains 366 research records and 33 formation designs. Its thirteen new community references and separate Lombard League/Commune of Milan records do not certify summer-1180 governments or owner mappings; see the [registry research report](../historical-registry/research/BATCH_REPORT.md). New regional cores remain unowned editing identities; research dates and modern locator names do not establish campaign ownership or town foundations.

Registry publication source check (2026-10-30): live `main` is `e47832befd58fa5f21b938829d6bb6ac248d935d`; `dlva/current` is absent from live Git/GitHub branch listings. The registry task uses that verified `main` integration baseline and a dedicated `dlva/registry/` branch. The declared V3 native content is preserved; the older branch references above describe its consolidation provenance. Recheck live branches before publishing later tasks.

## Workstreams

| Workstream | Owner / handoff |
| --- | --- |
| AI personalities | [Personality chat](https://chatgpt.com/s/cx_6ae34f9af4148191ae4aab3ecc821b57); versioned profiles, mappings and rationale |
| Map regions | [Region chat](https://chatgpt.com/s/cx_6ae34faf93588191bea0348703c9f68e), active [map fixes](https://chatgpt.com/s/cx_6ae3b0dd70f48191b70e004bf2c117e0); native layers, crosswalk and source baseline |
| Historical registry | [Registry chat](https://chatgpt.com/share/6ae35068-be4c-83e9-a516-ea6891a90785); dated identities, sources and succession |
| Systems / QA | Current workspace; dependency checks, engine adapter and runtime evidence |

Chats do not auto-synchronize. Identify the baseline commit and submit versioned native files or commits. [Branch audit](../reports/consolidation/branch-audit.json) records every inspected branch and its disposition. [Earlier main handoff](../reference-only/consolidation/previous-main-handoff.md) retains the broader feature backlog and historical context; its V8 baseline claims do not describe this newer map.

## Runtime target and next integration

The runtime target is the user-designated M2EX installation under `Build M2EX DLVA`, mod folder `mods/dlv_ascendance`. Rocc files supplied only the structural scaffold; its gameplay and art are not the DLVA baseline.

The template has now been inspected and replaced locally, with its original contents backed up. The native map cache compiled (613,719,939 bytes); the main menu and faction selection were observed. Castile start still crashes with stack overflow in WORLD::determine_faction_status at world.cpp:6076/6101, even with the approved separate 64 MiB stack copy. Campaign, battle, end-turn and save/reload success remain unverified. No executables or raw donor visual assets are included in this publication.

For map finalization, use the current canonical data/world/maps/base rasters and CURRENT-REGION-CROSSWALK.json. Preserve the explicit river-routing and marker amendments in validation/runtime-map-compatibility/changes.json. The original editor scenario retains all 547 assignments. Runtime gameplay adapters and the provisional 1180 sandbox remain separate under runtime-overlay. Coordinate any later installed-map changes with runtime testing. See [current runtime evidence](RUNTIME_VALIDATION.md).

Major content support ends at 1780, minimal events at January 1, 1800, with intended continued play afterward. The 1180 fixture and distant 9999 technical endpoint are not final historical bookmarks or evidence of unlimited engine calendars.

## Verification and delivery

Use `python tools/verify_current.py --archive` in a hydrated checkout, or omit `--archive` in the extracted current ZIP. Source V3 checks and provenance remain under `validation/world-redraw-v3/`, with the current consolidation result at `reports/current-build-validation.json`. The method archive remains under `regional-maps/world-redraw-review/`. No successful Windows editor, stable campaign start, battle, end-turn or save/reload test is claimed. Native map compilation and faction selection have been observed.
