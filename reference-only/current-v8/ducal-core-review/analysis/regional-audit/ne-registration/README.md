# Natural Earth registration for West African core review

The primary geographic vector removes the previous screenshot's unverified plot margins and equator placement. It does **not** establish 1–2-tile geographic accuracy on V8. The inherited coastline has local distortion that a single affine transformation does not reproduce closely enough.

No source game file was changed. This folder contains no CK3 asset. The land vector is public-domain Natural Earth data; its [terms](https://www.naturalearthdata.com/about/terms-of-use/) permit redistribution and modification.

## Pinned geographic source

- Official maintainer repository file: [`ne_50m_land.geojson`](https://github.com/nvkelso/natural-earth-vector/blob/693f11422f4e08d2da4566b854dda53eb7c39fb3/geojson/ne_50m_land.geojson).
- Source commit: `693f11422f4e08d2da4566b854dda53eb7c39fb3` (2020-12-13).
- SHA-256: `e874b27a51d146452be360cafb3cc50c86001074a67d534113e6534682f9826b`.
- 1,636,166 bytes, 1420 land features, explicit CRS84 longitude/latitude in degrees.
- Downloaded 2026-10-29; the commit-pinned download was independently re-fetched and matched. See `source-receipt.json`.

## Method and observed precision

`register_ne.py` rasterizes geographic polygons at 0.025 degrees, including polygon holes, then fits a six-parameter affine map from native V8 image coordinates to longitude/latitude. Land/sea agreement supplements coast distance to discourage flipped or misplaced fits. The old screenshot fit supplies only a broad optimization starting basin: the fitted objective has no screenshot coordinates or image-margin assumptions. It reads the authoritative V8 `map_regions.tga`, with image origin at top left and game y = 1519 − image y.

The fit domain is image x1790–2180, y955–1155. A distinct coastal holdout excludes **x1960–2030** from both coastline training and land/sea training. Training includes 520 native coastline pixels; the Ghana-band holdout contains 79. Native residuals are computed by projecting densified geographic coast segments back to V8 and finding the nearest point in image coordinates, rather than dividing a reference-image RMS by an arbitrary scale.

| Model | Training RMS, native tiles | Ghana holdout RMS | Ghana p95 |
| --- | ---: | ---: | ---: |
| Main affine, 0.025° | 2.07 | 6.23 | 9.49 |
| Finer reference grid, 0.0125° | 2.07 | 6.32 | 9.63 |
| Coarser reference grid, 0.05° | 2.09 | 6.08 | 9.23 |
| Local Gulf window, x1940–2180 | 1.01 | 3.05 | 4.63 |
| Axis-aligned alternative | — | 5.65 | 8.70 |

The finer grid shifts the seven core estimates only 0.18–0.26 tile from the main fit. Raster resolution therefore does not explain the holdout mismatch. The local Gulf fit improves coastline residuals but moves Ife by 7.82 tiles and Abomey by 8.60 tiles. A lower training residual alone would have concealed this spatial uncertainty.

Four additional fits leave distinct coastal sectors out. Their omitted-sector RMS values range from 3.28 to 11.47 native tiles. All point-level residuals for the main fit, including nearest model coordinates, are in `coast-residuals.csv`. `registration.json` records model parameters, residual quantiles and individual core estimates; `sensitivity.json` records resolution, local-window and model changes.

## Core results

The coordinates below are approximate reference points under the main Ghana-holdout fit. They do not identify exact medieval boundaries or fully verified historical capitals. All seven geographic coordinate inputs are those requested for this research task.

| Core | Latitude, longitude | Main image x,y | Main game x,y | Region across tested models |
| --- | --- | --- | --- | --- |
| Ile-Ife | 7.49, 4.56 | 2056.51, 1057.85 | 2057, 461 | Always `DLVA8_EA_Gold_Coast_Bight_07_Region` |
| Abomey | 7.19, 1.99 | 2027.33, 1064.19 | 2027, 455 | Always `DLVA8_EA_Gold_Coast_Bight_07_Region` |
| Old Oyo | 8.95, 4.42 | 2054.26, 1034.50 | 2054, 484 | Always `DLVA8_EA_Gold_Coast_Bight_12_Region` |
| Benin City | 6.34, 5.63 | 2069.23, 1075.68 | 2069, 443 | Ambiguous between Bight07 and Bight08 |
| Kumasi | 6.70, −1.62 | 1986.38, 1074.19 | 1986, 445 | Ambiguous between Bight07 and Bight11 |
| Kano | 12.00, 8.50 | 2099.41, 983.14 | 2099, 536 | Ambiguous between Bight03,04,06 |
| Katsina | 12.99, 7.60 | 2088.70, 967.78 | 2089, 551 | Ambiguous between Bight03 and Bight04 |

Across the ten tested variants (main, four sector holdouts, axis-aligned, coarse, fine, local Gulf and all-coast descriptive), the image-coordinate ranges are:

- **Ife:** x2055.58–2064.87, y1057.68–1064.01. Every sampled point stays in Bight07, with minimum pixel-centre clearance 5.66 tiles inside that parent.
- **Abomey:** x2026.77–2035.59, y1064.18–1069.72. Every sampled point stays in Bight07, with minimum clearance 9.22 tiles.
- **Old Oyo:** x2052.95–2065.08, y1032.98–1042.70. Every sampled point stays in Bight12, with minimum clearance 3 tiles.

This supports the narrower inference that **Ife and Abomey currently collide within the same broad V8 parent**, while Old Oyo already has a separate parent. It does not support assigning Benin, Kumasi, Kano or Katsina definitively from this coastline-only registration. A proposed split should preserve the Bight07 outer envelope and existing town/owner, be labelled a provisional geographic core division, and provide independent historical evidence before claiming a dated political frontier.

## Limits and reproducibility

Coast residuals measure mainly perpendicular disagreement. Smooth coastlines leave along-coast correspondence underconstrained, and inland points are farther from direct controls. Kano and Katsina are particularly weak extrapolations. Model ranges are sensitivity checks, not statistical confidence intervals; untested map distortions may exceed them. A modern 1:50m generalized coast is physical guidance, not an 1180 coastline or a source of political boundaries.

The preview is an annotated inspection image only: white is the fitted Natural Earth coast, red the held-out V8 Ghana coast, and yellow boxes show model sensitivity. It must never replace a source region raster.

Run with Python, NumPy, Pillow and SciPy:

```powershell
python register_ne.py
python test_sensitivity.py
```

The scripts use explicit relative paths to this project's extracted V8 baseline and local shared dependency directory. They only write diagnostics inside this folder. `register_ne.py --step 0.025` recreates the main fit deterministically with a fixed optimizer seed. The scripts retain the input GeoJSON receipt and do not download additional data or edit the V8 root.
