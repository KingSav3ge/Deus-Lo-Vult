# Recorded user crop and coordinate conversion

This Cycle 12 metadata review uses Alpha 1.11 commit `cf4fbe9a2f868e6be5e35f8459e6e2b236dbec42`, tree `ff62bca30ba345e3e9c4094cdab2a311d72229af`. The retained evidence identifies the historical R12 to Corrected V4 height-grid crop, also pinned as the `r13-source` preimage. The original user export could not be replayed from the available source.

## Chronology and identity

| Git witness | What it establishes |
| --- | --- |
| `cb145bed0aea267bd597bfd48e6fb48ebd19d508`, `development/map-85pct/STATUS.json` | The 17/20 trial kept the geographic extent and recorded 3468 × 1734 cells and 6937 × 3469 height nodes. Its checkpoint pair has different hashes from the later R12 parent in the crop sidecar. |
| `b7dd2ce9`, `reports/coordinator/runtime-native-r13-20261102/EXPERIMENTAL-CHANGE-LEDGER.json` | Earlier Git witness to the exact Corrected V4 HGT/TGA identities as the R13 preimages and the inverse targets of subsequent height edits. The R13 source manifest is `9a14430322145af9057738a282ab4d5472d61f2a6abfee61f4469d94e3295148`. |
| `60d5ff5c4ebddfc9ae97b0ae175149ee7f60b0d4`, `development/map-85pct/components/ometepe-rincon-v1.json` | The first matching explicit 3400 × 1540 and 6801 × 3081 dimension change found by the bounded Git history query (including its accompanying documentation). The component starts from the already-cropped `r13-source` bodies. Its builder validates size, header and source hash before a separate local byte ledger. |
| `d8b7c9c37c0fc19d44494a4748b8eae2ff626ffc`, `profiles/1180-observed/payload/data/world/maps/base/height-pair-report.json` | First committed copy of the historical Corrected V4 sidecar, 1,513 bytes, SHA-256 `f68b90f6fe2bb892912a23915f467adeb6d59bdb49032817efaf4479230a528d`. It names the two R12 bodies, both crop offsets and an earlier full-bit comparison. Published `SOURCE-ADMISSION.json` labels the later user crop and records no fresh resampling in this integration. |

| Frame and file | Bytes | SHA-256 |
| --- | ---: | --- |
| Parent R12 HGT | 96,257,820 | `cca24fa5e8a319e5e1178c18555044495655c1c0b988e22db6c346e19dd73fc4` |
| Parent R12 TGA | 72,193,403 | `ed552d3a2176865d64d73becbb33fdec48b139172f738d5926a5c7aabbf88891` |
| Corrected V4 HGT | 83,815,532 | `e7496142e740f45420297df5fd1e42a9e26b74898021c79b73250133b487afba` |
| Corrected V4 TGA | 62,861,661 | `c1b7c300565896a5b084b9325fe859f7d4852c2026a5e42af38e5f34537be526` |

The R12 node dimensions are corroborated by the documented predecessor grid shape, the recorded opposing Y offsets and the R12 HGT size. Both Corrected V4 sizes match the documented grid and simple headers. The pinned R12 TGA is 26 bytes longer than an 18-byte header plus the expected three-byte pixels. The recovered source does not supply the R12 headers, those additional bytes or the sample comparison body.

## Coordinate handoff for Map

Each range is half-open and each origin is zero-based. Convert crop to R12 by adding the indicated offset. Convert R12 to crop by subtracting it after checking that the point is inside both retained intervals. Reject coordinates from outside the rectangle. Both sides must first be identified by the body pins above. Node positions include the terminal east and north/south edge samples. Cells use half as many intervals, with the lower-resolution offset derived from the even node offset.

| Coordinate space | Crop to R12 offset | Retained R12 X | Retained R12 Y |
| --- | --- | --- | --- |
| Height node, image top-left | `(+136, +170)` | `[136, 6937)` | `[170, 3251)` |
| Height node, native bottom-left | `(+136, +218)` | `[136, 6937)` | `[218, 3299)` |
| Cell, image top-left | `(+68, +85)` | `[68, 3468)` | `[85, 1625)` |
| Cell, native bottom-left | `(+68, +109)` | `[68, 3468)` | `[109, 1649)` |

For example, crop image node `(1000, 900)` is R12 image node `(1136, 1070)`. The same point has crop native node `(1000, 2180)` and R12 native node `(1136, 2398)`. Image-to-native Y is `height - 1 - y` in each frame. This is an index conversion for the pinned historical height grid. Application to geographic coordinates, settlement markers, the 4080 × 2040 root map, or later native pairs requires a separate binding to that receiver.

## First missing export evidence

The versioned component builder, authoring export helper and current profile builder begin after the crop boundary. The sidecar records zero changed retained values and refers to the full float32 comparison by SHA-256 `30d909eb905b8c9a9a08ac659d537a8e441a748ee0e9d7ab05f7b5e7bc00e713`. The bounded history and tooling review found the reference only. The original crop operation, tool revision and proof body remain unlocated. Request the original export or staging receipt linking the exact R12 inputs, selected rectangle and origin, exporter invocation or GUI revision, and pinned Corrected V4 output pair. A receipt should identify the comparison proof by its recorded hash. Retained-grid bit equality remains a historical attestation pending that evidence.
