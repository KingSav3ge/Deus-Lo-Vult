# Deus Lo Vult: Ascendance — current consolidated branch

**The verified integration branch is `main`.** The earlier `dlva/current` content was merged into `main` at `e47832befd58fa5f21b938829d6bb6ac248d935d`; `dlva/current` is absent from the current remote branch list. This revision is developed on `dlva/map/river-source-passage-audit` from that exact baseline. Its active `data/` tree retains 391 native files, including the native religion/guild integration, current AI profiles and historical registry. The original runtime map corrections remain intact, followed by one separately audited river-source pixel repair.

**[Download this map revision](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/dlva/map/river-source-passage-audit/downloads/dlv-ascendance-current.zip?raw=true)** · [SHA-256](downloads/dlv-ascendance-current.zip.sha256) · [Editor instructions](OPEN-IN-EDITOR.txt) · [M2EX target](INSTALL-M2EX.txt)

The ZIP extracts into `dlv_ascendance/` and contains real native files. Open its `data/` folder in Campaign Editor and select `Ascendance_Editing`. GitHub's green Code → Download ZIP can contain LFS pointers for the loose TGA/HGT files; use the named current ZIP for a ready-to-open source set.

This is a **source refinement requiring a fresh runtime test**. Its predecessor compiled a native map cache and reached faction selection, then crashed at campaign start in `WORLD::determine_faction_status`. Those observations do not validate the changed raster. Compilation, campaign start, movement, battle, end-turn and save/reload have not been run on this revision. A provisional local sandbox remains separate in [runtime-overlay](runtime-overlay/README.md). See the [map refinement handoff](docs/MAP_REFINEMENT_HANDOFF.md); no playable release or historical bookmark is certified.

| Current content | Count |
| --- | ---: |
| Region canvas | 4080 × 2040 |
| Native data files | 391 |
| Region definitions / visible IDs | 1874 / 1848 |
| Town markers / assigned towns | 1844 / 547 |
| Physical port markers | 625 |
| Faction entries, including rebels | 93 |
| AI profiles | 109 |
| Registered religions | 12 |
| Guilds / accepted guild triggers | 19 / 310 |
| Geographic catalogue rows | 551 |
| Historical research records / formation designs | 351 / 33 |

## What was consolidated

- Published [world-map V3](WORLD-REDRAW-V3-README.md), its matching physical layers, signed HGT, current crosswalk and physical-access contracts, followed by the reversible runtime amendments and river-source refinement.
- Native religion registration, seven generated TGA icons, the 42 approved proportional normalizations and dependency-gated guild module already carried by V3.
- Registry **0.2.0**, editor identity links, current faction lists, 109 personality profiles and the personality matrix. Geographic editing identities do not automatically create or assign historical factions.
- Current validation, source receipts and the integration queue. Conflicting donor definitions, unported scripts and unresolved assets remain explicit review items rather than installed overrides.

[Branch reconciliation](reports/consolidation/branch-audit.json) records the disposition of all eight inspected branches. Older user imports, support collections and the ducal pilot are source history; their later accepted changes are already represented. Earlier binary downloads were removed from this branch's current tree; Git history retains them. Existing remote branches and `main` were not rewritten or deleted.

## Windows M2EX target

The user-provided target is `C:\Users\ian_c\Desktop\Build M2EX DLVA\Medieval II Total War EX\mods\dlv_ascendance`.

The predecessor's original Rocc scaffold was replaced locally with the DLVA assembly and preserved in a reversible backup. Its gameplay and art were not adopted. The inspected Oct 5 2026 M2EX build compiled the predecessor map and reached faction selection; Castile campaign start crashed during faction-status initialization. See [runtime evidence and map handoff](docs/RUNTIME_VALIDATION.md). The supplied original executable remains unchanged; neither it nor the separately tested stack-reserve copy is published here. The refined map has not been installed or tested in that environment.

## Layout and verification

- `data/`: the one active native source set; [CURRENT-BUILD.json](CURRENT-BUILD.json) records its hashes and source commit.
- `historical-registry/`, `Ascendance_AI/`: current research and personality work.
- `downloads/dlv-ascendance-current.zip`: the current standalone source package and its integrity sidecars.
- `regional-maps/world-redraw-review/`: previews and the current V3 method/audit archive, kept separate from installation files.
- `reference-only/`, `integration/`, `validation/`, `reports/`: provenance, scoped earlier evidence and remaining integration work.
- `runtime-overlay/`: exact local text/model-database adapters and hashed donor-input manifest, separate from the editor fixture.
- `validation/runtime-map-compatibility/`: four region-marker pixel edits and 546 redundant river pixels, with original raster reconstruction checks.
- `validation/map-refinement-v1/`: one successor source-marker repair, verified physical masks, and the complete disposition of 32 natural-shore edge flags. Reversing this delta reconstructs the runtime predecessor before replaying its unchanged receipt.

For an editable Git clone:

```sh
git lfs install
git clone --branch dlva/map/river-source-passage-audit https://github.com/KingSav3ge/Deus-Lo-Vult.git
cd Deus-Lo-Vult
git lfs pull
python -m pip install -r requirements-current.txt
python tools/verify_current.py --archive
```

For an extracted current ZIP, install the same requirements and run `python tools/verify_current.py`. Run `python tools/verify_runtime_map.py` for the exact map amendments. The portable `python verify_download.py --candidate .` also checks region RGB, markers, retained metadata, physical access and the signed height pair. [Current validation](reports/current-build-validation.json) distinguishes fresh consolidation checks from the published source audits. Repack with `python tools/package_current.py`; `tools/verify_v8.py` routes this consolidated layout to the current verifier.

Run `python tools/audit_physical_refinement.py` for current terrain, river-source and passage checks; it uses the same NumPy/Pillow dependencies and the compact masks shipped in the ZIP. `python tools/verify_map_refinement.py` verifies the successor receipt and every preserved native file. Neither command launches an editor or the game.

## Scope and workstreams

The current scenario remains an 1180 summer editing fixture. Playable bookmarks are provisional. Major content support runs through 1780, with minimal event support through January 1, 1800 and intended continuation afterward; unlimited engine-calendar behaviour is unverified.

See [project handoff](docs/DLVA_PROJECT_HANDOFF.md), [bookmark policy](config/campaign-bookmarks.json), [remaining work](REMAINING-WORK.md), [geographic credits](GEOGRAPHIC-DATA-CREDITS.md), and [source limitations](GEOGRAPHY-SOURCES.md). Workstream chats exchange versioned files or commits and do not automatically synchronize.
