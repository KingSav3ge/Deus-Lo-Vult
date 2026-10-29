# CK3 morphology reference audit for DLVA V8

These installed CK3 files were read as reference data. No installed CK3 file or frozen DLVA source file was changed. This folder contains metadata, hashes and an inspection script; it does not contain CK3 image or script assets.

`heightmap.png` is the useful geographic relief reference: **18432 × 9216, 16-bit grayscale**. The supplied province and river rasters are **9216 × 4608**, exactly half its width and height. This resolution relationship is consistent with a common map canvas; it does not establish a transformation into DLVA coordinates or prove cross-raster alignment at every coast.

The runtime topology is encoded differently. `heightmap.heightmap` points to a **3185 × 4061 16-bit packed atlas** and a **288 × 144 RGBA indirection table**, with 65-pixel tiles, compression levels 0–4 and horizontal wrapping disabled. Atlas tile order and lookup channels encode access to geographic height samples. Neither image should be stretched, recoloured or treated as a world map. The full geographic raster avoids the need to reverse this encoding for reference inspection. The configuration does not load `heightmap.png` directly; byte-equivalence between it and the decoded active atlas has not been established.

No coordinate reference system, geographic bounds or conversion from stored height to metres is supplied by `heightmap.heightmap` or `default.map`. A sparse 16× point sample of the geographic raster spans stored values 0–48311; those are encoding values, not measured elevations. Converting the reference to 8-bit before analysing it would discard detail. A slope in stored values per pixel is also not a physical gradient until horizontal and vertical scales are calibrated.

## Use for regional boundaries

DLVA V8 is **2762 × 1520**, includes the Americas, Greenland and Hawaii, and documents regional source-preserving transforms. Its inherited Old World land shape and scale differ from CK3's Eurasia/Africa map. A single resize or global affine transfer cannot align the two canvases faithfully.

Use the geographic heightmap as a cross-check for the shape and continuity of mountain arcs, drainage divides, valley floors and passes. Before tracing a boundary numerically:

1. Choose a small study area and independent coast capes, river mouths/junctions and other identifiable landmarks around it. Keep some landmarks out of the fit.
2. Fit a local transformation; report residual error in native DLVA tiles against the withheld landmarks, and inspect both the coast and inland drainage. A visually attractive fit alone is insufficient.
3. Compare ridge and valley continuity with V8's own height, ground-type and river layers. Do not infer a historical political frontier solely from a modern ridge or a CK3 province edge.
4. Clip any authorized internal split to the original V8 parent-region mask. Retain its outer border, original town, owner and ports. Keep the original land/sea and physical layers exact unless a separate terrain correction is explicitly being made.
5. Check cardinal connectivity, usable settlement locations and access through intended passes. A bright highland pixel does not by itself justify an impassable region or an uninhabitable wasteland.

No cross-engine control-point fit or numeric height transfer has been performed in this audit. Existing V8 height, ground, climate and feature layers remain the working terrain; CK3 adds morphological evidence rather than replacing them.

## Other supplied files

| Asset | Useful information | Limit |
|---|---|---|
| `provinces.png` + `definition.csv` | Province footprints and RGB/ID correspondence | Includes sea, rivers and wasteland; barony tessellation is much finer than the requested normal DLVA scale |
| `default.map` | Category lists, paths and topology choice | Its `positions` and `climate` paths are commented out |
| `rivers.png` | Encoded drainage features | Indexed palette categories, not grayscale height; do not use RGB interpolation |
| `climate.txt` | Winter-severity province lists | Not Köppen climate classes or a medieval habitability reconstruction |
| `adjacencies.csv` | Special crossings/connectivity | Not relief or a historical border source |
| `positions.txt` | Legacy map-object positions | Not georeferencing controls by themselves |
| `nodes.dat` | Opaque game data | Not used or executed |
| Holding files | Building/holding classes | They do not define territorial tiers |

