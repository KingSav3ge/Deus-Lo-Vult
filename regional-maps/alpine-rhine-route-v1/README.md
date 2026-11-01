# Alpine Rhine: isolated two-pixel route proposal

This candidate replaces one raster corner with the other corner of the same square. It improves agreement with **both** captured modern river references while preserving the whole35-node cardinal component, white source and endpoints. The current native files remain unchanged; the proposal exists only in `delivery/candidate/map_features.tga`.

Baseline: frozen Main `.7` **`4cac49448cf89e734ff06c945ae0b9a94c608cd2`**, checkpoint `dlva-source-edition-20261031.7`. Branch: `dlva/map/alpine-rhine-route-only`. It includes the read-only Rhône diagnosis/captures, cherry-picked as `16ba17d` from published `b1b93eb2cf85be2db149b2d36ffd5001a6964c2b`. That diagnosis used its explicit `.6` control; **this candidate independently binds `.7` metadata and all391 native files**. No F03, region pilot or J04 raster is applied or stacked.

| Native image coordinate | Before RGB | After RGB | Game coordinate |
| --- | --- | --- | --- |
| `[3005,674]` | blue `[0,0,255]` | black `[0,0,0]` | `[3005,1365]` |
| `[3006,673]` | black `[0,0,0]` | blue `[0,0,255]` | `[3006,1366]` |

Image origin is top-left; `game_y=2039-image_y`. Exactly **2pixels / 2raw blue-channel bytes** change on the full4080×2040 frame. Raw-byte reversal restores source feature SHA256 `801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88`. Candidate SHA256: **`dd23981ac84a3efd96133544bbe665e08b2201ea0c68096af49921f74e6ac5f4`**.

## Qualification

- Delivered and fresh cold-build independent consumer: **22/22 each**. The consumer imports no producer, decodes native TGA independently and reconstructs both references from raw sources.
- Actual isolated391-file native copy: only features differ;390 files are byte-identical. This includes signed heights, roughness, ground, climate, regions, definitions, campaign/547 owners and all town/port data. The three geography contracts and crosswalk remain exact.
- Actual candidate physical audit: **16/16**. Unchanged `.7` source chain: **18+8**. This latter check is a source **control**, not an approved chain amendment for the candidate.
- **11 regressions** pass, including real cold build with Windows-style `relative_to` objects followed by the unchanged strict consumer; wrong edition/pointers/stacking/extra native payload/out-of-scope pixel rejection; full-frame and disjoint-reference guards; complete pagination; and a real alternative Rhine corner that reduces accumulated rise but loses6 Swiss/30 Natural Earth reverse samples.
- Both complete frozen **selections**, sampled across the full native frame: **229 Swiss/551 Natural Earth reverse samples, zero pointwise losses**. Both references have nonworsening dense forward maximum and sum-squared distances (681 samples per35-node path). New blue lies within the original0.75-tile Swiss bound. No old routing ROI clips the references.
- The maximum sampling coordinate step is0.05tile. The reported0.04tile continuous cover bound is conservative; this is **sampled fidelity**, not proof of pointwise continuous nonworsening or surveyed medieval channel truth.
- Actual unchanged HGT centre profile: accumulated positive rise **1939.553375 → 1715.758698m**; maximum positive step **522.1875m unchanged**. Profile improvement is secondary to geography gates and establishes no engine flow. Height TGA/HGT agreement is inherited from the exact full-grid diagnosis/native-byte parity; no height edit is staged.

The bounded Swiss named selection leaves an inherited maximum forward offset of16.33 projected km; it is unchanged by this corner. Natural Earth's maximum decreases5.60→4.12 projected km. These residuals and the generalized reference coverage prevent any whole-river or whole-map accuracy claim. Detailed metrics and all reference sample pairs are in `delivery/CONSUMER-VALIDATION.json`.

![Feature comparison](delivery/RHINE-BEFORE-AFTER.png)

![Unchanged-terrain profile](delivery/RHINE-TERRAIN-PROFILE.png)

## Reference reconstruction

The frozen Swiss acquisition in `../rhone-height-diagnosis-v1/inputs/alpine-rhine-swiss-reference/` has17 raw responses, matching receipts/URLs and the preserved initial selection. Requested bbox `[8.6,46.5,9.8,47.55]`, limit200, offsets0..3200, language en, geographic coordinates. Actual row counts are `[202,202,202,202] + [200]×12 + [178]`; overlapping identical feature IDs are deduplicated to3182. The first short page terminates acquisition. The consumer checks these actual counts, exact file inventory, URLs, offsets, raw hashes and duplicate consistency; it does not silently assume exactly200 returned rows.

