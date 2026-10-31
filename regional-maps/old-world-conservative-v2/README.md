# Conservative Old World source review — J04

**J04 withholds the original Alpine and Iberian terrain passes, and all Rhône feature changes.** It cold-rebuilds only the four already reviewed **Pyrenees, Balkans, Carpathians and British Isles** passes from qualified source `61422607177de62a4ea4b076778196146d21be43`, Edition 2026.10.30.3. No new area, reference, shoreline, projection, protected-platform policy or river geometry is introduced. H05 and the full C07/F03 review remain immutable alternatives with their documented holds; J04 is a separate source candidate, not an overlay on either.

![Source, earlier H05 and J04 in the same Europe viewport](evidence/Europe-source-H05-J04.png)

![Iberian controls and retained northern Pyrenean overlap](evidence/Iberian-controls-source-H05-J04.png)

The [frozen-pass attribution](evidence/H05-Iberian-pass-attribution.json) identifies the original Iberian pass as the sole cause of both remaining H05 increased diagnostic profile maxima. The Pyrenean pass changes some upstream samples, but neither maximum; Balkans, Carpathians and Britain do not touch these paths. Withholding the complete original Iberian pass is reproducible and avoids inventing a locally carved river corridor or an unsupported transition collar.

| Native graph anchor, image coordinates | Qualified maximum positive centre step (m) | H05 (m) | J04 (m) |
| --- | ---: | ---: | ---: |
| `[2806,758]` | 298.392845 | 559.486633 | 298.392845 |
| `[2835,780]` | 149.196442 | 447.589355 | 149.196442 |

This restores **both maxima**, not every height sample on the paths or all Iberian terrain. Original Pyrenean overlap remains in northern Iberia: the first path's accumulated diagnostic rise changes **3,543.414974 → 3,804.508724 m**, with steps exceeding two native land quanta **8 → 11**; the second changes **2,200.647232 → 2,237.946365 m**, with that count unchanged at six. These are explicit source/native-review limits. The graph's white anchors and uniquely water-adjacent terminals do not establish surveyed flow direction; region-centre samples can fall on banks and protected terrain. No feature is moved or terrain incised to force these values.

The complete [river diagnostic](evidence/river-height-diagnostics.json) retains **519** single-anchor tree components, **158** uniquely oriented diagnostic profiles and **361** ambiguous-exit components excluded from orientation. Twelve components and four profiles have changed sampled heights. **Zero of the 158 profiles has an increased maximum positive centre step.** A new producer gate rejects any such increase; the fresh consumer separately traces the unchanged native feature graph and independently measures all 158 profiles from native HGT bytes.

J04 preserves the original **two fixed shore-land bands**, all coast/lake geometry, all **2,469 protected town/port footprints**, IDs, access, ownership and every original feature/source/ford/crossing byte, including the accepted source repair at `[3478,1021]`. J04 changes **146,232 unique height nodes** and **183,649 unique roughness nodes**. All **388 nonterrain native files** remain exact. Chur and Upper Rhône three-raster source windows remain exact qualified control, as do both held Iberian worst-edge windows. Chur's reported boundary edge stays **447.589355 m**; all 35 original Rhône centre samples remain exact, maximum rise **783.281250 m**. This preserves earlier source control and does not certify its game behavior.

The known Carpathian source-quality exclusion is propagated through both previous and new weights on every pass. Only physical node `[6278,1228]` has positive support from the diagnosed anomalous raw source pixel; it retains exact qualified RGB `[6,6,6]` and signed HGT **223.794632 m**. There is no raw-tile editing, smoothing or held-out fitting. See [C07 source-quality evidence](../old-world-source-quality-v1/README.md).

The four original source receipts/arrays, scopes, aprons, overlap reproduction, roughness model and eight-node guards remain unchanged. Mean absolute differences against held-out zoom8 are **91.44 → 21.85 m** (Pyrenees), **88.88 → 20.26 m** (Balkans), **44.42 → 15.52 m** (Carpathians) and **39.21 → 12.62 m** (Britain). These measure agreement within one terrain-provider hierarchy, not independent surveyed accuracy. Coastlines remain unchanged because the existing physical audit verifies all declared water cuts and no supported shoreline defect was identified; authored access/navigation masks are not cosmetically smoothed.

