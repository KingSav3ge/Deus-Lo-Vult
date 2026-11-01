This is a measured, read-only **Mosul–Samarra–Baghdad Tigris corridor benchmark** against Main **cd25dcbf4a99e652f0adf759a3afed986041047a**. It adds no native candidate. Geography, historical shorelines and location readiness remain open. Integration belongs to DLVA Development01a18d26; this isolated branch belongs to the existing Map Development owner01a18ee9.

The source identity is the accepted authoring/research successor, not a relabeled .7 checkout. All391 native files were freshly hashed against its manifest and the4cac native control; they match. This transfers byte identity only. Current source qualification is attributed in `inputs/BASELINE.json`; this benchmark does not rerun the full source suite or inherit old complete-source/gameplay qualification.

The fixed premeasurement [protocol](inputs/PROTOCOL.json), SHA256 `46f1647b564b92b1c7d3238a5a4937c4375b73b7cbb3887f48e675bca3c926cf`, declares42–45.5°E/32.5–37.5°N, native image envelope `[3622,870,3722,977)` and physical-node envelope `[7244,1740,7445,1955)`. The geographic domain covers177,176.54km²: **25,043 physical nodes and6,234 regional centres**, rather than the43,215-node rectangular halo. It is inland; no marine coastline or complete Tigris basin is qualified. The adjacent Lake Urmia corner is context, not an assertion that it drains to the Tigris.

The [regional figure](evidence/measured/REGIONAL-COMPARISON.png) and [three fixed transverse profiles](evidence/measured/TRANSVERSE-PROFILES.png) show actual source/reference comparisons. The complete numeric arrays include water, shores, marker platforms and every declared sample; exclusions affect interpretation only.

| Fixed dry-mask latitude stratum | Nodes | Mean absolute native–DSM difference |95th percentile absolute difference |
|---|---:|---:|---:|
|32.5–34°N|6,187|9.98m|23.28m|
|34–35.5°N|7,240|19.60m|59.58m|
|35.5–37.5°N|9,770|102.11m|394.77m|

These are product differences, not surveyed native error or pass thresholds. Northern unprotected dry differences reach910.64m; the broad relief is substantially smoother than the reference. The southern floodplain is mostly represented within the37.2991m land quantum. The fixed mask cannot exclude every modern dam/reservoir: frozenNE50 omits Mosul/Dokan polygons. Do not interpret `dry_unprotected` as historically untouched terrain or per-pixel independent validation.

The apparently missing lower Tigris is a **layer-representation trap**. The original147 blue/cyan/white-band cells give a retained50.585km NE50 reverse maximum. The archived pre-crop navigable-river ledger independently identifies40 current water cells in this domain. A separate joint blue-plus-documented-water screen gives187 cells,4.998km NE50 and5.976km NE10 reverse maxima; the original scores/selectors are not replaced. The finer/generalised river products belong to the same Natural Earth family. This explains the large apparent gap without adding river paint over the water lane; it does not prove a medieval channel, continuous engine river, port validity or navigation. The fixed band can include tributary/confluence cells, so forward residuals are retained rather than edited away.

All788 negative-water nodes match water ground; signed TGA/HGT agreement is exact. There are183 protected platform nodes,20 actual contracted markers and no physical-barrier cells in the domain. Their positions, all region/definition/crosswalk/assignment/ownership bytes and every other native input remain exact. The local mask checks say nothing about engine habitability or travel. Above-sea-level inland lakes use the existing negative water encoding: Urmia's modern DSM surface is near1268m while its native water is−12.244m. Do not convert that contrast into terrain corruption or a positive-water edit without the intended engine/water-surface contract.

FrozenNE50 polygons include Tharthar, Habbaniyah, Razzaza and a partial Urmia. [Sources and temporal limits](SOURCES.json) distinguish natural depressions from modern managed water extents. Their `Lake`/`Alkaline Lake` labels do not establish medieval shorelines. Native water remains preserved; neither a modern DSM nor a missing `Reservoir` label authorizes deleting a lake or changing Suez's separate exception.

The benchmark supports **no native correction yet**. Concrete remaining work is northern foothill/valley qualification with local filling/editing/water masks and an independently attributable elevation/contour source; dated Mesopotamian water-level/channel evidence; and the intended engine's elevated inland-water/mesh interpretation. The first two permit further source research without gameplay. No area-ratio region change, town/port move or faction assignment follows from this report.

Reproduce only in a **new isolated checkout/worktree at the published study commit**; preserve the loaded Windows/source tree. Hydrate `data/**` and this study's `.tif/.npy/.png` LFS files, excluding `downloads/**` and new archives. The existing68MB method ZIP is an ordinary Git reference object already in the repository; it is read, never generated or extracted into native data. No download/reinstallation of the editor is needed. Existing NumPy, SciPy, Pillow, pyproj and Matplotlib are required; no installer is included. Exact commit/branch is recorded in the external handoff/Forge after publication, avoiding a self-reference.

