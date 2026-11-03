# Reconstructed 1180 native observation

Tested source: `29801a3c66efa8a56ee4a3efc535db6bd7fbf82d`, a documentation-only successor of implementation `d8b7c9c37c0fc19d44494a4748b8eae2ff626ffc`. The source checkout was clean and matched remote main. The selected build used `profiles/1180-observed/BUILD-INPUTS.json`, SHA256 `74d68ee2e7d3e00872e656e39ecabb254a756e5870d6361e2df7682ab89b1949`, without saved-user or optional repair layers.

The cold builder reproduced the observed 18,694 managed files before deriving three portable controls. Its BUILD-RECEIPT SHA256 is `43a63355f1d550a834ffd1e3c85386dfb74d45405e30a8df8c45ee7db55bb968`. All 18,694 managed hashes/sizes passed before and after this native session. The game folder was the new isolated `mods/Deus_Lo_Vult_Ascendance`; the previous installed mods and user R13 source were not replaced.

## Observed checks

| Check | Actual result |
|---|---|
| Editor | Existing Campaign Editor 0.35.4 opened imperial_campaign factions and rendered the 3400x1540 map; height size6801x3081. No Apply/automatic repair. |
| Native compilation | New cache388,266,016B; SHA256 `c9141925d2f97f655cee666dec059b70047b32529a7a7e8a4236a2c3b9e7c068`, equal to earlier observed47 cache. |
| Selection/start | England selected; summer1180 strategy map rendered and accepted input. |
| AI/player turn | One round returned to winter1180; sponsorship/unrest reports and player control appeared. This remains the0.50 calendar, not native4tpy. |
| Save/reload | Unique manual save succeeded; reloading it in the same process restored the summer map and10,000 treasury after winter had shown15,965. A full application-restart reload was not part of this session. |
| Movement | Starting42-man bodyguard moved from London to nearby land north-west; model position changed and locomotion completion was logged. Ports and general world navigation remain unqualified. |
| Battle | Separate custom Grassy Plain battle rendered infantry/cavalry, executed orders, resolved Close Victory and returned to the main menu. A campaign-launched battle/return remains unrun. |
| Exit | Normal Leave Realm action; actual process exit code0. No watchdog termination or spontaneous exit. |

M2EX.exe SHA256: `4a4e204658a80067be9af737e4357a67b9109dc284f0c8df78acc12163cd408d`. Process36820 ran from03:36:47.580864 to normal exit observed04:08:38 UTC on November3. Its command line selected `@mods\Deus_Lo_Vult_Ascendance\dlva.cfg`; cfg SHA256 `cf4cc9af06c645b4c2cf6e9b2c325f9d0dd5365009f03b0492c9895ffeee221d`. Final log8,040,404B, SHA256 `51ed0356e57e76e09600a84d7cc2c5fb5ff59ebaa044b1d2b70368cab90a7553`.

The custom battle selected England two200-man Peasants companies and42-man General's Bodyguard versus France one200-man Peasants company and42-man General's Bodyguard, Early period, clear summer morning, Medium, no settlement. With engine-added captains the result showed443 versus243 deployed, England310 lost/133 remaining and France217 lost/26 remaining. Combat ran at up to2x speed. This is a smoke test, not a balance study or coverage of every unit/model.

Manual save `dlva29801a3start.sav`:8,406,811B, SHA256 `be84238a4ad948e4d0d20bac29804c1ac051c7b4277f1c9ebf43965407504c1e`. Test-mod Autosave:8,773,537B, SHA256 `d25a62a5c3b37d227c002cabe58aaf3a963130e3cbf3aae989b17f05bcd2a391`. These are separate from the user's previous deployment saves.

## Remaining defects and limits

Eleven internal-border/invalid-settlement assertions and two port assertions remain. The battle loader reported eight missing effects, missing animal models wardog/pig and twenty climate-index fallbacks. They did not stop this bounded battle; other units/effects are not certified. Two weighted-model bone fallbacks and texture/AGP warnings are retained. Widespread unrest and inherited placeholder leader/ownership data prevent historical/balance completion claims.

Campaign Editor reported four body-versus-weapons faction-key case mismatches. The later optional `ireland-model-case` and `host5` components were **not selected** here; their postimages must not inherit these native observations. Host5's eight-pixel proposal addresses five uncomplicated town rings; six conflicting town/port cases remain held. Optional terrain/detail and province mergers are separate work.

The generated PowerShell verifier was blocked by the PC's script policy; it was not executed through another interpreter or bypass. Native tests used a normal Explorer-created shortcut to the existing M2EX executable with the exact cfg and game working directory. The generated CMD launcher remains blocked, and its strict unexpected-file rule also needs a separate runtime-output contract for later launches. Offline build-time exact-file checks remain appropriate and unchanged.

Several frame captures timed out during modal transitions. One supported CUA JavaScript session reset restored capture without restarting the game or repeating uncertain clicks. Images were actually inspected in tool results; no saved local screenshot is claimed.

## Preservation

Eight existing named global output files (42,833,160B) had independent before-images. After normal exit, only the global log and preferences differed; preferences changed only campaign_num_time_play5 to7. The new log/preferences were captured and all eight originals and metadata restored and verified. Autosave remains1. All three previous saves and three previous crash reports were unchanged. The new mod's generated cache, two saves, editor preview textures and preference files are retained separately from the managed source manifest. No permanent deletion or power/security-policy change occurred.

Private exact logs,42 process samples, output manifests, before-images and reconciliation state remain in the existing task's `current-1180-integration-20261103/native-testing-20261103` evidence folder. This report records scoped observations, not a historically complete or fully playable release certification.