[Producer verification](evidence/validation.json): **14/14**, including exact cold recipe, all 391 native files, four exact control windows, all 158 profile maxima, four J-chain reversals to qualified source, original 18 + 8 proofs and all 16 physical checks. [Independent fresh extraction](evidence/independent-fresh-consumer-validation.json): **18/18**, including separate native layout readers, exact changed-node masks, all **33,305,041** HGT values against exact-decimal quantization tables, independently traced profiles, original complete features and all unchanged files. Five new regressions test the real Iberian increase, missing/failed profile evidence, independent tracing and ambiguous exits. Original H05 and earlier frozen evidence are unchanged. Scalar quality reports alone use the existing 1e-9 m absolute + 1e-12 relative tolerance; bytes, hashes, counts, paths and native arrays stay exact.

The [sparse-feature/platform report](evidence/sparse-features-platforms.json) records remaining surrounding-edge and provisional cliff diagnostics explicitly. Protected footprints are exact; 147 surrounding maximum platform edges change (105 increase, 42 decrease). Provisional encoded cliff support remains 55/65, with the same single changed loss at `[3129,740]` and compensating gain. These diagnostics remain native-review limits; adjacent terrain can still change. **All native access/rendering/editor/cache/campaign/battle/end-turn/save gates remain unrun, `promotable=false`, and Castile remains unverified.** Regions, Americas and political/religious assignments remain deferred.

[Full J04 three-terrain-map packet](evidence/DLVA-J04-conservative-old-world.zip): **28,549,964 bytes**, SHA-256 `8fb4d6ffa3e9791060d283216afe5097f4bdbfaab1fba110f024f640f3d8e707`. Manifest SHA-256: `f66b889481fa3e8492410a0414bd7f88841ff34feeece67027b378225675e299`.

| Native result | SHA-256 |
| --- | --- |
| `map_heights.tga` | `4e1438e4c099cebc17f71dbabd46f70e841a7805f032b920d24133245d0bc180` |
| `map_heights.hgt` | `d97fbddfe77ad907208dac1cebf0efede5abb1633f982db2fb6c8b97752b1e30` |
| `map_roughness.tga` | `627ed8e3d0fd378f7748161b46eb41e0c40e3276395bbd54b39644725b04199f` |
| `map_features.tga`, unchanged source | `801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88` |

**Apply once only to exact qualified source6142260 in a separate review tree. Never stack with H05, C06, C07, F03, the full review or any cumulative packet.** J01–J04 deltas belong only to this separate chain. Reversal checks each exact parent hash and restores source before the original 18 + 8 proofs. Published native files, current ZIP, contracts and runtime control remain unchanged. Eventual integration requires canonical receipt/package refresh and all native gates.

```sh
python -B regional-maps/old-world-conservative-v2/candidate.py build --candidate /new/external-J04
python -B regional-maps/old-world-conservative-v2/candidate.py verify --candidate /new/external-J04
python -B regional-maps/old-world-conservative-v2/verify_delivery.py
python -B -m unittest discover -s regional-maps/old-world-conservative-v2/tests -v
python -B regional-maps/old-world-conservative-v2/render_comparison.py --full /exact-H05 --conservative /exact-J04
```

Use hydrated qualified source and task-local dependencies. Source format/attribution remains in the four original acquisition records. Previews use common projection, viewport, palette and hillshade; they are source-derived figures, not game screenshots. Library prepared upload remains paused after HTTP401. The denied expanded PR11 metadata update remains pending explicit approval; neither action is retried here.

Independent support review at **3712cf4d8218f65b460ee8ec1049f1156157c6ed / PR10** pins this exact implementation017f585, manifest and packet. [Verbatim review](evidence/independent-support-review/REVIEW.json), [independent scope](evidence/independent-support-review/independent-scope.json), [provenance](evidence/independent-support-review/provenance.json): cold14/fresh18/scope11/physical16, four exact J reversals then18+8, owner5 and independent profile-tool5 tests pass. This is independent source QA; native playability and release gates remain unrun.
