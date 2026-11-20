# Reversible playable delta assembly

## Build the seven-file test overlay on the isolated MSI receiver

Use the verified toolkit ZIP and the original FE48 ZIP from the source
locator in `ACCEPTANCE.json`. The fresh output folder, extracted toolkit
and stopped isolated Alpha 1.0 snapshot must be disjoint. On the MSI use
64-bit Python 3.13. Keep the original scoped names JSON from the MSI run. Pass
it as a file, preserving its exact bytes. The toolkit has the reviewed
checker and the original generator sources. It reads installed inputs
locally and writes only a new overlay, scratch files and receipts.

Keep isolated game caches and saves outside the baseline snapshot. Use
`-E -s -B` for the commands below. The `-I` flag removes the script
directory from the import path and breaks `stage_msi.py`'s sibling import
of `assemble.py`.

```powershell
py -3.13 -E -s -B stage_msi.py snapshot --base "$IsolatedModRoot" --out "$SnapshotJson"
if ($LASTEXITCODE) { throw 'Snapshot refused' }
$InventorySha = (Get-FileHash -LiteralPath $SnapshotJson -Algorithm SHA256).Hash.ToLowerInvariant()
$Options = @('--base', $IsolatedModRoot, '--base-map', $SnapshotJson, '--base-map-sha256', $InventorySha, '--name-result', $NamesResultJson, '--assets', $OriginalFE48Zip, '--out', $FreshOverlay)
py -3.13 -E -s -B stage_msi.py stage @Options
if ($LASTEXITCODE) { throw 'Staging refused' }
py -3.13 -E -s -B stage_msi.py verify @Options
if ($LASTEXITCODE) { throw 'Overlay verification refused' }
```

`snapshot` records the exact observed receiver files. Use the already
approved isolated snapshot. The command refuses compiled map caches from
the snapshot. The operator inspects `RECEIPT.json` after verification.
It lists seven changes. The three replacements are the six-garrison scene,
guild table and one-word Yonne HGT. The other four paths are the new FE48
textures. This tool has no install or reverse-install operation.

For the separately authorized isolated apply, use only the seven
receipt-listed `forward/` files, verify each before and after pin, keep
the pristine snapshot, and leave all caches, saves and unrelated inputs out
of the transfer. For rollback, stop that isolated test, confirm all
postimages first, restore the three exact `rollback/` bodies, and remove
only the four exact FE48 additions. Rehash the restored files and confirm the
four paths are absent. Use fresh test-local caches on both sides. The
operator owns final fresh campaign, save, end-turn, reload and deployment.

The isolated Yonne A/A/B runs reached the main menu. The two cold A caches
were byte-identical. B's compiled cache includes the exact changed word.
Rendered geometry and region ownership remain outside this evidence.

On Windows Python 3.13 the operator observed different `ctime` values from
the path and open-handle stat calls on the same file. The initial comparison
between those views uses device, inode, size, nanosecond mtime and nanosecond
birthtime. The tool compares each view's full before/after stamp, including
`ctime`, and verifies all expected SHA-256 values. Linux retains its full
path-to-handle comparison.

## Assembly contract

This tool builds and verifies a forward overlay and exact inverse from a reviewed
plan and a separately retained local snapshot. The playable baseline is Alpha
1.0 with verified MSI hotfixes to Manuel I and prebattle audio. Commit
`37cd4f92b7f3e02a08df99e1912930461307528b` and tree
`fa73b178bd29dce246d5f9ba4d73bad960a500a5` identify the authoring checkpoint.

The two installed Wasteland tables must match their exact pins. The normal
Factions exporter produces the exact Manuel predecessor. The assembler can also
recover that predecessor from the fixed retained scene using the guarded
actor-header splice with an exact inverse. Campaigns may supply one scene
replacement only. It must start from the exact Manuel predecessor, preserve
his complete actor and army, and match the exact six-garrison postimage.
The runtime inverse returns the actual accepted snapshot body.

Bind `data/export_descr_sounds_prebattle.txt` as an unchanged local input,
342,132 bytes with SHA-256
`c6ba3ddc0ade263462c0d2a4e79c5e31f2bf4c5c0823456f2113a6acccf5252c`.
If missing, recover it on the authorized MSI from the separate reviewed
recipe and verify the exact output before attempting assembly. The loose
game-root include is 397,724 bytes with SHA-256
`8c01bea7b3f3c7a3d265c08cc7b49f3bd5103325418ed0745a837aca5ec20f47`.
The wrapper is 661 bytes with SHA-256
`b3fa5c72fa76b7ff4a2783031d579c158506ed8c3015c490a0e310706314dbb1`.
The MSI-only recipe SHA-256 is
`11165eebc2829beed97c4684224316b715a4c47f437c96642bd150e233531d99`.
Keep inherited audio and recovery inputs local. Both overlays omit audio.

## Inputs and commands

Use Python 3.11 or newer. Keep the snapshot, admissions and fresh output
directories disjoint. Exclude mutable saves and logs from the snapshot.
Inventory every snapshot file by its exact mod-relative path and
`{"bytes": integer, "sha256": "lowercase hex"}`. Use the raw inventory
JSON SHA-256 in `base_map_sha256`. Use the exact approved raw plan SHA-256 on
the command line.

