# Carpathian source-quality fallback — C07

The [explicitly requalified C07/F03 combined review](evidence/combined-C07-F03/README.md) provides one pinned four-map packet from original source, with 14 producer and 19 independent fresh-consumer checks. It preserves both Rhône reference curves and this source exclusion. The separate terrain packet below remains exact historical component evidence; no blind packet stacking is needed.

**Unpromoted source-review candidate.** C07 starts only from exact C06 at `b3cdae8ecab3286646d4af6c2730234249730cc6`, manifest `5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1`. Qualified published source remains `61422607177de62a4ea4b076778196146d21be43`, Edition 2026.10.30.3. No published native file, current download, game installation or runtime control changes.

![Native before/after and unchanged raw source](evidence/carpathian-source-withhold-before-after.png)

Independent support commit `0d39bada6b2a77677a8d97655db8239c1078f62a` reproduced an isolated raw zoom-7 source pixel, tile `70/43`, pixel `[214,89]`, world `[18134,11097]`. RGB `[142,220,0]` decodes to **3,804 m**; all eight neighbours are **229–268 m**. Its positive bilinear weight **0.522663051595803** gives a fine sample **2,098.5833 m** at physical node `[6278,1228]`, longitude/latitude `[19.22684936129612,50.109419292145766]`. The frozen coarse and held-out samples are **241.4514 m** and **232.8306 m**. This discrepancy occurs in the raw reference before native encoding. Provider processing cause and independent surveyed terrain remain unestablished.

The [complete support scan](inputs/complete-native-grid-influence.json) evaluates **all 33,305,041 nodes** of the unchanged 8161×4081 physical grid using the pinned cropped-origin projection and original source-pixel-centre convention. Exactly **one node** has positive support from the flagged raw pixel. It is even/even, and **no odd/odd regional-centre sample** used by the roughness model has positive support. The first bounded support estimate is corroborated by the complete scan rather than assumed from a projected bounding rectangle.

C07 applies an explicit one-pixel **source-data hold**. At every positive-support native node it restores the **exact qualified published native height bytes**. It changes one height TGA pixel and one signed little-endian HGT float, **1,678.4597 → 223.7946 m**. The replacement is not fitted to the held-out zoom-8 value. No median filter, raw-tile edit, invented elevation, neighbourhood smoothing or wider terrain change occurs. All 389 other native files are byte-identical to C06, including the entire roughness map and every feature, source, crossing, coast/water, region/ID, town/port, access, ownership and climate layer. The target lies outside the unchanged coast bands and marker footprints. The original two fixed shore-land bands and all existing protection rules remain intact.

The [policy](inputs/sources.json) pins the three raw tiles, original C04 samples/projection, independent point replay, full support scan, exact pixel RGB and explicit exclusion coordinates. Its evidence gate requires the flagged pixel to stand at least 3,000 m above every neighbour while their total range stays below 100 m. This is a check on the single reviewed exclusion, not a general mountain-removal classifier. A high neighbouring terrain value rejects the operation. The raw inputs remain frozen. The candidate carries the source exclusion, and ordinary geographic-sequence recipes now reject this parent until an exclusion-aware successor is implemented. This prevents a later refinement from silently reintroducing the withheld source pixel.

[Producer validation](evidence/validation.json) passes **14/14**, including another complete support scan, exact 391-file receipt, all unchanged layers, one-node TGA/HGT changes, exact published HGT restoration, seven terrain-delta reversals to the original baseline, all 16 physical checks and original 18 + 8 proofs. [Fresh consumer validation](evidence/independent-fresh-consumer-validation.json) passes **16/16**. It starts from fresh qualified source, applies the cumulative packet, parses native TGA/HGT byte layouts without the producer, proves the exact single-node fallback, runs all 16 physical checks and independently reverses to exact C06 hashes. Five source-policy regressions and 26 terrain-sequence tests pass, including rejection of ordinary successors that would lose the exclusion. The [current independent point replay](evidence/independent-raw-point-replay-current.json) recovers all three original float32 samples exactly using the frozen raw tiles.

**Native holds remain:** Chur's exact protected footprint still has adjacent edge step **447.59 → 745.98 m**, requiring native access/rendering review. Upper Rhône coarse-grid river/height representation remains unrun. C07 does not alter that area or establish runtime playability. Keep qualified published terrain for promotion until affected native holds are resolved; no protection is weakened to improve scores. The Castile crash remains unverified.

[Cumulative terrain packet](evidence/DLVA-C07-carpathian-source-withhold-terrain.zip): **28,619,431 bytes**, SHA-256 `a518fa5312eb27d5c458e3781e51c5fd8a31e6f44ab492db444caf563a9f1325`. Manifest SHA-256: `369da970353c5065e6ec6751d2d6f94654b5b931cc4726ae56ed2d97cc6dc417`. Incremental delta: `e73bd2b486761841728f75ebeafa7a4b3ce42291844fe5e4d9029003566e0510`.

Result map hashes:

| Map | SHA-256 |
| --- | --- |
| `map_heights.tga` | `4f6beeb3458c193749aab25bb834714f01c86bc73d710e202d0c435d11763c95` |
| `map_heights.hgt` | `91e9d588c371e9ad78e2c97240dbd51b2eeeb90cd02175da50a222da6b4092df` |
| `map_roughness.tga` (exact C06) | `fa74a57131ea7b613c723612f8e1cdb4d6cf929f0816beab249da56a6bcea2ff` |

**The full packet already includes terrain increments 01–06 plus this baseline fallback. Apply it once only to exact qualified main6142260; never stack cumulative terrain packets.** Its incremental delta requires exact C06. F02 is a feature overlay built against exact C06 and must not be blindly stacked on this new control: explicit combined integration and requalification are required. The raw reference PNGs and support JSON are read-only evidence, not map patches.

Reproduce from the repository root with a separate task-local dependency environment:

```sh
python -B regional-maps/old-world-source-quality-v1/scan_source_pixel.py --output /new/support-scan.json
python -B regional-maps/old-world-source-quality-v1/candidate.py build --parent /new/exact-C06 --candidate /new/external-C07
python -B regional-maps/old-world-source-quality-v1/candidate.py verify --parent /new/exact-C06 --candidate /new/external-C07
python -B regional-maps/old-world-source-quality-v1/verify_delivery.py --terrain-control /new/exact-C06
python -B regional-maps/old-world-source-quality-v1/replay_source_point.py --receipt regional-maps/old-world-physical-sequence/increments/04-carpathians/inputs/sources.json --projection regional-maps/old-world-physical-v1/inputs/projection.json --cache regional-maps/old-world-source-quality-v1/inputs --node 6278 1228
python -B -m unittest discover -s regional-maps/old-world-source-quality-v1/tests -v
```

The point-replay implementation is preserved verbatim from the support commit's `tools/replay_terrain_point.py`; its original evidence remains separately pinned. Source format/attribution: [Terrarium encoding](https://github.com/tilezen/joerd/blob/master/docs/formats.md), [terrain-source attribution](https://github.com/tilezen/joerd/blob/master/docs/attribution.md), and the original C04 acquisition receipt. Same-provider zoom levels do not establish independent surveyed accuracy. No game/editor/cache execution, main push/merge, installation, political/religious edit, region redesign, Americas refinement or environment setting change occurred. The denied PR11 metadata update remains pending explicit approval; Library batch upload remains paused after HTTP401. Neither action is retried here.
