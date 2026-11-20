# Sion north readback and DEM footprint

Base Alpha 1.15 is commit `cd7596b9970b496ceeccb1f8bb3002aa677b1b45`, tree
`9473ba810fa02cdfc4cc487f23bca285cb4ec74d`. This is an add-only Map review.

## Receiver disposition

The MSI readback closes the pending check for the exact Cycle 15 north window.
Benni reported **25/25** exact A/V4/R12 height words and pre-resize model
matches on the positive, nonflat 5×5 window. The centre, A raw `(4925,2081)`
or R12 raw `(5061,2299)`, is encoded as little-endian float32 `db7eba44`
(1491.9642333984375). The nearest authored Sion centre is six high nodes
away. The reported receipt and declared receiver hashes are in
[MSI-READBACK.json](MSI-READBACK.json). The independent cloud replay checks
the centre word, published frame inputs, arithmetic and public DEM. The
complete private MSI receipt and height words stayed on MSI.

Retain this north reference for regional relative-relief checks. Cycle 15's
feature and archived region evidence remains applicable to its stated
receivers. Current region words, absolute geographic registration, the
south exact-rounding gate and native qualification are separate.

## Footprint at the height-grid scale

The high-node step is **3027.1081 projected metres**. On the conditional
Robinson frame, sample a square one step wide using uniform projected
midpoints. Its nominal north centre is the frozen nearest A node. The
floor square has the same size and centres on the Cycle 15 geographic floor
reference. Run 9×9 and 17×17 grids. Repeat the north grid at all nine
combinations of −0.5, 0 and +0.5 high nodes per axis. Treat this as a support
comparison on the height grid. A logical region tile spans two high-node
steps in each axis.

| Modern sampled footprint, m LN02 | 9×9 median | 17×17 median | 17×17 P10–P90 |
| --- | ---: | ---: | ---: |
| North, nominal | 1672.1 | 1658.9 | 1200.4–1969.0 |
| Floor reference | 496.7 | 496.9 | 486.1–766.9 |
| North, nine shifts | 1235.0–1931.1 | 1241.3–1917.6 | See all nine pairs in receipt |

Even the lowest tested 17×17 north P10 (1025.7 m) exceeds the floor P90
(766.9 m). The median separation across tested shifts is at least 744.4 m.
These support higher modern relief at game height-grid scale. The sampled
minimum and maximum are resolution-sensitive. This sampling is neither
the vintage raster's filter nor a physical conversion of encoded height.
The finite shifts do not bound true horizontal error. Exact target height,
historical relief, south rounding, and native behaviour remain unqualified.

The [DEM receipt](DEM-FOOTPRINT.json) pins 69 public 2 m GeoTIFFs, 14,760
distinct interpolation taps, and the 20 sample digests. No GeoTIFFs or
game assets are included.
[swissALTI3D product specification](https://www.swisstopo.admin.ch/en/height-model-swissalti3d) ·
[Swiss federal STAC collection](https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d)

## Conditional Nile Delta lookup

The pinned Robinson projection uses longitude −60°, archived radius
6371008.8 m and the archived west/north grid edge. Convert the high-grid
coordinates by the 17/20 endpoint scale, then use the exact R12→A crop.
Subtract (136,218) from raw bottom-origin R12 or (136,170) from top-origin
R12. In A, top row equals 3080 minus raw y.

| Supplied point | A continuous raw bottom | A nearest raw bottom | R12 nearest raw bottom | Current region/feature tile lookup |
| --- | --- | --- | --- | --- |
| Ashmun | (5791.869,1542.173) | (5792,1542) | (5928,1760) | (2895,771) |
| Mansura | (5783.893,1540.045) | (5784,1540) | (5920,1758) | (2891,770) |

The nearest rounding boundaries are 0.327 and 0.393 high nodes away.
At ±0.25 high nodes per axis each nominal nearest node survives. At ±0.50
each point has four possible nearest nodes. These are sensitivity checks.
A Delta-local anchor is needed to measure positional error. The
[frame receipt](FRAME-CONTROLS.json) lists the exact height and mask
windows for a read-only MSI check. It makes no marker, present ownership
or historical place-identity assignment.
[PROJ Robinson reference](https://proj.org/en/stable/operations/projections/robin.html)

## Replay

Use the existing Python environment with Pillow, pyproj 3.7.2 and PROJ 9.5.1.
Place the public receipt-pinned tiles in one or more local folders, with
basename `{item}_2m.tif`. The verifier checks tile hashes before reading
any geometry. From the exact isolated repository root, run

```sh
python -B validation/alpha115-cycle16-sion-footprint-v1/replay.py \
  --projection regional-maps/world-redraw-review/projection.json \
  --crop profiles/1180-observed/payload/data/world/maps/base/height-pair-report.json \
  --tiles /path/to/pinned/public/tiles
```

The add-only inverse removes the five review files. This proposal changes
no selected map, settlement, region, campaign, ownership or native input.
