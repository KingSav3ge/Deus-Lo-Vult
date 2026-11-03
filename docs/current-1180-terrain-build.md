# Optional terrain in the current 1180 full builder

`tools/build_current_1180.py` remains the full-build entry point. Defaults
select no terrain, no repairs and no saved user edits. The immutable observed47
manifest, file-map hash and target token keep their original identities.

Select Etna, Eryri, or both with repeatable options:

```text
python -B tools/build_current_1180.py --terrain etna --terrain eryri --schema-only
python -B tools/build_current_1180.py --donor-backup "<original donor backup>" --terrain etna --terrain eryri --repair host5 --repair ireland-model-case
```

The first command checks plan, source-code and recipe metadata without opening
native provider payloads. The second performs read-only verification, including
selected inputs reconstructed in memory. `--saved-user-edits` and both existing
control modes retain their previous meanings.

To build, add `--output-new "<new disjoint parent>/Deus_Lo_Vult_Ascendance"`.
The destination must not exist and must be disjoint from every source provider.
The default portable mode requires its basename to match `--mod-name`. Existing
outputs, installed runtime folders and user data are never updated or reused.
Late failures retain their new partial output for inspection.

The builder proves the complete observed payload before applying any derived
replacements. Terrain replaces only `map_heights.hgt`, `map_heights.tga`, and
`map_roughness.tga`. Both terrain selections are composed together once from
the observed physical baseline, using compact exact ledgers and pinned
postimage hashes. No old complete R13 postimage is an input.

Terrain qualification reconstructs seven finite observed inputs through the
same checked source recipes as the full build: the three physical targets,
`map_features.tga`, `descr_terrain.txt`, region map and runtime crosswalk. The
pinned producer checks native float/TGA pairing, protected current marker pads,
feature/water guards, roughness closure, exact inverses and selected postimages.
When host5 is selected, only its complete matching map/crosswalk pair substitutes
for the two guard inputs. Other target/dependency overlaps, including selected
saved edits touching any of the seven inputs, fail before output creation.

Etna changes 42 height nodes and 122 roughness samples. Eryri changes 65 and 198;
together they change 107 and 320. Etna's declared policy changes ten wet roughness
samples to zero within relief support. Eryri preserves wet roughness. The
height-water signs and all 2,247 current marker pads remain protected.

Any terrain or host5 selection rejects an observed plan containing a
case-insensitive `map.rwm` basename. A fresh native cache is required after
explicit integration. The runtime generated-file presence policy does not
authorize importing an old cache into the build or prove cache compatibility.
Strict build-time exact-file and hash checks remain mandatory.

The receipt separates the exact observed replay from selected terrain and
repairs. It records pinned source/recipe bindings, the effective guard pair,
finite observed inputs, all three changed hashes, static proofs and final
manifest entries. All selected terrain native/editor/rendering/movement and
campaign results remain **UNRUN**. Modern DEM-shaped relief is not an exact
1180 landscape reconstruction. Neither PowerShell controls nor a launcher,
game or editor is executed by this workflow.
