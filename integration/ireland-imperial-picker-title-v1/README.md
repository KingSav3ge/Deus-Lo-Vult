# Preserve the Imperial Ireland subtitle

Main `6e9a6746c31a2b1b10aa984fa0cb4ba28b7ed1a4` carries the inherited subtitle `The Lordship of Ireland` under `IMPERIAL_CAMPAIGN_IRELAND_TITLE` in both selected mirrors. The Imperial roster and both selected `expanded.txt` labels call this faction `Ireland`. The existing playable build was independently read back in both locale mirrors and opened in the normal Spring 1180 picker. Ireland appeared as both header and subtitle on the green harp crest. The same session confirmed the Poland and Rum subtitles. No game files were changed for this carry-forward, and no campaign or save was opened. The Historical campaign title stays explicit in the replay as a control.

The selected campaign text comes from `authoring/current-source36/data/text/campaign_descriptions.txt` and `authoring/current-source36/data/text/english/campaign_descriptions.txt`. Both are raw Main Git blob `d85737dfa2b4a3d2f64c0856be984e00a78107bf`. The existing provider map treats them as canonical exact receiving bodies of the frozen source. Reuse the published Poland and Rum replays and stage Ireland separately. The only transformed row is the Imperial Ireland subtitle at byte 172, with the original eight spaces, UTF-16LE BOM and CRLF preserved. Faction IDs, the heading tables, the Historical caption, description, artwork, scene and the other picker rows keep their existing bytes.

| Input or output, per mirror | Bytes | SHA-256 |
| --- | ---: | --- |
| After published Poland and Rum source replays | 170592 | `428a58e516184ccdd56f7b2bacb9f5b2924369e42124f65d22c0cfe05a015697` |
| After Ireland, still in scratch | 170560 | `83cbb6bf229abea9da5217d671e90e6f2e32b99e8f8188142f771bd55a181953` |
| Last accepted installed post-Poland pair, for readback only | 170026 | `24f47faf5e0fa7d658aa76d983c056b7e9330b8161f3efbf64120a2a4ce64e87` |

In a new scratch directory, pass the exact output root produced by the integrated Rum `source-after-poland` replay. Omit `--output-new` to preview. Reverse Ireland first, then Rum and Poland if the full chain must be unwound.

```sh
python -I -B /path/to/replay.py --source-root AFTER_RUM --output-new after-ireland
python -I -B /path/to/replay.py --source-root after-ireland --inverse --output-new restored-after-rum
python -I -B /path/to/replay.py --source-root EXACT_EXISTING_MOD_ROOT --installed-check
```

The last command reads the two installed mirrors and refuses unknown pins, duplicate or missing keys, and all write options. `ALREADY_CORRECT` closes the installed item without any replay. `IMPERIAL_SUBTITLE_MISMATCH` gives Integration the verified row for a separate installed-profile rebase. The source postimage cannot stand in for that receiver. In a new candidate, click Ireland in the normal Spring 1180 picker and check the header and subtitle for `Ireland` with the same harp, description and Flanders/Hungary controls. Verify Rum and Poland retained `Rum` and `Piast Principalities`. Close at the picker.

