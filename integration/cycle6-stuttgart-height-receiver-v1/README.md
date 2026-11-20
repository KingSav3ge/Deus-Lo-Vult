# Stuttgart height probe receiver

Source-only Integration handoff on Alpha 1.5
`2cf38d1af78cb5a83d06d66503b9d136df51a71a` /
`dcbb23f308f1da0cdbd2286f4d548a2b0673a68c`. The first test is cold A, followed
by separately released single-node C. Whole R remains a separate map-wide
review. No native test has run for this handoff.
[Cycle 5 bounded height evidence](../../validation/alpha14-cycle5-interior-height-v1/README.md)

## Minimum receiver

| What staged A supplies | What the existing guest must also prove |
| --- | --- |
| Reported 19,992-file A inventory, no inherited cache or saves, autosave off and a test-local log | A fresh exact path/length/hash inventory of that scope. Record its byte total, effective mod root, no base or fallback warm cache, and the exact guest cfg. The MSI file count alone establishes neither the scope nor a complete guest. |
| The A map bodies and their source pins | One existing authorized Windows x64 game root, base assets and packs, exact supported M2EX build and DLL closure, mod cfg launch route, and working DirectX 11 rendering. Match the approved launcher tuple; retain the same renderer, settings and snapshot across comparisons. [M2EX mod layout](https://pannoniae.github.io/rex/gettingstarted/running-mods/) · [Renderer](https://pannoniae.github.io/rex/gettingstarted/faqs/) |
| A separate folder on the MSI | A private writable guest disk, clean test profile, and OS-enforced exclusion of production game files, saves, settings, profile and cloud state for the complete launcher and child-process chain. Verify host shares, drives and production Steam/cloud routes are absent or denied. Legitimate entitlement and offline operation must already work. A separate existing test machine with the same enforced boundary also suffices. |
| A known raw Stuttgart witness | An independently qualified numerical observation of this exact build's terrain or freshly compiled geometry, at the mapped Stuttgart centre and eight neighbors. Keep the compilation or sample evidence tied to the same effective input and process. |

The earlier MSI review reported Windows Home with no verified guest or
contained launch chain. Windows Sandbox is unavailable on Home. A separate
directory, backups, and post-run monitoring do not enforce a write boundary.
The shortest route is an already prepared isolated Windows receiver plus an
existing calibrated terrain readback for that build. Neither is established
here. [Microsoft Windows Sandbox requirements](https://learn.microsoft.com/en-us/windows/security/application-security/application-isolation/windows-sandbox/)

Budget one private game/mod footprint and a resettable cold snapshot. Measure
A's actual aggregate bytes. Add the approved game-root files only if the A
inventory excludes them. Additional storage for both separate candidate
streams is exactly 167,631,064 bytes, before cache, logs, snapshot growth
and other guest headroom. If only C is later admitted, the extra stream is
83,815,532 bytes and R stays offline. No three full game copies are required.

## Controlled inputs, writes and evidence

The single replacement target in the private guest comparison is
`data/world/maps/base/map_heights.hgt`, 83,815,532 bytes for all three forms.
The exact SHA-256s and common height TGA, regions TGA, and features TGA pins
are in [MANIFEST.json](MANIFEST.json). Use the same complete non-HGT inventory.
The HGT grid is 6801 × 3081 with an eight-byte header. The Stuttgart node
is bottom-origin `(5001,2171)`, top-origin `(5001,909)`, little-endian
byte offset `59079896`. A holds `008c0244` (522.1875 encoded units).
Whole R and C both hold `b671f243` (484.88836669921875) there. C changes only
that word. The separately reported MSI in-memory replay produced the exact
whole C hash and restored A in memory. There is no delivered C raster. R
alters other locations. A Stuttgart sample alone cannot distinguish R from C.

For any later released run, bind these paths in the guest's launch-stack
receipt before admitting it:

- **Test input.** Keep the guest game root and mod snapshot fixed. A uses the
  A HGT. Only an authorized offline C comparison can select the exact C
  default stream at the one relative HGT path. The next run starts from the
  same cold guest baseline. Roll back by restoring the guest snapshot and
  verifying A's complete hash. Confirm the TGA and other providers are intact.
- **Expected game writes.** Bind the exact guest-local compiled cache output
  candidate (normally mod `data/world/maps/base/map.rwm` if emitted), the
  exact configured guest log, and the previously observed guest-only
  profile/preferences/temp paths and any isolated Steam state. Any fallback
  cache writer outside the agreed route stops the comparison. The cache
  must be absent in the effective mod and game/fallback paths before each
  run. Use a cold snapshot, with no cache removal on the installed build.
  Leave saves absent. No autosave, manual save, turn, battle or reload is
  part of this probe.
- **Operator evidence writes.** Keep the preflight, process and resolved
  input/write trace, closed compile or load and exit logs, fresh cache
  path/size/hash if emitted, measurement data, and optional matched views
  under one guest-only evidence directory for each run. Capture run ID, PID
  and start time, executable/config and loaded-module pins, actual resolved
  HGT/TGA/cache paths, clean exit, checked output paths and post-close hashes.
  Compare protected paths from trusted containment evidence. A new or
  unaccounted route, process identity drift or stale cache leaves the result
  inconclusive.

### Observable result

Use either a qualified engine terrain query or a read-only decoder of this
build's fresh compiled geometry. Before approval, the method receipt must
state the coordinate transform to the centre and eight neighbors, units,
sample precision and repeatability, and show that the expected local delta
is resolvable. Fix the method, effective providers and run context across A
and C. Record all nine measurements and the centre/neighbor contrasts. An
observable C response attributable to the one-word change establishes local
influence under that build/config only. An unresolved or insensitive
comparison leaves influence unproven. Document the measured behavior before
drawing any conclusion about interpolation or native units. An opened
source file, different cache hash, menu pass or screenshot by itself cannot
show a geometry response. The published terrain and console documentation
does not supply a calibrated query or cache decoder for this pinned build.
[M2EX campaign terrain settings](https://pannoniae.github.io/rex/modders/campaign_terrain/)

## Metadata preflight

Run from this directory. The blank command emits expected pins and exit 2.
It opens no game inputs. Real evidence must be gathered separately by the
receiver owner. Use a coordinator-supplied SHA-256 of the exact JSON.

```sh
python3 -I -S -B preflight.py --variant A
python3 -I -S -B preflight.py --variant C --evidence EVIDENCE.json --evidence-sha256 EXPECTED_SHA256
```

JSON keys are strict. Use `null` while a section is unknown. SHA-256 fields
are lowercase hex. These records carry independently measured results and
references, not claimed measurements from this tool.

| Field | Exact keys and meanings |
| --- | --- |
| Envelope | `schema` = `dlva-stuttgart-receiver-evidence/1`, `manifest_sha256` = the exact adjacent manifest SHA-256, `variant` = `A`, `C`, or `R`, and the four sections below. |
| `receiver` | `binding_sha256` for the exact guest/snapshot and launch identity, `enforcement` = `OS_ENFORCED_TEST_ONLY`, `containment_receipt_sha256`, `launch_stack_receipt_sha256`, `a_inventory` = `receipt_sha256`, `files`, `bytes`, `without_hgt_sha256`. The latter binds the immutable A inventory with the selected HGT omitted. |
| `measurement` | `method` = `ENGINE_TERRAIN_QUERY` or `FRESH_COMPILED_GEOMETRY`, `qualification_receipt_sha256`, matching `receiver_sha256`, `bottom_xy` = `[5001,2171]`, `coverage` = `CENTRE_AND_EIGHT_NEIGHBORS`, `resolution` = `RESOLVES_EXPECTED_STUTTGART_DELTA`. |
| `input` | `receipt_sha256`, matching `receiver_sha256`, `hgt` = effective `path`, `bytes`, `sha256`, `word_le_hex`; exact `common_map_sha256` object from the manifest; matching `without_hgt_sha256`; `cold` = `{"prior_game_process":"CLOSED","effective_mod_and_base_cache":"ABSENT","inherited_saves":"ABSENT"}`. |
| `a_control` | Unneeded for A. C/R need `receipt_sha256`, `disposition` = `INDEPENDENTLY_ACCEPTED_CLOSED_A_CONTROL`, matching `receiver_sha256`, `measurement_sha256` (SHA-256 of sorted compact ASCII JSON for the exact measurement object, with no terminal LF), and `a_hgt_sha256`. The receipt includes same-run engine measurement, provider trace, unchanged protection and normal closure. |

Exit 0 for A or C only means the supplied metadata matched for operator
review. Exit 2 holds, including all whole-R cases. Hashes bind exact metadata
bytes. They cannot establish that an author's containment or measurement
claim is true. Keep independent acceptance separate from action approval.
The preflight never launches or writes and never issues native qualification.

```sh
python3 -I -S -B -m unittest discover -s . -p test_preflight.py -v
```

The source-only inverse removes this directory's four additions. There is no
installed rollback in this handoff.
