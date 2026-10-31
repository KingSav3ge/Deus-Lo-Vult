# Increment 05 — Iberian interior

Exact native parent: **candidate 04**, source delivery `8e3da4e8d9e94b2ccf54fba1d4c81455d01ae97e`. Original baseline: `61422607177de62a4ea4b076778196146d21be43`. Candidate 04 was preserved as a verified incremental Git bundle during executor HTTP 503 failures. Normal fast-forward publication subsequently succeeded through candidate 05 commit `75eecff72de819d73752ce0e0f5f2a485b735be9`; both packets were fetched back and freshly extracted with matching CRC and member hashes.

![Parent/candidate comparison at equal scales](evidence/05-iberia-comparison.png)

Scope: **10° W–4.5° E, 36–43.5° N**, physical-node box `[5400,1480,5996,1822)`. This continues the Pyrenean work into the Iberian ranges and plateaus. Coverage weights only increase, preserving all earlier full-quality terrain. The retained global source/encoding/roughness rules, 0.5° transition apron, water/shore bands and town/port platforms apply.

The [geography gate](evidence/geography-before-elevation.json) passes before elevation: Atlantic/Alboran points are water, Duero/central-plateau/Sierra Nevada points are connected land, and all sixteen physical checks pass. The window contains **25** inherited natural-land-to-water cuts, accounted for by the original navigable-river ledgers in the [complete coast audit](../../coast-evidence/provenance.json), and zero land additions. No unexplained defect justifies a coast edit. Coastlines and existing navigation channels stay exact; no historical shoreline survey is inferred.

From candidate 04, **52,512 height RGB pixels** and **66,077 roughness RGB pixels** change. On **71,799** newly fully refined interior nodes, mean absolute difference from held-out zoom 8 falls **54.44 → 15.84 m**, RMS **85.23 → 22.24 m**, maximum **801.75 → 237.46 m** after game encoding. This is same-provider resolution agreement. All **151** hashed source tiles reproduce **203,832** samples per zoom. The new registration helper verifies all **50,958** coarse region-centre samples exactly against the pinned original archive and checks the original coarse tile hashes; three added regressions detect half-node/crop alignment errors.

[Validation](evidence/validation.json) passes **13/13** sequence and **16/16** physical checks. Reversal is exact through **05 → 04 → 03 → 02 → 01 → baseline**, then the original **18 + 8** map/source-marker proofs to sealed V3. Nine Alpine plus fifteen sequence/coast/registration regressions pass. Scalar report tolerances remain tight; every native byte, count, hash and reversal remains exact.

All **388 other native files**, region identities/borders, **1,844 towns, 625 ports, 547 assignments**, source-marker repair, river routing/crossings, water geometry, categorical terrain/climate and access masks remain exact. Published native source, current download, runtime control and earlier packet/input/delta/report artifacts remain unchanged.

[Cumulative packet 05](evidence/DLVA-Old-World-physical-candidate-05.zip) includes **Alps + Pyrenees + Balkans + Carpathians + Iberian interior**. Size **28,593,398 bytes**; SHA-256 **251239fb3a60e39553c4590b9d8c48c52687de0111c5b35c95eeada02c984995**. CRC and all four member hashes pass. It starts only from the original baseline and already contains preceding increments; never stack full-raster packets. Its incremental delta starts only from exact candidate 04.

Use the [sequence reproduction workflow](../../README.md) with candidate 04 as `--parent` and this spec. Separate coordinated source promotion, manifests/package qualification and native installation/cache testing remain required. No editor/game/cache operation, merge, ownership/religion change, region redesign or Americas work occurred. The Castile crash and native runtime gates remain unverified.
