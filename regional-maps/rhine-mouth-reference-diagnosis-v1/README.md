# Alpine Rhine mouth: reference identity and date diagnosis

The inherited 16.33 km Swiss forward residual does **not** justify moving or lowering the native river. The exact original primary river data reproduces all 35 native component nodes, including the western mouth. Official pre-1900 maps support that reach's identity. Its precise medieval channel, shoreline and intended fixture date remain unqualified.

This is a **read-only diagnosis** on `dlva/map/rhine-mouth-reference-diagnosis`, based on source-review commit **`6833a9f8bd6fce70aa8669862a01bb0a1f4c168b`**, with native/source control **`.7` `4cac49448cf89e734ff06c945ae0b9a94c608cd2`**. All 391 canonical native files, contracts and the old candidate payload remain exact. No reference union, new native candidate, pixel/height correction or source amendment is created. The earlier selectors, scores and Rhône rejection remain preserved.

## What the residual measures

Native terminal `[3004,666]` (game `[3004,1373]`) inversely projects to **9.5476833235°E, 47.5066108575°N**. Its original nearest selected Swiss feature is `Rhein` `{1D4739D6-D3C5-4757-A3C5-4E75EADAF37F}`, segment12, ending `[9.651388,47.404719]`: **16,330.71401179 projected metres** away.

The same 17 raw responses contain seven excluded natural `Alter Rhein` LineStrings, totalling 51 segments. The separately identified nearest feature is `{F5B6319A-9E87-4D9C-B46B-A7B6E1FF9751}`, segment3: `[9.561824,47.504558] → [9.550546,47.53718]`. Its distance is **946.16241722 projected metres**. These two distances answer different reference questions. They are **not** a before/after improvement, a widened accepted selector or a new qualification score.

The original `Rhein`/`Rein Anteriur` selection remains 19 natural LineStrings/145 segments. Its original 229 Swiss/551 Natural Earth reverse samples and 681 dense forward samples per native path reproduce exactly. The qualified 6833 candidate's report, manifest and native TGA also retain their exact identities. No metric is overwritten or relaxed. `hoc=Natural` is a classification, not evidence of medieval temporal validity.

![Separate reference identities](evidence/REFERENCE-IDENTITIES.png)

## Original source recovered and replayed

The method archive's `terrain-audit/generate_world_terrain.py`, `prepare_rivers` lines209–235, uses **Natural Earth 1:50 million**, rather than the 1:10 million comparator. The archived primary receipt is in `terrain-audit/sources/source-receipt.json`. Its river GeoJSON was not included as an archive member, but was recovered from [immutable Natural Earth source commit 693f1142](https://raw.githubusercontent.com/nvkelso/natural-earth-vector/693f11422f4e08d2da4566b854dda53eb7c39fb3/geojson/ne_50m_rivers_lake_centerlines.geojson) with the **exact archived size/hash**: 827,318 bytes, SHA256 `f286e0ce978fde999ca2d7a78c764be08542e19b63cded52b05c12d5173ccc51`. The new capture is held here; no source cache is changed.

An independent bounded replay of the archived 0.12-degree densification, rounding/cardinal tie policy and frozen land mask reproduces the **entire ordered 35-node native component exactly**, with no missing or extra node. It writes no raster and does not reconstruct white/cyan marker semantics or the whole global generator. The primary River line's tail is `[9.625904,47.467025] → [9.554384,47.511157]`, toward the old western mouth. The 1:10 million comparator independently also ends toward that mouth. The archived navigation code uses its finer fallback only for Guadalquivir/Tekeze; it does not prove NE10m was the native Rhine's primary source.

This establishes mechanical source provenance and broad channel identity. It does not prove the original author's intended medieval date, historical survey accuracy or current main-channel semantics of a generic `River` label. Natural Earth is public-domain generalized cartography.

## Dated official evidence

