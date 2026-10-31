# Upper Rhône feature refinement — F01

**Geometry hold on this historical F01:** a later two-direction coverage audit found that the shorter route cuts a source bend. Its structural checks below remain valid, but its one-way distance improvement is insufficient to qualify the geometry. The [F03 two-reference successor](increments/F03-two-reference-rhone/README.md) requires nonworsening coverage at every bounded sample of both the Swiss and original Natural Earth curves. F02 restores the bend but retains other local Natural Earth regressions and is also withheld. F01/F02 remain exact reversible historical parents. Native Chur/river and Carpathian source-quality holds remain open for their C06 terrain control.

**Source-only private review branch. Native review holds remain open.** Exact terrain control: **candidate 06**, delivered at **b3cdae8ecab3286646d4af6c2730234249730cc6**, manifest SHA-256 **5c34e7199f4f86cde897b060c3edcd51acaeff973012b232b811836c40a2ced1**. Original qualified source is **61422607177de62a4ea4b076778196146d21be43**, Source Edition 2026.10.30.3. The published native tree, current download and runtime control are unchanged.

![Data-derived native-feature comparison on unchanged terrain](evidence/upper-rhone-before-after.png)

The retained Upper Rhône line was prepared from generalized river geometry. Finer Alpine terrain exposed large height differences at some of its regional centres. This pass improves the **river's position** against the pinned, more detailed Natural Earth **1:10 million** line. It does not lower real terrain, move settlements, change a coast or claim that a regional-centre height is the height of flowing water.

F01 removes **seven blue pixels** and adds **five blue pixels**, for **12 changed feature pixels** in region-image box `[2964,683,2995,699)`. Every white source, cyan generic ford, green strategic crossing, red/yellow feature and town/port feature pixel remains exact. All **390 other native files** are byte-identical to candidate 06, including all height/roughness, region/water, ground/climate, ownership and physical-access layers. The accepted white river-source fix at image `[3478,1021]` remains intact. The original **two fixed shore-land bands**, marker footprints and all existing protected constraints are unchanged.

The router derives the exact unbranched component from white anchor `[2990,687]`. It replaces only blue-only runs between fixed nonblue endpoints. Existing town/port carriers are also fixed anchors even if their feature pixel is blue. New blue pixels must lie on existing land, stay within **three quarters of a regional tile** of the pinned reference, avoid the unchanged one-tile marker buffer, and avoid cardinal contact with retained features except the named endpoints. Exact rational segment distances, fixed-point coordinates and positive integer Dijkstra costs give a deterministic route. There is **no height term** in routing cost, no constraint-weakening fallback and no invented connection between disjoint reference segments.

For the changed blue run, mean reference distance improves **1,960.11 → 1,564.91 projected metres** and maximum distance **6,021.67 → 3,230.59 m**. Whole-component distances improve **1,928.28 → 1,603.01 m** mean and **6,021.67 → 3,589.45 m** maximum. The retained source/ford anchors limit the improvement; the first blue run is unchanged. These measurements concern generalized modern source geometry, not surveyed medieval channels.

## River/height consistency and native holds

The maximum positive regional-centre height step along the old path increases from **783.28 m** in the published coarse control to **1,827.66 m** on terrain candidate 06. F01 reduces it to **1,305.47 m** without changing a height. The 783.28 m figure is the maximum across the whole old path, at a different pair; the particular pair that becomes 1,827.66 m rose **111.90 m** in the coarse control.

An [independent sampling review](evidence/DLVA-Rhone-Independent-Review-20261031.zip), using **©swisstopo** modern Swiss federal hydrography, corroborates a location/sampling issue. Whole-path mean distance from that independent geometry improves **2.36 → 1.95 km** and maximum distance **5.60 → 4.84 km**. At one old river centre, the fine native height is about **2,648 m**, roughly **5.27 km** from the modern river reference; the same terrain provider samples approximately **424 m** at the nearest reference point. Its zoom-7 sample at the native centre is about **2,640 m**, consistent with the encoded mountain-flank height.

![Independent geometry and sampling diagnosis](evidence/independent-swiss-sampling-comparison.png)

The available 3×3 physical-node land minimum within each river tile gives maximum positive steps **447.59 → 149.20 m** for old/F01 routes. This is an envelope diagnostic, not an instruction to incise terrain or an assertion that the engine uses the minimum. Bilinear native-height samples at the reference trace and provider elevations at that trace are separate quantities. Independent geometry does not supply independent vertical ground truth.

