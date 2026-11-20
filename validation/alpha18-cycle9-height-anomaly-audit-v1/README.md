# Salalah and Huallaga full-R height anomaly audit

**Exact named-node readback held.** Alpha 1.8 source
`9651c1003e9d68b7ddf24361561f745c9106657c`,
tree `96d63cc5129ad796df9a1180714988b405de31a5`.
Earlier MSI evidence reports a sharp rise at Salalah and a sharp drop
at Huallaga. The original closed extrema receipt and the exact local node
words were unavailable in this workspace. The names do not establish
which raw nodes were measured or whether those were signed world extrema.
[AUDIT.json](AUDIT.json) retains the available pins and gap explicitly.

## What the bytes establish

The retained MSI report gives 8,065,079 changed nodes out of 20,953,881,
51,397 sign changes, and zero residual mismatch between full R and the
T0 decoder. These totals belong to the exact A/full-R/T0 tuple in
`AUDIT.json`. I checked the original decoder source against its recorded
hash. Full R consumes the *same raw TGA index* for each HGT word. It
adds no projection, clamp, donor lookup, resampling or row flip. This
establishes how full R was constructed. The exact A, full R, T0 and
regions bodies were absent from the bounded cloud readset, so the two
individual deltas remain unverified here. The exact shared features
body was present but supplies no height or location for these extrema.

For raw high-grid `(u,v)`, `i = 6801v+u`, the HGT byte offset is
`8+4i` and the BGR24 T0 offset is `18+3i`. Both store raw bottom-origin
rows. The displayed top row is `3080-v`. Preserve the four little-endian
bytes and the three stored BGR bytes before converting for display.
Gray `B=G=R>0` encodes `float32(R*9511.272/255)`.
Blue-only `G=R=0` encodes `float32(-3122.256*(255-B)/255)`.
For example, gray 1 yields `49321542`, gray 255 yields `179d1446`,
and blue 0 and 255 yield `192443c5` and `00000080` respectively.
These are palette fingerprints. Neither extremum has an assigned bin.
Keep signed zero and byte equality separate from decoded numeric equality.

The pinned runtime crosswalk supplies authored leads. Salalah 442 has
town (3284,523) and port (3280,521). The three Huallaga labels are 1528,
1579 and 1582, with declared towns (1277,97), (1204,120), and (1247,46).
A settlement centre or label is insufficient to locate any extremal node.
An exact regions/markers join needs the pinned current raster. None of
these authored labels supplies a latitude/longitude transform.

| Cause under review | Current conclusion | Observation that could establish it |
| --- | --- | --- |
| Projection or row error | Same-index R conversion rules out a new transform in that step. A or T0 build registration is unresolved. | Bind the A/T0 producer receipts, raw-to-source transform, pixel origin and no-data policy. Reproduce the sampled donor coordinates and compare separated anchors plus coast/basin hold-outs. Sign, screenshots, or an old crop offset cannot close this. |
| Clamping or saturation | R converts existing palette bins. An observed terminal bin would show the encoded endpoint. Its producer cause stays unresolved. | Return T0 bins over the window and the pre-quantized upstream values and masks. Bind the producer clamp/rounding parameters and branch trace. Reproduce either a clipped value or an already in-range value at the same endpoint. A floor plateau alone is ambiguous. |
| Donor mosaic or fill seam | R does no donor read. Upstream donor selection and values are unresolved. | Pin donor version and tile hashes, footprint, mask/fallback ordering, resample weights and vertical scale. Reconstruct both sides of the alleged seam and confirm that the lineage actually reaches A or T0. |

The [geography notes](../../GEOGRAPHY-SOURCES.md) describe donor and clamp
methods used by some builds. The two checked height-pair reports carry
different output hashes from A/T0. One also uses the 8161×4081 legacy
frame. They cannot certify the upstream inputs of either measured node.

## Smallest receiving step

Use the original MSI producer receipt and the existing
[Cycle 2 risk diagnostic](../alpha11-cycle2-height-risk-v1/README.md).
Its pinned CLI already reports the largest signed rise/drop as R−A
with ascending raw row-major ties. Reuse that output or rerun its
existing read-only path on the pinned A, R, regions and features when
authorized. If the producer instead names a local sample, retain that
scope. Keep the original global result separate until the label-to-node
join is supported. The older in-memory A/R comparator provides summary
counts and first-seen sign-crossing samples. Those records alone cannot
supply a global rank or named-node tie.

Complete [READBACK.schema.json](READBACK.schema.json) with the two
actual rows. It identifies the immutable input reads, original receipt,
ranking witness, raw and display coordinates, offsets, A/R words and T0
triples. Use the existing receiver or sampler for a radius-four high-grid
window at each extremum, clipped only to the grid boundary. Place samples
in raw bottom-to-top row order, x increasing. Anchor all window lengths
to the inclusive bounds. Include the exact authored incident logical
tiles and their one-tile margin, together with BGR masks and uniquely
joined crosswalk keys where known. For high coordinate `q`, incident
logical indices are `floor(q/2)` for odd q and the in-bounds pair
`q/2-1, q/2` for even q. Populate the central row from the actual node,
match it to the window and require the decoded R word to match T0 at
the same index. Record finite A/R values, the signed delta and largest
eight-neighbor step change as derived annotations. Schema validation
checks shape. Those relationships still require independent calculation.

Return bounded arrays and hash receipts. Do not transfer full rasters.
Any unverified latitude/longitude, donor, clamp, or named-location claim
stays unresolved. No map input or runtime was changed for this audit.

## Reject a proposed height batch if

- The exact parent, one-to-one storage registration, target preimages,
  changed-word allowlist, and byte-exact inverse cannot be verified.
  Reject nonfinite values, unexpected provider changes and fixture-only
  proof. Whole R is a comparison input and has no batch authority.
- It changes a land/water sign, a region/feature/marker or known route
  input, or enters a shoreline, town, port, feature or protected
  approach footprint whose effects have no separately reviewed evidence.
  Centre signs alone leave off-centre slopes and geometry unchecked.
- It worsens an eight-neighbor edge beyond the predeclared baseline
  bound, creates a new break, or has an unresolved coast/route crossing
  at Salalah or basin/river support issue at Huallaga. Check edges
  spanning the edit boundary. Keep unrelated providers and roughness
  unchanged and account for their effective routes.
- Its claimed cause or physical improvement depends on guessed
  registration, unbound donor ancestry, or unobserved native access.
  Source checks can qualify a source-only comparison. Controlled cold
  terrain observations on the exact candidate remain a separate gate.

The add-only inverse removes this directory and restores the exact Alpha
1.8 source tree. No native admission or region changes are part of it.
