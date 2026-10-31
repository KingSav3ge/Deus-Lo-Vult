# Overnight map audit assistance

Ian confirmed that Benni's map work is the existing **Refine Old World geography**
chat, `01a18f8d-6d2b-7664-b880-492f047c30c6` on durable. This chat supports its
physical-map work with independent audits. Benni retains the raster implementation
on `dlva/map/old-world-physical-pass-1`. The support branch is
`dlva/map/current-baseline-audit`; do not introduce competing raster edits.

## Current source and review target

Support source: combined `main` at
`61422607177de62a4ea4b076778196146d21be43`, Source Edition 2026.10.30.3.
The support branch retains the earlier installed-map identity tool and incorporates
this current main without changing its native data. Read the latest remote refs
and work orders before each pass. Benni's in-progress Alpine pilot and reported
higher-zoom comparisons are pending independent review; no candidate branch was
published when this support audit began.

## Elevation candidate audit

Preserve a separately hydrated, qualified baseline. When a candidate checkout is
available, run from this support checkout:

```sh
python -B tools/audit_elevation_candidate.py \
  --baseline /path/to/qualified/baseline \
  --candidate /path/to/candidate \
  --node-bounds X0 Y0 X1 Y1 > /path/to/new/elevation-review.json
```

Bounds are explicitly approved **inclusive image/node coordinates** in the height
TGA grid (8161 × 4081 on this source), not region tiles, longitude/latitude or
game-y coordinates. Establish them from the candidate proposal; do not expand them
to hide a failing change. The audit writes only stdout and exits 0 on its scoped
PASS, 1 for a failed check or invalid input.

It first verifies the baseline's chained map proof and all native manifest bytes,
then inventories the entire candidate native tree. Only the two height files and
roughness are permitted to differ. It separately freezes the region PNG, crosswalk
and physical/count contracts. It reports exact before/after file hashes, height
node count and bounding box, out-of-area changes, existing water changes,
land/water conversions and signed HGT/TGA decode agreement. A no-change candidate
fails the change-present check.

This is one review component. Independently review roughness extent/values,
physical access and marker-platform invariants, town/port/river-crossing heights,
source licensing/projection/sampling and error comparisons, seams, complete
reversible receipts, package metadata, and a future cache plan. The existing
`tools/audit_physical_refinement.py` supplies physical checks; old exact-successor
verifiers must not be weakened to make an undeclared candidate pass. No audit
result proves native compilation or gameplay. Installed controls and caches remain
untouched.

## Evidence and overnight continuation

Six synthetic-grid tests cover bounded height edits, out-of-area changes,
water/classification changes, HGT orientation/corruption, unchanged input and
invalid shapes/bounds. Four installed-map inventory tests are also retained.
A full-size baseline-as-candidate control returns FAIL only for
`height_change_present=false`; all other checks pass. It is deliberately not a
real candidate review. External control evidence is at
`/workspace/scratch/dlva-elevation-NOCHANGE-control.json` in the originating
workspace; preserve real candidate outputs separately.

The six hourly overnight follow-up passes are configured from 23:30 through
04:30 America/Halifax, starting October 30. Each run should review new map work,
make an actionable supporting improvement when available, update this support PR
and Forge evidence, and notify only substantive progress or blockers. Do not
create more automations. Direct cross-chat message tools were unavailable during
setup; the Forge board and this PR provide a portable handoff, not proof that
Benni has read it.

The consolidated `verify_current.py --archive` run on the support branch passed
25/27 top-level checks. Its two failures are `current_payload_inventory_exact`
and `every_archive_member_matches_current_checkout`: the seven added support
files are absent from the preserved published inventory/ZIP. A separate inventory
comparison found no missing or changed existing payload members. Do not report
this branch as a qualified combined release. Packaging remains a later coordinator
step; the original archive and integrity receipts are preserved.

## Independent review of delivery 75eecff — candidate 05

Benni's cumulative Alps/Pyrenees/Balkans/Carpathians/Iberia packet is now available
in PR 11 at `75eecff72de819d73752ce0e0f5f2a485b735be9`. The independent
[review receipt](../reports/map-audit-support/review-75eecff/REVIEW.json) pins its
manifest, packet and review-tool hashes. Candidate 04 and 05 archives passed CRC,
exact member-set, length and hash checks before extraction into separate copied
source trees. Published native bytes remain untouched.

The authored sequence verifier was rerun on actual extracted candidate 05 with
its exact candidate-04 parent: **13/13** checks pass, including all **16** physical
checks, full native reproduction and ordered reversal through all five increments
to the exact baseline, then the original **18+8** map/source-marker proofs.
Recomputed Iberian mean difference from the committed zoom-8 array is
54.4383 → 15.8415 m over 71,799 interior nodes. Raw public tiles were not downloaded
again in this review. Provider-hierarchy agreement does not establish independent
surveyed or historical accuracy.

