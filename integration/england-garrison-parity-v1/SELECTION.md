# England garrisons on the selected 4TPY projection

Use this command from a hydrated DLVA Main checkout to build the complete
`quarterly-ayyubids-england-garrisons-1180-v1` selection in one step.

```sh
python3 -B integration/england-garrison-parity-v1/build_playable.py \
  --root . --output-new /scratch/quarterly-ayyubids-england-garrisons-1180-v1
```

Choose a fresh destination outside the source and the installed game. Use
`--scratch-parent` to put the temporary source export on a different volume.
The output includes four-turn cadence, End Turn, the two picker updates,
the Ayyubid shields, and one Town Militia replacement each at London, York,
and Rouen. It contains nine runtime files and the exact reviewed projection
manifest. The command prints the actual build commit. The manifest retains
its pinned historical A13 source reference and stays compatible with the
inverse below. The ordinary authoring export still uses its existing selection.

## Optional Almohad compatibility

Add `--almohad-compat` to the build command to remove the invalid
`sub_faction almohads` qualifiers for Asad and Asbat on the exact quarterly
source scene. The eight other runtime files are identical. The separate
native MSI receiver contained a third row, for Jalaf, and is outside this
source selection. This option uses the checked-in
[Almohad replay](../almohad-subfaction-compat-v1/README.md).

```sh
python3 -B integration/england-garrison-parity-v1/stage_almohads.py \
  --package-root /scratch/quarterly-with-compat --inverse \
  --output-new /scratch/quarterly-restored
```

The inverse restores the previous quarterly and garrison package exactly.

## Optional original custom battle catalogue

Add `--custom-battle-catalogue` to emit the 20 B20 locations and previews
beside the nine existing runtime paths. It also composes with `--almohad-compat`.
The [catalogue handoff](../custom-battle-catalogue-v3/README.md) records the
exact receiver map requirements and sparse inverse.

## Reproducing the historical A13 input and inverse

This opt-in extends only the runtime Imperial scene in the nine-file A13
source projection generated from Main
`11e81c1e1e94a0bfbe1a2f85f900a195152ee3a3`. It uses the unchanged Systems
replay in this directory. The default selected Imperial scene, historical
replays and A13 MSI evidence retain their original bytes.

Use a hydrated checkout pinned to that Main commit and fresh scratch
outputs outside the checkout and installed game. Run the first command
from your review directory with the reviewed component available locally.

```sh
python3 -B "$MAIN_ROOT/integration/quarterly-ayyubids-selection-v1/compose.py" \
  --root "$MAIN_ROOT" --output-new "$A13"
python3 -B stage_a13.py --package-root "$A13" --output-new "$GARRISONS"
python3 -B stage_a13.py --package-root "$GARRISONS" --inverse --output-new "$RESTORED_A13"
DLVA_GARRISON_A13_ROOT="$A13" python3 -B -m unittest -v test_stage_a13
```

The exact parent manifest SHA-256 begins `7f1bdeb3` and the successor
manifest begins `2948355e`. The previous 536,357-byte quarterly scene
`ca1476ba…ca0e` becomes the 536,369-byte scene `c904c28e…f109`. Only the
second of the two Peasants entries becomes Town Militia in each named
army. The first Peasants, remaining companies, positions, experience and
upgrade fields stay intact. The current selected EDU allows both types
for England and declares a nominal 80 soldiers for each.

The other eight A13 files are carried forward exactly, including the four
Ayyubid shields. The quarterly directives and all MSI observations remain
intact. The inverse returns the full, exact nine-file parent projection.
After that, the ordinary A13 inverse remains available using the
restored parent package. A partial, tampered or wrong-direction package
is refused before an output directory is created.

The forward package is an offline source proposal. In the verified
installation these three edits were already present, along with other
changes outside this source projection. The source artifacts must never
replace that installed scene or be reapplied on top of it. The separate
Battle and topology investigations remain outside this review.
