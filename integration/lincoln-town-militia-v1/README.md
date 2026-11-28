# Lincoln 1180 starting Town Militia

This replay replaces one existing Peasants company with one Town Militia company at Lincoln. Both use nominal strength 80. The zero experience, armour and weapon fields, exact army owner, village tier, population 400, wooden palisade and recruitment rules are preserved. Leicester retains the existing Peasants company and Gloucester retains its tested Town Militia. No art files are included. Kalisz's separate scene candidate stays sealed.

The current raw map places the Lincoln marker at (2314,1156), surrounded on all four sides by Lincoln_Alt_Province RGB 195/206/9. A31 logs the same opening army under runtime Lincolnshire region 327 and the Leicester control under 334. The exact same A31 log has SHA-256 `b31328ec529c497ceca16efe395fb807a3fd05e2fd0ea7861508acd8fa272c3c`. Lines 50644 and 50716 bind the Lincoln ownership and army. Lines 50640 and 50704 do the same for Leicester. The historical justification is its existing fortified centre. [Lincoln Castle heritage record](https://heritage-explorer.lincolnshire.gov.uk/Monument/MLI70129)

| Scene | Input bytes and SHA-256 | Candidate bytes and SHA-256 | Token offset and line |
|---|---|---|---|
| Main selected | 536304 / `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5` | 536308 / `1760f0563abbf8b2d24f5fcde0b0005216af742fec09d90f4c11429fe5aee514` | 40738 / 2823 |
| MSI receiver | 536890 / `00b1e0f2ead21db38bbecbfbfaf254a4608bc3f9b02b4e87028dfb1f10f9f96d` | 536894 / `4f85f41d794583fc367c147eac45e7d5c1b8e1a0f32a00a8864b208e304519c4` | 40884 / 2827 |

The source baseline is `5db0c0a1c1b401312915e77ce95a6d85586bdcef`. The Main selected scene is `authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt`. The MSI profile uses the corresponding relative path under the mod root. The receiver scene and all 47 exact provider pins were read without writes. Providers cover base and upgraded meshes, cards, sprites, officer and banner assets, the model routes, unit and construction data, and map pins. Both forward and inverse pairs were verified in memory against the exact scene bytes.

## Replay and acceptance

```powershell
py -3 -B replay.py --profile $Profile --source-root $InputRoot
py -3 -B replay.py --profile $Profile --source-root $InputRoot --output-new $Staged
py -3 -B replay.py --profile $Profile --source-root $Staged --inverse --output-new $Restored
```

Use `main` or `msi` and fresh scratch output paths outside Steam. Run `python3 -B -m unittest -v test_replay` for the six portable regressions. The replay records input and output pins and refuses byte drift.

For native acceptance use matched fresh England starts at the same unit scale. Check Lincoln's one Peasants company on A and one Town Militia company on B. Verify both cards, nominal 80 and any displayed officer count, unchanged Leicester Peasants, and the already accepted Gloucester control. On B require Lincoln's company, ownership and village tier through one ordinary round and a restart and reload of one approved disposable save. A missing card or company, foreign owner, or unexplained roster change fails acceptance. The engine's handling of Robert's lesser-general record is separate from whether the company persists. Native B38 passed a cold launch, fresh England opening, Lincoln and Leicester cards, one full campaign round, and a same-process save and reload. A fresh A37 opened with one Lincoln Peasants company. B38 showed 202 Town Militia personnel including officers, while Leicester remained at 200 Peasants. The pre-existing saves were protected; the isolated diagnostic save was removed after the test. An independent cross-process reload was not run. Operator receipt SHA-256: a4df9fe3e12837d43de9f8650478c9c7cd2c4a4f78d13d47841f88f3758815a7.
