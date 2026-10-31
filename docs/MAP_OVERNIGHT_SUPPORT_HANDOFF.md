# DLVA overnight map support — final handoff

Qualified source: **main `61422607177de62a4ea4b076778196146d21be43`**, Source
Edition 2026.10.30.3. Support branch: `dlva/map/current-baseline-audit`, draft
[PR 10](https://github.com/KingSav3ge/Deus-Lo-Vult/pull/10). Benni owns raster
implementation in **Refine Old World geography**, chat
`01a18f8d-6d2b-7664-b880-492f047c30c6` on durable. Shared Forge records and exact
Git commits carry this handoff; no direct chat receipt is asserted.

## Independently reviewed alternatives

| Candidate | Pinned owner delivery | Review outcome | Remaining qualification |
| --- | --- | --- | --- |
| Full C07/F03 | `04512361846409e3e5422bec36420b6648e4de4d` | C07 source correction verified; combined fresh consumer 19 checks; 1,817 exact nonworsening Rhône reference pairs | Chur/Upper Rhône native access/rendering holds; all runtime gates |
| H05 five-region fallback | `81e6be48f8de5d81bd559f2d8967cc2d51ee75c7` (review tree `ff2cde5`) | Cold replay 13, fresh consumer 16, support scope 11 and physical 16 pass; qualified Chur/Rhône controls retained | Two Iberian profile maxima increase; preserved as an immutable alternative |
| J04 four-region fallback | `017f585085ce465d80041c6aaa63f300790ee0c2` | Cold replay 14, fresh consumer 18, support scope 11 and physical 16 pass; four exact J-chain reversals then original 18+8 proofs | No diagnostic maximum-step regressions, but total-rise/native interpretation and runtime gates remain open |

All are **unpromoted source-review candidates**; none is a playable release.
J04 cold-rebuilds only Pyrenees, Balkans, Carpathians and Britain, withholding the
original Alpine/Iberian passes and all Rhône feature edits. It changes 146,232
height and 183,649 roughness nodes, with all other 388 native files exact. Original
features, all 2,469 protected footprints, region/crosswalk/contracts, 625 ports and
547 owners remain exact. The excluded Carpathian node retains qualified baseline
RGB/HGT bits. Four named Chur/Rhône/Iberian worst-edge windows remain exact.

J04's fresh native-byte consumer checks all 33,305,041 signed height values against
independent exact-decimal quantization tables, compares TGA/HGT changed-node masks,
and independently traces all native feature components. Of 519 components, 158
have a unique water-adjacent terminal and 361 are excluded from oriented profiles.
**None of the 158 profiles has an increased maximum positive centre step.**
Five owner profile-gate tests and five new support profile tests pass.

## What the independent Iberian checks establish

`tools/audit_unique_exit_river_profiles.py` separately traces unchanged cardinal
blue/cyan/white trees from the inherited white cartographic anchor to the unique
water-adjacent terminal. It excludes off-path branches, rejects cycles/multiple
sources/ambiguous exits, and samples native region-centre HGT values. Green army
crossings are excluded from this river graph. It reports maxima, accumulated
positive rise and individual samples with exact input hashes.

| Anchor, region image coordinates | Qualified maximum rise | H05 | J04 |
| --- | ---: | ---: | ---: |
| 2806,758 — 151 sampled path nodes | 298.392845 | 559.486633 | 298.392845 |
| 2835,780 — 149 sampled path nodes | 149.196442 | 447.589355 | 149.196442 |

J04 restores these **maxima**, not every sampled height. Accumulated positive rises
still change **3543.414974 → 3804.508724** and **2200.647232 → 2237.946365**.
These are encoded-height diagnostics, not surveyed channel profiles, observed
flow, historical hydrology or game movement results. Do not incise terrain or
move a feature merely to force these statistics downward.

```sh
python -B tools/audit_unique_exit_river_profiles.py \
  --source /path/to/preserved/qualified/source \
  --candidate /path/to/independently/extracted/J04 \
  --anchor 2806 758 --anchor 2835 780
```

## Source-quality issue and evidence

The Carpathian spike was independently localized to a pinned raw zoom-7 pixel
(3804 m surrounded by 229–268 m), reproduced from three public tiles, and bounded
to one sampled native node/no roughness centres. Benni's explicit C07 exclusion
restores exact qualified baseline bytes rather than fitting held-out data; this
bounded source-correction review is closed in Forge. The exclusion remains in
J04 and its overlap policy. Provider processing cause and surveyed truth remain
unknown. Earlier reports remain historical evidence rather than being relabelled.

Review receipts and actual executed outputs:

- [C07/F03 review](../reports/map-audit-support/review-0451236/REVIEW.json)
- [H05 review](../reports/map-audit-support/review-H05/REVIEW.json)
- [J04 review](../reports/map-audit-support/review-J04/REVIEW.json)
- [Detailed audit history/reproduction](MAP_OVERNIGHT_ASSISTANCE.md)

J04 manifest SHA-256:
`f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299`.
Its full packet SHA-256:
`8fb4d6ffa3e9791060d283216afe5097f4bdbfaab1fba110f024f640f3d8e707`.
The packet was hydrated from LFS before testing, freshly verified and extracted.

## Exact next steps and scope boundary

Select one exact candidate in a separately authorized coordination task. A full
packet applies once only to qualified main6142260 in a fresh review tree. Never
stack C06/C07/F03/full/H05/J04 cumulative packets or mix their incremental chains.
Preserve immutable alternatives and withheld experiments. Refresh canonical
manifests/receipts and validate the integrated archive/fresh extraction before
any release qualification; this support branch's extra audit files are unpackaged.

An intended Windows operator still needs exact installed source/executable/config/
cache identities and fresh native logs, then separately controlled map/editor,
rendering/access, movement/ports/crossings, campaign, battle, end-turn and
save/reload tests. The predecessor Castile crash remains unverified. Portable
source passes do not close any of these gates or establish that earlier control
terrain is playable.

The six-pass overnight support scope ends with this handoff; no new automation,
chat or extension is configured. Benni's separate authorized work may continue.
Published native source/current ZIP, owner packets and installed maps/caches were
not changed by support; no merge, deployment or game launch occurred. PR11's
previous metadata approval denial and the separate Library authentication failure
were not retried or bypassed. Main and all native gates remain unchanged.
