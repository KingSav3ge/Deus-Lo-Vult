# Stuttgart receiver handoff

Source review at Alpha 1.8 `9651c1003e9d68b7ddf24361561f745c9106657c`,
tree `96d63cc5129ad796df9a1180714988b405de31a5`. Current state is
`HOLD / OWNER_ACTION_REQUIRED`. There is no verified receiver or qualified
active-campaign measurement in this handoff.

## 1. Owner nominates an existing receiver

Use an already prepared spare Windows x64 Steam PC or VM with legitimate
offline entitlement, working DirectX 11, the approved local DLVA control A
installation and an existing Python capable of running the retained
preflight. Reply with the receiver kind and whether the test can use an
isolated profile and cold starting state. Keep actual paths, account details
and machine identifiers in the private receiver review.

A spare is eligible for review when the whole launch chain is already
confined to its own game, Steam and profile state. A second folder on the
playable installation, reachable production shares or reachable production
Steam/cloud state means `HOLD / AVAILABLE_NOT_ISOLATED`. If hardware,
installation, receiver data or permissions are missing, stop at that
prerequisite. Leave the playable installation and its saves alone.

## 2. Reviewer and operator complete the no-game preflight

- **Reviewer** verifies the existing OS boundary for M2EX, Steam and child
  processes on this exact boot/snapshot and launch identity. Bind the
  real cfg and working directory, game/mod, saves, logs, temp, Steam
  userdata, base/mod/fallback cache routes and the non-HGT inventory.
  Record separation from production paths and cloud state. Check that
  the receiver starts cold, with the game closed, no inherited saves or
  effective map cache, and guest-local logs and autosave off in the
  selected cfg. Keep the approved cold state recoverable.
- **Reviewer** supplies the exact `PLAN.json` and `BOUNDARY.json` and their
  independently reviewed SHA-256s using the [retained preflight's
  schema](../cycle8-height-receiver-preflight-v1/README.md). Its plan
  `base` remains **Alpha 1.7** because that is the retained tool's schema
  pin. Identify the Alpha 1.8 source of the tool in the handoff. Use the
  retained `check_paths` and `measure` to bind the reviewed local digest
  on this receiver. A self-issued matching digest alone cannot establish
  the boundary.
- **Operator** runs the existing read-only preflight on that receiver
  outside a Steam-launched shell, with the game closed. From the selective
  source root, with the two review JSON files available:

```powershell
python -I -S -B integration/cycle8-height-receiver-preflight-v1/preflight.py --plan PLAN.json --plan-sha256 PLAN_SHA256 --boundary BOUNDARY.json --boundary-sha256 BOUNDARY_SHA256
```

Exit 2 or any unavailable witness keeps the run held. Exit 0 reports
`REVIEWED_SPARE_PREFLIGHT_MATCH`, `execution_authorized: false`, and
`native: NOT_RUN`. Record stdout, exit code, source pins, document digests,
boot identity and UTC time. Use a fresh review if the receiver, boot,
launch identity or write routes change.

## 3. Transfer small records and verify local inputs

Transfer through an already approved private handoff. The minimum bundle
is this runbook, the pinned preflight and its retained Windows helper at
the exact relative paths below, the approved plan and boundary metadata,
and the retained contract and Map site evidence. Keep sensitive raw
receipts on the approved receiver and send their lengths and SHA-256s
with redacted descriptions. A selective source export can omit the
game tree entirely. Use the receiver's own legally provisioned game, mod
and Steam files. Do not send any game folder, donor body, executable,
archive, raster, save, cache, credential or user profile.

