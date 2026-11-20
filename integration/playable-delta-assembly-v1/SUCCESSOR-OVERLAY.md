# Rehearse the six admitted successor files

The baseline is the already installed seven-file update. Keep the game closed
and use its isolated copy, with caches and saves outside the snapshot. The
scene adds BASIC Peasants in Pisa and Toulouse and sets France's opening
leader to Louis, age 59. The guild fix changes the Hanseatic trigger's exact
Aarhus key. The four original HRE selector textures regenerate from the
verified source generator, with no image payload in this handoff.

The exact MSI snapshot and two-lane scene stage and verify passed. The HRE
selector passed separately with a blank A, a visible dark eagle on gold in
B and a blank A′. France and Byzantium remained correctly selectable in B.
The exact trial, inventory and source pins are recorded in
`SUCCESSOR-OVERLAY-ADMISSIONS.json`. No combined gameplay test is recorded.

## Isolated Windows rehearsal

Use 64-bit Python 3.13. Keep this toolkit, the baseline and the output
disjoint. Use the existing verified snapshot file and its recorded SHA-256
if the stopped copy remains unchanged, or capture it with `stage_msi.py snapshot`.

```powershell
$Options = @('--base', $IsolatedModRoot, '--base-map', $SnapshotJson, '--base-map-sha256', $InventorySha)
py -3.13 -E -s -B successor_overlay.py preflight @Options
if ($LASTEXITCODE) { throw 'Successor preflight refused' }
py -3.13 -E -s -B successor_overlay.py rehearse @Options --out "$FreshRehearsal"
if ($LASTEXITCODE) { throw 'Successor rehearsal refused' }
py -3.13 -E -s -B successor_overlay.py verify-rehearsal @Options --out "$FreshRehearsal"
if ($LASTEXITCODE) { throw 'Successor rehearsal verification refused' }
```

Expect `SIX_FILE_REHEARSAL_MAP_HELD`. Preflight writes nothing. The
rehearsal writes the six exact forward files, the two exact rollback
preimages, and a receipt listing four added files to remove during
rollback. Retain the untouched baseline. Keep the rehearsal outputs
separate from any later staging.

## Map admission and the seventh file

`stage` and `verify` refuse without an independently approved Map plan
path and exact raw SHA-256. Map remains held. This handoff supplies no
candidate terrain pin and stages no HGT.

When the Map owner supplies an exact qualified recipe, use a separate evidence
directory containing the plan and its receipt. The plan has these fields:

| Field | Required value |
| --- | --- |
| `schema` | `dlva-successor-hgt-admission/1` |
| `source` | Exact `commit` and `tree` in the admissions JSON |
| `target` | `data/world/maps/base/map_heights.hgt` |
| `before` | Complete size and SHA-256 pin of the installed HGT |
| `after` | Independently reviewed complete pin of the proposed HGT |
| `edits` | One or more objects with zero-based `offset`, `before_hex`, `after_hex` |
| `qualification` | Object with `scope` set to `EXACT_ISOLATED_NATIVE_COMPILE`, the same `before` and `after` pins, and `receipt` with a relative `path` and exact `pin` |

Use exact four-byte substitutions on aligned words after the eight-byte HGT
header. The tool verifies the whole predecessor, substitutions, expected
postimage, qualification receipt bytes, and byte-identical inverse.
The approved plan SHA-256 must come from coordination independently of the
plan file. The tool does not interpret game logs or establish native
qualification itself.

Once approved, add `--map-plan $MapPlan --map-plan-sha256 $MapPlanSha` to
`stage` and `verify` with a new output directory. The staged inverse
also restores the exact prior HGT. The tooling stages files in scratch.
The operator owns the later isolated game test, deployment and rollback.
