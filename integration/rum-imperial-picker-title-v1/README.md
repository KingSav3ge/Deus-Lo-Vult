# Preserve Rum’s accepted 1180 picker subtitle in source builds

The two selected source36 campaign text mirrors at Main `9690a3a4a37249b2ea582b8437c49a594d48f26b` still give `IMPERIAL_CAMPAIGN_RUM_TITLE` the value `Tīmūrīyān`. The B95 picker displayed `Rum`, and the accepted Poland receipt pins the installed post-Poland text pair that carries that value. The selected declaration and Imperial scene have distinct `rum` and `timurids` entries. This replay changes the Imperial Rum value at byte offset 24592 in each selected source mirror. The historical campaign row, prose, artwork, factions and all other bytes retain their original values.

The selected source profiles and the installed receiver have different hashes. The source roles list these mirrors as exact accepted source36 receiving bodies and select them as canonical authoring providers. The current protected source proof pins their exact bytes. Export or validate that frozen source first, then use this explicit replay to emit a **fresh scratch pair**, following the published Poland replay convention. The default source verifier and exporter stay intact. The existing accepted runtime replay index covers terrain, opening scenes and certain selector art. The locale route here is governed by the provider map and the two picker receipts.

| Profile | SHA-256 before, per mirror | SHA-256 after, per mirror |
| --- | --- | --- |
| `source` | `fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719` | `2b4db7918942fe2fb9c3dfe5578ea795d9f5b44654b72ccc542774cdd97bbb2f` |
| `source-after-poland` | `807d1d900b588be6ca39d2464e248423ce80e5c20e8371784a23484afa7a798f` | `428a58e516184ccdd56f7b2bacb9f5b2924369e42124f65d22c0cfe05a015697` |
| `installed-check` | `24f47faf5e0fa7d658aa76d983c056b7e9330b8161f3efbf64120a2a4ce64e87` | same, read-only |

Run from a separate scratch working directory. `EXACT_SOURCE` has the two files under `authoring/current-source36/`. For the composed source pair use this order: canonical export → published Poland replay in `source` mode → Rum with `--profile source-after-poland`. Reverse Rum first, then run the published Poland inverse. Forward replay refuses an already-corrected source pair, including a pair that already carries Poland and Rum together. Omit `--output-new` for preflight.

```sh
python -B /path/to/replay.py --source-root EXACT_SOURCE --profile source --output-new rum-forward
python -B /path/to/replay.py --source-root rum-forward --profile source --inverse --output-new rum-inverse
```

The installed route had Rum before Poland. Poland’s accepted runtime preimage `9232eb870aaf4b1ff6e5b8ac4f83f766b77d9f3bf24d08d1eb2f36a539bebaaf` already included `Rum`. Applying Poland yielded the accepted `24f47faf…` pair. The installed probe returns `ALREADY_COVERED` for that pair and accepts neither an output destination nor an inverse.

```sh
python -B /path/to/replay.py --source-root EXISTING_MOD_ROOT --profile installed-check
```

For a later build that needs native acceptance, select Rum in the normal Spring 1180 picker and inspect its subtitle for `Rum`. Check that the shield and description are unchanged, that the Almohad Caliphate and Ayyubids still select normally, and that Poland shows `Piast Principalities` if that accepted replay is included. Close at the picker. The existing playable pair already carries the accepted change, so no runtime replay is needed on a matching installed probe. A future test against a different physical provider needs fresh before/after pins and the established isolated locale-cache handling. [B95 native receipt](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/9690a3a4a37249b2ea582b8437c49a594d48f26b/integration/rum-fe48-picker-v1/NATIVE-ACCEPTED.json) · [Poland native receipt](https://github.com/KingSav3ge/Deus-Lo-Vult/blob/9690a3a4a37249b2ea582b8437c49a594d48f26b/integration/poland-imperial-picker-title-v1/NATIVE-ACCEPTED.json)
