# Sion platform support across the archived resize

Alpha 1.14 source only, commit `a75606ad37b6bacf5382d691c06d0d5a9691d5fb`, tree `2b2ea2e9473003699ca5ab83058390ebf110feec`. This review identifies which old nodes can contribute to the later Sion 3×3 footprint under the tested endpoint-aligned model. The four reported residual words and the mixed-sign coast rule remain unresolved.

## Documented authoring phases

- The 4080 × 2040 archival generator in `validation/greenland-surface-v1/policy-source/generate_world_terrain.py` reconciles the land-node mask, then applies `city_platforms` before `write_height_pair`. The policy selects existing land nodes within each 3×3 city box, unites overlapping boxes, and snaps the median positive input DEM to a land-height quantum. The paired encoder uses an explicit land/water mask and separate quantizers. Those rules govern initial terrain generation and encoding. They supply no rule for choosing the sign of a later mixed-sign resize sample.
- The older Sion city placement is image tile `(2977,691)`, with top-origin high-node box `[5954,5957) × [1382,1385)`. This is outside the audited Greenland repair bound, which reported zero height changes outside its approved bounds. The actual Sion plateau words were not read.
- `development/map-85pct/POSTSCALE-GEOMETRY-DELTAS.json` specifies endpoint-aligned same-sign decoded-height interpolation. Its seven-site height ledger names original HGT `4f20d04466116dd137acba9884dcf7ba98bdd6571bcaf66922809f0b7ebcaad2` and six source-centre choices plus one separately qualified target patch. Sion is absent from that ledger. Later R8 documents an exact copy of R7 physical bytes. These entries do not bind the R12 export to the seven-site procedure or supply its mixed-sign branch.

## Exact footprint calculation

R8 places Sion at logical bottom-left `(2530,1146)`, while the later observed crop records `(2462,1037)`. The two documented positions close to the same uncropped high-node centre `(5061,1175)` in top-origin coordinates after restoring the historical crop once. This locates the comparison footprint. It does not identify R12 bytes by crosswalk alone.

For each target axis index `i`, compute `d,r = divmod(20*i,17)`. The contributing indices are `(d,d+1)` for nonzero `r` and `(d,)` for zero `r`. Take the Cartesian product per target node. Under that model the number of nonzero-weight source contributors inside Sion's old 3×3 box is:

| R12 top-origin Y | X 5060 | X 5061 | X 5062 |
| ---: | ---: | ---: | ---: |
| 1174 | 0/4 | 2/4 | 2/4 |
| 1175 | 0/4 | 4/4 | 4/4 |
| 1176 | 0/4 | 4/4 | 4/4 |

The four 4/4 nodes would inherit the old level if their source words form one positive flat level. The five other nodes can be influenced by adjacent terrain. In particular, the western column has zero direct contribution from the old platform. There is no coordinate evidence that the four reported residual words are the four 4/4 cells. Equal or different heights at the five peripheral cells depend on the actual source words and quantization.

## Minimal follow-up readback

Use the nine R12 output words and the union of their 20 contributing pre-resize words on the local authorized reader. Return exact match masks and sign/class summaries, with source and output hashes. Keep the raster files local.

- Input `4f20d044…`, 8161 × 4081 nodes. Top-origin inclusive X 5952–5956 and Y 1381–1384, or the same X with raw bottom-origin Y 2696–2699.
- Output `cca24fa5e8a319e5e1178c18555044495655c1c0b988e22db6c346e19dd73fc4`, 6937 × 3469 nodes. Top-origin inclusive X 5060–5062 and Y 1174–1176, or the same X with raw bottom-origin Y 2292–2294.
- Compare the nine outputs to the zero-shift predicted words and to a single actual R12 plateau level. Record the nine positions explicitly. An interior mismatch with a confirmed unchanged and flat positive input rejects simple plateau inheritance under the tested model. Edge-only disagreement can be consistent with a later stamp but cannot establish which method produced it.
- Keep coast policy separate. Resolving it needs either the exact resize branch or a source/output witness that discriminates candidate class-selection and weighting rules on mixed inputs. The authoring mask and code quantizer by themselves do not discriminate those rules.

The coordinator-reported local replay (receipt SHA-256 `38870f2f3c9f09bfa641009000fb401f00f140e8053e761b28f34757a4403b73`) counted 24,064,453 total nodes, 23,866,055 same-sign nodes, 23,859,727 bit-exact matches and 198,398 excluded mixed-sign nodes. The 6,328 same-sign residuals are the difference between those same-sign counts. This source review did not rerun that raster comparison or infer a production change from the match counts.
