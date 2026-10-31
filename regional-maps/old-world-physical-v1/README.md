# First Old World physical refinement: Alps

This delivery implements finer Alpine elevation and matching land roughness in an **isolated native source candidate**. It starts from current `main` **61422607177de62a4ea4b076778196146d21be43**, Source Edition **2026.10.30.3**. The published `data/`, combined metadata and current download stay exact. The candidate is ready for coordinated source review; no editor, cache or game test has run on it.

Ian's order is Europe and its land-connected Old World extent first, then the Americas; geography/coasts, elevation, map features, and region boundaries in that order. This first bounded increment checks the Alpine geography and retains its water geometry, then refines elevation. It does not claim that the whole Old World coastline or topography has been completed. Region redesign, political/religion assignments and the Americas are deferred.

The current work order reserves the active native tree while the faction-status control is established. This packet supplies the new coordinated delta, reversal proof and cache plan required for a physical change, with actual generated native rasters for review. It does not replace that control or silently relabel its manifests. The task's later authorization permits implementation; retaining a separate candidate avoids changing the pending runtime control.

![Identical colour scale and 2x hillshade before and after](evidence/alps-comparison.png)

## Source and visible findings

All six user-supplied Library previews were materialized locally with their original IDs, versions and attributes and inspected. Their identities and byte hashes are in [preview-identity.json](inputs/preview-identity.json). They are 2048 × 1024 display exports. The native region grid is 4080 × 2040; physical nodes are 8161 × 4081. No preview was rescaled into native input.

The source uses a single Robinson projection centred on 60° W. Its current origin already includes the original column crop `[521,4601)`. Native height node `(i,j)` lies at `x_edge+i*resolution/2, y_edge-j*resolution/2`; region centre `(x,y)` is node `(2x+1,2y+1)`. HGT rows run south to north. The existing exact signed decode passes; the topography export's dark ocean is not evidence of a sign failure.

The dark Arctic wedge is the generator's deliberate navigation barrier, documented in `terrain-audit/generate_world_terrain.py` in the pinned method archive. Its latitude/longitude rules are `latitude>=78, longitude between -190 and -45`, plus the narrow `longitude≈-100` barrier. It is not a fabricated land wedge or a renderer-only defect. The angular Sahara/Arabia patches coincide with the separately audited gameplay physical-barrier mask and are authored desert-core envelopes. Their geographic realism can be reviewed later against better evidence; arbitrary rounding would change access policy without establishing a correction. Neither is edited here.

The first verified refinement is sampling resolution in the Alps. Contrary to the older summary in `GEOGRAPHY-SOURCES.md`, the actual current method uses Terrarium **zoom 5**, confirmed against its acquisition receipt and all **44,100** original region-centre DEM samples in this window. This pass samples **zoom 7**, with **zoom 8** reserved as a comparison. All **165** public source tiles have URL, byte length, SHA-256 and response metadata in [sources.json](inputs/sources.json). The [reproduction check](evidence/reference-reproduction.json) recovers all **176,400** samples per zoom exactly.

