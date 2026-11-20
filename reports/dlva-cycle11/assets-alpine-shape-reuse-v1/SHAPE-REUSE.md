# Upper Rhône shape check for the retained Alpine patch

Alpha 1.10 reviewed at `ac3dd9cbb512312cb07767a38311c5d502a7c149`, tree
`e9968de6e1efd9b7672aab94ce662fcd1dd0112e`. This is a reusable offline shape
check for one south–north transect near Sion. The retained patch is
`regional-maps/old-world-physical-v1` on original baseline
`61422607177de62a4ea4b076778196146d21be43`. Its 8161 × 4081 height frame
is specific to that candidate.

## Pinned DEM input and independent reference

The patch uses the z7 Mapzen Terrain Tiles Terrarium samples from
`inputs/alps-dem.npz` (1,925,707 bytes, SHA-256
`368b9f30ac217d414e0ba9e1ac70b49f411a4df5e258a3df537d49f2d12e3fc2`).
The original acquisition receipt pins 165 tile bodies across z5/z7/z8
(13,615,753 total recorded bytes) and three arrays with 176,400 sampled
nodes each. For this transect all z7 bilinear taps are inside the same
256 × 256 tile, 102,807 bytes, SHA-256
`058ac8c71951f0a01a3b22d9e74e81cb529038464912b8a4b07009dfd5d73949`.
The tile's nominal ground sampling interval is about **845–848 m**
at these latitudes. [Pinned z7 tile URL](https://s3.amazonaws.com/elevation-tiles-prod/terrarium/7/66/45.png)
· [Terrain Tiles registry](https://registry.opendata.aws/terrain-tiles/)
· [Terrarium format](https://github.com/tilezen/joerd/blob/master/docs/formats.md)

Terrarium encodes metres and identifies the horizontal grid. The tile
receipt supplies no per-point winning DEM contributor or vertical datum.
Tilezen credits EU-DEM in Europe, and GISCO describes EU-DEM's
EVRS2000/EGG08 reference. That documentation does not assign that datum
to these exact blended samples. [Tilezen attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md)
· [GISCO EU-DEM](https://ec.europa.eu/eurostat/web/gisco/geodata/digital-elevation-model/eu-dem)

For the independent check, the Swiss federal height service returned
three point responses with the requested DTM2 model. Provider
documentation identifies DTM2 as swissALTI3D. The product is a bare-earth
grid with 0.5 m or 2 m delivery spacing, 1 km² tiles, and LV95 / LN02.
The three JSON responses total 59 bytes. They do not identify the
underlying acquisition dates or interpolation for individual points.
Use within-source relative relief for this comparison. No vertical datum
conversion was applied. [Point service](https://docs.geo.admin.ch/access-data/get-point-height.html)
· [Provider DTM2 parameter documentation](https://mf-chsdi3.readthedocs.io/en/latest/services/sdiservices.html#height)
· [swissALTI3D product specification](https://www.swisstopo.admin.ch/en/height-model-swissalti3d)

The 2026-11-20 GET requests used the LV95 coordinates below as
`easting` and `northing`, with `sr=2056&elevation_model=DTM2`. The
south, floor and north response SHA-256s are, in order:
`782a493c82d94a9607beaa3c4624cefd82f95c2a8331f3f50a0419a6079d069f`,
`b82a770c478d43746fc47a4607c481793f045adfe33822f52ba4232ef4c6f563` and
`2f223cbf0fdba20be3ad43e3db93fc392d49b409ea7b4c9bd7530fa6b7ca4336`.

## Fixed footprint and result

Choose the nearest historical projected height nodes to longitude 7.35° E
at latitudes 46.120°, 46.218° and 46.320° N. Use the frozen Robinson origin
and spacing in `inputs/projection.json`, with no additional crop offset.
Transform those selected nodes to LV95 using inverse Robinson and WGS84
to EPSG:2056. This fixes three points approximately 22 km end to end.

| Position | Old top-origin image node | LV95 easting, northing | z7 metres | Encoded before → after | DTM2 metres |
| --- | --- | --- | ---: | ---: | ---: |
| South flank | 5957, 1389 | 2593797.622, 1108480.314 | 2609.2 | 2088.8 → 2610.9 | 2530.0 |
| Valley floor | 5956, 1385 | 2594580.300, 1119406.951 | 492.9 | 708.7 → 596.8 | 488.5 |
| North flank | 5954, 1381 | 2593006.010, 1130339.040 | 2356.6 | 2349.8 → 2349.8 | 2233.6 |

The encoded columns are decoded from the retained patch's original
grayscale TGA delta, with its float32 land-height rule. DTM2 gives a
south/floor relief of 2,041.5 m and a north/floor relief of 1,745.1 m.
The patch changes these contrasts from 1,380.1 / 1,641.2 to 2,014.2 /
1,753.1 encoded metres. Both flanks remain above the floor and both
contrasts move closer to the local reference. Reuse this point ordering
and the two relative-relief contrasts when reviewing a separately
registered draft for this same transect. The result covers these
three points, with no inference about unsampled slopes, exact historical
elevations, or broad DEM accuracy.

The comparison reads frozen source arrays and authored RGB values. It
does not establish how M2EX consumes or interpolates an HGT, uses a
compiled cache, renders terrain, or permits movement. These old node IDs
cannot be carried into the current height frame without a separate
coordinate registration. No native or map change is part of this handoff.
