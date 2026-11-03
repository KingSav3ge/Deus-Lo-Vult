# Optional Ometepe/Rincon in the full current 1180 builder

Use the existing full-build entry point, `tools/build_current_1180.py`.
`--map-component ometepe-rincon` is explicit and defaults off. Existing
`--repair host5`, `--repair ireland-model-case`, `--terrain etna`,
`--terrain eryri`, saved-user and control options retain their meanings.

```text
python -B tools/build_current_1180.py --schema-only --map-component ometepe-rincon --repair host5 --terrain etna --terrain eryri
python -B tools/build_current_1180.py --donor-backup "<original donor backup>" --map-component ometepe-rincon --repair host5 --repair ireland-model-case --terrain etna --terrain eryri --saved-user-edits
```

The first command reads pinned metadata/code only. The second verifies sources
and selected composition in memory without writing payloads. To construct a
full build, add `--output-new "<new disjoint parent>/Deus_Lo_Vult_Ascendance"`.
Existing destinations, the installed runtime and user files are never updated
or reused. Late failures preserve the new partial output for inspection.

The full observed47 payload is reconstructed and verified before derived writes.
The production CLI, including `--plan`, requires the complete canonical target
map SHA256 `58331d83898bbee3483235a9ec574d7cffbf1a6f2ee523f6a54bb5fc695d0fe7`,
18,694 files and 5,994,305,442 bytes, plus the fixed manifest/file-map/token
declarations. It binds resolved specs and the actual observed readback to the
same complete map before an exact-observed receipt is permitted. JSON ordering,
escaping and newlines are not identity: parsed, normalized semantic metadata is.
There is no partial-profile CLI/environment bypass. Small unit fixtures mock
only the internal expected-target binding in imported test modules; those
fixture helpers retain the same stream, mutation, ordering and receipt checks.
Earlier builders checked the declared profile identifiers without independently
binding every target. A custom partial plan could therefore produce a false
exact-replay receipt. This version rejects omitted, additional or changed target
metadata before opening providers, and checks resolved and read-back targets
again before issuing proof. The unchanged complete default plan remains valid.

Ometepe composition starts from nine exact observed targets: six native maps,
runtime crosswalk, feature map and terrain definition. No current runtime or
old whole R13/component postimage is a source provider. All producer code and
recipes are pinned; verified source buffers are compiled directly without
import-name or cached-bytecode substitution.

The standalone Ometepe and terrain producers retain their original whole-file
receiver guards. Their individual preflights are checked against immutable
observed inputs; the full builder does not feed composed postimages back into
those standalone interfaces. It instead unions the verified equal-width byte
ledgers, rejects every overlapping span, and patches only direct CW count tokens.
Ometepe carrier 1254 and host5's ten count rows must remain distinct. Both forward
and reverse component order restore exactly the same output and inverse.

The frozen v2 qualification table binds all sixteen geography combinations.
The final union rechecks baseline and changed height pairs, all 2,247 current
town/port bindings and defined pads, and selected terrain roughness, water,
feature and slope semantics against the combined physical values. All seven
final map/CW sizes and hashes must match the selected table entry. Each changed
shared target is written only once after observed replay; earlier host5 and
terrain whole-file buffers never overwrite a coalesced result.

The full receipt labels retained repair/terrain reports as standalone baseline
preflights. `map_components.component.final_output_files` and `final_manifest`
are the final union identities. With all geography selected, the union changes
15 region pixels, 140 paired height nodes, 356 roughness samples, 26 ground samples,
26 climate samples and 11 crosswalk count rows. Ireland modeldb and the two saved-user
targets are independent and remain subject to their existing checks. Any other
saved/repair overlap with the nine geography inputs fails. A declared
case-insensitive `map.rwm` basename also fails: a fresh native cache is required.

Observed47 manifest/file-map/token and source metadata remain immutable. The
selection does not activate mechanics, change the imperial clock, place factions
or merge region density. Carrier 1254 is technical geography, not certification of
dated island affiliation. Native island/lake access, movement, rendering, ports,
economy, campaign and cache results remain **UNRUN/unqualified**. Source checks
and small composition fixtures do not establish those outcomes. No game,
editor, PowerShell verifier or CMD launcher is executed by the builder.
