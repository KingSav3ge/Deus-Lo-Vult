# Cycle 5 interior height candidate

Source parent `49ab5592fd28680e5391c82275154d2b5c074fe4`, tree `441414e451b66f2dcba57894aff4399f6db7893c`. This review adds a JSON verifier and a bounded operator readback. The verifier emits a reversible recipe and has no raster writer.

## Measured candidate

The MSI operator reported matching all five whole-input pins recorded in [interior-witness.json](interior-witness.json). The cloud review replays the supplied window. It has no copy of the whole A or R height file. The reported read-only scan screened 5,013,504 sampled nodes across 136 crops. Of those, 29 were numerically eligible, and 18 met the ordinary-land and empty-feature halo check. The operator chose the largest absolute change, breaking ties by raw y then x.

| Item | Value |
| --- | --- |
| Height node in raw bottom-origin coordinates | `(5001,2171)` |
| Same node measured from the top | `(5001,909)` |
| Little-endian HGT word | Byte offset `59079896` |
| A → proposal, raw hex and decoded values | `008c0244` (522.1875) → `b671f243` (484.88836669921875) |
| Exact byte inverse | `b671f243` → `008c0244` at the same offset |
| Eight immediate A edge magnitudes | Each 37.29913330078125 → 0 |
| Authored mask | All 25 tiles at x2498–2502, y1083–1087 share ordinary RGB `102,48,116`; all feature RGBs are black |
| Halo height conservation | Eight unchanged A words. The corresponding eight R words already equal A. |

The established Normandy witness stays `KEEP_A`.

## Replay and constraints

From this directory:

```sh
python -I -B interior_height.py interior-witness.json
python -B -m unittest -v test_interior_height.py
```

For a supplied node, JSON rows run from raw bottom to top, x increasing. The height arrays are 3×3 on the 6801×3081 node grid. The authored region and feature arrays cover the incident footprint of those nine nodes plus a complete one-tile margin on the 3400×1540 logical grid. The receiving operator must attest the ordinary-region classification against the matching authored inputs. The verifier rejects incomplete windows and mismatched pins. A well-formed coastal, protected, nonpositive, or unhelpful window emits `KEEP_A`.

The selected positive float32 is the one closest to the R centre within the A→R segment, the A neighbor range, and all eight per-edge bounds. Each bound is measured as an absolute height difference between the centre and that same neighbor. Comparing each edge separately also preserves the direction-specific grid slopes since its horizontal distance is fixed. Float32 rounding is inward against exact rational bounds. The measured window reaches R. A separate synthetic case clips 16→28 with an R target of 37.29910659790039 and reduces the largest edge from 53 to 41.

For any future draft application, pin the original whole-file A hash, header, exact four-byte preimage and original window before applying the single operation. Require an independent full byte comparison showing changes confined to the one word and exact A SHA-256 restoration after the inverse. Reverify the four other providers unchanged before and after. This review establishes the expected bytes and replayed inverse over the bounded window. Whole-file postimage and rollback hashes, engine height precedence, compiled geometry and gameplay remain unmeasured. Any later native comparison requires the coordinated cold A control and isolated candidate, matching input identities and a same-coordinate terrain/compiled-geometry observation. A file-read event alone cannot establish which source contributed to the terrain.
