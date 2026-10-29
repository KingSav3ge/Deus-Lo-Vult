# V8 raster and engine compatibility review

Reviewed on 2026-10-29. This review reads files and documentation; it does not launch the editor or game. A source-ready raster means a lossless, correctly indexed editing input with its definitions and crosswalk. It does not mean a playable campaign has been demonstrated.

## What this source proves

The pinned V8 standalone source describes a 2762 × 1520 editor placement dataset, with 1801 definitions, 1779 black city markers, 608 white physical ports, 93 faction entries and 547 assigned regions. Its `README.md:11`, `REMAINING-WORK.md:8` and `docs/DLVA_PROJECT_HANDOFF.md:34` explicitly leave Windows/M2EX capacity, map compilation, campaign loading and gameplay untested. The source's offline validation claims are not independent runtime evidence.

`format-inventory.json` is a fresh read of all eight TGA headers and SHA-256 values. `map_regions.tga` is uncompressed type-2 true-colour, 24-bit RGB, 2762 × 1520, descriptor 0 (bottom-left stored origin). The source has no colour map. Features and trade routes match the region raster dimensions. Heights, climates and ground are 5525 × 3041; roughness is 5524 × 3040. Fog is 5525 × 3041 and 32-bit. Preserve these physical layers byte for byte for a region-only refinement.

The definition parser counted 1801 RGB lines and four `wasteland` keywords. Do not infer that every difference between definition and city counts is wasteland: retired scaffold definitions can remain absent from the raster. Audit active colours, absent definitions and cityless wasteland separately.

## Current first-party M2EX evidence

