# Paired Iberia Imperial opening

This explicit Imperial Summer 1180 opt-in composes the Málaga #120 and Almería #118 scene moves on the committed Granada #778 opt-in at `aecba01527ae677c4d0793a84cf49e560ac15676`. It moves the two settlements and their two complete resident armies from `slave` to `almohads`. It removes `sub_faction almohads,` only from the two moved resident headers because the engine reports that field as invalid under a non-slave faction. Almería's resident at `(2368,872)` becomes `Miswar`, a gameplay placeholder from the selected Almohad name pool. Málaga's resident keeps `Aban` at `(2339,870)`. Both residents keep their positions, ages, roles and army bytes. Valencia's leader `A_id` at `(2387,919)`, Benta's Aban at `(2323,810)`, Granada and Jalaf retain their exact records. The stock exporter, Editing scene, crosswalk, terrain and FE48 are preserved.

Use an already hydrated private reviewer checkout of the exact baseline and apply the three-file review patch. All output paths must be absent and outside the checkout.

```sh
LANE="$REVIEW_ROOT/integration/iberia-paired-opening-v1"
python3 -B "$LANE/receiver.py" --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --export-new "$SCRATCH/iberia-paired"
python3 -B "$LANE/receiver.py" --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --output-new "$SCRATCH/paired-scene.txt"
python3 -B "$LANE/receiver.py" --root "$REVIEW_ROOT" --scenario imperial-summer-1180 \
  --restore-from "$SCRATCH/paired-scene.txt" --output-new "$SCRATCH/granada-restored.txt"
DLVA_IBERIA_REVIEW_ROOT="$REVIEW_ROOT" python3 -B "$LANE/test_receiver.py" -v
```

The receiver invokes the stock exporter once with the paired scene and its exact pin. Its staged delta is `runtime-delta/data/world/maps/campaign/imperial_campaign/descr_strat.txt`. The paired candidate is already composed with Granada. A second application or an alternate campaign route is refused. Reverse staging restores the exact Granada source preimage. The offline exported-scene inverse likewise restores the Granada export.

| Layer | Granada baseline SHA-256 | Paired SHA-256 |
| --- | --- | --- |
| Campaigns input | `1240ee39c84bcca434f0d73af4569e6394e04e261456192c282f4cd68a85a56c` | `418f8f622f78d91882d94dae26e2727e273385348d185a38d7d5e046ff774fa2` |
| Exported Imperial | `539afa0e31c6c5bbccca78b482096e038817f44527ed28d03bf264937d4d35fb` | `9705506c70299fc191ba5ae5397202c3b50d5a1d5a12ed115f240c864e94fb4a` |

The earlier Almería-only outputs remain independent controls. This patch supersedes the rejected pair and applies directly to the pinned baseline. The forward and inverse both refuse the previous pair, an output with only one resident corrected, and any unrelated byte change. The MSI build has a separate scene baseline and requires its own exact pins and inverse.

**Native admission remains held.** On the exact isolated, fresh Almohad receiver, check both towns, Miswar, both separately selectable Aban stacks, and the unchanged Valencia leader. Compare like-for-like fresh logs to the qualified Granada control over the same two scene parses. Require zero additional `world.cpp(1020)` non-slave sub-faction errors and stop on any recurrence tied to Miswar or Málaga Aban. The rejected run recorded 10 versus 6. Save into a fresh disposable slot with a label under the 20-character engine cap, such as `DLVA_IBPAIR_02`. Reload and verify both towns and both distinct Aban stacks persist. The rejected run wrote no save.
