# Rhône route-only geography candidate — current `.6` control

This isolated proposal changes **four feature pixels and four native TGA channel bytes** on exact qualified main **`c8881a316448547b57436c8ca2e889a7af652ec4`**, Source Edition 2026.10.31.6. It uses the current canonical terrain. It applies **no C06/C07/J04 terrain packet, region pilot, town/port move or faction assignment**. The canonical `data/` and current source manifests remain unchanged on this branch.

It requalifies only the existing F03 route geometry against current terrain. The old F03 cumulative packet and terrain-dependent qualification are not reused as an accepted successor. The preceding read-only physical QA was attributed to `.5` `e39441e`; this writer freshly compared **all 13 base-map files and three geography contracts** against current `.6` before reuse. `delivery/PREFLIGHT-PARITY.json` records exact hashes; the other executor's scratch handoff was not assumed accessible.

## Exact bounded change

All coordinates are native image `(x,y)`, origin top-left; game y is `2039-image_y`. No crop offset is subtracted a second time.

| Image coordinate | Before RGB | After RGB |
| --- | --- | --- |
| 2971,691 | black 0/0/0 | blue 0/0/255 |
| 2972,692 | black 0/0/0 | blue 0/0/255 |
| 2970,692 | blue 0/0/255 | black 0/0/0 |
| 2971,693 | blue 0/0/255 | black 0/0/0 |

Each edit changes only its blue byte. The full 4080×2040 native TGA diff is exactly these four cells, with no header/footer/other channel change. Candidate SHA-256: **`5b3bf2241d6fa53228a60a19d13ddfb33faf91506d0e1f16cda31406f91b78d6`**. Source SHA-256: **`801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88`**.

The candidate, delta and explicit held manifest live in `delivery/`; the TGA is under `delivery/candidate/`, not the active source. A full independent hash inventory of an actual separate 391-file review copy confirms **only `map_features.tga` changes; all 390 other native files are byte-identical to `.6`**, including the qualified naming files, region raster/definitions, scenario/547 assignments, 1,844 towns/625 ports, all heights/roughness, coasts, ground and climate.

![Actual native feature excerpts](delivery/RHONE-BEFORE-AFTER.png)

## Full-frame reference evidence

Both complete **frozen upper-Rhône selections** are reconstructed, projected and checked independently of the producer:

- **©swisstopo:** all 12 hashed raw API pages, exact original bounded query and offsets through the first exhausted page, duplicate-ID consistency, and all 112 natural `Le Rhône` LineStrings. Their 1,086 projected segments reproduce the pinned fixed-point array exactly.
- **Natural Earth:** the immutable source member in the existing method archive, exact named/rivernum/type selection and line index 0, 46 vertices/45 segments, and exact reprojection of the selected upper-Rhône line.

No new archive is created. Existing frozen source archives are read only. `inputs/baseline.json` binds these inputs and their metadata to current `.6`. The source receipts retain their original provider URLs, selected raw geometries and hashes. The Swiss query is geographically bounded `[6.8,46.0,8.4,46.65]`; these are complete captured selections, **not a claim to have audited worldwide hydrography or surveyed medieval channels**.

The consumer traverses the entire native component from white source `(2990,687)` on the full feature raster, retaining all **35 nodes and both endpoints**. It uses every captured source segment on the **entire native frame**, with no old routing-ROI clipping and no connector between disjoint Swiss lines. Exact rational fixed-unit distances check both directions:

| Screen | Swiss | Natural Earth |
| --- | ---: | ---: |
| Complete source segments | 1,086 | 45 |
| Full-frame source samples | 1,284 | 533 |
| Source→native regressed samples | **0** | **0** |
| Dense native→source samples per path | 681 | 681 |
| Dense forward mean projected distance, before→after | 2,223.55→1,902.60 m | 1,613.74→1,244.12 m |
| Dense forward maximum projected distance, before→after | 5,599.57→5,599.57 m | 6,021.67→4,522.34 m |

Maximum coordinate displacement between samples is 0.05 tile, with a conservative 0.04-tile rounding/cover allowance. The reports distinguish exact sampled pointwise nonworsening from conservative continuous cover bounds; **pointwise continuous certification is not claimed**. Forward maximum and sum-squared distances are nonincreasing for both references. Both novel blue nodes remain inside the original 3/4-tile Swiss distance envelope. The previously lost southern-bend point `(2973.318516,693.990765)` retains its exact original distance (`CRITICAL-BEND.json`); a guard test reproduces the held F01 omission as a failure case.

Modern generalized source geometry supplies positional evidence, not independent vertical truth. Routing adds no height term or vertical adjustment.