| Selected source file | Bytes | SHA-256 |
| --- | ---: | --- |
| `integration/cycle8-height-receiver-preflight-v1/preflight.py` | 11033 | `bb8ced618bec0fe318933ae6e4bfc1ba15d8811753281de818e8ac420582974a` |
| `integration/cycle5-native-receiver-preflight-v1/preflight.py` | 13061 | `b6990827fb065ef2cc5d03f462ab8f82cebd32db4b3b5178d32e48abe1e8fdb8` |
| `integration/cycle7-height-runtime-evidence-v1/CONTRACT.json` | 2556 | `60e11b8b542b6fcd1d7d5a89f3053cfb88f7965e6c88173f372865aa3d8b472b` |
| `validation/alpha17-cycle8-stuttgart-panel-v2/PANEL.json` | 6604 | `3314ccc3bb2a7d22aa8a61523afad1b0a75eae21143b43d24f349f2cd1cb1dd0` |
| `validation/alpha15-cycle6-stuttgart-stage-v1/stuttgart_stage.py` (later scratch only) | 9144 | `33ebf987deaeb54e71dc522a143409c59ff11bf8f9a5d7cdc7703f3670c43112` |

Use `Get-FileHash -Algorithm SHA256 -LiteralPath <reviewed-path>` and
`(Get-Item -LiteralPath <reviewed-path>).Length` on the already isolated
local source files. In the no-game checkpoint, the same read-only checks
on the intended A input at `data/world/maps/base/map_heights.hgt` must
yield 83,815,532 bytes and
`511ad7797945ef16fe4f440e44d09af7a9d93cea9d2373e0fb9a23542f3962f8`.
Match all three common TGA hashes from `CONTRACT.json`. Bind M2EX
1.5.3.0, the exact engine SHA-256 from that contract, and the separately
reviewed receiver-specific cfg, DLLs and remaining effective inventory.
An old source pin for a same-named cfg or cache is insufficient.

The optional later C descriptor is text only. It specifies zero-based file
offset **59,079,896**, four bytes `008c0244` → `b671f243`, same file
length, and expected C SHA-256
`013945ceb089b45707cf80af71cda1ff78efdd9141384ef789ecdb302fda9782`.
Inverse swaps the words at the same offset and must restore exact A.
After separate scope and release, the existing staged-copy tool can
generate and invert C on a fresh receiver-local scratch copy, keeping
the original A and game files intact. Do not materialize C for the
baseline gate. Whole R and TGA edits remain outside it.

## 4. Observe one baseline metric before C

First require a separately qualified read-only numerical terrain method
for the exact engine and active campaign VM. Record the mapping from the
bottom-origin logical tile **(2500, 1085)** and HGT node **(5001, 2171)**
to the qualified engine query, its units and IEEE 754 precision. The
source HGT, an estimated visual height and the synthetic discriminator
cannot supply an engine sample. If no method can be qualified without
changing the receiver or engine, keep the baseline held.

Only after separate owner release for **one cold A-only observation**,
reconfirm the preflight on the same live receiver context and use the
reviewed M2EX working directory and `@mods/<approved-test-mod>/dlva.cfg`
argument. Start one fresh process. Once the campaign VM is active, take
one numeric Stuttgart sample, then close normally. There is no save,
turn, battle or reload in this observation. On a failed start or unclear
measurement, close and return the failure evidence without switching
variants or retrying into a warm cache.

The operator returns one sealed record with:

- Start time, process identity, active VM identity, observation time,
  method and mapping pins, units and the original fixed-width
  little-endian IEEE 754 bytes. Missing, zero, nonfinite, rounded or
  undocumented measurements hold the checkpoint.
- Effective A HGT and common TGA read evidence, fallback and per-run
  write trace, plus either a fresh closed guest-only cache with its
  route, producer and hash or evidence of no cache use/output.
- Closed log and capture digests, completion or failure, and
  post-close A and guest-only write reconciliation. Preserve the cold
  reset point.

A reviewed baseline records only that a usable metric could be observed
at one site on A. It does not establish an A/C/A response or HGT/TGA
precedence. Return it for review before any C action. The
[full A/C/A contract](../cycle7-height-runtime-evidence-v1/README.md)
requires its own fresh cold runs, independently registered controls,
qualified measurement and separately approved release. Its current
receipt schema is VM-only. A dedicated PC baseline is eligible for this
handoff with the same containment evidence and must remain a standalone
observation unless an applicable full-run receipt is separately reviewed.

No receiver, Windows preflight, native capture or C action was exercised
in drafting this source-only handoff.
