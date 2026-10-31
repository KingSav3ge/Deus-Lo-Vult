# Joint feature and terrain review

This read-only review evaluates exact candidate 06 after the six regional terrain increments. [audit_feature_support.py](../audit_feature_support.py) pins the original method archive and its **cropped V3** sparse-feature ledger, verifies the entire candidate inventory, and reads the signed, bottom-up HGT in the current frame. The cropped ledger is already in current coordinates; do not subtract 521 columns again.

[Candidate-06 support](candidate06-support.json) passes six preservation checks. All **11 volcano and 65 cliff pixels** exactly match the archived retained targets, lie on positive native land, and avoid protected map objects. All **1,844 town and 625 port 3×3 physical-node footprints** preserve their exact heights. These include existing town platforms and port terrain; the test does not assert that port terrain is flat. The accepted river-source repair remains intact, and no native feature or political layer changes.

The original cliff rule is provisional: land-only 5×5 regional relief of at least **150 m within two tiles of water**, or **400 m inland**. It is not evidence of a surveyed vertical face or medieval passability. All 65 targets meet that rule in the archived raw source. Only 55 meet it in the baseline encoded heights, and 55 in candidate 06. Two individual threshold outcomes change:

| Image coordinate | Baseline encoded relief | Candidate encoded relief | Raw zoom 7 | Held-out raw zoom 8 |
| --- | ---: | ---: | ---: | ---: |
| `[3129,740]` | 186.50 m | 149.20 m | 179.13 m | 208.80 m |
| `[3134,742]` | 149.20 m | 186.50 m | 225.74 m | 236.03 m |

Both locations still meet the source rule in the finer raw terrain fields. Encoded quantization and the protected coastal transition explain why the encoded threshold can differ. The feature pixels are therefore retained; the review does not delete or relocate a cliff merely because one encoded measurement lies 0.80 m below a provisional threshold. [Study evidence](coastal-feature-study.json) records the exact measurements.

The Vesuvius marker retains coarse encoded height because of the two fixed coastal node bands, while Etna's encoded height improves **2,237.95 → 2,797.43 m** at its existing marker. These are heights at distinct native grid points, not summit-height claims. A local one-band coastal-height experiment at `7bf3a4c12718decc1d42c6aa86e79d34a21619da` is **quarantined** on `dlva/map/coastal-height-trial-7bf3a4c`; its numerical improvement does not authorize weakening the original two-band guard. It is not part of the active terrain or feature sequence. Its frozen packet and evidence remain archival, and the active height builder rejects an exception spec or parent chain containing one.

Preserving a footprint does not prove native access. Of the 2,469 protected footprints, **208** have a changed maximum adjacent land-node edge step: **150 increase and 58 decrease**. These diagnostics use cardinal node edges, not a game movement model. The largest increase occurs at **Chur**, image `[3008,680]`, from **447.59 → 745.98 m** across one projected physical-node interval (approximately 2.57 km). Other leading review cases include Ephesus and the ports of Palermo, Mystras and Linz. Their exact coordinates and values are in the support report. No smoothing, platform relocation or invented engine threshold is used to hide these changes; native terrain rendering and settlement/port access checks remain required before promotion.

**Explicit native-access hold: Chur settlement access and terrain rendering remain unrun.** Preserve this case through integration. Exact protected footprint heights do not close the access hold, and no source-only diagnostic qualifies native movement or playability.

[Candidate-06 validation](candidate06-unchanged-validation.json) and the accompanying [9 Alpine](alpine-tests.log) / [25 sequence](sequence-tests.log) test logs record the historical experiment checkpoint; they do not authorize the quarantined coastal exception. Active validation records the restored two-band rule and exception-rejection regressions separately. The published source and current package remain unchanged, and no native editor/game/cache was run.