- The [official first-edition Dufour layer](https://api3.geo.admin.ch/rest/services/api/MapServer/ch.swisstopo.hiks-dufour/legend) shows the western river mouth. The collection reports data status 31 December1864; the endpoint metadata identifies sheets `004 + 005`, Frauenfeld/St.Gallen. We have not assigned a specific publication year to that individual mosaic sheet. The [swisstopo account](https://www.swisstopo.admin.ch/de/dufourkarte) dates the map series to the nineteenth century.
- Captured Siegfried WMS displays explicitly request 1890 and 1930. At the native endpoint, the returned historical sheet metadata resolves these display years to **Rorschach 078 editions1885 and1928**. A requested display year is not automatically a map's publication/survey year. Other mosaic sheets can have different dates or missing coverage.
- [Lustenau's municipal history](https://www.lustenau.at/de/neuigkeiten/125-jahre-internationale-rheinregulierung-1892-2017), sections on the works, dates the Fußach diversion to May1900 and Diepoldsau's opening to April1923. The [Historical Dictionary of Switzerland](https://hls-dhs-dss.ch/de/articles/008768/2020-05-19/) identifies the old reach west of the modern channel between St.Margrethen and Lake Constance. These support the dated reach distinction, not a pixel-accurate medieval reconstruction.

The original registered WMS pixels, query URLs, response identities and point metadata are preserved in `inputs/maps/`. Both figures were visually inspected. The later lake/shoreline geometry cannot automatically be carried backward to1428. The excluded modern `Alter Rhein` line also extends toward the lake; its generalized endpoint is not a dated historical shoreline.

![Dated official map context](evidence/DATED-MAP-CONTEXT.png)

`inputs/historical-sources.json` retains short excerpts, retrieval fingerprints and access limits. Lustenau, HLS, swisstopo and the legend were retrieved with the quoted excerpt found. Direct St.Gallen archive retrieval returned HTTP403; its PDF discovery also timed out. Those failures are recorded, and neither is required for the finding. Full articles are not republished. Historical interpretation remains a human assessment separate from automated arithmetic and receipt checks.

## Reproduce without network or native writes

Python3.11+ with `numpy`, `Pillow`, `pyproj`, `scipy`; optional figure regeneration uses `matplotlib`. Use a new isolated worktree at the **exact published diagnosis commit** accompanying this handoff. Preserve the canonical/loaded `.7` source and old review pins.

```powershell
git fetch origin dlva/map/rhine-mouth-reference-diagnosis
$dlvaPreviousSmudge = $env:GIT_LFS_SKIP_SMUDGE
try {
    $env:GIT_LFS_SKIP_SMUDGE = '1'
    git worktree add --detach C:/CodexScratch/rhine-mouth-scope <diagnosis-commit>
} finally { $env:GIT_LFS_SKIP_SMUDGE = $dlvaPreviousSmudge }
Set-Location C:/CodexScratch/rhine-mouth-scope
git lfs pull --include="data/**,regional-maps/alpine-rhine-route-v1/delivery/candidate/*.tga" --exclude="downloads/**,**/*.zip"
python -B regional-maps/rhine-mouth-reference-diagnosis-v1/verify_evidence.py --source .
python -B regional-maps/rhine-mouth-reference-diagnosis-v1/diagnose_scope.py --source . --output C:/CodexScratch/rhine-mouth-diagnosis-new
python -B -m unittest discover -s regional-maps/rhine-mouth-reference-diagnosis-v1 -p test_scope.py -v
```

`--source` and `--output` are mandatory for the diagnosis. Output must be a **new directory**. Existing committed reference archives are read only; no ZIP or fresh network acquisition is created. The old 6833 candidate TGA is hydrated solely to bind its unchanged identity; it is never installed/applied.

Expected `DIAGNOSIS.json`/stdout status: `SOURCE_SCOPE_MISMATCH_SUPPORTED_EXACT_HISTORICAL_INTENT_UNRESOLVED`. Stdout identifies391 native inputs,35 nodes, unchanged sample counts, the two separate distances, `exact_primary_source35node_replay=true`, `native_edits=false` and `new_union_reference=false`. The full JSON includes feature IDs/segments, all35 node comparisons, exact primary replay/receipt, map dates, access limits and unresolved historical intent. All **7 regressions** pass. Fixtures reject changed primary bytes, relabelled map time, wrong metadata location and overwriting prior evidence; they remain distinct from real-source diagnosis evidence.

Optional scientific figure regeneration, always into a new directory:

```powershell
python -B regional-maps/rhine-mouth-reference-diagnosis-v1/render_scope.py --source . --report C:/CodexScratch/rhine-mouth-diagnosis-new/DIAGNOSIS.json --output C:/CodexScratch/rhine-mouth-figures-new
```

## Disposition and next gate

Retain native geography and the original qualified selectors. The 16.33km value exposes incomplete reach identity/coverage in that selected Swiss reference; it is not an instruction to force the native mouth toward a channel engineered in1900. The exact native generation can now be reproduced from its recovered original input, while the dated channel/shoreline contract for DLVA's fixtures remains unresolved.

Before any new native amendment, obtain an explicit dated intended-channel/shoreline specification and supporting period evidence, then create a **separate attributed reference version** with inclusion/exclusion and date limits. Preserve the current reference and rejection evidence. Any later candidate must pass full-frame symmetric reference fidelity, topology/protected-marker, actual HGT profile, exact scope and raw reversal checks against its explicitly selected source; no F03/R01/J04 or 6833 stacking.

This diagnosis has not been independently rerun on Windows. It does not reopen or replace the separately completed Windows source reviews of b1b93/6833, and does not establish editor rendering, compilation, navigation, gameplay or whole-map/location readiness. Geography remains before towns/ports, then faction territories. Main/Steam/cache/executables/source-library and all placements remain untouched.
