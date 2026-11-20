# Cycle 12 registration attempt for the current A frame

The Alpha 1.11 source is `cf4fbe9a2f868e6be5e35f8459e6e2b236dbec42`,
tree `ff62bca30ba345e3e9c4094cdab2a311d72229af`. This is a bounded
authored-marker comparison. Current physical region readback and
geodetic registration to the 6801×3081 A frame remain held.

## Exact archived observations

The best available parent comparator is observed47. It carries the same
3400×1540 logical frame and the exact shared current features body
`d6964d2b…`. I also read the second archived regions body
`411617c7…` as a same-grid map comparator. The two archived regions files
have different whole-file hashes. Each has identical 5×5 region pixels
in all six windows, including the north/south negative controls. Each
window has one black settlement with adjacent ordinary host color at
the stated coordinate. The three hash-pinned crosswalks agree on all six
coordinates, labels and host colors. Crosswalk agreement alone supplies
no current-raster measurement.

| Use | Authored marker | ID | Raw logical bottom XY | Odd/odd high-grid reference |
| --- | --- | ---: | --- | --- |
| Fit | York | 14 | 2302,1168 | 4605,2337 |
| Fit | Cairo | 566 | 2893,751 | 5787,1503 |
| Fit | Salalah town | 442 | 3284,523 | 6569,1047 |
| Fit | Casas Grandes / Sky City | 1021 | 931,731 | 1863,1463 |
| Held-out | Huallaga Basin seat | 1528 | 1277,97 | 2555,195 |
| Held-out | Sion | 163 | 2462,1037 | 4925,2075 |

Salalah and Huallaga are settlement anchors here, separate from the
height-anomaly nodes. Sion contributes no fit parameter. On the archived
pair, fixed identity and fit-only constant translation both predict the
same mapping. Fit shift, maximum fit residual and maximum held-out
residual are exactly **0 high-grid nodes**. Same-region color is absent
from the mirrored marker neighborhoods. The exact shared features body
has zero raw displacement by whole-file identity. The Cairo and Sion
windows include seven and five nonblack feature pixels respectively.
These are authored features and marker evidence. A matching archived
fit does not certify current marker locations or an external geographic
transform.

## One read-only MSI input

Use the exact existing current `data/world/maps/base/map_regions.tga`,
15,708,018 bytes, SHA-256
`eed30b49f4492f9afbdf032c7d2034bc0a955d015d6fd52ec5fdbf1637c9fa14`.
This body and the exact current A HGT were absent from the cloud readset.
The current feature pin is already available. No height or full raster
transfer is needed for this panel.

```powershell
python -I -S -B read_panel.py --role current --regions PATH_REGIONS --panel-sha256 9855c4123d5e6b5a290341b5db0ff2b60f278bba6f9f09f5467221e671744ba8
```

The reader hashes the full input and returns the 5×5 raw BGR windows
around the six named coordinates and their mirrored rows. It searches
only the inner 3×3 for a unique black marker touching the exact host
color in its eight neighbors. A missing or ambiguous marker, or a
matching mirrored candidate, holds the result. It estimates translation
as the mean displacement of the four fit sites only. It reports each
residual on both axes in high-grid steps, doubling logical displacement.
Require a maximum absolute residual of **½ high-grid node on each axis**
on every fit and held-out site. A translation needed to align current
markers conflicts with the fixed features and also holds. No fitted
scale, rotation, 521-column historical crop, 85% nominal ratio or
8161×4081 Robinson frame enters the computation.

Return stdout for the two held-outs as well as the fit sites. A passing
result establishes agreement for the sampled authored marker panel only.
An independent A height/landform registration tie is still required
before selecting a Sion terrain correction. The height and native
results stay held. No asset or runtime file is written.

The archived replays use the same command with `--role observed47` or
`--role source70-map-comparator` and the matching archived regions body
pinned in [PANEL.json](PANEL.json). The source inverse removes just these
three files.