The separate support auditor passes **11/11** checks on the cumulative packet:
212,126 changed height nodes, 258,262 changed roughness pixels, zero out-of-window
changes, zero changed existing water nodes or land/water conversions, exact signed
HGT/TGA decode and unchanged platform heights at all **2,469** marker tiles
(1,844 towns + 625 ports). All other 388 native files and the crosswalk/contracts/
region PNG remain exact. Nine elevation-support regressions, four installed-map
regressions, nine Alpine and fifteen sequence/coast/registration regressions pass.

The CLI now accepts repeated `--node-bounds` for an explicit union, so unrelated
space between refinement windows is not silently approved. For this exact
cumulative candidate, convert its five half-open recipe boxes to inclusive bounds:

```sh
python -B tools/audit_elevation_candidate.py \
  --baseline /path/to/preserved/6142260-source \
  --candidate /path/to/extracted/candidate05 \
  --node-bounds 5740 1270 6369 1549 \
  --node-bounds 5636 1438 5937 1595 \
  --node-bounds 6126 1378 6839 1821 \
  --node-bounds 6152 1196 6651 1491 \
  --node-bounds 5400 1480 5995 1821
```

Changed roughness must also remain within that union and use grayscale 0–47.
The auditor independently checks the entire 3×3 physical-node town/port platforms.
The initial single-box/no-change report above is historical evidence of the first
version; the new report records the expanded checks. These source checks support
continued review, not promotion or a native runtime pass. Visual seam quality,
roughness gameplay effects, independent accuracy, coordinator integration and
Windows cache/game gates remain open.

## Candidate 06 review: structural pass, Carpathian apron issue

Delivery `b3cdae8ecab3286646d4af6c2730234249730cc6` adds the British Isles as
increment 06. Its packet CRC, member set, lengths and hashes pass. Fresh extraction
and replay against exact candidate 05 passes 13 sequence and 16 physical checks,
all six ordered reversals and original 18+8 proofs. The independent support audit
passes 11 checks using the same five windows above plus inclusive British bounds
`5162 786 5793 1289`: 237,209 changed height nodes, 293,581 roughness pixels,
zero out-of-window/water/classification/encoding/palette errors, all 2,469 marker
platforms unchanged, and all other 388 native files exact. Eighteen owner sequence
regressions pass. [Pinned review evidence](../reports/map-audit-support/review-b3cdae8/REVIEW.json).

New boundary diagnostics found an actionable inherited **Carpathian transition
apron outlier**, even though the structural checks pass. At image/node
`(6278,1228)` (approximately 19.22685° E, 50.10942° N in the pinned projection),
baseline HGT is **223.7946**, cumulative candidate HGT **1678.4597**, held-out
zoom-8 sample **232.8306**, and zoom-7 sample **2098.5833**. The maximum
absolute reference error over all 31,401 changed Carpathian nodes rises from
**606.08 to 1445.63** encoded-height units, while the mean improves
73.08 → 19.46. The existing headline quality metric measures only fully refined
interior nodes, excluding this transition-apron point. This is a quality-review
blocker for promotion, not a native-format failure or proof of a surveyed height.

Benni should inspect/replay the relevant raw tile samples and the transition recipe,
explain the isolated fine/held-out mismatch, and select any correction explicitly.
Do not silently clamp a height, fit output to held-out data, mutate the frozen
packet, or claim the whole Carpathian improvement fails. Return a reversible
successor and checks if a change is justified. No raster change was made here.

Two read-only diagnostic tools now cover the omitted review area:

```sh
python -B tools/audit_height_seams.py --before /path/to/parent/map_heights.hgt \
  --after /path/to/candidate/map_heights.hgt
python -B tools/audit_reference_outliers.py --delta /path/to/native-delta.npz \
  --reference /path/to/inputs/dem.npz --terrain /path/to/descr_terrain.txt
```

The first reports changed/unchanged land-edge step distributions and the worst
increases with exact node coordinates/input hashes. Quantization can create such
boundaries inside refined terrain; these are **not automatically window seams or
artifacts**. The British maximum increase (~484.89 units at node 5396,901) has much
closer source/held-out agreement than the Carpathian point, so height steps alone
cannot judge correctness. Visual inspection of the supplied British comparison
shows increased Scottish/Welsh relief and the retained water/coast representation;
that preview cannot certify local seams or movement.

The second diagnostic measures reference errors over **every changed node**,
including aprons, and lists worst regressions. British all-changed mean error
improves 64.14 → 14.49 and maximum error 612.79 → 399.42. Both tools reject
nonfinite/shape-invalid inputs, retain same-provider limitations and make no
runtime pass claim. Seven new diagnostics regressions and the existing nine
elevation tests pass. Raw provider tiles were not fetched again in this review.

Forge reports an earlier automatic-approval denial of Benni's PR11 metadata update.
This support work does not retry that action or change PR11. Evidence and code
updates remain on the authorized support PR10. Native promotion, archive refresh,
installation and cache/game execution remain outstanding.

