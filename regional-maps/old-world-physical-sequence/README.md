# Old World physical-map sequence

This sequence continues the Europe-first physical work from the [Alpine delivery](../old-world-physical-v1/README.md), commit **b06ad6f57eec191771abcc8f3d66616f1ddaeb4e** in draft PR 11. The published native baseline remains **61422607177de62a4ea4b076778196146d21be43**, Source Edition **2026.10.30.3**. Published `data/`, combined manifests, download and runtime control stay unchanged. Original native packets, input receipts, deltas and original reports are frozen; [validator portability successor](portability-qa/README.md) **3be54c1e86a1adc32c62eea8adac6cac14c8cddd** changes only scalar report comparisons and adds regressions.

| Increment | Exact native parent | New height / roughness pixels | Interior mean difference from held-out zoom 8 |
| --- | --- | ---: | ---: |
| [01 — Alps](../old-world-physical-v1/README.md) | Published baseline | 44,621 / 52,369 | 151.53 → 29.18 m |
| [02 — Pyrenees](increments/02-pyrenees/README.md) | Exact 01 candidate | 13,313 / 16,733 | 91.44 → 21.85 m |
| [03 — Balkans and Adriatic neighbours](increments/03-balkans/README.md) | Exact 02 candidate | 72,861 / 85,381 | 88.16 → 20.34 m |
| [04 — Carpathians](increments/04-carpathians/README.md) | Exact 03 candidate | 31,401 / 42,723 | 44.30 → 15.52 m |
| [05 — Iberian interior](increments/05-iberia/README.md) | Exact 04 candidate | 52,512 / 66,077 | 54.44 → 15.84 m |
| [06 — British Isles](increments/06-british-isles/README.md) | Exact 05 candidate | 25,083 / 35,319 | 39.21 → 12.62 m |

These values measure agreement within one public terrain provider hierarchy. They do not establish independent surveyed accuracy or historical terrain reconstruction. Editor, map compilation, movement, ports/crossings, campaign, battle, end-turn and save/reload checks remain unrun. The Castile crash is not addressed or certified resolved.

## Parent and cumulative packet rules

Each increment pins the SHA-256 of its parent's `CANDIDATE.json` and all three native parent raster hashes. An incremental before/after delta applies only to that exact parent. Reversal runs in order back through every parent, then reconstructs the published baseline and its unchanged original runtime/source-marker proofs to sealed V3.

Each full native ZIP is **cumulative**: packet 02 already includes both Alps and Pyrenees and starts from the original published baseline. Do not stack full-raster ZIPs or apply the Alpine packet after a later packet. The builder refuses a wrong or modified parent, refuses existing output directories, and never installs into the user's game. The frozen first packet remains a separate reproducible historical delivery.

Where geographic windows meet, the finer-source coverage weight can only increase. The new window cannot reset an earlier full-quality area to coarse terrain. Exact water and shore bands, all town/port platforms, categorical ground/climate, region identity/borders, physical access masks, river source/routing and crossings remain protected. The roughness dependency area is recomputed using the same retained local-relief rule. Numerical source fields and masks drive changes; no decorative smoothing or invented landforms are introduced.

## Geography before elevation

Every increment records a pre-elevation geography gate: land/water reference points, mainland connectivity on the existing land/green-crossing graph, agreement with the pinned natural land/lake mask, and the current 16 physical-map checks. This checks the current representation before making height changes. A coastline is retained when the bounded review finds no verified defect; modern reference disagreement or a visual impression alone does not authorize changing a medieval shore or gameplay passage.

In the Pyrenees window, the current native land mask agrees exactly with the pinned natural land/lake mask: **zero** land-to-water or water-to-land differences. Bay of Biscay and Gulf of Lions points are water; Madrid, Paris and Andorra points are land, connected through the existing land/crossing graph. The existing shared-node signs and water ground pass. Consequently, there is no justified coast edit in this increment. This does not certify every local or campaign-date shoreline.

The Arctic wedge and angular desert patches retain the findings from the first handoff: authored navigation/access masks, rather than demonstrated source corruption. Region redesign and the Americas remain deferred.

The read-only [coast provenance audit](coast-evidence/provenance.json) accounts for **all 3,371** inherited natural-land-to-water differences in the current frame, in both directions: every actual cut is declared and every in-frame declaration is realized. There are **zero** natural-water-to-native-land additions. Of these cuts, **3,208** fall in the existing Old World geographic domain: 3,024 river-port cuts, 177 passage cuts and seven island-strait repairs. Source archive, natural mask and ledger hashes are pinned; original ledger coordinates translate by the documented −521 image columns. Five dedicated provenance regressions join the seven sequence regressions. This checks source fidelity and explicit amendments, not independent or historical coastline accuracy, and it changes no land/water cell.

