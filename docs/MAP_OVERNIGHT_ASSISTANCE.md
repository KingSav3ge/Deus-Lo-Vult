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