From that isolated source root (use a new absolute output directory each time):

```text
git lfs pull --include="data/**,regional-maps/tigris-benchmark-v1/**" --exclude="downloads/**,**/*.zip"
python -B regional-maps/tigris-benchmark-v1/verify_evidence.py --baseline . --evidence regional-maps/tigris-benchmark-v1/evidence/measured
python -B regional-maps/tigris-benchmark-v1/independent_review.py --baseline . --evidence regional-maps/tigris-benchmark-v1/evidence/measured
python -B -m unittest discover -s regional-maps/tigris-benchmark-v1 -p test_registration.py -v
python -B regional-maps/tigris-benchmark-v1/benchmark.py --baseline . --output C:/CodexScratch/tigris-new-run
python -B regional-maps/tigris-benchmark-v1/figures.py --evidence C:/CodexScratch/tigris-new-run
python -B regional-maps/tigris-benchmark-v1/verify_evidence.py --baseline . --evidence C:/CodexScratch/tigris-new-run
python -B regional-maps/tigris-benchmark-v1/independent_review.py --baseline . --evidence C:/CodexScratch/tigris-new-run
```

On POSIX replace the Windows output example with a fresh `/workspace/scratch/...` path. The builder refuses a nonempty output directory. Existing raw reference files/receipts are preserved by `capture_reference.py`; normal replay is offline and never calls that capture tool. `INPUTS.json` has an exact POSIX inventory of54 preserved files. Supplied output hashes are strict; recomputed float coordinates/metres allow absolute1e−5 cross-platform tolerance, with exact counts/types/keys. Supplied PNG hashes are checked, but cold encoded PNG identity across Matplotlib/Pillow versions is not required. Arrays are uncompressed `.npy`, not ZIP packets. No native file is written by any of these commands.

Expected:13 source checks,75 checks from a separate local raw implementation,11 analytical/fault-injection regressions;25,043 nodes/6,234 centres/40 documented water cells. The independent script imports no producer implementation. This is **local independent implementation**, not external review or a Windows result; current Windows replay is unrun. Synthetic grid/water fixtures remain separate from actual native/reference evidence. See [actual local receipt](evidence/LOCAL-VALIDATION.json).

Output schema: `BENCHMARK.json` contains source/bounds/checks/encoding, all terrain strata, original-source comparison, inland-water inventory, original and separate joint hydrography scores, access/marker rows and explicit holds. `COLUMNS.json` describes every `.npy` column; `nodes.npy` retains all25,043 samples. `OUTPUTS.json` binds the complete supplied report/arrays/figures. Fresh outputs contain the same schema, with figure hashes added only by the figure command.

The [Suez later manual case](SUEZ-LATER-MANUAL-CASE.json) preserves11cf's independently Windows-qualified source diagnosis and exact probes. It remains **blocked/unrun for engine movement**: first record actual executable/version/SHA, source/native/cache identity and a known-good same-engine control. Then observe two-way bank crossing at game`[3496,1032]`↔`[3501,1032]` and local two-way naval transit`[3494,1044]`↔`[3511,1006]`, distinguishing previews from executed movement and local transit from routes around Africa. No valid controlled unit/fleet, cache identity or control means blocked. No launch/install/cache deletion or UI control occurs now.

`tools/audit_elevation_candidate.py` was read: it binds a separately hydrated baseline and changed native heights, but cannot establish independent terrain accuracy, engine sampling, reversibility or gameplay. This no-change source benchmark is intentionally **not** presented as a passing native candidate audit. If a future terrain candidate is supported, preserve this baseline separately and require exact pixel/node/byte scope, every platform/coast/water/feature/topology/access guard, bounded signed deltas, seams/roughness/reference checks and byte reversal before source review; compilation/rendering/navigation/gameplay remain separate gates. J04, Rhône/Alpine Rhine and the64-cell region pilot stay inactive and unstacked.

Copernicus Digital Elevation Model was accessed2026-11-01 from https://registry.opendata.aws/copernicus-dem/ (DOI10.5270/ESA-c5d3d65).

Produced using Copernicus WorldDEM-90 © DLR e.V.2010–2014 and © Airbus Defence and Space GmbH2014–2018 provided under COPERNICUS by the European Union and ESA; all rights reserved. [Free/open GLO90 licence and required attribution](https://dataspace.copernicus.eu/sites/default/files/media/files/2025-06/copernicus_contributing_mission_data_access_v2_cop_dem_licenses.pdf). Raw references retain their providers' terms; the study does not claim ownership of those data. Natural Earth is public domain.
