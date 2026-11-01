# Bolu core inclusion, freshly bound to cd25

This is one isolated **region-color/derived-area proposal**, rebuilt from exact
`cd25dcbf4a99e652f0adf759a3afed986041047a` (.7). The old430d333 `.5` packet
is a recipe/reference only: this builder neither reads nor applies its payload
or ledger. Nothing is installed in active `data/`; Main and all391 native files
remain the selected baseline. No new edition or ZIP is produced.

The Pleiades844879 locality/extent identifies Bithynion/Claudiopolis with Bolu.
Its core at31.5858565E40.7561925N falls in current Eregli ID347. The bounded
three-tile buffer from that core towards the preserved Bithynium town recomputes
64 unprotected Eregli cells, giving them the existing Bithynium ID756/color.
This supports locality-core inclusion; it is **not a surveyed medieval frontier**.
The inherited town remains8.67tiles/43.54geodesic-km east of the representative
core. Bithynium's elongation worsens1.396→2.736; this increment does not solve
the whole corridor-shaped region or impose uniform province areas.

| Contract | Current cd25 | Isolated candidate |
| --- | --- | --- |
| Eregli347, RGB89/189/101 | 2061tiles | 1997tiles |
| Bithynium756, RGB222/122/27 | 77tiles | 141tiles |
| Unique changed pixels / raw native bytes | — | 64 /192 |
| Both changed regions | Single town-connected components | Same |
| Region adjacency | Baseline | No additions/removals |
| Definitions / towns / ports / owned fixture towns | 1874 /1844 /625 /547 | Exact |

The candidate crosswalk changes **two derived numeric tokens only**, preserving
all source fields/order and UTF-8/CRLF bytes. Native header/trailer are exact;
both TGA and crosswalk reverse byte-for-byte to cd25. Marker/feature3×3 rings,
water5×5 exclusion and complete physical barriers are protected. Heights,
roughness, coast/water, rivers, IDs, native slots, names, all location coordinates,
scenario ownership and newer accepted localization files are untouched.

## Area evidence included for independent replay

Coordinates are native top-left image coordinates with exclusive upper bounds.
Projection is the pinned spherical Robinson lon0=-60, pitch5146.083829m;
image_y=2039-game_y. Geographic ranges below are **corner envelopes** of inverse
projection, not rectangular acceptance polygons.

| Area | Image box | Geographic corner envelope |
| --- | --- | --- |
| Land/region dependencies | [3398,775,3511,894) |28.39135–37.69843E,36.42669–42.19150N|
| Sea gateways |[3328,776,3426,832)|25.48919–32.58492E,39.42396–42.14282N|
| Bolu core/pilot |[3414,796,3432,812)|31.00781–32.45225E,40.39347–41.17025N|
| Heraclea/current-port context |[3408,786,3423,798)|30.97627–32.15824E,41.07310–41.65631N|

The land and sea windows respectively cover13447/5488cells and54253/22261
height nodes (overlapping windows, not additive coverage). Current HGT/TGA bits,
finite/sign/ground/marker checks and frozen uniform roughness rule agree. All
native feature pixels in both windows are black. Native water reaches Aegean
control through both straits in116static edges; this is not engine navigation.
The11 regional-reference differences in the sea window exactly reproduce the
existing3Bosphorus+8Dardanelles natural-strait receipts, separately from Suez.

**Coarse and fine references stay separate.** The archived regional land mask
agrees with the Heraclea native window exactly. The finer, frozen NE10 land
member is rasterized with the original Pillow polygon exterior-minus-holes
rule, then MultiPolygon union. Actual `land-fine-land.npy`/`sea-fine-land.npy`,
original captured masks, exact provider-member SHA, selector/code, reports and
comparison figure are supplied. This same-family modern generalized context is
not independent medieval shoreline surveying. Eight cells remain provisional:
`[3421,786],[3418,788],[3417,789],[3413,791],[3414,791],[3412,792],[3409,796],[3410,796]`.
Each has an opposite native land/water cell one cardinal tile away. No coast edit
is proposed. Bolu's288/288land cells have zero fine-reference disagreements.

`evidence/initial-area/` preserves the original scratch reports, script, figure
and actual fine masks unchanged. `area-measured/` is the new portable replay on
cd25; `REFERENCE-SOURCES.json` pins original method archive/members, projection,
date limits and raw bytes. The existing archive is read-only source evidence;
no archive is created. `evidence/DEVELOPMENT-CHECKPOINTS.json` preserves first
portable-boundary/CRLF decisions and the failed harness import trace. No failed
attempt is recast as a pass.

