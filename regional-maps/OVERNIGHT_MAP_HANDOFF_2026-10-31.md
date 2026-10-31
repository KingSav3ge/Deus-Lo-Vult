# DLVA Old World map review — 31 October 2026

Ready checkpoint at 07:15 UTC; authorized work deadline remains 11:00 UTC / 08:00 user UTC−03. Source baseline is **61422607177de62a4ea4b076778196146d21be43**, Edition **2026.10.30.3**, build SHA-256 `3062e41dc69fde3f2a678f6d2f97fe0a893df5eeeea59d7a14904d93e40e5ef1`. Published native data/current download and all canonical metadata/contracts remain unchanged. No game/editor/cache execution, installation, main push/merge, environment-setting change, region redesign or Americas work occurred. Castile remains unverified.

The ready deliverables are on private branch **dlva/map/old-world-feature-review**. Exact implementation commits: conservative H05 **81e6be48f8de5d81bd559f2d8967cc2d51ee75c7**; full C07/F03 review **04512361846409e3e5422bec36420b6648e4de4d**. A later documentation-only commit may advance the branch without changing these candidate identities.

| Review target | Conservative H05 | Full C07/F03 |
| --- | --- | --- |
| Contents | Five frozen terrain passes; original Alpine/feature increments withheld | Original six terrain passes, one-node Carpathian fallback, final F03 features |
| Original native files retained | All 388 outside height TGA/HGT and roughness; full feature graph exact | All 387 outside the four named maps; all nonblue/carrier features exact |
| Chur reported boundary edge | Exact earlier control 447.5894 m | 745.9822 m versus control447.5894 m; native hold |
| Upper Rhône centre rise | Exact original path/control783.2813 m | FinalF031715.7589 m versus C061827.6563 m and coarsecontrol783.2813 m; native hold |
| Producer / fresh consumer | 13/13 + 16/16 | 14/14 + 19/19 |
| Physical checks | 16/16 | 16/16 |
| Exact provenance reversal | Separate H01–H05 terrain chain to614, then18+8proofs | Three feature and seven terrain reversals to614, then18+8proofs |
| Native qualification | Unrun; promotable=false | Unrun; promotable=false |

**Use one full packet once only against exact qualified source6142260, in a separate review tree. Never stack either target with C06, C07, F01–F03 or another cumulative packet.** H05 has its own cold-built delta chain; its similarly named passes are not patches for the original chain. These are source reviews, not canonical integration or permission to bypass native gates.

The [H05 README](old-world-conservative-v1/README.md) contains the exact retained/withheld areas, source pins, each regional quality result, fresh-extraction evidence and rollback instructions. [Europe comparison](old-world-conservative-v1/evidence/Europe-source-full-conservative.png) and [Alpine/control comparison](old-world-conservative-v1/evidence/Alpine-control-source-full-conservative.png) show qualified source, full review and conservative fallback in identical viewports/palette/hillshade. All images derive from real candidate rasters, not game screenshots.

The [full C07/F03 README](old-world-source-quality-v1/evidence/combined-C07-F03/README.md) pins both input candidates and proves their explicit four-map composition. [F03](old-world-feature-v1/increments/F03-two-reference-rhone/README.md) fixes the reported bend omission without sculpting terrain: at source point `[2973.318516,693.990765]`, original reverse coverage47.524 m became5098.560 m in heldF01 and returns47.524 m inF03. Exact sampled reverse regressions are **0/1284 Swiss and0/533 NaturalEarth**, with every one of1817integer distance pairs independently recomputed. Forward Swiss mean/max2359.68/5599.57→2149.45/5599.57 m; NaturalEarth1928.28/6021.67→1663.55/4522.34 m. Whole-box reverse maxima include source sections beyond fixed native endpoints; they are not channel-placement accuracy. This proves the stated sampled-reference criterion, not native rendering or surveyed medieval hydrology.

[C07](old-world-source-quality-v1/README.md) restores one physical node `[6278,1228]` to exact qualified baseline223.7946 m rather than the1678.4597 m encoded from an isolated3804 m fine-source pixel. Independent raw replay and a complete33,305,041-node support scan find exactly that one even/even node, zero roughness centres. Source tiles/arrays stay frozen. The explicit exclusion propagates through H05 weights and remains in every applicable manifest; ordinary terrain builders reject exclusion-unaware successors. Provider processing cause and independent surveyed truth remain unestablished.

H05 is a concrete baseline-preserving alternative, not a blanket playability claim. It changes197,809height nodes and247,685roughness nodes elsewhere, retains all2469protected footprints, all519exact anchored components and the accepted white source repair. Its broader diagnostic review identifies two Iberian profiles with increased centre rises298.39→559.49 m and149.20→447.59 m, and186changed surrounding platform edges (135increase/51decrease). The source supports remain better against the held-out same-provider data, but these cases require native interpretation. No terrain is incised, platform protection weakened or sparse feature moved to force a score.

