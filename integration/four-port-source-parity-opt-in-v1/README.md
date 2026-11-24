# Four-port source parity opt-in

This standalone replay carries four offline-verified MSI marker fixes onto
the distinct selected raster at Main
`731c4dda192b9d50ec9cd9d404535b10645e4239`, tree
`a9ba34409641b3beeff80acf94ee77f07f7e4e89`.
The 4,280-byte MSI sparse receipt has SHA-256
`52ba8d0f965f7d0e56921a3356713a325e34ec8c00d3e3165676d93bbef306f5`.
Only its eight exact BGR transitions are reused. The full MSI raster
fingerprints describe a different source body.

The recipe verifies selected providers, full body and TGA header pins,
recomputed offsets in the bottom-left 3400-by-1540 logical frame, and
the authored coast and native region bindings. It relocates the four
existing white port markers and restores the four vacated cells to the
original receipt's host colours. Pskov's old cell restores to
`5fb13a`, and Tartu's own port stays unchanged. The crosswalk changes
only `ports_game_xy` for stable IDs 231, 989, 1118 and 1864. The exact
inverse restores both selected inputs.

The default exporter has no reference to this recipe. The patch
carries code, tests and source evidence only. There is no native
loading, route, compiled-cache or MSI installation claim.

## Run

Use a hydrated source checkout with the exact selected pins. With no
output argument the command verifies the replay and prints a receipt.
An explicit output must be absent and separate from the source and
any forward output used for an inverse.

```sh
python3 -B replay.py --source-root "$DLVA_SOURCE"
python3 -B replay.py --source-root "$DLVA_SOURCE" --output-new "$SCRATCH/ports-forward"
python3 -B replay.py --source-root "$DLVA_SOURCE" --restore-from "$SCRATCH/ports-forward" --output-new "$SCRATCH/ports-inverse"
DLVA_FOUR_PORT_SOURCE_ROOT="$DLVA_SOURCE" python3 -B test_replay.py -v
```

The two output names are `map_regions.tga` and
`RUNTIME-REGION-CROSSWALK.json`. They are scratch artifacts, outside
all runtime roots. Keep the pair together.
