# Ayyubid Imperial picker Trial D

This reviewed proposal covers the source baseline `4afeb068b160457ffba16dc503e7a80880a22e78`. The MSI Trial D showed the Ayyubid crest and heading, a fitted Ghulams portrait, and the readable **Ghulams** caption under M2EX 1.53. England, Poland, Rum and Almohad controls passed. No campaign or save was opened. The pinned D closure records exact baseline restoration.

## Scope

The replay inserts one CRLF-terminated UTF-16LE row at offset 142004 in both `data/text/expanded.txt` mirrors and materializes the one portrait from the exact already-present mod-local `data/ui/unit_info/ayyubids/ghulams_info.tga`. The inverse removes exactly the inserted row and the owned portrait. The two Imperial tables are pinned canaries.

For source integration, reserve these three authored additions on the named baseline, subject to the coordinator's claim and ancestry review:

- `integration/ayyubid-picker-expanded-d-v1/Install-AyyubidPicker.ps1`
- `integration/ayyubid-picker-expanded-d-v1/contract.json`
- `integration/ayyubid-picker-expanded-d-v1/README.md`

The proposal does not require a catalog or version change. Package manifests and rehearsal receipts are review evidence outside the three source additions. The packet contains sparse code, metadata and rehearsal output. The local donor, trial captures, save names, absolute local paths and locale bodies stay on the MSI.

## Coordinator commands

Run in PowerShell 7.5 from a new direct subdirectory of the existing DLVA `work` directory, alongside the existing pinned Trial D receipts and Devon file helper. Keep the same scratch directory and exact `APPLY-RECEIPT.json` for a future inverse. Begin with the read-only plan when the game is closed.

```powershell
.\Install-AyyubidPicker.ps1 -Mode Plan
```

`Rehearse` runs the exact three-file forward and inverse in a newly created local disposable receiver using the pinned D backup bodies and mod-local donor. It validates both original caption bodies, the new portrait, both restored byte streams and times, the restored portrait vacancy and the parent timestamp. It also refuses a stale second mirror and an occupied portrait directory. It removes its known temporary bodies after success. Move the existing rehearsal receipt aside in scratch before rerunning, or use a fresh packet directory.

```powershell
.\Install-AyyubidPicker.ps1 -Mode Rehearse
```

The coordinator owns installed writes. Advance only after a clean Plan on the exact baseline. Apply and rollback acquire the existing DLVA mutex, require the closed game, verify the exact five Trial D saves and 60 map and locale cache positions, and use a create-only intent and receipt. Rollback checks the portrait identity from the forward receipt. Preserve any recovery hold and its intent for review before another attempt.

```powershell
.\Install-AyyubidPicker.ps1 -Mode Apply -Approval AYYUBID-PICKER-PRODUCTION
.\Install-AyyubidPicker.ps1 -Mode Rollback -Approval AYYUBID-PICKER-PRODUCTION
```

Source and scratch rehearsal do not establish that this production installer has been run. The release remains under coordinator control.