The initial exact `Rhein`/`Vorderrhein` selector found13/0 and is preserved. The explicit derived provider-name selector `Rhein`/`Rein Anteriur` selects13/6 natural LineStrings,145 independent segments. This documents the Romansh label rather than overwriting the absent-name result. It is a bounded named-natural selection, not every headwater or lake outlet. Source: [swissTLMRegio](https://www.swisstopo.admin.ch/en/landscape-model-swisstlmregio), [documented identify API](https://docs.geo.admin.ch/access-data/identify-features.html), ©swisstopo.

The existing immutable world-method archive supplies Natural Earth10m rivers raw member SHA256 `bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a`. Exact unique selector: `name=Rhein`, `rivernum=105`, `featurecla=River`, MultiLineString line indices1,2 (31+21 vertices,50 segments). Line0 is a separate lower/lake-outlet reach and is explicitly excluded. Disjoint lines are never joined. Source: [Natural Earth rivers](https://www.naturalearthdata.com/downloads/10m-physical-vectors/10m-rivers-lake-centerlines/), public domain. Modern generalized geometry is not a medieval channel reconstruction.

## Independent Windows reproduction

Use Python3.11+ with `numpy`, `Pillow`, `pyproj`, `scipy`; optional figure regeneration needs `matplotlib`. Use a **new isolated worktree** at the exact published candidate commit. Preserve canonical `.7`, unsaved maps and prior failed evidence. No UI, editor or game launch is needed. From an existing repository:

```powershell
git fetch origin dlva/map/alpine-rhine-route-only
$dlvaPreviousSmudge = $env:GIT_LFS_SKIP_SMUDGE
try {
    $env:GIT_LFS_SKIP_SMUDGE = '1'
    # Substitute the exact candidate commit supplied with this handoff.
    git worktree add --detach C:/CodexScratch/dlva-rhine-route <candidate-commit>
} finally { $env:GIT_LFS_SKIP_SMUDGE = $dlvaPreviousSmudge }
Set-Location C:/CodexScratch/dlva-rhine-route
git lfs pull --include="data/**,regional-maps/alpine-rhine-route-v1/delivery/candidate/*.tga" --exclude="downloads/**,**/*.zip"
python -B regional-maps/alpine-rhine-route-v1/verify_evidence.py
python -B regional-maps/alpine-rhine-route-v1/review_delivery.py --baseline-root . --delivery regional-maps/alpine-rhine-route-v1/delivery --output C:/CodexScratch/rhine-review-new
python -B -m unittest discover -s regional-maps/alpine-rhine-route-v1 -p test_candidate.py -v
```

Every output directory must be new. `review_delivery.py` requires all three explicit arguments. It validates the delivered candidate, cold-builds from exact `.7`, consumes the new output, compares native/ledger/manifest bytes, copies and independently hashes all391 native files, runs physical checks against that isolated copy, and checks the unchanged source chain. It writes `DELIVERED-CONSUMER.json`, `COLD-CONSUMER.json`, `NATIVE-SCOPE.json`, `PHYSICAL.json`, `SOURCE-CHAIN.json` and `SUMMARY.json` beneath the output. Expected summary: `PASS_BOUNDED_SOURCE_ONLY`,22+22 consumer,16 physical,18+8 control,391 native/390 unchanged, cold byte identity true; every native/editor/navigation/gameplay/location gate false. It never activates this copy. The11 regression fixtures stay distinct from real candidate evidence.

For a new cold payload alone:

```powershell
python -B regional-maps/alpine-rhine-route-v1/build_candidate.py --baseline-root . --output C:/CodexScratch/rhine-cold-new
python -B regional-maps/alpine-rhine-route-v1/qualify_candidate.py --baseline-root . --delivery C:/CodexScratch/rhine-cold-new
```

The expected consumer status is `PASS_SOURCE_REVIEW_NATIVE_HELD`. Receipt keys are POSIX on all platforms, with exact completeness/hash gates. Native TGA bytes must reproduce. PNG figures are illustrative; cross-version encoded PNG byte identity is not claimed. Frozen images match their own evidence hashes. Existing reference archives are read only; no archive, source cache or network acquisition is created during these commands.

## Remaining gates

This is a reviewable **source-only** increment, `promotable=false`. Actual Windows cold QA of this new candidate is pending; the path-policy regression is not an observed Windows run. No native editor rendering, compilation, engine river-mesh sampling, navigation or gameplay is certified. The Rhône high bank remains intact, with source evidence supporting a hillside sample and native interpretation unresolved. J04 and other held terrain stay inactive. Whole-map geography and location readiness remain open.

See [HANDOFF.md](HANDOFF.md), [PHASE-GATES.json](PHASE-GATES.json) and [INTEGRATION-CACHE-PLAN.md](INTEGRATION-CACHE-PLAN.md). Integration belongs to `01a18d26`; Windows verification belongs to `01a18f92`. Towns/ports follow qualified geography; faction territories follow locations. No locations, regions, IDs, crosswalks, actors or ownership move here.
