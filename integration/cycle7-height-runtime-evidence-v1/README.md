# Stuttgart cold A/C/A receipt

Source-only Integration contract on Alpha 1.6
`de45ca94d7b2b15ad77f666c119bdca0afd01485` /
`04100170c940475b0d85a3493ee30259d67ccbca`. This companion consumes completed
receipts. Use the [Cycle 6 receiver preflight](../cycle6-stuttgart-height-receiver-v1/README.md)
for prerelease checks. Use the [corrected Map stage proposal](../../validation/alpha15-cycle6-stuttgart-stage-v1/README.md)
only within separately approved offline scratch scope. Cycle 6 produced exact
C and inverse A in that scratch scope. Native A/C/A remains unrun.

## Inputs before any separate release

- Reuse an existing isolated Windows Steam guest with its own legitimate
  working setup. Bind the active guest identity, resettable cold snapshot,
  exact M2EX 1.5.3.0 executable and complete launch stack, mod cfg, and verified
  writable test-only routes. Prove that the guest and process chain cannot
  access live game, saves, cache or user profile roots. This contract requires
  no changes to the installed game, Steam configuration or VM settings.
- The only changed effective input is `data/world/maps/base/map_heights.hgt`.
  `CONTRACT.json` pins the full 83,815,532-byte A and C streams, the exact
  Stuttgart word at offset 59,079,896, and unchanged height, regions and
  features TGA hashes. Pin the remaining non-HGT inventory as part of the
  receiver, including any effective fallback game-root inputs. Whole R is
  outside this experiment.
- Receive Map's exact, separately pinned site packet before reviewing any
  capture. It must name the Stuttgart probe at bottom-origin `[5001,2171]`,
  one or more predeclared fixed controls, and one or more predeclared
  held-out sites expected to be unchanged across A/C/A. No defaults, inferred
  sites, or synthetic sites may substitute for Map's actual list. If a handoff
  has a different shape, an exact, traceable field projection requires
  independent review of every site before pinning.
- Require a qualified, read-only numerical terrain measurement on the exact
  engine, in the active campaign VM. The method receipt binds the query or
  observed measurement route, precision, units with higher meaning higher
  terrain, raw-to-engine coordinate mapping, expected detectable drop,
  and repeatability tolerance. There is no active-VM query qualified by this
  repository receipt. Nil, positive or negative zero, nonfinite values,
  abbreviated displays and integer or rounded decimal transcriptions cannot
  support the observation.

## Evidence for each phase

Record **A1 → C → A2** on the same verified guest and launch stack. Restore
the cold guest snapshot for each phase, independently recheck effective
inputs, and start a fresh process. A2 uses the exact original A stream.
Keep the earliest A capture and the recovery capture as separate records.
Use fresh process identity including start and matching active game VM
identity for each phase. Close normally and seal the capture before the
next cold reset. Reused PIDs alone do not identify a returning process.
Preserve the independently clocked capture order when guest clocks reset.

Each phase starts without an effective mod or game/fallback cache. In the
per-run trace, identify the actual guest HGT/TGA paths, fallback paths
checked, process and VM, and successful writes. Bind either an unambiguously
fresh guest cache from that phase, with closed hash, location and evidence
of its producer and use, or a proven absence of cache use and output.
An old, unreadable or ambiguously sourced cache holds the result. Cache
hash equality alone neither proves freshness nor changes the inference.
No live cache may be read or removed for the experiment. Preserve only
the approved guest outputs, closed logs and receipt evidence. No saves,
turns, battles or reloads are part of this experiment.

Record lossless, fixed-width little-endian hex for each measurement at its
qualified IEEE 754 precision. Do not obtain sample values by reading the
input HGT. Independently anchor the measurement to the same resolved
provider, active campaign VM and process. Capture the probe and every
predeclared fixed and held-out site in all three phases. Record the raw
sample evidence and the guest isolation and write reconciliation evidence
under the phase's sealed receipt. Capture the exact bytes of these inputs
before passing their expected digests to the checker.

