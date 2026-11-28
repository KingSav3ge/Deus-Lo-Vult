# Original B20 custom battle catalogue

The checked-in runtime selection carries one original descriptor and twenty
original procedural previews from `DLVA-Custom-Locations-All20-v3.zip`,
SHA-256 `07c764e72dc8701b10d94f3b9682842d4d2e8c6f339ece643b0f55b01f81dc64`.
The composer regenerates all 21 files using the original pinned source in this
directory and compares their full bytes with the checked-in runtime files.

```sh
python3 -B integration/england-garrison-parity-v1/build_playable.py --root . \
  --output-new /scratch/playable-with-custom-battles --custom-battle-catalogue
```

This creates a dry sparse package in a fresh scratch directory. It preserves
the nine playable runtime routes and adds the 21 B20 files. The command also
accepts `--almohad-compat`. The unflagged playable and ordinary authoring exports
keep their existing selections.

The B20 terrain result depends on five exact receiver inputs in
`B20-MANIFEST.json`. To check actual receiver files during dry composition, pass
`--custom-battle-map-root /path/to/data/world/maps/base`. This reads their bytes
and refuses a mismatch. Require those five matches and vacancy of all 21
mod-local destinations before installation. The old diagnostic and legacy
catalogue are separate providers. The build requires its own complete original
set and has no route through either provider.

```sh
python3 -B integration/england-garrison-parity-v1/stage_custom_battles.py \
  --package-root /scratch/playable-with-custom-battles --inverse \
  --output-new /scratch/playable-restored
```

The inverse recreates the exact nine-path parent package in a new directory,
including its receipt. It verifies the 21 attached postimages before writing.
For a separately authorized installation, restore vacancy only after matching
all 21 postimages. The original stock resolver inputs have no role in this
source build.

The MSI operator reported all twenty ordered menu entries and original
previews and eight B20 dry-ground runs through results and main menu.
The earlier B19 Argyll run separately covers Scottish Glen. Eleven wide-apron
fields have offline map evidence only. The native controls and all five map
pins are recorded in the manifest.
