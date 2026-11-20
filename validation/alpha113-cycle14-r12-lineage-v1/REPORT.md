# R12 archival lineage and Sion node ambiguity

Alpha 1.13 `bc7246a7723b2ba4f66bd900deb4b0bc23b948e9`, tree
`1d3cecc8bd3db01c509c3350668ded3a43140925`. This review advances the
archival lineage. The exact Sion node choice and any terrain correction
are held. Native status is `NOT_RUN`.

## Verified archival join

The Greenland recipe pins the archived baseline CURRENT-BUILD at
`360160bbdc9c48aa73097cfe93f8bc1fd3bacc6e1c433046ceba58de1dfd96a8`.
The independent elevation audit names that same baseline and its
`b2db66a8…` HGT as the preimage of `4f20d044…`. The recipe's projection
pin `91930c44…` matches both copies of the frozen Robinson grid exactly,
including the 8161×4081 node frame and the existing cropped origin.
The local qualification pins the same output HGT. The generic audit
reports zero height changes outside the approved bounds and zero sign
changes. It failed old-platform preservation, with 161 changed
platform nodes. That failure remains part of the lineage record.

The MSI reports independently rehashed `4f20d044…` and R12
`cca24fa5…`. Sampling the pre-resize raster at
`(20*x/17,20*y/17)`, with same-sign bilinear sampling and code
quantization, strongly favors endpoint-aligned zero shift on the
reported common support:

| Reported sampling scope | Zero shift | Best tested alternative |
| --- | ---: | ---: |
| First disjoint holdout | 28,445 / 28,461 | 11,190 / 28,461 at ±1 |
| Discovery, same-sign | 82,470 / 82,483 | — |
| Third disjoint global residue, (7,9) mod 17 | 28,961 / 28,970 | 27,391 / 28,970 in the axial ±0.025 family; 26,292 / 28,970 in the axial/diagonal ±0.05 family |
| Three overlapping 21×21 Sion windows | 433 / 437 each | 394, 393, and 398 out of 437, respectively, at tested nonzero offsets |

[Machine-readable evidence](EVIDENCE.json) pins both reported MSI
receipts and the sensitivity script. The raw MSI bodies and receipt
contents were not rerun or read in this workspace. The three local
windows overlap and do not supply independent replicates. These match
counts establish empirical support for the tested axes and zero-shift
model. They give no continuous residual bound, local distortion bound
or proof of every cell in the R12 stream.

## One crop, with the axes reconciled

Both old node intervals scale exactly: 8160 × 17/20 = 6936 and
4080 × 17/20 = 3468. For old top-origin node `(u,v)`, the supported
R12 top-origin hypothesis is `(17u/20,17v/20)`. The exact R12-to-V4
crop reverses by adding `(136,170)` in top-origin coordinates or
`(136,218)` in bottom-origin coordinates. The Y offsets reconcile
because `3468 − 170 − 3080 = 218`. Assuming that model, the current
A-frame bottom-origin position is `(17u/20 − 136, 3250 − 17v/20)`.
The older 521-column crop is already in the projection origin.
The reported A–V4 delta has 16 components on the same frame. Coordinate
continuity does not imply unchanged height at a node. Yr Wyddfa
`(4538,2309)` is excluded as an unchanged control.

## Sion ground points

The three LV95 rows are the independent Swiss DTM2 ground observations,
with their original Robinson nodes. The settlement marker plays no
part. Apply the transform above and choose the nearest high-grid node.
Each row gives the **strict signed offset interval** in R12 high nodes
that keeps the zero-shift selection. At a boundary both adjacent nodes
are possible.

| DTM2 point | Nominal A raw XY | Signed X interval | Signed Y interval |
| --- | --- | --- | --- |
| South flank | (4927,2069) | (−0.95, +0.05) | (−0.85, +0.15) |
| Valley floor | (4927,2073) | (−0.10, +0.90) | (−0.25, +0.75) |
| North flank | (4925,2076) | (−0.40, +0.60) | (−0.65, +0.35) |

The common translation that preserves all three nodes lies strictly
inside X **(−0.10,+0.05)** and Y **(−0.25,+0.15)**. To reproduce the
sensitivity test for axis coordinate `q) and assumed per-axis error
`r`, enumerate each integer node from `ceil(q − r − ½)` through
`floor(q + r + ½)`, inclusive. Take the Cartesian product and
subtract the bottom-origin crop once. At ±0.05 only the south flank
has two candidates, (4927,2069) and (4928,2069). At ±0.50 each ground
point has four possible cells. These are hypothetical sensitivity
radii. Neither represents a measured bound. The JSON includes the
candidate sets, exact byte offsets, and outward-rounded cell envelopes
in the inherited Robinson plane.

To clear the south rounding boundary, tie the exact R12 exporter to the
projected origin and endpoint convention, or bound the continuous
local registration residual independently on the exact R12 stream.
A sub-node replay used for that purpose needs fixed support on both
axes, declared quantization and an explicit residual bound, including
the uncertainty between tested offsets. Modern DTM2 measures the
reference landform. A vintage height correction and its physical/native
behavior remain separately unqualified.

The add-only inverse removes these two evidence files. Neither file
stages or writes native data.
