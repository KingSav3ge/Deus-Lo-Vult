# Castile FE48 selector review

This opt-in scratch generator checks the selected Imperial source on main at commit `e37f4d2bfb39fd48c86edca14bb14367791fd990`, tree `a5f4cf6a8e20858d3e0bd74280f1dd139c6eec11`. It is independent of Vitoria and of the Málaga–Almería scene recipe. It does not change the default source export.

## Provider evidence

- In the exact `authoring/current-source36` faction table, `castile` and `spain` are separate declarations. Castile's `models_strat/symbol_spain.CAS` and `loading_screen/symbols/symbol128_spain.tga` are the strategy symbol and loading logo. Preserve both. The exact authoring Imperial scene places `castile` in the playable list and gives both keys distinct faction blocks.
- The MSI operator observed that the blank native control at full-client (530,256) hovers **Kingdom of Castile** on the normalized M2EX 1.53 x64 Imperial receiver. Portugal and Almohads were visible. Neither Castile nor Spain names were present in the current loose mod FE48 directory. An earlier seven-pack check found the four standard Spain and France variants in `packs/data_1.pack` and zero Castile FE48 members. That pack check is historical and must be matched to the receiver before activation.
- The admitted Almohad four-state trial is the same-engine precedent for the modern faction key under `data/menu/symbols/fe_buttons_48/`. Together with the separate Castile selector and its unoccupied modern paths, it supports a Castile-only scratch trial. The separate MSI B trial rendered the Castile shield, showed the Kingdom of Castile label on hover and selected the correct slot. Portugal and Almohads remained selectable. The MSI operator restored the temporary overlay. The disabled grey state was unobserved, and the trial did not include a direct file-open trace. Unknown or changed packs and any conflicting modern body hold activation.

The art reuses the earlier original Castile geometry and palette. The three-towered castle is based on Alfonso VIII's late twelfth-century seal device. The palette, shield outline and highlights are design choices for the selector. No seal imagery or donor pixels were used. [José María de Francisco Olmos, study of Alfonso VIII's Castilian devices](https://ramhg.es/wp-content/uploads/2024/09/anales-17_2014-04_de_francisco.pdf)

## Scratch rehearsal and readback

Use Python 3.10 or newer. Work with the two pinned authoring bodies from the exact source and a stopped, separately authorized receiver. Record the normalized Imperial scene SHA-256 independently from the operator's source receipt. The independently observed receiver scene hash is a required argument. The physical receiver faction table must match its own pin.

```text
python -B test_fe48.py -v
python -B fe48.py stage --source-root SOURCE --game-root GAME --mod-root MOD --observed-scene-sha256 SHA256 --output-new FRESH_SCRATCH
python -B fe48.py check-after FRESH_SCRATCH
```

The authoring faction table is 82,477 bytes, SHA-256 `ec79fabea38afd9f8c1856bb2e128a6f1c8bd237033354c1ba461d31703b1ec5`. The authoring Imperial scene is 536,304 bytes, SHA-256 `9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5`. The separate MSI receiver faction table is 82,470 bytes, SHA-256 `438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4`. The validator checks each pin and the selector structure. It reads the receiver's loose paths only. Partial, case-conflicting or competing TGA/DDS variants in either loose root block generation. The fresh output is outside all input roots.

The only writes are four 13,968-byte TGA files in the fresh scratch tree. Exact targets appear under `data/menu/symbols/fe_buttons_48/`. Each file has header `0000020000000000000000003b003b002008`, 59 × 59 BGRA, eight straight alpha bits and a bottom-left origin.

| Filename | SHA-256 |
| --- | --- |
| `symbol48_castile.tga` | `ec42f56c0b4637faf8f661f73d637695dd7bebf98cf4960c8daf6287bda1b8d7` |
| `symbol48_castile_grey.tga` | `9c4365be5f861c6053e51a0666f5dd78ab3237fe30b74953a790580e22d2bd5c` |
| `symbol48_castile_roll.tga` | `ae66f881933d6927e0865ccba2c5993b849a907f27142d628c4da0cd580911fb` |
| `symbol48_castile_select.tga` | `61e7285d0c48818e201dba32b47107a5da8ed23deec1d335bf8e44de2049f44b` |

## Separate operator acceptance

After confirming the exact launch setup, pack scope and loose preimages, the sole MSI operator may stage these four paths by exclusive creation in a stopped isolated receiver under separate authorization. Proceed to B only if readback returns the full four-state set. Require the visible castle and the unchanged Kingdom of Castile heading after selection. Keep Portugal and Almohads working. Record grey separately if unavailable. For the inverse, remove only additions made during this trial after verifying each full pin, then run `python -B fe48.py check-before MOD` and recheck the original UI. Preserve existing assets, resolver rules and Spain routes. The recipe itself performs no receiver activation or rollback writes.