## Holds and local readiness

Bolu land and the Heraclea coast support **coarse local proposals**, subject to
region/alias decisions and the eight shoreline cells. Exact coordinates are not
finalized. The candidate contains the captured Bolu extent's27sample points
without moving the town. Eregli's inland Cybistra-like town and Black Sea
Heraclea-like port are NOT silently assigned a new identity or historical link.
The historical-metadata owner's dated-alias annex is pinned separately at
[`0ecaa4914b05b7d2b574847f873e69e53595ddbb`](https://github.com/KingSav3ge/Deus-Lo-Vult/tree/0ecaa4914b05b7d2b574847f873e69e53595ddbb/historical-registry/research/anatolian-place-identities-v1).
Its final declared15checks/11tests are owner evidence;14/10 belong to initialc140.
Exact nine-file scope and raw hashes were read here (`SEMANTIC-ANNEX.json`), without
copying or applying its mappings. Independent final-pin Windows qualification is
pending. It supports the locality core only, retaining the uncertain port binding,
marker offset and frontier limits.

The151-edge dry same-ID path is an inherited diagnostic, **not an approved
historical town–port pair or access proof**. Frozen NE10feature710 intersects it
twice while native drainage is absent. See `KIZILIRMAK-DISPOSITION.md`. There is
no river/course/bridge/ford/port-link correction in this packet. The river finding
does not freeze otherwise stable local Bolu/Heraclea proposals.

Geography/layer/region acceptance precedes local towns/ports, then territories.
Native compilation, exact-candidate editor rendering, pathfinding, navigation
and gameplay remain unrun. Old430/J04/Rhône/Rhine packets remain inactive and
separate; never stack them or apply this proposal over an already modified map.

## Replay (existing NumPy, Pillow, SciPy, pyproj; no Matplotlib)

Use a NEW isolated checkout at the published successor pin. Hydrate exact LFS
objects without downloading optional ZIPs:

```sh
git lfs pull --include="data/**,regional-maps/bolu-core-cd25-v1/delivery/candidate/*.tga" --exclude="downloads/**,**/*.zip"
python -B regional-maps/bolu-core-cd25-v1/verify_candidate.py --baseline-root . --delivery regional-maps/bolu-core-cd25-v1/delivery
python -B regional-maps/bolu-core-cd25-v1/verify_area.py --baseline-root . --evidence regional-maps/bolu-core-cd25-v1/area-measured
python -B regional-maps/bolu-core-cd25-v1/check_reconstruction.py --baseline-root . --delivery regional-maps/bolu-core-cd25-v1/delivery
python -B -m unittest discover -s regional-maps/bolu-core-cd25-v1 -p "test_*.py" -v
```

Cold outputs **must be new directories outside active data**. Substitute new
absolute Windows scratch paths as appropriate; preserve published evidence:

```sh
python -B regional-maps/bolu-core-cd25-v1/build_candidate.py --baseline-root . --output /scratch/NEW-bolu-candidate
python -B regional-maps/bolu-core-cd25-v1/verify_candidate.py --baseline-root . --delivery /scratch/NEW-bolu-candidate
python -B regional-maps/bolu-core-cd25-v1/audit_area.py --baseline-root . --output /scratch/NEW-bolu-area
python -B regional-maps/bolu-core-cd25-v1/verify_area.py --baseline-root . --evidence /scratch/NEW-bolu-area
```

Expected outputs: candidate verifier28checks; area consumer24checks;
candidate physical16checks, baseline reconstruction18+8;24regressions
(11candidate+7area+6route guards). Source/consumer outputs are JSON; tests use
standard unittest output. Supplied payload hashes/keys/counts are strict; cold
reports retain absolute1e-5 numeric tolerance and integer/Boolean/mask exactness.
Each cold output must pass its own receipt. PNG decoded pixels must agree;
encoded PNG byte identity across Pillow/zlib versions is not asserted.

`render_review.py` optionally generates new Pillow-only figures in a NEW output
directory with `--baseline-root`, `--delivery`, `--area`, `--output`. Supplied
`review/` figures were actually rendered here; original figure is attributed as
the earlier capture. Windows qualification must report the exact successor pin,
actual results and fresh/reused distinctions; old430 acceptance does not transfer.
