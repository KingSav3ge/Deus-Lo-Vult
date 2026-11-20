# Independent Sion north-relief control

Alpha 1.14 source `a75606ad37b6bacf5382d691c06d0d5a9691d5fb`, tree
`2b2ea2e9473003699ca5ab83058390ebf110feec`. This review freezes one
north-control replacement and its public terrain evidence. South-flank
rounding and all native testing remain held.

## Selection before height readback

The retired north point fell inside the authored 3×3 plateau centred at
R12 (5061,2293) / A (4925,2075). The MSI readback reports nine identical
words `2482ac44` and four mixed-stencil replay residuals. The plateau
supports an authored-intervention screen. It supplies no natural relief
measurement or authoring chronology.

I preserved the failed first prospect at LV95 (2596000,1142000).
Its wider review halo touches three blue pixels in the exact shared
features raster at logical y1038. The alternate was therefore selected
by a new geometry-only preregistration before obtaining its DEM or MSI
heights. Of 48 fixed kilometre-lattice points to the north, two met
the geometric and archive guards. The nearest was **LV95
(2598000,1146000)**, the only alternate sent for confirmation. The exact
selection and geographic sample positions are in [PREREGISTRATION.json](PREREGISTRATION.json).

Under the supported 17/20 endpoint model and the one R12-to-V4 crop,
the alternate is at conditional A (4925.071123,2081.020941), nearest
A (4925,2081) / R12 (5061,2299). Its tightest nearest-cell margin is
**0.428877 high-grid nodes**. An assumed ±0.25 per-axis displacement
retains one nearest node. An assumed ±0.50 permits four nodes and all
bilinear stencils stay within A x4924–4926/y2080–2082. These radii
describe sensitivity. They are not measured positional error bounds.
The 5×5 review ring extends to A x4923–4927/y2079–2083. Its first row
is three high-grid steps north of the plateau's last row. The exact
shared features are black in all nine incident logical tiles. Both
archived region rasters show ordinary Sion color in those tiles.

## Independent primary relief evidence

I used the Federal Office of Topography's issued **2 m swissALTI3D**
GeoTIFF tiles. Each of the 15 used tiles matched the provider SHA-256
multihash. I verified LV95 and the grid geometry and used the four
pixel-centre taps around each point, crossing tile boundaries where
needed. Request metadata, tile identities, tap values, and bilinear
results are in [DEM-EVIDENCE.json](DEM-EVIDENCE.json). No provider
raster bodies are included.

The fixed centre is **1899.4506 m LN02**. The nine fixed samples
across the conditional ±0.50 high-grid window range from **1108.1227
to 2236.0358 m** after bilinear interpolation. Even the lowest 2 m tap
is above the largest tap for the earlier valley-floor coordinate,
which independently interpolates to **488.4521 m** on the same
product. This verifies sampled north-over-floor relief without
assuming interpolation weights other than nonnegative weights on
those four taps. These are point stencils, so unsampled terrain in
the broader box remains unmeasured. Native encoded heights and
historical relief have their own qualification.
[swissALTI3D product specification](https://www.swisstopo.admin.ch/en/height-model-swissalti3d) · [Official STAC collection](https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d)

## Receiver and remaining gates

The exact readback request freezes R12 x5059–5063/y2297–2301,
A x4923–4927/y2079–2083, and current regions logical x2461–2463/y1039–1041.
The readback needs finite distinct heights, exact A/R12 spatial
correspondence, and no platform, authored features, unexpected A–V4
edit, or replay residual within the review ring. See
[CONTROL-EVIDENCE.json](CONTROL-EVIDENCE.json) for the recorded
receiver disposition. The south rounding and native gates are
independent of this control.

The add-only inverse removes the four evidence files. This packet
contains no native, ownership or scenario edit.