## Area selection and source consistency

The [area study](area-study.json) used the same projection, physical-node sampling, quantization, protected platforms/shore bands and held-out zoom-8 comparison for three predefined windows:

| Area | Interior nodes | Parent mean difference | Candidate mean difference | Mean reduction |
| --- | ---: | ---: | ---: | ---: |
| Pyrenees | 13,785 | 91.44 m | 21.85 m | 69.60 m |
| Balkans | 91,883 | 85.76 m | 20.26 m | 65.50 m |
| Carpathians | 66,633 | 47.41 m | 15.66 m | 31.76 m |

Pyrenees was selected for the largest mean reduction per interior node and the smallest, nonoverlapping next scope. Balkans and Carpathians followed, with actual increment measurements excluding already fully refined parent nodes. Different study-window sizes mean these are not a survey of all possible areas or a proof of a global optimum. The study itself contains measurements only; applied results are recorded per increment. Further areas are compared before application.

The [second study](area-study-2-partial.json) completed cached comparisons for the Apennines, Iberian interior and British Isles. Iberia had the largest mean reduction among those completed windows and was applied next, with existing Pyrenean coverage protected. Acquisition for Scandinavia and the later planned areas was interrupted by executor HTTP 503 transport failures; absent measurements are not filled or treated as completed. The checked code and available source data remain usable offline.

Every increment pins raw tile URLs, hashes and lengths, projected coordinates, sampled zoom-5/7/8 arrays, the original source edition and its parent. Zoom 8 is held out of the output recipe. The original zoom-5 region-centre samples are checked against the pinned method archive to detect projection or half-pixel mistakes. The same [Terrarium encoding](https://github.com/tilezen/joerd/blob/master/docs/formats.md), [Robinson projection](https://proj.org/en/stable/operations/projections/robin.html) and [provider attribution](../../docs/world-redraw/terrain-provider-attribution.md) apply throughout.

Increment 06 explicitly preserves the original pre-crop arithmetic when sampling the mathematically identical physical grid. This recovers a single near-zero coarse sample exactly instead of accepting a numerical tolerance in reference arrays. The archived original edge plus the documented crop offset must equal the current edge exactly; current map frame and mask calculations stay unchanged. Original 01–05 sampling recipes remain frozen. The complete 06 native result is byte-identical before and after this sampling correction; the [diagnosis](increments/06-british-isles/evidence/sampling-arithmetic-diagnosis.json) records the coastal Rogaland sample outside the applied British scope, its minimum encoded land height, and exact hashes. Reference-array registration, native rasters and reversal remain exact.

## Reproduce

Use a hydrated checkout containing the frozen first delivery and the original published native bytes. Install task dependencies in a separate virtual environment. Build the exact first candidate before its successor:

```sh
python -B regional-maps/old-world-physical-v1/candidate.py build --candidate /new/external/alps
python -B regional-maps/old-world-physical-sequence/reproduce_reference.py --spec regional-maps/old-world-physical-sequence/increments/02-pyrenees/inputs/sources.json --cache /path/to/public-cache --output /path/to/reproduction.json
python -B regional-maps/old-world-physical-sequence/sequence.py build --parent /new/external/alps --spec regional-maps/old-world-physical-sequence/increments/02-pyrenees/inputs/sources.json --candidate /new/external/pyrenees
python -B regional-maps/old-world-physical-sequence/sequence.py verify --parent /new/external/alps --spec regional-maps/old-world-physical-sequence/increments/02-pyrenees/inputs/sources.json --candidate /new/external/pyrenees
python -B -m unittest discover -s regional-maps/old-world-physical-v1/tests -v
python -B -m unittest discover -s regional-maps/old-world-physical-sequence/tests -v
```

Baseline manifests retained in the external candidate identify the original control; they are not rewritten to make an unintegrated candidate claim to be a combined edition. Use the sequence verifier on that candidate. The coordinator must select an exact aggregate, integrate its chained receipt, refresh dependent source/manifests and package qualification, verify a fresh extraction, then use a separate installed identity and rebuilt test cache for native tests. No merge, installation, cache rebuild or runtime claim occurs in this workstream.
