# Runtime map correction and campaign-start handoff

## Successor map source, not yet tested

The current source adds a white river-source marker at image `(3478,1021)`, game `(3478,1018)`, after the runtime corrections recorded below. This repairs a 42-pixel river-only component without restoring any deleted routing pixels. `validation/map-refinement-v1/changes.json` reverses that one pixel to reconstruct the exact tested predecessor; the unchanged runtime receipt then reconstructs original V3. All terrain, ports, town markers, region IDs, and ownership remain exact. See [map refinement handoff](MAP_REFINEMENT_HANDOFF.md) and its fresh static physical checks. No editor or M2EX test was run for the successor. A rebuilt map cache and separately authorized engine testing are required before attributing any runtime result to it.

## Predecessor observations

The corrected map compiled in the supplied Windows M2EX build on 2026-10-30. The generated `map.rwm` was 613,719,939 bytes. The main menu and faction-selection screen were observed. **Campaign start still crashes; this is not runnable DLVA 1.0.** The user reported the failing faction as Castile (`spain`).

## Canonical map for the map workstream

Use the current `data/world/maps/base/map_regions.tga`, `map_features.tga`, root `map_regions.native.png` and `CURRENT-REGION-CROSSWALK.json`. The canvas remains 4080 x 2040, with 1874 definitions, 1844 towns, 625 ports, 93 actors and 547 source-owned towns. Height, coast, terrain, climates, physical exclusion mask, faction identities and the `Ascendance_Editing` ownership fixture are unchanged.

The predecessor amendments remain unchanged in `validation/runtime-map-compatibility/changes.json`; the current source also carries the successor source-marker receipt described above:

- Remove 542 redundant unmarked blue river pixels which formed routing cycles, then four one-pixel blue spurs at forbidden four-way river junctions. All non-blue feature pixels remain exact. There are still 660 river components, with no blue/cyan routing cycles or four-way nodes. The original crash was in `WORLD_MAP::route_river` at `world_map.cpp:4480/4497`.
- Keep the user-selected primary port `(1475,994)` for Pinar_Lu / Ais_Town, removing its secondary white marker `(1505,1003)`; keep `(1033,891)` for Region_295 / Stadt_295, removing `(1024,899)`. Native M2EX reported that a region already had a port position. The removed pixels receive their existing province RGB, without changing land or sea.
- Move the unowned placeholder `DLVA8_EA_Northern_Scandinavia_12_Centre` from `(2936,1806)` to `(2937,1806)`, one pixel east within its existing province. Its old marker preceded the province's first RGB pixel in native scan order. This resolves the native missing settlement position for runtime region index 78. It is not a researched town foundation or ownership decision.

The original contracts and crosswalk remain under `reference-only/runtime-map-baseline/`. The current contract explicitly amends only these marker entries; it does not silently waive the old checks. `python tools/verify_runtime_map.py` first reverses the successor source-marker delta, then the original runtime edits, checking both sets of exact SHA-256 values. It also verifies the amended contract against the archived original, every preserved native file, marker counts, crosswalk, current river graph and original ownership scenario.

After an intentional map redesign, create a successor audit and package rather than silently editing expected hashes to pass this historical receipt. Preserve the engine's river-routing constraints and the user's port decisions. Regenerate the current PNG, crosswalk, manifests, archive and checksum sidecars together. Do not redeploy map changes into an active runtime test without coordinating the handoff. Generated `.rwm` caches must be rebuilt after native-map changes and are not versioned.

## Runtime overlay and fixes

The canonical native tree remains the editor fixture. `runtime-overlay/` separately records the exact provisional runtime adapters and a staging tool. The sandbox retains all 547 source assignments, adds 1297 explicitly provisional rebel towns, and supplies 65 generic leaders and 71 starting units. It is not a certified historical bookmark.

Observed local faults corrected in that overlay include six mismatched armour-upgrade arrays, 104 zero formation spacings, bodyguard ownership for additional actors, five starting-bodyguard mismatches, character/accent/skin coverage for added actors, original advice dependencies, default creator references, English lookup tables, and native-required tab delimiters in starting-character and unit records. Added strategy-map skins now appear in their texture sections before model geometry; appending them after shadow geometry caused a native parse error. Two cyclic seasonal triggers are quarantined with their original content retained in the local build evidence; the seasonal controller is not claimed as ported.

The DLV visual baseline and 44 exact KU dependency files were used locally. The input manifest contains 18,267 relative paths and hashes; the raw assets are not published. File availability is not redistribution permission. No Roccs gameplay/art or EU5/CK3 assets were imported.

## Current failure and validation limits

The newest native capture resolves to:

| Field | Observed value |
| --- | --- |
| Supplied build | development x64 `078b01a2c`, Oct 5 2026 |
| Exception | `0xC00000FD`, stack overflow |
| Fault / recursive return RVA | `0x19193c2` / `0x1919516` |
| Function | `WORLD::determine_faction_status` |
| Source | `src/game/world.cpp:6076/6101` |
| Effective stack reserve | 67,108,864 bytes in the approved separate test copy |

The original executable SHA-256 is `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`. The separately approved stack-reserve-only copy is `89e6e573406ebf0e35fad3a8232ac225ff394d094ac27b1427adddb8c49278aa`. Only file bytes 418 and 419 differ. No executable is included; the reproduction tool creates a separate copy and never launches it. A larger stack does not resolve the faction-status recursion.

Next investigation: dormant faction lifecycle and succession/status handling. The provisional scenario currently has no `dead_until_resurrected` declarations for its empty actors, while the supplied stock campaign uses that declaration for dormant invaders. This is a candidate to test, not an applied or verified fix. Do not remove factions, assign invented ownership, or disable desired systems to call the build successful.

Legacy CAS material-index/bone warnings and a missing `radar_map_background.tga` were also observed. Sixty-one model-database loose paths remain unresolved after checking original donors and mounted pack indexes. The England test army's 104 direct LOD/skin/sprite paths and all 186 direct campaign symbol references are present, but that does not validate skeletons, attachments, animation, banners or rendered quality.

Static source checks, regression tests, AI decisions, exact map-amendment checks and sandbox consistency checks are separate from runtime completion. A stable campaign start, battle, end turn, save/reload, port movement, religion/guild UI and historical bookmarks still require validation. Full DLV/BB military, trait and event integrations remain dependency-held; see `reports/runtime/remaining-integration-scope.json`. The overnight runnable-1.0 target was not achieved.
