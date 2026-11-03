# Repaired 1180 trial: native results, 3 November 2026

The explicit `host5` and `ireland-model-case` selections passed Campaign Editor
loading, England campaign start, one AI/player round, manual saving and a full
application-restart reload. This is a bounded development checkpoint, not
historical completion or whole-map navigation certification.

## Exact trial

- Repair source: `00706f2ecd7407efff76aa1180485b34449e5f68`.
- Installed folder: `Game/mods/Deus_Lo_Vult_Ascendance`.
- BUILD-RECEIPT SHA256: `8b987f272018cdeed45b03e27952f23b3eda6230eb1d17ac4df08db2fec08544`.
- Final-manifest SHA256: `ec8c48a015161701650c8e137680ca0b12c40649280159f3a36535a09f073796`.
- Managed files: 18,694, totaling 5,994,307,729 bytes. The three controls are
  included in this count. The post-test full readback found no discrepancy.
- M2EX.exe SHA256: `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`.

The receipt preserves its original `source_repository_commit` and separately
records the repair source as `derived_from_source_commit`; these histories were
not rewritten. No optional Etna, Eryri, Ometepe/Rincon or saved-user layer was
selected. Subsequent source/tooling commits do not inherit this all-byte native
test identity automatically.

## Observed tests

The existing Campaign Editor 0.35.4 loaded the trial's `data` and
`imperial_campaign`, reporting 93 factions and rendering the 3400 x 1540 map
with 6801 x 3081 height pixels. The four Ireland faction-key case warnings did
not recur. No automatic repair or Apply operation was accepted. The unchanged
test-owned editor was closed before M2EX launched.

M2EX PID 41036 ran from 06:48:38.998 UTC to normal exit 0, observed at
07:01:19 UTC. Its fresh map cache was emitted at 06:51:33.212 UTC, about
174 seconds after launch. The loading interval was observed rather than stopped
at a short arbitrary timeout.

England reached interactive summer 1180 with 10,000 treasury. The UI confirmed
successful creation of `dlvahost5summer.sav`. Ending the turn completed the AI
procession and returned to winter 1180 player control with 15,965 treasury.
The optional sponsorship was declined and the civil-disorder report acknowledged.
Widespread unrest remains a setup/balance defect, not a resolved feature.

After a normal full exit, the same unchanged trial was restarted as PID 19268
at 07:02:39.367 UTC. The operator selected the named manual save from Load
Campaign. Summer 1180, summer terrain and 10,000 treasury returned, and the
campaign menu responded. That visual evidence establishes the restart reload;
no filename-bearing native load marker was found. The second process exited
normally with code 0 at 07:07:58.699 UTC.

The clock remains approximately 0.50 year per turn; this does not validate the
planned quarterly calendar. No new movement, campaign battle, custom battle,
port operation or other-faction test was performed on this repaired trial.
The earlier baseline's separate custom-battle result remains scoped to its
[own exact source and receipt](../runtime-cold-1180-20261103/README.md).

## Loader improvement and remaining conflicts

The fresh compilation emitted no invalid-position diagnostic for Lincoln,
Shrewsbury, Dumfries, Tepeya or Upper Nile 07 Centre. The distinct town-conflict
count fell from eleven to six. This confirms the targeted loader improvement;
absence of the diagnostic alone does not prove every army can reach those towns.

Six town conflicts remain: Pecs (2615,1033), Zagreb (2586,1027), Panticapaeum
(2881,1020), Tunis (2552,871), Thapsus (2569,845) and Northern Yucatan
(1113,590). Two duplicate-port assertions also remain. The cached restart's
absence of these diagnostics does not clear the underlying fresh-cache findings.
Two bone-root fallbacks and a strategy-model auto-promotion notice were
nonterminal. Historical ownership, rulers, garrisons and campaign balance remain
unfinished; the placeholder roster is not a completed 1180 reconstruction.

## Preserved evidence

Private evidence root: `task-2/current-1180-integration-20261103/native-testing-20261103`.
Logs, samples, receipts, cache identity and both saves are retained separately
under `stage2-monitor`, including the late supplementary watcher's honest
failure. The original observer retained the first exit code; the early second
watcher retained the second. No locally saved screenshot artifact is claimed.

| Item | Bytes | SHA256 |
| --- | ---: | --- |
| Fresh map cache | 388,265,976 | `b2396c93887d83fba219baabc21d84fa031cbb057e63f04d26d3ee2f6ebadd7e` |
| Summer manual save | 8,406,835 | `5c4f11298af5fb59a025b960519eb88429583491edbf5054321be3440b1c958d` |
| Winter autosave | 8,799,237 | `fe9ba6ceabd4abd7a913ed7d1cab91ce9bdc9e7eb4f43a183f1d2eda1681ddf7` |
| First session log | 7,028,688 | `19382e26814a6d4a66dab3eacdc9093570b31518934bcced55c8ebecc195630c` |
| Restart session log | 2,056,543 | `fa73568c4c3719f8cc9a866dd088510391472cbd0921b9260e9640f07a99f0ab` |

The post-native managed-readback receipt SHA256 is
`fcd7f45967869e48015240a4f151866253ad2f208728402d0140184a17a3029b`.
Both saves and the build receipt remained exact across the restart.
The separate global-output transaction captured the task's log/preferences and
restored all eight protected originals and their metadata. Autosave remained
enabled; existing user saves were unchanged. No game executable, base assets,
old deployed mod or shared source library was modified.

The generated PowerShell verifier remains blocked by the PC's script policy.
It was not bypassed or run through another interpreter. These native sessions
used the existing, separately inspected normal shortcut to the known M2EX.exe
and exact trial configuration. No security or permanent power setting changed.
