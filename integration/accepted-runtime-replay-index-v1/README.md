# Accepted runtime replay index

This opt-in index binds the accepted packets to Main
`6b941530b4b7ba34a1fd192214434c2f340aeb6e`. The tranche tracks six loose
paths: the Imperial scene, ground TGA and four Ireland FE48 textures.

| Step | Required checkpoint | Accepted change |
|---|---|---|
| Pays d’Ouche | Post-Comminges ground and pre-Norwich scene | Post-Ouche ground |
| Norwich | Post-Ouche ground and pre-Norwich scene | Norwich starts with Town Militia |
| Ireland | Post-Norwich scene and vacant FE48 destinations | Four Ireland picker textures |
| Wenlock–Wyre | Post-Ouche ground and post-Norwich scene | Post-Wenlock ground |
| Exeter | Post-Wenlock ground and post-Norwich scene | Exeter starts with Town Militia and retains Norwich militia |

Each next-step check hashes its predecessor and the required providers. Use
the indicated packet guard for the actual rehearsal. Whole-runtime parity
is outside the index scope.

## Norwich on post-Ouche ground

The new `msi-post-ouche` profile keeps all 47 archived Norwich provider
requirements, selecting the exact installed post-Ouche SHA-256 for ground.
The archive retains its original Comminges ground pin. The published B85
record covers the Town Militia card, a full Spring-to-Summer round and a
same-process reload. The Atlas readback binds that scene pair to the
post-Ouche ground and records the Norwich receipt digest.

Run from the repository root. Use an idle, explicit receiver and two fresh
scratch directories outside it and Steam. Omit `--output-new` for read-only
rehearsal. The inverse reads the forward scratch scene and verifies its
original scene and provider pins against the receiver.

```sh
python -B integration/accepted-runtime-replay-index-v1/verify_index.py --receiver RECEIVER --next norwich
python -B integration/norwich-town-militia-v1/replay_post_ouche.py --source-root RECEIVER --output-new FORWARD_SCRATCH
python -B integration/norwich-town-militia-v1/replay_post_ouche.py --source-root RECEIVER --inverse --staged-scene-root FORWARD_SCRATCH --output-new INVERSE_SCRATCH
```

## Readback and legacy authoring

`--checkpoint exeter` covers the six tranche paths. The optional
`--checkpoint novgorod-art` reads only the four installed Novgorod FE48
paths. The native art receipt records the post-Exeter scene context.
Novgorod stays outside the tranche order and has no route from this index.
Disabled-grey rendering was checked offline.

The default authoring exporter uses the older selected scene and ground
with a separate Guadalcanal ground delta. The independent Norwich and
Exeter authoring opt-ins use separate alternatives to the same older
scene. Exeter’s authoring alternative retains Norwich Peasants.

For a source-only index check omit the receiver options. In a source handoff
use `--repo` with the pinned source projection. Run the focused suites
with `python -B -m unittest discover` from each integration directory.
Receiver tests use synthetic bytes. The archived Norwich suite can
separately run against the exact selected authoring scene.
