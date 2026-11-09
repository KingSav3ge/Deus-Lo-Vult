# Integrated 1180 development iteration

## 9 November source integration

The latest iteration adds a complete, default-off Americas-optimized source build:
1,618 regions, 1,613 towns and 568 ports. Its 18,694-file cold reconstruction and
independent final hash readback passed. All native definition rows and stable IDs
are retained. See [build instructions](docs/current-1180-americas-optimization.md)
and [exact evidence](reports/coordinator/overnight-integration-20261109/AMERICAS-COLD-BUILD.json).

This is an inert source candidate, not a newly certified playable release. Native
control tooling was unavailable, so the existing installed terrain trial was not changed
and no new native test was claimed. Earlier native results below retain their own
exact source and receipt scope. Six town and two port conflicts remain in the
last qualified repaired trial; this source iteration does not claim to clear them.

Additional admitted work is listed in the [owner index](integration/OWNER-DELIVERIES-20261109.json):
Factions life-status/parentage validation, separate Scotland research, required-base
trait compatibility tooling, failure-safe campaign review tooling and dated asset reconciliation. None silently changes
native identities, historical ownership, artwork or the campaign calendar.
[Source test setup](docs/source-tests.md) documents reproducible checks and host skips.

Iteration `1180-development-20261109-01` on Main has one supported current build
entrypoint: `tools/build_current_1180.py`. Use Git HEAD as source identity and
[the current profile instructions](profiles/1180-observed/README.md).

The repository now includes actual cropped native map/scenario source and the
creator/town/platform repairs. A cold build from this checkout plus retained
original donor inputs reproduced all 18,694 observed files and hashes before
deriving portable controls. No existing runtime was used as an input. The later
[native smoke session](reports/coordinator/runtime-cold-1180-20261103/README.md)
tested that reconstructed build at source29801a3. Main's
root Data is a retained legacy provider; it is not the current-map opening path.
Open the generated build's Data for the 3400 x 1540 candidate.

The generated configuration preserves every observed cfg byte except the mod
path and autosave value. Autosave is enabled. The new relative controls are
derived. On this PC Windows blocked the PowerShell verifier because scripts are
disabled. That script and generated CMD launcher remain blocked; no policy change
or bypass occurred. A normal shortcut launched the existing M2EX executable with
the pinned cfg for the subsequent native session. Previous deployments and user
source were not replaced. Offline construction/readback is a distinct passed check.

The reconstructed source29801a3 build reached England's summer1180 campaign,
completed one AI/player round, saved/reloaded within the same process, moved its
bodyguard and resolved a separate custom land battle before normal exit0.
Thirteen border/port assertions, dependency warnings, historical ownership/balance,
broader navigation, full-restart persistence and campaign-battle integration remain
open. The observed native calendar is0.50; native4tpy is unrun.
The new user layer is explicit and unplayed:
496 saved cost fields and three Editing-only settings preserve engine adapters
and the native Ireland identity. It does not retime the full imperial campaign.

The same builder now supports explicit --repair host5 and --repair ireland-model-case
source stages. Both are default off and retain the exact observed replay before
derivation. They repair eight town-ring pixels/ten crosswalk counts and four
model faction-key initials respectively. Their offline combinations pass; native
qualification must be recorded against the selected output, separately from the
unamended29801a3 session.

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
Native desktop testing is currently blocked by unavailable control tooling.
