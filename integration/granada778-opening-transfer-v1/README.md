# Granada #778 Imperial opening transfer

This offline Campaigns opt-in relocates Granada's complete settlement record and Jalaf's complete actor and army record from `slave` to `almohads`. It preserves their contents, including `faction_creator`, `sub_faction`, coordinates and the single `ME Peasants` entry. The Editing scene, crosswalk, selected Imperial source and default exporter stay untouched. Granada's crosswalk owner remains empty. The opening reference below is the stock exporter's supported review selector for this scene and leaves the native `1180 summer` date and timescale intact.

Use the hydrated private source at `23276a0da0658731e521d361ae04f1f13cf40b0c` with this proposal applied in a disposable reviewer copy. Use scratch paths outside that source. Outputs must be absent.

```sh
LANE="$REVIEW_ROOT/integration/granada778-opening-transfer-v1"
python3 -B "$LANE/stage.py" --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --output-new "$SCRATCH/granada-campaigns.txt" > "$SCRATCH/granada-receipt.json"
python3 -c 'import json,sys; print(json.dumps(json.load(sys.stdin)["campaigns_scene_pin"]))' \
  < "$SCRATCH/granada-receipt.json" > "$SCRATCH/granada-scene-pin.json"
python3 -B "$REVIEW_ROOT/tools/export_current_authoring_source.py" --root "$REVIEW_ROOT" \
  --output-new "$SCRATCH/granada-export" --campaigns-scene "$SCRATCH/granada-campaigns.txt" \
  --campaigns-scene-pin "$SCRATCH/granada-scene-pin.json" --opening-reference 1180-06-14
python3 -B "$LANE/stage.py" --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --restore-from "$SCRATCH/granada-campaigns.txt" --output-new "$SCRATCH/granada-restored-source.txt"
DLVA_GRANADA_REVIEW_ROOT="$REVIEW_ROOT" python3 -B "$LANE/test_stage.py" -v
```

| Layer | Original SHA-256 | Granada SHA-256 |
| --- | --- | --- |
| Campaigns input (536,290 bytes) | `afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22` | `1240ee39c84bcca434f0d73af4569e6394e04e261456192c282f4cd68a85a56c` |
| Exported Imperial scene (536,298 bytes) | `05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22` | `539afa0e31c6c5bbccca78b482096e038817f44527ed28d03bf264937d4d35fb` |

This source-only recipe does not project offsets or output hashes onto the installed MSI scene `84600c7aa8f29bf5e36e34980ead516850256d3088b09c477c107ff13bd54920`. The selected source and provider map pin their own exact preimages. A local review of that different installed scene must separately bind the two original record spans and destination insertion anchors, derive a postimage from the exact MSI file, and prove its own byte-exact inverse. Keep the installed crosswalk at `69ef16814fdf342767b1491993ad8ada3ffa3969adfb718ab5ff6d489daf5abb` and leave the Editing scene alone. Native behavior remains untested.

## Receiver export

Apply this three-file receiver patch directly to the pinned baseline in a private reviewer checkout. It supersedes the earlier three-file review patch. This command runs the actual stock authoring exporter with the verified Campaigns scene, its exact pin and the `1180-06-14` route selector. The selector leaves the native Summer 1180 date intact. This command is the Granada receiver entry point.

```sh
python3 -B "$REVIEW_ROOT/integration/granada778-opening-transfer-v1/stage.py" \
  --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --export-new "$SCRATCH/granada-receiver"
```

The normal `SOURCE-EXPORT-RECEIPT.json` identifies the verified scenario delta at `runtime-delta/data/world/maps/campaign/imperial_campaign/descr_strat.txt`. The already-approved terrain output and other selected files are preserved. The stock exporter without this opt-in remains unchanged. The standalone `--output-new` command above remains available for review and exact reversal.

## Separate installed evidence

The coordinator reports that the MSI scene was tested at SHA-256 `c5c4b176eaf3625cba3b4243675d6b94e3014467ce46104f40d3eb144d27c430` and restored to `84600c7aa8f29bf5e36e34980ead516850256d3088b09c477c107ff13bd54920`. The fresh Almohad campaign assigned engine region 859, Emirate of Granada, to `almohads`, registered Jalaf and matched the Baza control's lesser-general lifecycle. The town and its single 200 Peasants card were selectable. An ordinary move from `(2350,878)` to `(2352,879)` completed under General Tammam. Battle, save and end turn were outside that run. This is native evidence for the separate MSI candidate only. The source-exported `539afa0e…` scene requires its own native verification if used as a different receiver build.
