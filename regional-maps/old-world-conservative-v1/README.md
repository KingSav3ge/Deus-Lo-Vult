# Conservative Old World source fallback — H05

**Unpromoted source-review alternative, rebuilt from qualified main6142260.** H05 retains the five completed Pyrenean, Balkan, Carpathian, Iberian and British terrain refinements while withholding the original Alpine increment and Rhône feature changes. It preserves **exact qualified height, roughness and HGT bytes around Chur and the Upper Rhône**, and the entire original native feature raster. This implements the instruction to retain the earlier control where a supported correction is unavailable, without sculpting a local terrain patch around a score. The full [C07/F03 review](../old-world-source-quality-v1/evidence/combined-C07-F03/README.md) remains separately preserved with its native holds open.

![Qualified source, full review and conservative fallback in the same Europe viewport](evidence/Europe-source-full-conservative.png)

![The original Alpine source increment and retained qualified controls](evidence/Alpine-control-source-full-conservative.png)

The Chur apron study showed that extending a protected footprint can return the headline boundary step to 447.59 m while leaving the larger 1,417.37 m terrain step unchanged and worsening agreement with the reference. No such apron is selected. H05 instead starts from the exact qualified source and cold-rebuilds only the other five frozen regions, in their original order and with the same two fixed coast-land bands, marker platforms, overlap rules, roughness derivation, source arrays and validation criteria. No new area, reference or projection is introduced. Some eastern Alpine terrain can still be refined by overlapping Balkan/Carpathian scopes; withholding the original Alpine increment does not assert that an entire geographic rectangle remains coarse. The two named control windows are explicitly byte-checked.

The known Carpathian fine-source pixel is excluded from **both previous and new coverage weights** on every applicable step, so a later overlap cannot silently reintroduce it. The sole positive-support physical node `[6278,1228]` retains exact published RGB `[6,6,6]` and HGT **223.7946 m**. This is baseline retention, not fitting to zoom-8 elevation, raw-tile replacement or smoothing. Its complete support/raw-source evidence is preserved in [C07](../old-world-source-quality-v1/README.md). Unknown or odd-centre exclusions are rejected until their roughness policy is explicitly reviewed.

The result changes **197,809 unique height nodes** and **247,685 unique roughness nodes** versus qualified source. All **388 other native files** remain byte-identical, including the entire original feature graph, coast/lake geometry, region IDs, town/port positions, ground/climate, access and ownership. Every source, ford, strategic crossing and sparse feature stays exact. The prior accepted white source repair at image `[3478,1021]` remains intact. No region redesign, political/religious assignment, Americas work or map-extent change occurs.

All five new-interior held-out checks retain the established improvement gate. These are comparisons within one terrain-provider hierarchy, not independent surveyed accuracy:

| Applied frozen pass | Interior samples | Mean absolute difference to zoom8, before → after (m) |
| --- | ---: | ---: |
| H01 Pyrenees | 13,785 | 91.44 → 21.85 |
| H02 Balkans | 91,883 | 88.88 → 20.26 |
| H03 Carpathians | 54,835 | 44.42 → 15.52 |
| H04 Iberia | 71,799 | 54.44 → 15.84 |
| H05 Britain | 43,249 | 39.21 → 12.62 |

[Producer validation](evidence/validation.json) passes **13/13**, including exact cold recipe reproduction, frozen source identities, overlaps, source exclusion, all unchanged native files, both retained control windows, five new H-chain reversals to original source, all 16 physical checks and original 18 + 8 proofs. [Independent fresh-consumer validation](evidence/independent-fresh-consumer-validation.json) passes **16/16**, starting from fresh qualified source. It reads native TGA/HGT byte layouts without the producer, checks every file, verifies the exact changed-node masks and all **33,305,041 signed HGT values against independent exact-decimal quantization tables**, and confirms both control windows. Four exclusion regressions cover overlap/reintroduction, half-open bounds and rejection of unsupported policies. Only scalar quality reports use the established 1e-9 m absolute + 1e-12 relative tolerance; native bytes, paths, arrays, counts and hashes remain exact.

