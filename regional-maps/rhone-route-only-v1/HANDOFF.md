# Rhône route-only source handoff

Candidate writer: existing Map Development `01a18ee9-1470-77e6-b8de-0b3663bd00dd`. Integration/main writer: existing DLVA Development `01a18d26-cb17-740a-b727-20d89fc130fb`. No callable direct thread-send tool is present; this branch and Forge provide evidence without a claimed direct delivery.

- Branch: `dlva/map/rhone-route-only-qualification`.
- Exact current control: `c8881a316448547b57436c8ca2e889a7af652ec4`, edition 2026.10.31.6. Fresh 13-base-file and three-geography-contract parity with the earlier `.5` QA source is recorded, not assumed.
- Target: four F03 geometry-only cells in `map_features.tga`: add blue `(2971,691),(2972,692)`; remove blue `(2970,692),(2971,693)`. Exactly **four channel bytes** change. No other candidate/terrain/region packet is applied.
- Native candidate SHA-256: `5b3bf2241d6fa53228a60a19d13ddfb33faf91506d0e1f16cda31406f91b78d6`.
- All 390 other native files are exact `.6`, including naming, heights, regions, markers/ports and ownership. An actual separate 391-file review copy independently confirms this scope.
- Independent raw-TGA/reference consumer **24 checks PASS**; actual candidate **16 physical checks PASS**; seven guard/cold-build regressions PASS. Exact raw-byte reversal returns qualified current features `801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88`; `.6` source control passes **18+8** chained map checks.
- Reference proof reconstructs the complete frozen Swiss 12-page acquisition/112 natural lines/1086 segments and NE selected upper-Rhône line/45 segments. Full-frame source samples **1284+533**, zero reverse regressions; dense forward **681 points per path**, maximum and sum-squared nonincreasing for both references. Disjoint lines remain disjoint. Coverage has explicit conservative bounds, not a pointwise-continuous or medieval-channel certification.
- On unchanged actual terrain, accumulated positive height rise **4848.88394→4438.59372 m**; maximum positive step **783.28125 m unchanged**. Thirty-five nodes, source, terminal endpoint and all nonblue/marker features retained.
- Inherited edge `(2975,693)→(2974,693)` remains **783.28125→1566.5625 m**, with the higher node **3803.27 projected m** from the Swiss curve. Cause unresolved; bank/grid sampling is only a hypothesis. Lower accumulated rise does not establish physical flow or native readiness.

Review `delivery/RHONE-BEFORE-AFTER.png`, `delivery/RHONE-TERRAIN-PROFILE.png`, full consumer arrays/profiles, actual physical and scope reports, guards and `PHASE-GATES.json`. `README.md` gives exact reproduction commands and source limits; `inputs/baseline.json` binds all existing native/reference bytes. Existing source archives were read only; none was created or applied.

Keep this candidate separate from the Bithynium pilot. Its corrected producer is Windows-source-qualified at `430d333b3fb3af06d015b07af8b3142efedcc13d`, but that pilot's geographic, editor/native and location-readiness holds remain independent. No combined source or cumulative packet is supplied.

Coordinator next step is source review and explicit successor amendment/manifest qualification, preserving frozen current main and the loaded Windows copy. Actual candidate editor rendering, map compilation, engine navigation and gameplay are **not run**. Whole-map geography is unfinished; town/port finalization and then faction holdings remain downstream. J04 and all terrain candidates stay inactive. No ZIP, main push, installed map/cache/executable edit or location/faction move occurred.