The [Chur stronger-apron study](old-world-source-quality-v1/evidence/combined-C07-F03/review-qa/Chur-stronger-apron-withheld.json) is explicitly withheld. Some variants restore the headline platform edge to447.59 m while worsening reference agreement and leaving the larger1417.37 m edge unchanged. No variant is applied. Full Alpine/F03 native holds remain open even though the alternative H05 retains earlier paired terrain/features exactly in the named windows.

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| [H05 full packet](old-world-conservative-v1/evidence/DLVA-H05-conservative-old-world.zip) | 28,587,913 | `c2fb6145e7838a78c3525819b6769d43f408a69bd6ab1638169a6edfb08e3c9d` |
| H05 manifest | — | `bb079de9ce7a95f4b6ca8d6f7000623663daae878e85dfdc651199397d45941d` |
| [Full C07/F03 packet](old-world-source-quality-v1/evidence/combined-C07-F03/DLVA-C07-F03-combined-source-review.zip) | 28,700,745 | `1eaa2fc83e6f7cbfa98a5bbe9981476c08d79e512f8e6cee0cc85b9b80434e5e` |
| C07/F03 manifest | — | `4dbfbb3ef9185d03d24a142663ce11739d43c4997ef2f73b6d201606a6f727fb` |

Independent consumer commands require only a hydrated source checkout at the review branch; no game installation, producer cache or old candidate directory is needed:

```sh
python -B regional-maps/old-world-conservative-v1/verify_delivery.py
python -B regional-maps/old-world-source-quality-v1/verify_combined_delivery.py
```

Task-local dependencies were supplied through `PYTHONPATH=/workspace/scratch/dlva-map-deps`; nothing was installed into the game or system settings. Live producer/fresh-consumer results and native-format proofs are committed beside each packet. H05 additionally checks every signed HGT value against independent exact-decimal terrain quantization tables and exact equality of all changed TGA/HGT node masks. Integer paths, arrays, counts, native bytes and hashes are exact; only scalar report fields use the established tight1e-9 m absolute +1e-12 relative tolerance.

Local native review trees remain `/workspace/scratch/dlva-conservative-H05`, `/workspace/scratch/dlva-combined-C07-F03`, `/workspace/scratch/dlva-source-quality-candidate-07`, `/workspace/scratch/dlva-feature-candidate-f03-two-reference`, and exactC06 `/workspace/scratch/dlva-physical-candidate-06`. Their paths are consumer-local; use the committed packets for cross-environment review. Current local backups: H05 incremental Git bundle31,121,647bytes SHA`73c0fbe4657f3d264c570475b83336df7c5fb1293bf3388317b70a40f3786b14`, requires0451236/provides81e6be4; combined bundle28,349,247bytes SHA`c3f518329e6eb6a49b412a38cf32162573ebab6fa05ee561a4206203df9d00d1`, requires222ab7d/provides0451236. Both passed git bundle verify and ordinary private branch publication succeeded.

Do not select historical F01/F02 routes: F01 cuts the bend; F02 restores it but retains64other NaturalEarth sample regressions. Both remain exact reversible parents/evidence. The old C07/F02 combined intermediate is archived privately, not active. The one-band Vesuvius experiment7bf3a4c is quarantined on an archival branch and Library backup; it weakens the original coast constraint and is not inherited. **Do not push the local legacy physical-pass-1 ref blindly**: the remote qualified terrain-review head isb3cdae8 while a local archival ref may still point at7bf3a4c. Publish only explicit reviewed refs; no force push or main merge occurred.

Publication blockers remain separate from source validation. Automatic approval review **denied the expanded PR11 title/body update**, stating that original approval covered creation of the Alpine draft rather than the broader payload. The exact action did not execute and remains pending explicit approval; no retry or alternate metadata-publication route was attempted. Original PR11 exists, but its metadata remains stale. Exact proposed args are preserved at `/workspace/scratch/DLVA-PR11-metadata-proposal.json`.

The F01 prepared Library batch **failed during hosted-apps tools/list HTTP401**; no new Library identities/creates were confirmed. Uploads remain paused per parent instruction, with no retry/direct-upload substitute. [Library instructions](skill://plugin_connector_1p_1b8ff8edfc1481918b252c8277e23125/library/SKILL.md) and their [prepared-upload reference](skill://plugin_connector_1p_1b8ff8edfc1481918b252c8277e23125/library/references/prepared-uploads.md) require: “Never switch a started helper write to a direct action.” Existing independent Swiss review **libfile_e4221f58de08819182c53549cbfaa48e**, version0, is confirmed:1,312,472bytes, SHA`3707fecdee2b6588375003945e43c68e0fe9eab08fc3dc31ec7f2d70492eb85b`. New source/visual artifacts remain preserved locally and on the authorized private Git branch; no new Library upload is claimed.

Remaining work is independent source QA and separately authorized native source/install identity, cache, editor/rendering, movement/ports/crossings, campaign/battle, end-turn and save/reload qualification against one selected exact baseline. Keep source-ready and runtime-tested states distinct. Wider connected Old World geography/features remain unfinished; region redesign and Americas stay deferred. No unsupported coastline, plateau or historical channel detail is invented to fill those gaps.

Final source check rollup: [74 passing relevant regressions and unchanged published-source/archive27checks](old-world-source-quality-v1/evidence/final-source-checks/validation.json). These checks do not run a native game or close any native gate.
