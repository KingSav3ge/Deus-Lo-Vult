# Almohad opening sub-faction compatibility

Scratch proposal from private Main `004c45365fe2aac56c2b14667a475b4351f393f6`. The only runtime target is `data/world/maps/campaign/imperial_campaign/descr_strat.txt`. The selected-source profile uses the same path under `authoring/current-source36/`. No shared file, claim record, or playable file is changed by this work.

The MSI opening log `de7c038db6b9ad8501b404e5289c9b39829f0acb07da8721645b3a7770249cd2` reports `world.cpp(1020)` once before the creation of each of Asad, Asbat, and Jalaf, stating that sub-faction setup on a non-slave faction is ignored. The current Imperial scene has exactly three such tokens under the Almohads faction. The rejected tokens carry the same faction as that enclosing block. Remove the exact 22-byte qualifier `sub_faction almohads, ` on these records.

| Armies | Coordinates | Selected Main line | MSI line |
| --- | --- | ---: | ---: |
| Asad | 2556,851 | 6380 | 6427 |
| Asbat | 2550,871 | 6384 | 6431 |
| Jalaf | 2350,878 | absent from the pinned selected scene | 6435 |

Each record keeps its complete character and army, including one `ME Peasants` company with exp, armour and weapon level zero. Other same-name records are untouched. The replay preserves every other byte, including 1,149 slave-faction qualifier records on MSI, campaign ownership, four-turn settings, opening date fields, the previous English garrison changes, and Miswar. Main projection changes two rows. The MSI operation changes three. It never copies the installed scene into Main.

| Profile | Input bytes / SHA-256 | Output bytes / SHA-256 |
| --- | --- | --- |
| Selected Main | 536304 / `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` | 536260 / `90bab54246ba3bcb02ec151b0677719341866824b8980eefe543837e3124d6b8` |
| Main quarterly plus English garrisons | 536369 / `c904c28edc66afaed56292e95f43069f420a4672508345e9381a91514fb7f109` | 536325 / `dc2e4e5b4a0c3899b76af61a4e4141e04a725ae39db0ce8411946fa4aa52e606` |
| MSI receiver | 536952 / `ed2737edf932710e35401e9a7f13b01ed0492ec87106d3500ca6b3a751179d80` | 536886 / `03530ffdba35deb8ada8e126df8ce5767930a0b7a757accee3b6495e9d9c0d70` |

## Scratch replay

Run from this directory. Set the input root to the verified source tree, the already projected quarterly delta root, or the installed receiver for read-only checks. The forward and inverse destinations must be absent, disjoint scratch paths outside Steam.

```powershell
py -3 -B replay.py --profile $Profile --source-root $InputRoot
py -3 -B replay.py --profile $Profile --source-root $InputRoot --output-new $Forward
py -3 -B replay.py --profile $Profile --source-root $Forward --inverse --output-new $Reverse
```

For tests, set `DLVA_MAIN_FIXTURE` to the exact selected source fixture and `DLVA_MSI_RECEIVER` to the exact MSI root. Run `py -3 -B -m unittest -v test_replay`. All eight checks passed, including exact forward and inverse for all three profiles, stale input and wrong-direction refusal, retained-army guard, foreign-qualifier refusal and duplicate application refusal. The MSI test reads the installed scene and computes the result in memory.

Use these as opt-in successors to the existing pinned source and projections. A future default source change needs its selected-scene manifest and dependent producer pins reconciled. A later MSI test should use the approved disposable fresh-scene procedure and require disappearance of the three exact `world.cpp(1020)` assertions, equivalent attachment and teardown for the three Almohad stacks, and unchanged rebel faction handling. The candidate was never launched.

## Original ancillary check

MSI `data/export_descr_ancillaries.txt` is 743676 bytes, SHA-256 `34f883c631c430421b85fa7f16d253521d8b041116143ed225e1058af310059e`. Main selects 743674 bytes at `e27924a575d52caf3d8e484f6a4549e906e9adaffdc96669203e60f45f3a2eac`. On each exact receiver, all 1,422 checked faction operands resolve against its own 93-faction roster. The six old active operands occur zero times. The MSI log snapshot contained zero lines matching unknown or bad faction. No ancillary replay is needed. Utrecht's separate actor/ownership decision remains held.