The retained Chur boundary edge is exactly **447.5894 m**, and every centre-height bit on the original 35-node Upper Rhône path is exact qualified control, with maximum positive centre step **783.2813 m**. This withholds the full candidate's changed local data; it does not certify the earlier control's game behavior or close the full Alpine/F03 native review holds. **All native editor/access/rendering/campaign/release gates remain unrun, `promotable=false`, and Castile remains unverified.**

The broader [joint diagnostics](evidence/joint-review/river-height-diagnostics.json) remain explicit: 519 exact anchored components, 158 unique diagnostic tree profiles, 361 ambiguous-exit components excluded from oriented profiles, 15 components with changed heights and four changed diagnostic profiles. Two Iberian-region profiles still have increased maximum centre rises, **298.39 → 559.49 m** at source anchor `[2806,758]` and **149.20 → 447.59 m** at `[2835,780]`. Those are sampling/native-review cases, not proof of surveyed flow or an instruction to incise terrain. The [sparse-feature/platform audit](evidence/joint-review/sparse-features-platforms.json) retains all 11 red/65 yellow targets and all **2,469 exact protected footprints**; 186 surrounding platform edges change, 135 increase and 51 decrease. Encoded support under the provisional cliff diagnostic stays 55/65, with one changed loss/gain outcome. No feature is moved to force a diagnostic score. These findings prevent treating structural passes as blanket playability qualification.

Qualified source: **61422607177de62a4ea4b076778196146d21be43**, Edition 2026.10.30.3, build SHA-256 `3062e41dc69fde3f2a678f6d2f97fe0a893df5eeeea59d7a14904d93e40e5ef1`. [Full H05 packet](evidence/DLVA-H05-conservative-old-world.zip): **28,587,913 bytes**, SHA-256 `c2fb6145e7838a78c3525819b6769d43f408a69bd6ab1638169a6edfb08e3c9d`. Manifest SHA-256: `bb079de9ce7a95f4b6ca8d6f7000623663daae878e85dfdc651199397d45941d`.

| Native result | SHA-256 |
| --- | --- |
| `map_heights.tga` | `0105b22e23ee3ed4415fad4452ca02e93c54714bf2ab9b9673ec2c000d497bfe` |
| `map_heights.hgt` | `811912dfb04458f19bd5be4badde7e1515ec84c901930bd6ec36d01c3c2dc7f9` |
| `map_roughness.tga` | `9b5783fca80d52890a66cd7c94dee9860e9f711771fbe7cd47a809f38b16d499` |
| `map_features.tga` — unchanged qualified source | `801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88` |

**Apply this full three-terrain-map packet once only to exact qualified source6142260 in a separate review tree. Do not stack it with C06, C07, F03, the full review or any other cumulative packet.** H01–H05 deltas belong to this separate cold-built chain; they do not apply to similarly named original increments. Published native/current download and runtime control are unchanged. Eventual integration still requires canonical manifest/receipt refresh, fresh extraction and all native gates.

```sh
python -B regional-maps/old-world-conservative-v1/candidate.py build --candidate /new/external-H05
python -B regional-maps/old-world-conservative-v1/candidate.py verify --candidate /new/external-H05
python -B regional-maps/old-world-conservative-v1/verify_delivery.py
python -B -m unittest discover -s regional-maps/old-world-conservative-v1/tests -v
python -B regional-maps/old-world-conservative-v1/render_comparison.py --full /new/exact-C07-F03 --conservative /new/exact-H05
```

Use hydrated qualified source and task-local dependencies. The original five acquisition receipts and arrays remain pinned in [inputs/sources.json](inputs/sources.json); terrain format/attribution remains in their original source documentation. Previews use identical viewports/colours/hillshade and are not game screenshots. No game/editor/cache execution, installation, merge/main push, environment setting change or release qualification occurred. Library prepared upload remains paused after HTTP401; the separately denied expanded PR11 metadata update remains pending explicit approval. Neither blocked action is retried here.