The tier hierarchy is in `common/landed_titles`: `e_` empire, `k_` kingdom, `d_` duchy, `c_` county and `b_` barony. The audit records a small German-area sample of duchy subdivisions. For example, CK3's Bavaria entry contains 9 counties and 27 baronies; Swabia contains 7 counties and 23 baronies. The DLVA request points toward duchy-scale areas and selected important county exceptions, not one DLVA province for every CK3 barony. The installed hierarchy is a game design reference, not verified territorial history across DLVA's full timeframe.

## Reproduce

Run `inspect_ck3.py` with Python, NumPy and Pillow on the machine with these installed assets. It reads files from `D:\SteamLibrary\steamapps\common\Crusader Kings III\game`, saves `ck3-reference-audit.json` beside itself, and exports no source pixels. The JSON includes SHA256 receipts, PNG header details, categorical roles, configuration values, registration limitations and a small tier sample. Original installed assets are only opened for reading.

## Concrete V8 morphology previews

`inspect_v8_morphology.py` generates three analysis previews from the pinned DLVA V8 layers only: `v8-world-morphology-preview.png`, `v8-central_europe-morphology-preview.png` and `v8-africa-morphology-preview.png`. The regional comparisons show the same terrain without and with original region edges. Blue/cyan source feature pixels are highlighted as drainage; other categorical feature colours are not interpreted. These labelled previews are not installable region rasters. They contain no CK3 pixels.

Height and ground maps have **5525 × 3041** nodes. Region/feature maps have **2762 × 1520** tiles. The analysis samples height/ground nodes at `[1::2, 1::2]`, the tile centres, before any display resizing. TGA readers normalize storage origin; all report bounding boxes use top-left image coordinates. Land grayscale intensity is used for relative relief; blue-only water depth encoding must not be interpreted as land height. A small number of coast/boundary land centres have non-grayscale values and are explicitly counted.

The previews expose a material limitation for border planning: **a sharp horizontal height join at native image row 954**, across the African study window `x=1820..2639`. Across continuous-land neighbour pairs, its mean absolute red-channel height step is **23.77** stored intensity units. The next strongest row in the inspected 801–1051 window averages **2.85** units. This exact horizontal step is an inherited source-layer discontinuity, not an escarpment. The last blue/cyan drainage pixel in the African study window lies on row **953**; there are **zero** such pixels on rows 954–1449. The added southern terrain has relative relief but lacks a source river network in that window. A watershed solver or ridge-following partition must not follow that join, and proposed Congo/Niger/southern-African river boundaries cannot be evidenced by the absent feature pixels.

`v8-morphology-audit.json` records these measurements and all input hashes. Its windows are rectangular study crops, not continent or HRE political masks. The Africa crop includes parts of neighbouring Mediterranean/Arabian land. At native tile centres:

| Study window | Land tiles | Land height R median / 90th percentile | Flat 3×3 interior land centres |
|---|---:|---:|---:|
| Entire V8 | 1,478,706 | 14 / 50 | 21.90% |
| Central Europe crop | 38,099 | 15 / 55 | 2.65% |
| Africa crop | 441,940 | 23 / 45 | 14.91% |

Here, “flat” means identical height-R values across a 3×3 all-land neighbourhood. It does not distinguish a genuine plain from quantized/coarse terrain, a plateau, ice or a scaffold; it is never a habitability test. The largest connected flat interior patch has stored height 75 and 51,963 tiles in the Greenland area. Other large constant patches are listed for review. Do not split preserved wasteland merely to add detail.

The V8 view resolves the broad Alpine arc and central European upland/basin contrast. Its African relief includes the Atlas and eastern highland belt. These broad structures are also identifiable in the user's geographic CK3 height reference, so CK3 is useful as a qualitative cross-check of mountain-arc and valley organization. This is visual agreement at a broad scale; it does not validate coincident ridgelines, individual passes, elevation units or exact historical frontiers. The source city's displayed name/position is also inherited data rather than an independent geographic control point.

`v8-region-morphology.csv` gives per-active-colour height ranges/quantiles, flat-neighbourhood proportions and blue/cyan feature counts. It excludes city/port marker pixels from each region's colour footprint. These metrics help identify which source provinces already span a ridge or lack resolved drainage; they are not a rule for adding regions. Duchy-scale political cores and the selected important counties still require dated territorial evidence.
