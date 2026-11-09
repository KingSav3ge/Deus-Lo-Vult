# Americas optimization: complete inert source build

`tools/build_current_1180.py --region-optimization americas` composes the reviewed
Americas region and terrain aggregate into a complete current-1180 build. It is
default off and does not modify the installed game or any existing output.

Exactly these prerequisites are required:

```text
python -B tools/build_current_1180.py --donor-backup <original-donor-root> --repair host5 --repair ireland-model-case --terrain etna --terrain eryri --map-component ometepe-rincon --region-optimization americas --controls observed
```

This invocation verifies only. Add `--output-new <new-isolated-directory>` to
construct a complete output. Its parent must exist; the output must be absent,
outside the repository/providers and outside a game installation. Output requires
inert observed controls. The historical launcher is not a playable launch route.
No deployment, game launch, security-policy change or save reuse occurs.

The new candidate contains 1,618 active regions, 1,613 towns and 568 ports.
Sixty-four region retirements preserve ownership fields and stable IDs. All
1,813 native definition rows and their ordinal positions remain byte-identical;
inactive definitions are retained as tombstones, not deleted or reindexed.
Passive lookup aliases remain intact. Fifteen finite declared consumers are pinned,
including explicit absent files. This is not a claim about every possible future
mod or implicit engine consumer.

The adapter first verifies every source/guard fingerprint and the exact immutable
component and consumer contracts. It reconstructs inputs from the observed source
plan plus existing approved repair/terrain/geography stages, never from an installed
runtime. Full observed replay and readback pass before the final region deltas are
written once per target. The full receipt covers final payload hashes, component
identity, executed builder hash and the distinction between historical observed
source and the new integration. Partial failed outputs are retained, never reused.

Saved-user-edit and Pecs combinations are deliberately rejected because this
aggregate was not admitted against those receivers. Wales/Tywyn and Sicily
aggregates remain separate proposals. Required base systems, writing, historical
rosters and calendar changes are not silently activated by this map option.

The output is `STATIC_SOURCE_CANDIDATE`, with native activation `HELD` and native
tests `UNRUN`. Editor/compiler compatibility, towns and ports, movement, campaign,
turn progression and save/restart tests still require this exact complete build.
Offline tests do not transfer the earlier repaired campaign's native results to
this changed map. Historical precision and balance remain unqualified.
