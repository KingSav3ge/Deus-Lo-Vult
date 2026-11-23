# Vitoria/Gasteiz #849 explicit Imperial scene owner

This scratch-only scenario proposal moves Vitoria's complete settlement record and its existing abstract `Alvaro` general and Peasants company from `castile` to `navarre`. It preserves every byte of both records, including the settlement's original `faction_creator` and the actor's tile `(2340,977)`. The actor is a gameplay abstraction. The proposal makes no identification with Álvaro Muñoz. The exact selected region raster preserves the city marker and its four Vitoria-colored neighbors. There is no geographic repaint.

Apply the review patch in a disposable hydrated checkout at `a017681efcbb4dc4d4083da9011d9389cad37b7b`. The expectation is the exact tuple `(imperial-summer-1180, data/world/maps/campaign/imperial_campaign/descr_strat.txt, 849, castile, navarre)`. All commands write only to fresh scratch destinations outside the checkout. Omit `--output-new` for read-only proof.

```sh
LANE="$REVIEW_ROOT/integration/vitoria849-imperial-opt-in-v1"
IMPERIAL=data/world/maps/campaign/imperial_campaign/descr_strat.txt
python3 -B "$LANE/scene.py" --root "$REVIEW_ROOT" \
  --expect-owner imperial-summer-1180 "$IMPERIAL" 849 castile navarre \
  --output-new "$SCRATCH/vitoria-campaigns.txt"
python3 -B "$LANE/scene.py" --root "$REVIEW_ROOT" \
  --expect-owner imperial-summer-1180 "$IMPERIAL" 849 castile navarre \
  --restore-from "$SCRATCH/vitoria-campaigns.txt" --output-new "$SCRATCH/vitoria-undo.txt"
DLVA_VITORIA_REVIEW_ROOT="$REVIEW_ROOT" python3 -B "$LANE/test_scene.py" -v
```

The stock receiver accepts the default and the normalized Málaga–Almería export. It rejects the Vitoria transfer against the unchanged historical crosswalk with `Nonblank crosswalk owner epoch differs`. The opt-in first proves the exact scene and exact historical row, then supplies an in-memory expected owner for only that row to the same strict stock receiver. The receiver continues to check every other owner. The historical crosswalk, Editing scene, receiver implementation, default stock export, FE48, and committed Málaga–Almería opt-in remain unchanged. The complete Almohad section, including the two moved towns and their armies plus Granada and Jalaf, remains byte-identical to the published pair. The opt-in refuses any other tuple, incomplete transfer, actor movement, and scratch-source drift.

| Layer | Normalized pair SHA-256 | Pair plus Vitoria SHA-256 |
| --- | --- | --- |
| Selected Campaigns input | `418f8f622f78d91882d94dae26e2727e273385348d185a38d7d5e046ff774fa2` | `695bd986daea8e27ae761697f587eec4cf0175cbf31d4e556562f68a9ebef541` |
| Stock-composed Imperial scene | `9705506c70299fc191ba5ae5397202c3b50d5a1d5a12ed115f240c864e94fb4a` | `e577f8cb94ad44dbb9d1366e673e4093e95f6054cc14735391e98434b668758b` |

Both inverses restore the exact normalized pair preimages. The separate MSI scratch candidate is `01e97b6b2765044895eff18eddf293b77245d81fd3be215afe60a9b1be93eb3d`, reported from the normalized native pair. The source receiver derives its own different scene bytes from the published source pair. The local source offsets and pins apply only to the two source layers.

For one fresh native check, launch the exact separate MSI scratch candidate as Navarre and verify Vitoria and the existing abstract Alvaro with his Peasants stack at `(2340,977)`, with Pamplona serving as the unchanged Navarre control. Compare the fresh startup log against the exact normalized native pair. Native confirmation remains pending.
