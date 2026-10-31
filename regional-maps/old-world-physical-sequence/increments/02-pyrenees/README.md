# Increment 02 — Pyrenees

This is a real native elevation/roughness increment over the **exact Alpine candidate** from commit `b06ad6f57eec191771abcc8f3d66616f1ddaeb4e`, preserving all of that first increment. The published baseline remains `61422607177de62a4ea4b076778196146d21be43`. [Sequence and application rules](../../README.md) explain parent and cumulative packet identities.

![Before/after at the same height scale and aspect](evidence/02-pyrenees-comparison.png)

The geographic scope is **2.5° W–4.5° E, 41.5–44.5° N**, physical-node box `[5636,1438,5938,1596)`. Source sampling, 0.5° transition apron, water/shore protections, town/port platforms, signed game height transfer and land roughness rules match the first pass. The new scope does not overlap the Alpine geographic scope.

Before height changes, [geography checks](evidence/geography-before-elevation.json) pass the 16 physical checks, land/water reference points and Iberia–Andorra–France connectivity. Native regional land/water matches the pinned natural land/lake mask exactly within the window. No verified defect supports changing the coast, so it stays exact. The small-scale coastline remains a generalized representation, not a surveyed 1180 shoreline.

**13,313 height RGB pixels** and **16,733 roughness RGB pixels** change from the parent. On **13,785** unprotected interior nodes, mean absolute difference from held-out zoom 8 falls **91.44 → 21.85 m**, RMS **149.28 → 32.30 m**, and maximum difference **1120.43 → 315.25 m** after game quantization. These are same-provider resolution comparisons, not independent terrain accuracy measurements. Forty-one hashed source tiles reproduce all **47,716** samples at each zoom exactly; all **11,929** zoom-5 region-centre samples match the original cropped method-grid data.

Only cumulative height TGA/HGT and roughness differ from the original baseline. All other **388 native files** stay exact: region raster/PNG, definitions and borders, **1,844 towns, 625 ports, 547 assignments**, source-marker repair, river topology, passages, categorical ground/climate and access masks. Current published source/download and the frozen first delivery remain unchanged.

[Candidate validation](evidence/validation.json) passes **13** checks, with all **16** physical checks and ordered reversal: Pyrenees → exact Alps → exact original baseline → unchanged **18 + 8** runtime/source-marker checks to sealed V3. The seven new sequence regressions and seven frozen Alpine safety/format regressions pass. [Source reproduction](evidence/reference-reproduction.json) and [original source registration](evidence/baseline-source-registration.json) pass.

[Download cumulative candidate 02](evidence/DLVA-Old-World-physical-candidate-02.zip): **Alps + Pyrenees**, three native rasters plus `CANDIDATE.json`, **28,477,851 bytes**, SHA-256 **98add22f72f1b558e86181f46f2f9d175a2da22653fd98c7bfc6d5d968e6761b**. CRC and every member hash match the generated candidate. This component packet is applied only from the exact original baseline, already includes the Alps, and must not be stacked with the first full-raster packet. The compact [incremental delta](evidence/native-delta.npz) reverses specifically to the named Alpine parent.

Editor/cache/game checks remain unrun. No native installation, control-cache change, active-map promotion, merge, historical ownership change, region redesign or Americas edit occurred. The next supported comparison favours the Balkans, followed by Carpathians, while maintaining the same coast-first gate and cumulative-parent safeguards.
