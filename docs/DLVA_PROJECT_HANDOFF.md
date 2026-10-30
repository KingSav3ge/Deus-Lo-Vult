# DLVA current consolidated handoff

Use `main` as the integration branch and `CURRENT-BUILD.json` as the source contract. Live GitHub and `git ls-remote --heads origin` verified `main` at `e47832befd58fa5f21b938829d6bb6ac248d935d`; the formerly recommended `dlva/current` branch is absent, and its content is already merged at that commit. The map successor is on `dlva/map/river-source-passage-audit` from that exact baseline. The active native tree has 391 files. The original runtime map corrections are followed by a separate one-pixel river-source repair; reversing both receipts reconstructs the exact original V3 rasters. Coast, height, ownership, regions and actor identities are unchanged. See [MAP_REFINEMENT_HANDOFF.md](MAP_REFINEMENT_HANDOFF.md).

The native build already contains systems integration from `a8edf36e4d43105b7ed0c7ecd5c18440bd3407c8`: 12 religions, seven generated TGAs, the 42 user-approved proportional repairs, 19 guilds and 310 accepted triggers. Do not reapply older V8 raster overlays or run the pinned V8 migration against this newer region set.

Current counts are 4080 × 2040 tiles, 1874 definitions, 1844 towns, 625 ports, 93 actors, 547 assigned towns and 109 AI profiles. The registry remains 0.2.0 with 351 research records and 33 formation designs. New regional cores remain unowned editing identities; research dates and modern locator names do not establish campaign ownership or town foundations.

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

On the predecessor, the template was inspected and replaced locally, with its original contents backed up. Its native map cache compiled (613,719,939 bytes); the main menu and faction selection were observed. Castile start crashed with stack overflow in WORLD::determine_faction_status at world.cpp:6076/6101, even with the approved separate 64 MiB stack copy. The successor raster has not been installed, compiled, or tested in M2EX. Current runtime flags are false; the earlier observations are preserved under `previous_runtime_validation`. No executables or raw donor visual assets are included in this publication.

For map finalization, use the current canonical data/world/maps/base rasters and CURRENT-REGION-CROSSWALK.json. Preserve `validation/runtime-map-compatibility/changes.json` and chain `validation/map-refinement-v1/changes.json` after it. The original editor scenario retains all 547 assignments. Runtime gameplay adapters and the provisional 1180 sandbox remain separate under runtime-overlay. Coordinate any later installed-map changes with runtime work; this task does not authorize installation or game testing. See [recorded runtime evidence](RUNTIME_VALIDATION.md).

Major content support ends at 1780, minimal events at January 1, 1800, with intended continued play afterward. The 1180 fixture and distant 9999 technical endpoint are not final historical bookmarks or evidence of unlimited engine calendars.

## Verification and delivery

Use `python tools/verify_current.py --archive` in a hydrated checkout, or omit `--archive` in the extracted current ZIP. This includes the new physical audit and chained runtime-map reconstruction. Source V3 checks and provenance remain under `validation/world-redraw-v3/`, with fresh current results at `reports/current-build-validation.json` and `validation/map-refinement-v1/physical-validation.json`. The method archive remains under `regional-maps/world-redraw-review/`; compact verified masks make the new audit usable without it. Engine results remain scoped to the predecessor.