**Native holds:** Chur's exact protected footprint still has an increased maximum adjacent edge step **447.59 → 745.98 m**, image `[3008,680]`; native settlement access/terrain rendering remains unrun. Upper Rhône river/grid representation also remains unrun. F01 is a supported geometry correction, **not a certified native river-rendering fix**. Keep the earlier qualified source for affected promotion decisions until those holds are explicitly resolved. No guard is relaxed to improve a score. The one-band Vesuvius experiment at local commit `7bf3a4c12718decc1d42c6aa86e79d34a21619da` remains quarantined on `dlva/map/coastal-height-trial-7bf3a4c` and is not a parent of this overlay.

The Swiss review pins 12 bounded API responses, selects 112 natural line features named exactly “Le Rhône”, includes four hashed terrain tiles, and reproduces its diagnostics independently of the unpublished route implementation. It is also preserved privately in Library as **libfile_e4221f58de08819182c53549cbfaa48e**, version **0**. Review archive: **1,312,472 bytes**, SHA-256 **3707fecdee2b6588375003945e43c68e0fe9eab08fc3dc31ec7f2d70492eb85b**. See [swissTLMRegio](https://www.swisstopo.admin.ch/en/landscape-model-swisstlmregio), [API documentation](https://docs.geo.admin.ch/access-data/identify-features.html) and [source terms](https://www.swisstopo.admin.ch/en/terms-of-use-free-geodata-and-geoservices). This review changes no native map and claims no historical channel reconstruction.

## Validation and application

[Producer validation](evidence/validation.json) passes **17/17** checks, including exact native recipe reproduction, all 390 unchanged layers, all fixed features/marker protections, **519 exact white-anchored components**, all **16 physical checks**, feature reversal to its exact parent, all six terrain reversals back to the original baseline, then original **18 + 8** map/source-marker proofs. Fifteen focused feature tests cover exact distances, large integer products, disjoint segments, deterministic ties, unreachable routing without weakening, an old-blue port carrier, source/output guards, scalar report comparisons and explicit native-hold retention.

The initial geometry-report failure came from applying the height-only comparison helper to a different report schema. The [diagnosis](evidence/review-qa/geometry-schema-fix-diagnosis.json) reproduces that rejection even for identical geometry dictionaries. A geometry-specific comparator uses only the established **1e-9 m absolute + 1e-12 relative** scalar tolerance. Paths, fixed-point coordinates, integer costs, counts, native bytes, hashes and reversal remain exact. No native raster or delta changed during this fix.

[Independent delivery validation](evidence/independent-fresh-consumer-validation.json) applies the two-member ZIP to a fresh exact C06 copy, checks every native file, parses RGB24 TGA without Pillow, verifies exact delta reversal and independently re-encodes the original control TGA byte-for-byte. The fresh extraction passes all 16 physical checks. These are source checks, not game/editor tests.

[Feature-only overlay packet](evidence/DLVA-F01-upper-rhone-feature-overlay.zip): **83,477 bytes**, SHA-256 **4f4edb8112715805dd3f1dfc9047cdb6c29f197d309351869587d05d5882f123**. It contains only `map_features.tga` and the unpromoted candidate manifest. Its resulting feature SHA-256 is **f4a1dc6da339268db9cf9ee8986245adb8335647cc1b4041a5300668747d52d9**, from exact parent **801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88**. Incremental delta SHA-256: **ea4e573e11f21b501602e5b51a6b0617a3c77496cfbe1ed6c362c4f6c8e15d53**.

**This is a cumulative feature-only overlay over exact terrain candidate 06.** It is not a terrain packet and must not be applied directly to main or stacked with another cumulative feature packet. The incremental delta requires its named parent. The independent-review ZIP is read-only evidence and must not be applied as a map patch.

```sh
python -B candidate.py build --parent /new/exact-candidate06 --candidate /new/external/F01
python -B candidate.py verify --parent /new/exact-candidate06 --candidate /new/external/F01
python -B candidate.py package --parent /new/exact-candidate06 --candidate /new/external/F01
python -B render_review.py --parent /new/exact-candidate06 --candidate /new/external/F01
python -B verify_f01_delivery.py --terrain-control /new/exact-candidate06
python -B -m unittest discover -s tests -v
```

Use a hydrated exact source checkout and a separate task-local environment with [requirements.txt](requirements.txt). No installation into the game, cache rebuild, editor/game execution, merge, political/religion change, region redesign or Americas refinement occurred. The Castile crash remains unverified. The denied expanded PR11 title/description update remains pending approval; this work does not retry that action by another route.
