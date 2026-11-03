# Optional Etna and Eryri terrain components

`tools/build_current_1180.py` remains the full development-build entrypoint.
`tools/build_current_1180_terrain_component.py` verifies or emits only a bounded
three-file optional terrain component. It never installs or launches a game and
does not update a full build receipt. The observed/native-tested baseline stays
unchanged unless an integrator explicitly composes and qualifies a successor.

For a complete new mod output with selected terrain recorded in its final
manifest, use the [full builder's explicit terrain options](../../../docs/current-1180-terrain-build.md).
This standalone component tool remains useful for bounded review; do not copy
its three outputs over an existing runtime or reuse an old compiled map cache.

Read-only verification from the repository root:

```text
python -B tools/build_current_1180_terrain_component.py --source-root profiles/1180-observed/payload --component etna
python -B tools/build_current_1180_terrain_component.py --source-root profiles/1180-observed/payload --component eryri
python -B tools/build_current_1180_terrain_component.py --source-root profiles/1180-observed/payload --component etna --component eryri
```

A generated observed1180 build is also a valid `--source-root` if all finite
input hashes match. The tool accepts either the exact observed47 region-map and
crosswalk guard pair, or the exact host5 guard pair. A mixed pair is rejected.
Ireland model-key normalization is disjoint: no model, unit, faction or scenario
file is read or emitted by these terrain components.

Only an explicit `--emit-to <new-directory>` writes output. Its parent must
already exist, the destination must be disjoint from the source and not exist,
and symlink/reparse paths are refused. A component contains the three native
height/roughness files and `TERRAIN-COMPONENT-RECEIPT.json`; it is not a mod or
an authorization to overwrite an existing runtime. Partial failed output is
retained for inspection. Never copy older whole R13 height files over repaired
runtime heights.

| Selected component | Height nodes | Roughness samples |
| --- | ---: | ---: |
| Etna | 42 | 122 |
| Eryri | 65 | 198 |
| Both | 107 | 320 |

Every input is pinned. Verification checks all 20,953,881 baseline HGT/TGA pairs,
all changed pairs, exact full-file inverses, native offsets/origins, current
2,247 town/port pads, local water/feature guards, complete local roughness
recomputation and final composition hashes. The maximum changed edge is about
21.52 degrees for the combination, below the offline 35-degree design guard;
that guard is not an engine movement rule.

The original Etna recipe zeroes ten existing water roughness samples inside its
relief support. Eryri preserves water roughness. The component recipe and receipt
record that distinction explicitly. Height water signs, coast/land masks,
features and region/faction/ownership records remain unchanged.

The recipe retains exact original contract and DEM-receipt fingerprints and
source URLs. Modern DEMs inform broad long-established landforms, not exact
1180 elevations, volcanic events, land use or political boundaries. Etna and
Eryri source provenance is described in the originating map review; no network
fetch, external method archive or absolute task-folder dependency is needed to
replay these pinned byte ledgers.

Native rendering, movement, cache compilation and campaign tests remain UNRUN
for these optional compositions. Their static checks do not inherit the separate
observed1180 baseline's native result. Province mergers, settlement retirement,
dated ownership, Ometepe/Rincon and other terrain proposals are not selected.
