# Integrated 1180 development iteration

Iteration `1180-development-20261103-04` on Main has one supported current build
entrypoint: `tools/build_current_1180.py`. Use Git HEAD as source identity and
[the current profile instructions](profiles/1180-observed/README.md).

The repository now includes actual cropped native map/scenario source and the
creator/town/platform repairs. A cold build from this checkout plus retained
original donor inputs reproduced all 18,694 observed files and hashes before
deriving portable controls. No existing runtime was used as an input. Main's
root Data is a retained legacy provider; it is not the current-map opening path.
Open the generated build's Data for the 3400 x 1540 candidate.

The generated configuration preserves every observed cfg byte except the mod
path and autosave value. Autosave is enabled. The new relative controls are
derived and unplayed. On this PC Windows blocked the PowerShell verifier because
scripts are disabled. No policy change, bypass, game launch, editor control or
runtime overwrite occurred. Offline construction/readback remains a distinct
passed check; portable launch is blocked here.

The exact precursor reached England's1180 campaign map and a user-driven turn
to displayed1181. Save/reload,controlled movement,battle and native4tpy remain
unrun;13 border/port assertions,roughness/3D and historical ownership remain open.
The observed native calendar is0.50. The new user layer is explicit and unplayed:
496 saved cost fields and three Editing-only settings preserve engine adapters
and the native Ireland identity. It does not retime the full imperial campaign.

The authoring starts remain1060,1100,1180,1225,1280,1330,1380,1428,1444; official
starting-state fields remain unknown until reviewed. Required seven-group core
tooling, readable faction-name metadata and1180 writing remain implemented source
work. They are not silently activated in the frozen baseline. Ometepe/Rincón,
Etna,Eryri and Sicily optimization are separate candidate/test branches of the
source workflow, not claims about the observed campaign.

[Source admission](profiles/1180-observed/SOURCE-ADMISSION.json) records exact
profiles,repairs and limits. [Owner admissions](integration/OWNER-DELIVERIES-20261103.json)
distinguish implementation from proposals. Verification now requires the current
profile's repository inputs as well as the retained legacy source gates:

```powershell
python -B tools/verify_current.py --root .
python -B tools/build_current_1180.py --donor-backup D:/DLVA-Source-Unification-Backup-20261031T123413Z
```

Default build invocation verifies only; add an explicit unused `--output-new`
to create a build. Full source instructions explain donor layout, optional saved
edits and audit-only historical controls. No ZIP or executable replacement is
required. Restored autosave and all original saved user edits remain preserved.
Desktop control is still paused.