The [M2EX developers' FAQ](https://pannoniae.github.io/rex/gettingstarted/faqs/) and [project README](https://github.com/Pannoniae/rex) describe removal of major region and faction limits. They do not establish a numeric guarantee for this specific canvas and province count. The original engine's familiar province cap must not be silently applied to M2EX; unlimited data structures must likewise not be treated as proof that this dataset loads.

The [developers' wasteland specification](https://pannoniae.github.io/rex/modders/wasteland_regions/) supports both a short region/name/RGB record and an older full body with `wasteland` replacing its settlement name. Such regions have no town, owner or economy. Inaccessibility still depends on terrain: visible `impassable_land` uses RGB64,64,64, while hidden `impassable_shrouded` uses RGB32,32,32. Preserve V8's existing broad Arctic/ice/desert masks and verify terrain independently of political colour.

The [June release announcement](https://github.com/Pannoniae/rex/discussions/8) describes automatic `map.rwm` rebuilding when source maps change. The [August announcement](https://github.com/Pannoniae/rex/discussions/30) describes a generated `corrected_regions.tga` for M2TW. Both are version-dependent diagnostic aids; the actual installed build must match the applicable release before relying on either.

The [official installation guide](https://pannoniae.github.io/rex/gettingstarted/installation/) distinguishes Stable and Test releases and uses `M2EX.exe` to start the patched game. No replacement engine or updater is installed by this work.

The local installed executable at `C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/M2EX.exe` has SHA-256 `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`. This matches the previously recorded supplied executable. Its inherited version resource reports `1, 5, 3, 0`/`kingdoms.exe`, which does not identify an M2EX release date/channel. No binary-to-release correspondence or runtime capacity is certified here. See also the baseline's `docs/references/M2EX-source-constraints.json`.

## Region refinement packaging contract

1. Keep the native 2762 × 1520 lossless RGB PNG as the inspection/master interchange and supply an uncompressed 24-bit TGA for the engine/editor. Decode both and compare every RGB pixel; file hashes differ across encodings by design. Do not resize, quantize, dither, anti-alias, blur, apply colour profiles or add labels to these master rasters.
2. Reserve black `(0,0,0)` for cities and white `(255,255,255)` for ports; preserve every existing marker and its affiliation. All other non-water colours must map uniquely and exactly to `descr_regions.txt`. Never use a preview image with borders/text as the installed raster. A mixed-colour marker neighbourhood is a review flag; it is not automatically an unassigned city (see the diagnostic below).
3. Internal splits inherit the original outer envelope; all pixels outside selected parent masks remain exact. Keep existing town IDs, coordinates and full scenario payloads. State explicitly whether any new child has an assigned editing owner or remains unassigned. A marker/definition alone is not an economic settlement in `descr_strat.txt`.
4. Supply a stable parent-to-child ID/RGB crosswalk, localisations and campaign lookup entries for new settlement-bearing records, plus a changed-pixel mask, baseline hashes, deterministic method and validation report. Preserve the four baseline wasteland entries and all source physical maps.
5. Deliver a separate candidate/overlay with an explicit source hash check. Avoid overwriting source ZIPs or installed maps with local differences. A complete candidate needs a regenerated manifest and inventory; a small overlay must describe exactly which V8 paths it replaces and retain the original source receipt.

## Meaningful checks before handoff

Offline checks should cover lossless PNG/TGA equivalence; dimensions and unique palettes; defined/absent/orphan colours; no unexpected geography changes; exact protection of unselected regions, existing markers and source terrain; deterministic reproducibility; and retained existing scenario ownership/town payloads. For each new district, measure four-neighbour connectivity, detached islands, center affiliation/standability, port access where relevant and travel reach. Tiny fragments and inherited detached islands should be reported separately from mainland connectivity. Do not force a path through water to make a graph connected.

The runtime handoff still needs a separate usable campaign fixture, exact M2EX release identification, a new campaign/map rebuild, representative movement and sea crossing tests, AI/end-turn behaviour and save/reload. Capture the current build identity and fresh `system.log.txt` promptly; the [developer troubleshooting guide](https://pannoniae.github.io/rex/gettingstarted/troubleshooting/) notes that normal logs are overwritten on subsequent runs. Do not send a report to anyone automatically.

Adding justified districts is meaningful now as a stable map/registry editing contract. The existing 1801-definition dataset is already outside a conventional stock-engine campaign design, so a handful of additional regions does not resolve or materially redefine the outstanding capacity test. Keep counts and runtime limitations visible, and avoid increasing density merely to reproduce every CK3 barony or every historical title.

## Re-run the header inventory

```powershell
python inspect_formats.py '<extracted V8 root>' --out format-inventory.json
```

This script only reads the provided source root and writes the explicitly requested inventory output. Its result is a format inventory, not a full validator.

## Follow-up: marker assignment reference and baseline result

The current official editor repository no longer publishes program source: even tag `v0.35.4` now contains only `LICENSE` and a README stating that source is not distributed there. No executable was unpacked, decompiled or disassembled. An older GPL source snapshot survives in the repository's fork network at commit `de4a0912689a63a0cdc4249735e566a847cd27ca` (2026-09-29). This is an older tool implementation reference, not certification of the local 0.35.4 executable or M2EX engine behaviour.

In that snapshot, [`ModData.city_tiles`, lines265–288](https://github.com/Jupiter-craft/RTW-M2TW-Campaign-Editor/blob/de4a0912689a63a0cdc4249735e566a847cd27ca/faction_tool/moddata.py#L265) assigns each black pixel by a vote of defined region colours in its eight neighbours. The offsets are checked in game coordinates in this order: east, west, north, south, northeast, southwest, southeast, northwest. The largest vote wins; a tied result follows the first colour encountered in that order. The scan proceeds from game y0 upwards and x0 rightwards. Multiple markers won by the same region would replace its earlier coordinate in the returned dictionary. [`CampaignMap._ports`](https://github.com/Jupiter-craft/RTW-M2TW-Campaign-Editor/blob/de4a0912689a63a0cdc4249735e566a847cd27ca/faction_tool/mapdata.py#L100) uses the same voting order for white port markers.

`audit_editor_votes.py` independently reproduces that rule on the pinned V8 data, taking the root agent's RGB catalogue as input. The fresh `editor-vote-audit.json` reports:

| Diagnostic | Cities | Ports |
| --- | ---: | ---: |
| Physical markers | 1779 | 608 |
| Distinct winning regions | 1779 | 606 |
| Mixed region neighbourhoods | 60 | 32 |
| Tied winning votes | 16 | 3 |
| No defined neighbour | 0 | 0 |
| Earlier region coordinate overwritten | 0 | 2 |

Consequently, a strict rule that a city must have only one defined neighbour colour would wrongly label 60 baseline markers as unassigned. Keep that stricter rule for newly placed interior markers if helpful, while recording the inherited mixed/tied cases without silently repainting them. The port result distinguishes 608 physical markers from 606 region-to-port dictionary entries; it is consistent with the baseline documentation's distinction between canonical and physical ports. This does not establish the game engine's exact marker arbitration rule.

All 480 IDs and city coordinates in `NEW-GEOGRAPHIC-REGIONS.csv` match the inferred city affiliations exactly under this older reader (zero mismatches). This comparison verifies agreement with the district catalogue, without certifying arbitrary marker placement in the engine.
