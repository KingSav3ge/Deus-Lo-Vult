# DLVA unified world-map redraw review

One **4800×2040 Robinson region grid** replaces the composite V8 geography, with matching9601×4081 physical layers and HGT. Existing playable coverage remains; unplayable land continues beyond the inherited crop cuts. Terrain and normal province borders are rebuilt consistently, with the approved wide Central American and Suez waterways, restored river harbours and primary-source island alignment.

![World preview](world-preview.png)

- [Complete native editing copy](DLVA-world-redraw-review.zip): exact RGB TGA/PNG, all physical maps/HGT, radars, definitions, scenario and religion/guild integration.
- [Method, audit and frozen V8 inputs](DLVA-world-redraw-method-and-audit.zip).
- [Lossless region PNG](map_regions.native.png), [full preview](world-preview-full.png), [Europe](europe-preview.png), [Africa](africa-preview.png), [Central America](central-america-preview.png).
- [Method/readme](METHOD-README.md), [geographic data credits](GEOGRAPHIC-DATA-CREDITS.md), [region crosswalk](CURRENT-REGION-CROSSWALK.json).

**Preserved:** all1803original region definitions/IDs and the complete current scenario, including547assigned towns. The review has1776active town markers and604ports, with23oldIDs retained inactive (including5unsupported clipped-Pacific identities). One context wasteland brings the definition count to1804. The branch includes12religions and19guilds/310accepted triggers from the pinned reconciliation integration.

**Verification:** [18region checks](validation/region-validation.json), [43physical checks](validation/physical-validation.json) and [12portable download checks](validation/portable-download-validation.json) pass. Detached island components retain source-affinity review; no unsupported normal fragments or broken original shared-land town–port connections remain. The frozen603-file input snapshot is intact. Its old installed directory became unavailable during the work; no source restoration or installed writes were performed.

This is an offline-verified **editing review**, with researched and conditional placements distinguished in the audits. It does not certify every historical frontier or a playable campaign. The [editor load attempt](validation/editor-load-check.json) was incomplete because desktop input conflicts prevented loading the review; campaign loading, movement, AI and save/reload require testing with the intended M2EX build. Raw large TGAs/HGT are inside the lossless ZIP because they exceed ordinary GitHub per-file limits. Main and the canonical data tree are unchanged.

After extraction, install NumPy and Pillow and run `python verify_download.py --candidate /path/to/DLVA-world-redraw-review`. Archive receipts and SHA256 sidecars accompany both downloads.
