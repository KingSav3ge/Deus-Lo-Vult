# Flanders picker portrait production replay

Source baseline `48d9ffc0c08ccaf32e1ee0e11b29d8552e7bb872`. This source-only proposal reserves only this integration directory. The coordinator owns source admission and production writes. The active scene, locale, map, build metadata and default exporter remain outside this proposal.

The one runtime addition is `data/menu/symbols/fe_faction_units/flanders.tga`, created from the same local receiver's `data/ui/unit_info/flanders/goedendag_militia_info.tga`. Both must resolve to 213,964 bytes, SHA-256 `9055919ad1e6f51e226cb5f4e0aa45c891fe2428401037e071ec562d81468bc4`. The contract pins 12 existing controls and preserves the existing `Goedendag Milita` caption exactly. Artwork, screenshots, saves and native receipts stay on the MSI receiver.

## Portable source verification

```sh
python -I -B replay.py --receiver /path/to/authorized/dlva --expect before
python -I -B replay.py --receiver /path/to/authorized/dlva --expect after
```

The first command verifies vacancy and derives the candidate in memory from the exact same-faction donor. The second verifies an already-present exact body. Both are read-only and return metadata. For an authorized scratch caller, `derive(receiver, load_contract(), "before")` in `replay.py` exposes the exact bytes for create-only use. Preserve the exact donor and reject a differently cased destination, extension alias, existing body, changed control, or nonempty mod pack directory.

## MSI production latch

Keep this packet in a new local DLVA work directory, outside Steam and outside the native trial folder. The script verifies the existing pinned Flanders, Scotland and Devon helpers and uses only their named transaction functions. It never starts the game. Wait until the native slot is free, A and B have both closed `RESTORED` for the same pair and receiver, and the operator has independently compared both screenshots. The earlier A must still record that the portrait panel was empty under the exact caption. B must show a fitted portrait under the exact existing crest, heading and caption with England, Poland, Ayyubids and Portugal controls intact.

Place a reviewed copy of `PRODUCTION-VISUAL.template.json` at `trial-<id>/PRODUCTION-VISUAL.json` in the existing native packet only after B closes. Fill the same trial ID and actual booleans, hash `A/CLOSED.json`, `A/OBSERVATION.json`, `B/CLOSED.json`, `B/PORTRAIT-INTENT.json`, and `B/PORTRAIT-OWNERSHIP.json`. Copy B's PID and `evidence.sha256` from its closure. Supply the SHA-256 of the completed visual record in lowercase. Its separate record certifies what the operator actually saw. The script checks provenance, timing, matching closed receipts and the exact B postimage.

With PowerShell 7.5+ and the game closed, use the same trial ID for all commands. `$visual` and `$applied` are the exact lowercase receipt digests from the named files.

```powershell
.\Install-FlandersPortrait.ps1 -TrialId $trial -VisualSha $visual
.\Install-FlandersPortrait.ps1 -Mode Apply -TrialId $trial -VisualSha $visual -OperatorAuthorization FLANDERS-PRODUCTION-APPLY
.\Install-FlandersPortrait.ps1 -Mode Rollback -TrialId $trial -VisualSha $visual -ApplyReceiptSha $applied -OperatorAuthorization FLANDERS-PRODUCTION-ROLLBACK
```

The first command is read-only. `READY_READ_ONLY` reports both slot guards, five exact locked saves and 60 vacant cache positions on this baseline. Apply requires live vacancy, journals before writing, creates one file with exclusive create semantics, and rechecks the receiver after writing. Its return value gives the hash of `production-<id>/APPLIED.json`. Rollback requires that exact ownership receipt and unchanged protected state. It verifies the owned postimage with a retained Windows handle, removes it, checks vacancy, restores the prior parent timestamp and rechecks all pins. If interrupted or held, preserve the journal and any unresolved file for the coordinator. A redirect, foreign replacement, receipt change or later baseline requires review.

## Verification

```sh
python -B -m unittest -v test_replay
pwsh -NoProfile -File ./Test-PairedAcceptance.ps1
```

The portable tests exercise a synthetic exact forward and inverse and the refusal paths. The PowerShell tests exercise the new acceptance join with synthetic process, timing and metadata witnesses. The previously pinned Windows transaction performed its own scratch rollback tests. This packet has no production execution or completed Flanders A/B result embedded.
