# River-source and passage refinement — 30 October 2026

The map source now gives a disconnected 42-pixel river segment its own white source marker. No river routing pixels are restored. All terrain, coasts, heights, regions, towns, ports, actors and original ownership assignments remain exact.

## Source and integration

- Repository: `KingSav3ge/Deus-Lo-Vult`.
- Verified integration branch: `main`, at `e47832befd58fa5f21b938829d6bb6ac248d935d` when this task began. Both connected GitHub and `git ls-remote --heads origin` agreed. The historical `dlva/current` content was merged at that commit; the branch itself is absent. The unrelated personalities branch is preserved.
- Task branch: `dlva/map/river-source-passage-audit`, created from that exact commit without resetting the platform's `work` branch.
- No applicable `AGENTS.md` was found in the workspace. The current project and runtime handoffs were read before editing. The pre-existing map audit from this chat was retained and completed.

## Exact native change

`data/world/maps/base/map_features.tga` changes image `(3478,1021)`, game `(3478,1018)`, from blue `(0,0,255)` to white `(255,255,255)`. The canvas remains 4080 × 2040 and game y remains `2039 − image y`. Current coordinates are already cropped.

| Raster | SHA-256 |
| --- | --- |
| Runtime predecessor | `03e93298ab00d7f7322f4e25c21a209c88ad765d1cc5cbc68667964a0bcf3005` |
| Refined features | `801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88` |

The source audit counts blue, cyan and white pixels as the cardinal river graph, separately from green army crossings. After the earlier routing cuts, one 42-pixel component had no source. In the reconstructed original V3 river graph, its three endpoints are 44, 19 and 4 steps from the original white source at image `(3480,1023)`. The repaired endpoint is nearest that source. This restores the generator's source-coverage invariant without undoing its native routing corrections; it is not a claim about a real river's headwaters.

![Diagnostic comparison; not engine source](../validation/map-refinement-v1/river-source-review.png)

The new receipt at `validation/map-refinement-v1/changes.json` reverses the single pixel to the exact runtime predecessor. `tools/verify_runtime_map.py` then reverses the original, unchanged receipt at `validation/runtime-map-compatibility/changes.json` to the exact sealed V3 rasters. All other 390 native files match the frozen predecessor manifest. The region TGA, its PNG, crosswalk, count contract and physical-access contract remain byte-identical because this change affects none of their contents.

## Terrain and passage findings

All 677 green crossing pixels are preserved, including 233 wet crossing pixels. All 600 authored passage cells remain water with negative height. Their masks form three cardinally connected passages:

| Passage | Cells | Water cut from reference land | Reused natural water |
| --- | ---: | ---: | ---: |
| Suez | 212 | 162 | 50 |
| Nicaragua | 272 | 116 | 156 |
| Panama | 116 | 47 | 69 |

The earlier 32 passage-edge flags all fall on pre-existing natural water. The archived generator samples natural shoreline nodes directly, while cells explicitly cut to water use complete `floor(node_index / 2)` bands. Applying the cut-cell rule to unchanged natural shoreline cells caused these flags. The complete set of 3,371 explicit water-cut cells has zero incorrect ground/height nodes. The 32 coordinates and dispositions remain in `physical-validation.json`; no terrain edits are justified by them. All physical-node ground water classifications agree with signed height, and the approved physical barrier mask is unchanged.

The three compact mask PNGs under `validation/map-refinement-v1/` were derived from the hash-verified V3 method archive. `inputs.json` records the archive, member, output and array hashes. These inputs let the audit run from an extracted current ZIP using only the existing NumPy/Pillow dependencies.

## Offline validation

- The predecessor passed all 20 consolidated/archive checks before modification; scoped evidence is in `validation/map-refinement-v1/predecessor-validation.json`.
- The successor passes all 16 physical checks, including river source coverage, acyclic transit, no four-way routing nodes, exact crossings, water bands and passable marker carriers.
- The successor receipt verifies all 391 native files and exact reversal. The chained runtime-map verifier additionally checks original V3 reconstruction, the amended marker contract and ownership fixture.
- Four map regression tests reproduce the predecessor's missing source, reject an undeclared extra pixel, check exact reversal, and check cardinal adjacency. Five editor-download tests and four runtime-delivery script tests also pass. These script tests do not run M2EX.

Reproduce:

```sh
python -B -m unittest discover -s tests -p test_map_refinement.py -v
python -B tools/audit_physical_refinement.py
python -B tools/verify_map_refinement.py
python -B tools/verify_runtime_map.py
python -B tools/verify_current.py --archive
```

For a fresh extraction of `downloads/dlv-ascendance-current.zip`, omit `--archive`. Use `tools/package_current.py` to refresh the package inventory, current ZIP and integrity sidecars together. The current validation report is excluded from its internal inventory to avoid circular hashes; the external archive receipt covers every packaged member.

## Workstream handoff and runtime limits

AI, registry and systems work should retain their current source and merge this map task through `main`. No faction mappings, identities, historical assignments or adapters are changed. Keep both map receipts and current package metadata together; use the new physical audit when making later river or passage edits.

The successor was not installed, opened in an editor, compiled or run in M2EX. No deployment or engine testing was authorized for this task. `CURRENT-BUILD.json` sets current runtime flags to false and keeps the predecessor's map compilation, faction selection and campaign-start crash under `previous_runtime_validation`. The existing faction-status crash is not addressed by this map refinement. A cache rebuilt from these exact rasters and separately authorized editor/engine checks are still required; do not reuse an old `.rwm` or infer playability from the offline checks.