The [Tilezen format documentation](https://github.com/tilezen/joerd/blob/master/docs/formats.md) supplies the Terrarium numerical encoding. [PROJ's Robinson documentation](https://proj.org/en/stable/operations/projections/robin.html) supplies the projection definition. The existing [provider attribution](../../docs/world-redraw/terrain-provider-attribution.md) and [Tilezen provider credits](https://github.com/tilezen/joerd/blob/master/docs/attribution.md) continue to apply, including Europe terrain produced using Copernicus data and information funded by the European Union, EU-DEM layers. No proprietary donor assets are introduced.

## Exact candidate delta

The geographic pilot is **5–17° E, 43.5–48.5° N**, within physical-node window `[5740,1270,6370,1550)`; it covers the Alpine arc and adjacent lowlands. The native canvas, projection, crop, horizontal scale and global height transfer remain unchanged.

Only these three files differ from the pinned baseline:

| Native file | Result SHA-256 |
| --- | --- |
| `map_heights.tga` | `8d47cd1bbd86a64843acd058533d5f6ba42547e7e2b393dc27c0b49f4ca48339` |
| `map_heights.hgt` | `441e0536ba559042750a7fc8954f699528a70632876992169d3c94210d6edc00` |
| `map_roughness.tga` | `b0978a8f8917529418fd34f579c975f017884d50341ccdfafbd06abb9e2cbc10` |

**44,621** height RGB pixels and **52,369** roughness RGB pixels change. [CANDIDATE.json](evidence/CANDIDATE.json) records both predecessor and result identities. The compact [native delta](evidence/native-delta.npz) stores exact before/after pixel windows; reversing it reconstructs all three original files byte for byte, including HGT row order. All other **388** native files stay exact.

The builder decodes source RGB to metres before bilinear sampling. It blends the old and finer source only within a **0.5° outer apron**, retaining exact exterior pixels and the existing land-height quantization of about **37.30 m**. The first two land-node bands beside every shore/lake remain exact, followed by a two-node transition. All town and port **3 × 3** node platforms remain exact with a two-node transition around them. This is a source-resolution transition, not a cosmetic terrain smoothing operation. It does not raise sea nodes or invent mountain forms.

Roughness uses the retained method's land-only 5 × 5 regional relief, `clip(relief/40,0,47)`, bilinear expansion, integer rounding, and exact zero over water subcells. The old rule reproduces the baseline exactly in the affected window before it is applied to finer relief. Ground types and climate categories stay exact; their later design review is separate from this height pass. New height detail can change slopes and needs native movement and camera inspection even though access topology is unchanged.

The region raster/PNG, all IDs and borders, all **1,844 towns**, **625 ports**, **547 assignments**, source-marker repair at image `(3478,1021)`, river graph, strategic crossings, all channel cuts, physical-barrier mask and navigation barriers stay exact. Alpine lakes, the Ligurian/Adriatic shore, and navigable river water remain on their existing geometry. No claim is made that these generalized shorelines exactly reconstruct 1180.

## Evidence and limits

On **48,901** unprotected interior land nodes, comparison with zoom 8 after game encoding gives:

| Difference from zoom-8 reference | Published baseline | Candidate |
| --- | ---: | ---: |
| Mean absolute | 151.53 m | 29.18 m |
| RMS | 231.45 m | 42.51 m |
| Maximum absolute | 1361.51 m | 327.95 m |

These are resolution-agreement measures within the same provider hierarchy, **not independent surveyed accuracy**, historical terrain certification or a proof that every narrow valley is represented. Zoom 8 is not an output input. Existing town platform approximations and water encoding clamps are deliberately preserved. The map's roughly 5 km region spacing still limits geographic detail.

[Candidate validation](evidence/validation.json) passes **15** checks, including exact full-raster reproduction, all other native bytes, signed HGT/TGA equality, marker/shore protection, source agreement and exact reversal. Its embedded physical audit passes all **16** checks for water signs, passability, sources, river topology and passages. After reversal, the unchanged original chain passes **18** checks plus **8** successor checks to sealed V3. Seven binary/protection regressions pass. The unchanged published combined source and archive pass **27** checks; this is a separate baseline result, not qualification of the new candidate as a combined edition.

The successor validator permits **1e-9 m absolute plus 1e-12 relative** variation only in scalar measurement reports. Integration QA found a cross-environment RMS reduction difference of approximately 7.1e-15 m despite identical native rasters. Counts, schema, raster reproduction, file hashes and exact reversal remain exact. Two added regressions accept last-bit RMS variation and reject a 1e-6 m mismatch, nonfinite results or changed counts. Original receipt, report, delta and native packet bytes remain frozen; the numerical comparator fix does not regenerate or alter terrain.

## Reproduce and review

From a hydrated checkout at the pinned source, install this folder's task dependencies in a separate virtual environment, then run:

```sh
python -B regional-maps/old-world-physical-v1/reproduce_reference.py --cache /path/to/new/public-cache --output /path/to/reference-result.json
python -B regional-maps/old-world-physical-v1/candidate.py build --source /path/to/pinned/checkout --candidate /path/to/new/external-candidate
python -B regional-maps/old-world-physical-v1/candidate.py verify --source /path/to/pinned/checkout --candidate /path/to/new/external-candidate
python -B -m unittest discover -s regional-maps/old-world-physical-v1/tests -v
```

`build` refuses existing output directories and outputs inside the source checkout. It writes a separate copy, never installs into the user's game. Baseline manifests in that copy identify the control and are intentionally not rewritten; use this candidate's verifier there. Do not run the combined verifier and change expected hashes to make the unintegrated candidate appear to be edition 2026.10.30.3.

[Download the three generated native rasters and their receipt](evidence/DLVA-Alpine-physical-candidate-v1.zip). This is a **component source candidate, not a standalone mod or installed overlay**. ZIP SHA-256: `1ff798df69f51be7c159083f620d9938692ff1e23d80fdfd0d034427c4afd301`; **28,465,838 bytes**; four members with CRC and individual SHA-256 checks. All other source layers must come from the pinned baseline. A coordinator can reproduce the result with the builder rather than manually copying rasters.

Before promotion, preserve the current runtime control, integrate the exact delta into a separately identified source edition, refresh the dependent source/combined manifests and chained physical receipt, and requalify its package and fresh extraction. For native testing, use a separate test installation, capture its exact identity, preserve its control cache, rebuild a new cache from matching layers, and inspect Alpine camera/ground display, town and port access, water/coast transitions, passes, river crossings and AI movement. Campaign entry, battle, end turn and save/reload remain unrun. The current Castile faction-status crash is still unverified on the successor and is not addressed by this map change.

Next physical increments should use the same source/coordinate/height/protection rules across neighbouring European areas and the connected Old World. Review ambiguous coast or feature changes against explicit reference evidence; retain them rather than silently changing access or markers. The Americas and region geometry remain later work.