A1 and A2 must agree within the reviewed tolerance at every site. C must
be lower than both A observations by at least the calibrated minimum
drop at the Stuttgart probe. Every fixed and held-out site must remain
within tolerance of both A phases. The checker compares the exact decoded
floats and does not infer native units from the HGT values. Subthreshold
response, control drift or a failed restoration leaves the result held.

A matching independently reviewed capture supports **one tile's height
observation under the exact conditions measured**. It supplies no render,
pathfinding, TGA influence or precedence, wider terrain, or game
qualification result.

## Strict receipt shape

Use the SHA-256 of each exact file from an independently trusted handoff.
This checker validates metadata consistency and exact bytes. It cannot
authenticate the author or determine that the hash-referenced OS, engine,
cache, or capture artifact describes an actual observation.

| Object | Exact fields |
| --- | --- |
| Map site packet | `schema` = `dlva-stuttgart-map-sites/1`, exact `base` object from the contract, `points` = array of `{"id":"…","role":"PROBE|FIXED_CONTROL|HELD_OUT","bottom_xy":[x,y]}`. Use separate unique lowercase IDs and coordinates. |
| Capture | `schema` = `dlva-stuttgart-aca-receipt/1`, `contract_sha256`, `map_sha256`, `kind` = `INDEPENDENT_NATIVE_CAPTURE` or `SYNTHETIC`, `receiver`, `measurement`, `runs` = ordered A1, C, A2 array. |
| Receiver | `platform` = `ISOLATED_WINDOWS_STEAM_VM`, `scope` = `OS_ENFORCED_NO_LIVE_ROOTS_OR_CACHE`, `vm_sha256`, `cold_snapshot_sha256`, `launch_stack_sha256`, `non_hgt_inventory_sha256`, `containment_receipt_sha256`. |
| Measurement | `method_sha256`, `calibration_sha256`, `mapping_sha256`, `format` = `IEEE754_BINARY32_LE` or `IEEE754_BINARY64_LE`, `units`, `repeat_tolerance_f64_le`, `minimum_drop_f64_le`. Both limits use binary64 little-endian hex in measured units. Tolerance may be zero and must be below the positive minimum. |
| Run | `phase`, `process_sha256`, `active_vm_sha256`, `context_sha256`, `measurement_sha256`, `engine`, `hgt`, `common_map_sha256`, `cold`, `cache`, `trace_sha256`, `closed_receipt_sha256`, `samples` keyed by all Map site IDs. Context and measurement pins are the hashes of the corresponding receiver and measurement objects encoded as sorted compact ASCII JSON with no final LF. |
| Engine and HGT | `engine` is the contract's `sha256` and `version`. `hgt` is the phase's exact `bytes`, `sha256`, `word_le_hex` and contract `path`. `common_map_sha256` is the exact contract object. |
| Cold | `snapshot_sha256` matches receiver, `prior_process` = `CLOSED`, `mod_and_fallback_caches` = `ABSENT_BEFORE_LAUNCH`, `active_game_vm` = `CAMPAIGN_TERRAIN_MEASURED`, `trace_scope` = `GUEST_ONLY_RESOLVED_PROVIDERS`, `writes` = `EXPECTED_GUEST_ONLY`. |
| Cache | `status` = `FRESH_CLOSED_GUEST_CACHE` with `body_sha256`, or `NO_CACHE_USED_OR_EMITTED` with null `body_sha256`. Both require a separate `route_receipt_sha256` per phase. |

```sh
python3 -I -S -B receipt.py --map-sites MAP-SITES.json --map-sha256 MAP_SHA256 --capture CAPTURE.json --capture-sha256 CAPTURE_SHA256
python3 -I -S -B -m unittest discover -s . -p test_receipt.py -v
```

Exit 0 means supplied independent capture metadata matches the one-tile
contract. Missing or ambiguous evidence returns exit 2 and a hold. Synthetic
pattern matches also exit 2 and record `NOT_RUN`. The checker only reads
the JSON inputs, prints a disposition, and never authorizes a launch.

Rollback of this proposal is the exact inverse of four text additions.
There is no native change or game rollback in the transfer.
