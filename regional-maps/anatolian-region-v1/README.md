# Bithynium core geography candidate — R01

This optional review candidate reassigns **64 accessible land tiles** from the existing `Eregli_Province` to the existing `Bithynium_Province`, putting a documented Bithynion/Bolu geographic core inside its corresponding region. It moves **no town or port** and assigns no faction territory. Baseline: stable main **`e39441e0552e20cfdfa2eb29151af509b75e2e60`**, Source Edition 2026.10.31.5. The canonical `data/`, source manifests and loaded Windows copy remain untouched on this branch.

This is the first bounded geography increment following Ian's region-density/size/shape review. The governing dependency is **geography and map-layer consistency → towns/ports → faction holdings**. This packet does not declare the whole map geographically proper or authorize downstream location/ownership finalization.

## Evidence and bounded rationale

[Pleiades 844879, Bithynion/Claudiopolis/Hadriana](https://pleiades.stoa.org/places/844879) identifies the settlement with modern Bolu. Its representative coordinate, **31.5858565°E, 40.7561925°N**, projects to image **(3420.329940447143, 804.025941753968)** under the exact existing Robinson projection. Its two recorded locations span a small east-west extent; all 27 samples across that captured extent fall in the candidate Bithynium region, whereas its representative core previously fell in Ereğli.

The preserved Bithynium town is image **(3429,804)** / game **(3429,1235)**, about **8.67 native tiles east** of that representative coordinate. That inherited placement remains a later location-review issue. This candidate includes both the scholarly core and the inherited town without pretending their positions agree exactly.

The provisional internal boundary uses a three-tile buffer around the line connecting the core to the inherited town, clipped to existing Ereğli cells and the explicit half-open image window **[3414,3432) × [796,812)**. A three-tile radius is a modest design buffer, **not a reconstructed historical frontier**. Radii 2/3/4 are screened separately; each contains the core and retains connected regions and the old town-port route. No river, ridge or historical border is invented to justify this small internal line.

Existing province names, IDs, indices, colors, settlements, owners, active flags, resource/religion/default fields and all marker positions are unchanged. Only two crosswalk `candidate_tiles` values change. `REGION-COUNT-CONTRACT.json`, `PHYSICAL-ACCESS-CONTRACT.json`, definitions, scenarios, actor mappings, all height/roughness/ground/climate/feature rasters and default overlays remain exact. The new TGA and PNG live solely under `delivery/candidate/`; they are not automatically installed.

### Larger faults explicitly held

- Ereğli has an inland town near [Pleiades 648614, Cybistra](https://pleiades.stoa.org/places/648614), but its protected Black Sea port is near [Pleiades 844944, Heraclea Pontica](https://pleiades.stoa.org/places/844944). The same name alone does not resolve which core the existing ID should represent. The long connecting region is retained; truncating it would break the contracted town/port route. No coastal/inland ID migration is invented.
- The Serres/Thasos island split remains unchanged pending geographic identity and later location review. Size ratios alone do not justify merging them.
- Bithynium's area increases and its documented core is included, but its PCA axis ratio increases from **1.40 to 2.74** because of the inherited marker offset. This is a core-geography correction, not a claim that its final shape is settled. Ereğli remains oversized and retains its long arm.

`inputs/pleiades-anchors.json` preserves the exact three gazetteer rows, individual contributors, record versions, modification dates, original download hash and CC BY 3.0 attribution. Pleiades supplies settlement geography and identity, not a dated provincial frontier or sovereignty assignment. `inputs/baseline.json` binds the 391 native inputs and relevant metadata to the exact source above.

## Results

| Metric | Source | Candidate |
| --- | ---: | ---: |
| Bithynium tiles, including existing town | 77 | 141 |
| Ereğli tiles, including existing town/port | 2,061 | 1,997 |
| Changed native pixels | — | 64 |
| Changed region IDs | — | 2 existing IDs |
| Cardinal components of each changed region | 1 / 1 | 1 / 1 |
| Region adjacency additions / removals | — | 0 / 0 |
| Town / port markers | 1,844 / 625 | 1,844 / 625 |
| Definitions / visible region IDs / assigned towns | 1,874 / 1,848 / 547 | unchanged |
| Other native files | 390 | byte-identical |

Candidate native TGA SHA-256: **`3852c7d2e70c39e2340f7afe086235b3bb647ed0dc9bd6715f65c04ed1ce1d53`**. The source is **`ec1166297a0bfce02a06cc3ee2e87040a3c9e6274e8d7a2685f025664d23ec9c`**. Full per-pixel before/after RGB and coordinates are in `delivery/changes.json`; images are `delivery/BEFORE-AFTER.png` and `delivery/UNRESOLVED-CONTEXT.png`.

The independent native consumer imports no producer code. Its **26 checks pass** on the actual generated TGA, including exact source/payload hashes, type-2/24-bit dimensions, native/PNG equality, all 1,874 definitions and per-region areas, 1,844 towns, 625 ports, 547 assignment IDs, marker attribution, complete unchanged crosswalk fields, independent protection/policy reconstruction, geographic extent coverage, cardinal connectivity, unchanged adjacency and exact native reversal to `.5`. The 390 other native files, including the signed TGA/HGT pair and river layers, match the qualified baseline inventory.

Protections are independently reconstructed: every town/port and its 3×3 ring, every non-black feature pixel and its 3×3 ring, the 5×5 ring of water pixels, and the complete physical-barrier mask. Changed cells intersect none of these protections. The actual TGA header, PNG and full native diff are checked; this is not a synthetic/no-change test.

**Seven candidate guard regressions pass** separately: the original six test the delivered payload plus rejection of pointer input, already-applied crosswalk input, output replacement, a real forged change near a protected marker even with resealed payload hashes, and silent settlement-name migration; the seventh exercises both Windows path inventories through a real cold build and strict consumer. Temporary malformed inputs in those tests are guard evidence, not native qualification.

**Windows cold-rebuild correction, now independently cleared:** Windows QA reproduced a real producer bug in `0eb23a6`: both manifest comprehensions serialized relative paths with `str()`, emitting backslashes that the strict consumer correctly rejected. Both key sites now use `.as_posix()`; the consumer schema is unchanged. The seventh regression exercises actual cold production with `PureWindowsPath` semantics and both inventory key sets, requiring exact TGA/crosswalk/delta bytes and decoded-pixel equality for both PNGs. **PNG encodings and therefore manifest hashes may legitimately differ across Pillow/zlib versions**; each rebuilt output must match its own strict byte/hash receipt. The existing Windows owner subsequently reports **actual fresh Windows build → unchanged strict consumer 26/26 PASS at `430d333b3fb3af06d015b07af8b3142efedcc13d`**, with no receipt repair, plus **13/13 regressions PASS** (7 candidate + 6 route). Static route screens reproduce 599/619/625 with zero regressions and a 151-edge Ereğli route. The prior 16 independent scope/reversal checks were **reused, not rerun**, after eight critical committed payload/input files matched `0eb23a6`. Receipt SHA-256: `1485871e99151348c0b3fa178f5d0db66bf1b9101639ef803d4680c72dc26631`; this cloud executor did not directly inspect that Windows file. `PORTABLE-SUCCESSOR.json` records the attribution, exact source pin and limits. The original failed Windows build and historical Linux receipts remain preserved. The committed candidate's five payloads and manifest are unchanged; **the portability hold is closed, while geography/editor/native/location-readiness holds remain open**.

The exact source control separately passes **18 runtime-map reconstruction checks plus 8 successor checks**, and **16 physical-refinement checks**. The actual candidate also passes **all 16 physical-refinement checks** on a separate local review copy containing the real candidate TGA and unchanged other native files. Those checks cover coast/ground/signed-height agreement, physical barriers, rivers and crossings, and accessible marker carriers. The candidate independently reverses byte-for-byte to the source control. A cold rebuild reproduces all five payloads and the manifest byte-for-byte and passes a fresh independent consumer. These are source checks, not native compilation, editor rendering, movement or gameplay.

### Independent native-definition and terrain-route follow-up

`audit_region_routes.py` imports neither builder nor the first consumer. It derives its palette from **native `descr_regions.txt`**, joins all 1,874 rows, verifies an explicit bijection of all 1,844 black town and 625 white port pixels, and checks local region affiliation. It then tests cardinal routes through same-region land with **positive finite HGT centre heights, non-water/non-grey ground, and no audited physical barrier**. This closes the blindspot where local marker votes or a color-only component could pass without a terrain-mask route.

All 625 town–port pairs are screened on both source and candidate. **599 connect on dry land**. A conservative additional profile permits documented wet-green crossing components touching only that region's banks and connects **619**. The explicit source-crossing profile permits the baseline's green **water** crossing cells (negative finite height and water ground) without traversing any other region's colored land or assigning bridge ownership; it connects **625**. All three profiles are unchanged by R01; none is engine navigation or observed habitability. Six synthetic route guards separately reject blocked endpoints, terrain blockage hidden by continuous colors, diagonal bank attribution, multi-region bank assumptions, and crossing another region's colored land, while allowing an explicit wet crossing.

A separate deque BFS traces an actual **151-edge dry cardinal route** between Ereğli's preserved town and port on each raster. The minimum sampled centre height is **37.2991066 m**, and every cell passes the stated dry mask. The full path coordinates and per-port results are in `delivery/MARKER-TERRAIN-CONSUMER.json`. Route length is a raster metric, not gameplay travel time. Slope limits, army clearance, sea navigation, AI access and native engine interpretation remain untested. The 26 pairs requiring wet crossings must not be mislabeled as broken merely because the stricter dry-only screen cannot connect them.

## Reproduce without overwriting source or results

Dependencies: Python 3, NumPy, Pillow, SciPy and pyproj. Hydrate native source files first; leave archives alone. Commands from the repository root:

```sh
python -B regional-maps/anatolian-region-v1/build_candidate.py \
  --baseline-root . --output /path/to/NEW-review-directory
python -B regional-maps/anatolian-region-v1/verify_candidate.py \
  --baseline-root . --delivery /path/to/NEW-review-directory
python -B -m unittest discover -s regional-maps/anatolian-region-v1 -p 'test_candidate.py' -v
python -B regional-maps/anatolian-region-v1/audit_region_routes.py \
  --baseline-root . --delivery regional-maps/anatolian-region-v1/delivery
python -B -m unittest discover -s regional-maps/anatolian-region-v1 -p 'test_route_screen.py' -v
```

The builder rejects a wrong/modified/previously applied input and any existing output directory. It only creates new files, never edits the baseline. The consumer runs on actual native payloads independently of the builder. Delivered evidence pins all input and output byte identities. No ZIP or cumulative terrain packet is required.

## Integration and remaining gates

DLVA Development `01a18d26-cb17-740a-b727-20d89fc130fb` remains the sole integration writer; this map owner supplies an isolated branch for review. A newer naming successor must be explicitly reconciled and requalified: do not weaken source hashes or silently apply this `.5`-bound packet on an unknown source. The unchanged region raster hash alone does not establish complete source compatibility.

Current-main readback during the follow-up is **`c8881a316448547b57436c8ca2e889a7af652ec4`**, Source Edition **2026.10.31.6**. Its map raster, crosswalk, region/physical contracts, projection and barrier mask match the R01 source exactly. The 391-file native inventory differs in the two accepted naming files only: `text/expanded.txt` and `text/expanded_geo.txt`; build metadata also differs. `delivery/CURRENT-MAIN-COMPATIBILITY.json` records the full comparison. **R01 remains bound to `.5`; no automatic rebinding, main integration or full `.6` candidate qualification is claimed.**

Before any canonical acceptance, the coordinator needs to review the provisional core buffer and remaining shape/identity holds, integrate a new explicit map amendment and metadata identities into a separate successor, run its source and reversal proofs, and hand a safely isolated editor copy to the Windows owner. This packet supplies candidate assets and a reversible receipt, **not a changed canonical `CURRENT-BUILD.json` or a complete editor-ready source edition**.

Future cache handling must retain the old copy/hash, use a separate candidate root and a separately named generated cache, record the exact executable/data/campaign/source inputs and render outcome, and preserve unsaved work. No cache deletion or installation occurs here. Actual supported-editor rendering, native compilation and gameplay remain **not run** on this candidate. Town/port moves and faction territorial assignment remain deferred until the relevant geography gates are satisfied. J04 and every held terrain candidate stay inactive.
