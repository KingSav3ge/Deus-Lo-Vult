# Stage a successor scene from the installed seven-file update

The [dated deployment pointer](DEPLOYMENT-STATUS-20261120.json) identifies the
MSI readback and separately recorded native test. The installed scene is
536,565 bytes with SHA-256
`c35efbfe513a2b4181aab61e36c43e2c0ca398b6cbc89593356541305a6340b3`.
This is the scene **after** the six garrisons and Manuel. Build from the
operator's isolated copy of that installation. The original staging
recipes and acceptance JSON remain pinned to their original roles.

The tool verifies all seven installed postimages and the retained names,
audio and two Wasteland tables against the original acceptance pins. It
also rechecks the complete local inventory. The overlay contains only
`descr_strat.txt`, its exact installed predecessor under `rollback/`, and
the deterministic receipt. No prior overlay is reapplied.

## Prepare the admitted edit packets

For each admitted Campaigns or Factions contribution, use an original packet
with these fields:

| Field | Required value |
| --- | --- |
| `schema` | `dlva-scene-byte-edits/1` |
| `lane` | `Campaigns` or `Factions` |
| `target` | `data/world/maps/campaign/imperial_campaign/descr_strat.txt` |
| `before` | Complete size and SHA-256 pin of the installed predecessor |
| `after` | Complete pin of the one lane's independently verified result |
| `edits` | List of objects with `offset`, `before_hex` and `after_hex` |

Pins use `{"bytes": INTEGER, "sha256": "LOWERCASE_DIGEST"}`. Offsets are
zero-based byte positions in the same installed predecessor. Use lowercase
hex, with an empty string for the absent side of an insertion or deletion.
Every lane must match its own standalone result hash and reverse exactly.
The builder refuses overlapping consumed spans and any edits that start at
the same offset. Adjacent non-overlapping edits can compose. This establishes
byte compatibility. Review actor, ownership and gameplay semantics in the
normal lane handoffs.

The approved plan has four fields:

- `schema` is `dlva-installed-scene-successor/1`.
- `source` has `commit` and `tree` from the dated deployment pointer.
- `predecessor` is the complete installed scene pin above.
- `lanes` maps either or both exact lane names to an object with a relative
  `path` and complete `pin` for the original packet.

Coordination supplies the raw approved plan SHA-256 independently of the
plan file. Keep the raw lane packets unchanged. A lane based on an
intermediate or older scene must be reviewed again against this predecessor
before admission.

## Stage and verify locally

Use 64-bit Python 3.13 on the isolated MSI and keep test caches and saves
outside the stopped baseline snapshot. Keep the toolkit, snapshot,
admissions and output in separate directory trees. Keep the JSON file map
and approved plan outside the snapshot and output.

```powershell
py -3.13 -E -s -B stage_msi.py snapshot --base "$IsolatedModRoot" --out "$SnapshotJson"
if ($LASTEXITCODE) { throw 'Snapshot refused' }
$InventorySha = (Get-FileHash -LiteralPath $SnapshotJson -Algorithm SHA256).Hash.ToLowerInvariant()
$Options = @('--base', $IsolatedModRoot, '--base-map', $SnapshotJson, '--base-map-sha256', $InventorySha, '--plan', $ApprovedPlan, '--plan-sha256', $ApprovedPlanSha, '--admissions', $AdmittedInputs, '--out', $FreshOverlay)
py -3.13 -E -s -B successor_scene.py stage @Options
if ($LASTEXITCODE) { throw 'Successor staging refused' }
py -3.13 -E -s -B successor_scene.py verify @Options
if ($LASTEXITCODE) { throw 'Successor verification refused' }
```

Both successful commands emit `PASS_SUCCESSOR_SCENE_OVERLAY` and the exact
combined scene pin. Verify reads the unchanged snapshot again and rederives the
overlay, receipt and inverse. For a later separately authorized native test,
keep the baseline copy intact and apply the single forward file to an isolated
test copy. Verify its exact postimage before attempting rollback and restore
only the corresponding inverse file. No install or launch command is included.