## Targeted raw-source replay of the Carpathian point

A new independent scalar sampler fetched **three** public tiles, verified exact
receipt lengths/SHA-256 and RGB dimensions, then replayed node `(6278,1228)` at
zooms 5, 7 and 8. All three float32 samples reproduce the frozen numerical arrays
**exactly**. [Raw-point receipt and corner contributions](../reports/map-audit-support/carpathian-source-point/raw-point-replay.json).
This is targeted point reproduction; full-window tile replay is not claimed.

The high zoom-7 sample is localized to tile `terrarium/7/70/43.png`, pixel
`(214,89)` (world source pixel `18134,11097`): RGB `(142,220,0)` decodes to
**3,804 m**. Its bilinear weight at the map node is **0.52266305**. The 3×3 decoded
source neighbourhood is:

```text
235   230   229
231  3804   233
234   231   268
```

The four zoom-7 corners decode to 231, 3804, 234, 231 m, producing 2098.5833 m.
The zoom-8 corners are 234, 231, 230, 235 m, producing 232.8306 m. The coarse
zoom-5 sample is 241.4514 m. This confirms an isolated high value in the pinned
zoom-7 source bytes at this point; the mismatch is reproduced before game encoding
and does not arise from the candidate TGA/HGT representation. It does not establish
which provider processing step caused that source value, or independently survey
the true terrain height. Candidate HGT remains the previously reviewed 1678.4597.

Benni's next source-quality decision can now be bounded to this documented raw
source anomaly and its influence footprint. Preserve raw tiles, archived samples,
deltas and packets. Review a documented source-quality policy and reversible
successor if justified; do not silently patch a frozen tile, clamp a native height,
or fit the output to the held-out zoom-8 field. Source replay, scientific accuracy,
source-policy acceptance and native runtime qualification remain distinct.

Reproduce from the support branch with a task-specific public cache and `pyproj`:

```sh
python -B tools/replay_terrain_point.py \
  --receipt /path/to/owner/regional-maps/old-world-physical-sequence/increments/04-carpathians/inputs/sources.json \
  --projection /path/to/owner/regional-maps/old-world-physical-v1/inputs/projection.json \
  --cache /path/to/public-tile-cache --node 6278 1228
```

The tool writes only its verified public cache and stdout; it rejects tile drift,
unsafe paths, unpinned public URLs, changed projection/reference fingerprints and
unsupported acquisition arithmetic. Four new regressions cover signed fractional
Terrarium decoding, four-tile corner interpolation, pixel-centre weights, cached
hash mismatch and unsafe source paths. The seven previous seam/reference diagnostics
regressions also pass. No native, packet, default overlay, install/cache, main or
PR11 change occurred; source review remains open in Forge.

## Source-spike influence footprint across all six acquisitions

The [pinned footprint report](../reports/map-audit-support/carpathian-source-point/influence-footprint.json)
traces raw zoom-7 world pixel `(18134,11097)` through **all six** frozen acquisition
windows, using each recorded projection/arithmetic and verified array hashes.
Exactly one sampled physical node has positive bilinear weight: Carpathian
`(6278,1228)`, coefficient **0.522663051595803**. Alps, Pyrenees, Balkans, Iberia
and British acquisition windows have zero contributing samples for this pixel.
The British original-pre-crop arithmetic is handled explicitly and its frame
identity checked, rather than silently substituted with cropped-origin arithmetic.

There are **zero affected odd/odd region-centre samples** across those windows.
The documented roughness recipe consumes `[1::2,1::2]` physical-node samples at
region centres, so this particular raw source pixel has no direct sampled input
to that roughness field. This bounds the specific anomaly's sampled influence;
it is not a correction policy, a guarantee about arbitrary source pixels or a
claim to have sampled every native node outside the six declared windows.
The report also pins both original and cumulative-06 HGT hashes and records a
read-only 5×5 neighbourhood around the affected node, retaining the exact
223.7946 → 1678.4597 encoded-height observation.

`tools/audit_source_pixel_footprint.py` implements the compact bilinear-support
trace. Reproduce for each increment's pinned receipt, for example:

```sh
python -B tools/audit_source_pixel_footprint.py \
  --receipt /path/to/owner/regional-maps/old-world-physical-sequence/increments/04-carpathians/inputs/sources.json \
  --projection /path/to/owner/regional-maps/old-world-physical-v1/inputs/projection.json \
  --zoom 7 --source-pixel 18134 11097
```

The frozen Alpine receipt uses `alps-dem.npz`; successor receipts use `dem.npz`.
Both layouts are supported. `pyproj` is an optional diagnostic dependency, as in
the source replay tools; core regression tests exercise the bilinear support
without that dependency. Four tests cover support-centre/zero-weight boundaries,
two-axis coefficients, agreement with independent scalar corner weights and
nonfinite/shape rejection. No tile, reference array, candidate raster or packet is
written. Benni still chooses any documented reversible source-policy successor.
