# Optional Almohad faction-selector shield

Source base `350009b87c550a34e75104032c623ee63175f251`, tree `c08fe5adb85ecc806721dc0d893c8dfa46ae9155`. This add-only recipe is independent of the campaign-scene exporter. The reviewed procedural source is unchanged. Main at `e37f4d2bfb39fd48c86edca14bb14367791fd990` still declares the modern `almohads` faction, and the selected Imperial scene lists it as playable. This source has no default activation and adds no binary assets to Git.

Run with Python 3.10 or later. The recipe uses only the standard library.

```text
python -B fe48.py generate <new-scratch-overlay-directory>
python -B test_fe48.py -v
```

All four generated files are 13,968 bytes under `data/menu/symbols/fe_buttons_48/`. They use uncompressed 59 × 59 BGRA, bottom-left origin and eight straight alpha bits.

| File | SHA-256 |
| --- | --- |
| `symbol48_almohads.tga` | `24cb29477d6bd35e552f9fe3ba81616e8cf317123d02675a15dc8661c2b45513` |
| `symbol48_almohads_grey.tga` | `1e732aceb8f3dfb37aec2e9d83b45242f66baf989b56d6d293efb0dd9e27ec07` |
| `symbol48_almohads_roll.tga` | `631b08a5a1ad299d3471b6d33d3bc089c51a6a1e9eb2b4df33e30a8c472143de` |
| `symbol48_almohads_select.tga` | `3484c23bfb7df84ffe610010dfaab822aef47cb38d4b89bba044414a653703f3` |

## Explicit receiver opt-in

On the authorized, stopped receiver, record the current launcher, scenario and faction-table identities. Confirm that the intended Imperial selector slot uses the exact key `almohads`, and that the receiver still has the reviewed provider conditions. The prior MSI inspection found the four modern basenames absent as TGA, DDS and TGA.DDS in both loose roots and all seven game packs. The mod had no packs. Legacy `moors` and working Portugal remain outside the overlay. Changes to that provider context require an updated operator check.

1. Generate into a new scratch directory outside the source and receiver trees. Use `python -B fe48.py check-after <scratch-overlay-directory>` to verify the generated bodies.
2. Run `python -B fe48.py check-before <stopped-mod-root>`. A same-stem TGA, DDS or TGA.DDS at any case blocks a missing-only activation. The checker reads loose paths only.
3. After reviewing the evidence, the receiver owner may copy the four files to their exact relative destinations with exclusive creation. Record each successful addition and use `python -B fe48.py check-after <stopped-mod-root>` to read back all four byte pins before launching. Leave faction IDs, scene, legacy art and all other paths untouched.
4. To reverse the overlay, stop the receiver. Remove only files recorded as created by this activation and still matching the full pins above. For a completed overlay, `check-after` verifies the whole pre-rollback set. For interrupted activation, compare the recorded partial additions individually. Preserve any changed or foreign file and hold for review. Finish with `check-before`.

The previous isolated MSI M2EX 1.53 Imperial trial used these exact four bodies. The formerly blank slot rendered the normal shield, displayed the correct Almohad Caliphate tooltip on hover and opened the correct faction panel on selection. Portugal remained functional. The menu never exposed the disabled grey state. The game exited normally and the trial overlay was removed. This recipe does not run a game, inspect packed providers, or qualify a changed receiver.