The plan has `schema` set to `dlva-playable-delta/1`, `authoring` with the
commit and tree above, `base_map_sha256`, `audio` and `lanes`. The audio
entry is `{"path": "data/export_descr_sounds_prebattle.txt", "installed":
{"bytes": 342132, "sha256": "<exact SHA-256 above>"}, "reconstruction": null}`.
Each lane has a `receipt` and `changes`. A receipt identifies an exact file
under admissions by `path` and `pin`. Each change has `target`, `before`,
`after` and `payload`. Targets are mod-relative `data/` paths. An addition
has a null `before`. The payload uses the same shape as the receipt, and its
pin equals `after`. Use an empty changes list for a lane that supplies no
runtime write. Factions is the verified predecessor producer when Campaigns
supplies the one final scene payload. Only Campaigns includes `scene_controls`,
which uses the receipt input shape and pins the exact `GARRISONS.json`.
For the known MSI names variant, add `name_bindings` to Campaigns. Its
`checker` and `result` entries use the same `path` and `pin` shape. Use
the exact reviewed checker and exact original MSI JSON output, with its
observed byte length and the fixed SHA-256 from `ACCEPTANCE.json`. Keep both
unchanged. The assembler reads them as evidence and leaves the checker
unexecuted. It verifies the eight unique rows and confirms that the scoped
result names the broad receiver receipt and the exact local MSI names body.
The four Byzantine FE48 files are exact additions and are admitted together.

```sh
python3 -I -S -B assemble.py rehearse --plan PLAN.json --plan-sha256 REVIEWED_SHA \
  --base-map LOCAL-FILES.json --base LOCAL-SNAPSHOT --admissions ADMISSIONS --out FRESH-DELTA
python3 -I -S -B assemble.py verify-rehearsal --plan PLAN.json --plan-sha256 REVIEWED_SHA \
  --base-map LOCAL-FILES.json --base LOCAL-SNAPSHOT --admissions ADMISSIONS --out FRESH-DELTA
```

`rehearse` accepts a proper subset of the six lanes and reports a partial
rehearsal. The `assemble` and `verify` modes require admitted receipts for all
of Assets, Campaigns, Factions, Integration, Map and Systems. Neither mode
executes an installer or game. The tool first verifies exact inventory, bytes
and receiving controls. It writes replacements and additions under `forward/`,
and exact prior bodies under `rollback/`. The receipt lists the added paths
to remove during inverse and binds both inventories. The digest uses compact,
ASCII-escaped sorted JSON followed by LF. An interrupted run can leave an
incomplete new directory. Verify the output against the original inputs.

## Campaigns control check on the MSI

Use the original `check_install.py` beside `GARRISONS.json`, on an already
isolated mod with the game closed. Write the JSON report outside that mod.

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath @('.\check_install.py', '.\GARRISONS.json')
py -3 -I -B .\check_install.py "$IsolatedModRoot" before > "$EvidenceRoot\garrison-before.json"
$ReadbackExit = $LASTEXITCODE
$Result = Get-Content -LiteralPath "$EvidenceRoot\garrison-before.json" -Raw | ConvertFrom-Json
$Result.files.PSObject.Properties | Where-Object { -not $_.Value.matches } | Select-Object Name, Value
$ReadbackExit
```

Expected hashes are
`da6ea39dedbc2e3c41c52942c852e037eed5fd09d8066090d6d099b6d97440a8` for
`check_install.py` (2,717 bytes) and
`487344ff74b548b43ae6f41740b04f9406d980db224b2751e6325306e3412cfe` for
`GARRISONS.json` (40,792 bytes). Success is exit 0 with
`physical_readback_matches: true` and 54 matched files. Use `after` only
on a separately approved staged candidate to verify the new scene with the
same unchanged prerequisites. The MSI operator reported 53/54 matches on the
current receiver, including all 46 armour files. The sole mismatch,
`data/descr_names.txt`, passed the separate eight-binding check. The six
garrison edits introduce no names. The broad result remains 53/54, the
original contract remains intact, and the specific MSI names body is carried
forward unchanged. The assembler rejects a different names body, missing or
altered evidence, and any overlay edit to the retained names path. The local
audio pin is checked independently.

Use `ACCEPTANCE.json` for the exact path allowlist, forward/rollback pins,
receipt identities, and the scope of the offline acceptance.
Supply the approved isolated receiver's full file map and exact original
evidence and recipe outputs before running the partial commands. Keep the
same stopped snapshot for rehearsal and verification. This workflow produces
an overlay for review in a new directory. The separate Yonne compilation
receipt is admitted. Combined gameplay and deployment remain separate.

## Verification

```sh
DLVA_AUTHORING_SOURCE=EXACT_AUTHORING_CHECKOUT \
DLVA_GUILD_REHEARSAL=EXACT_LOCAL_GUILD_REHEARSAL \
DLVA_COMPOSITION_REHEARSAL=EXACT_REHEARSAL_INPUTS \
python3 -B -m unittest -v test_assemble test_windows_file_identity
```

The combined rehearsal uses exact scene, FE48 and guild bodies with synthetic
unchanged controls and audio. The separate refusal test uses the original
Campaigns contract and the actual reported MSI names pin. Synthetic scoped
evidence tests exercise the reported schema, crossed pins, duplicate rows,
and a names replacement refusal. These experiments qualify offline bytes and
refusals. Windows file metadata and a combined native run remain pending.