## Actual current terrain and remaining hold

![Unchanged-height comparison and profile](delivery/RHONE-TERRAIN-PROFILE.png)

Signed HGT regional-centre heights are sampled in full path order on unchanged `.6` terrain:

| Diagnostic | Source | Candidate |
| --- | ---: | ---: |
| Native path nodes | 35 | 35 |
| Accumulated positive centre-height rise | 4,848.88394 m | 4,438.59372 m |
| Maximum positive step | **783.28125 m** | **783.28125 m** |
| Positive steps | 16 | 16 |

The inherited edge **`(2975,693)→(2974,693)` remains 783.28125→1,566.5625 m**. Its higher node is **3,803.27 projected metres** from the frozen Swiss curve. Bank/grid sampling is a hypothesis requiring qualification; this packet does not establish its cause or repair the height field. Lower accumulated rise is a comparative diagnostic, **not physical river correctness, native flow, navigation or render qualification**.

J04 remains optional and inactive. Its residual accumulated-rise/platform-edge increases are properties of that separate candidate, not regressions introduced into current main. Nothing here promotes or stacks it.

## Checks and tests

- **24 independent native/reference consumer checks PASS**, with no producer import: exact source/payload bindings; raw TGA decoder and Pillow agreement; full-frame exact four-pixel/four-byte scope; every fixed source/ford/crossing/marker feature retained; new blue on existing land outside 3×3 marker and fixed-feature protections; whole 35-node component/endpoints; raw-page source reconstruction; complete symmetric sampled coverage; current terrain profile; explicit inherited edge; and exact raw-byte reversal to the qualified feature file.
- **16 physical checks PASS on the actual candidate in a separate local native review copy**: river/source topology, acyclic blue/cyan routing, crossing preservation, coast/water/signed-height masks, passable marker carriers and related layer consistency. These are offline map checks.
- The actual `.6` source control passes **18 runtime-map reconstruction checks plus 8 successor checks**. The new consumer reverses exactly to that control; it does not run the old receipt verifier directly on an unregistered candidate and call it a new source edition.
- **Seven guard regressions PASS**, separately from actual native evidence: real cold build with Windows relative-path semantics and the unchanged consumer; rejection of stacking, pointer input and resealed out-of-scope edits; full-frame sampling outside the old ROI; disjoint reference preservation; and the actual held F01 missing-bend counterexample.

Manifest keys use `.as_posix()` from the start. Each output must match its own exact size/hash receipt. Review PNGs are scientific illustrations; PNG encoded-byte equality across Pillow/zlib versions is not a gate. Source qualification is based on native bytes, geometry and explicit masks, not a screenshot or synthetic no-change fixture.

## Reproduce

Python 3, NumPy, Pillow, SciPy and pyproj are required. Start from the pinned hydrated `.6` baseline; the builder refuses a different/already modified source and any existing output directory.

```sh
python -B regional-maps/rhone-route-only-v1/build_candidate.py \
  --baseline-root . --output /path/to/NEW-rhone-review
python -B regional-maps/rhone-route-only-v1/qualify_candidate.py \
  --baseline-root . --delivery /path/to/NEW-rhone-review
python -B -m unittest discover -s regional-maps/rhone-route-only-v1 -p 'test_candidate.py' -v
```

The actual native diff, source-binding inventory, reference-distance arrays, profiles, actual 391-file review-copy inventory and test output are committed alongside the candidate. No installation or automatic application command is supplied.

## Handoff and stage gates

Existing Map Development remains candidate writer; existing DLVA Development `01a18d26-cb17-740a-b727-20d89fc130fb` remains sole main/integration writer. No direct chat delivery is claimed where no send tool exists. The branch/Forge evidence provides exact inputs for review.

The coordinator must review this separate route-only proposal and explicitly qualify a new amendment/manifest chain on a separate successor before any canonical acceptance. Keep it separate from the Bithynium region pilot. Retain `.6` and its qualified naming bytes as the control; never copy a cumulative F03 terrain packet onto it.

Any future native test needs an isolated source/editor copy, exact executable/config/data/campaign identity, retained control map/cache hashes and backups, and a cache generated only inside that isolated copy. Preserve existing loaded/unsaved work. No cache deletion, installed-map replacement, new executable, game launch, ZIP, main push or terrain promotion occurred here. Actual editor render, compilation, native navigation and gameplay for this candidate are **not run**.

**Geography/map-layer consistency precedes towns/ports, then faction holdings.** These source passes do not establish a geographically proper finished map or location-placement readiness. The inherited Rhône height issue, Ereğli binding, Bithynium marker offset and other regional decisions remain separate holds. No location/faction moves are finalized.
