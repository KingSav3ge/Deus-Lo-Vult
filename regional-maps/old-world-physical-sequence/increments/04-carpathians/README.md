# Increment 04 — Carpathians

This increment starts from exact **candidate 03** (Alps + Pyrenees + Balkans), delivered at `86873ada7f342d9e2d1ebc98b7dec2f188ebcbd7`. Original source baseline: `61422607177de62a4ea4b076778196146d21be43`. Candidate, input and parent hashes are explicit in [CANDIDATE.json](evidence/CANDIDATE.json) and [sources.json](inputs/sources.json).

![Parent/candidate comparison at equal height scale and preserved aspect](evidence/04-carpathians-comparison.png)

Scope: **16–27° E, 44–50.5° N**, physical-node box `[6152,1196,6652,1492)`. Existing full-quality Alpine/Balkan coverage is retained; the source-weight union only increases coverage. Height and matching roughness are refined with the same zoom-5/7 source transfer, 0.5° outer apron, exact water/shore and town/port platform protections, global game quantization and retained relief rule.

The [geography gate](evidence/geography-before-elevation.json) precedes elevation. Tatra, Transylvanian and Pannonian interior points are connected land; the Black Sea point is water; all 16 physical checks pass. The rectangle includes **553** existing natural-land-to-water differences and zero land additions. The complete [coast provenance audit](../../coast-evidence/provenance.json) accounts for every in-frame water cut against its original source ledgers. No unexplained geography change supports modifying the coast or waterways in this pass; they stay exact, with generalized/historical shoreline limits retained.

From candidate 03, **31,401 height RGB pixels** and **42,723 roughness RGB pixels** change. On **54,835** newly fully refined interior nodes, held-out zoom-8 agreement improves: mean absolute **44.30 → 15.52 m**, RMS **72.44 → 21.85 m**, maximum **606.08 → 182.14 m** after game encoding. This is same-provider resolution agreement, not independently surveyed accuracy. All **148** hashed source tiles reproduce **148,000** samples at each zoom; **37,000** original zoom-5 region-centre samples agree exactly with the pinned cropped method grid.

[Validation](evidence/validation.json) passes **13/13** sequence checks, **16/16** physical checks, exact reversal **04 → 03 → 02 → 01 → original baseline**, then the unchanged **18 + 8** original map/source-marker checks to sealed V3. Nine Alpine regressions plus twelve sequence/coast-provenance regressions pass. Tight tolerances apply only to scalar reports; sample counts, native values, hashes and reversals remain exact.

All **388 other native files** remain exact, including regions/IDs/borders, all **1,844 towns, 625 ports and 547 assignments**, river source/routing and crossings, physical access masks, ground categories and climate. Published native data/current package and earlier increment artifacts remain unchanged.

[Cumulative packet 04](evidence/DLVA-Old-World-physical-candidate-04.zip) already includes **Alps + Pyrenees + Balkans + Carpathians**. Size **28,555,308 bytes**, SHA-256 **5e80ff871e5ecb1d242ddc93818d6b23cde82efa852f138a10f900c142995a25**; all four members pass CRC and individual SHA-256 checks. Use it only from the original baseline, once; do not stack full-raster packets. The compact incremental delta starts only from exact candidate 03.

Reproduce with the [sequence workflow](../../README.md), this folder's spec, and candidate 03 as `--parent`. A separate coordinated source edition, manifest/package qualification and native test installation/cache are still required. No native editor/game/cache operation, merge, ownership/religion change, region redesign or Americas edit occurred. Castile gameplay and all native gates remain unverified.
