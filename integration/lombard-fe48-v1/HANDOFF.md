# Lombard League picker shield

This add-only overlay proposes four loose picker images for the existing `lombard_league` slot. Start from private Main `90082ebe33555ea385a77b2b408ac04664bbe8f0` (tree `d024f5307a68653e643e50f98aad0146b9e51cb7`) for the source evidence. There are no tracked changes. The Spring 1180 live symptom (blank shield between Sicily and Scotland, with a working slot) is reported by the operator.

The exact paths follow the Flanders A37/B40/A41 and Castile FE48 controls on this engine family. The earlier Flanders control proved normal, rollover and selected appearance and an exact rollback to blank. Its disabled-state file was checked offline. No Lombard file-open or new native run is available. Keep the existing slot, campaign scene, faction descriptor, strategy and loading symbols, atlases, layouts, banners and saves intact. The old descriptor's explicit Milan assets serve their separately typed fields.

The vetted project-local emblem is the 53,207-byte hydrated `data/loading_screen/symbols/symbol128_milan.tga` pinned in the exact checkout's LFS pointer. Its only approved use here is as a local image input. Its identical second retained path is `data/models_strat/textures/#banner_symbol_milan.tga`. The selected faction declaration points to the former, and the accepted namespace catalogue links legacy `milan` to `lombard_league` in slot 6. Inspection found a green roundel with a white serpent and gold rim. The recipe resizes that exact image and derives 4 UI states. This packet contains no rendered images, previous provider bytes or runtime files.

## Operator preflight and replay

Use Python 3.10+ and Pillow 13.0.0 for the tested recipe. Use the exact project-local loose or separately hydrated emblem with the hash in RELEASE.json. Supply the Spring receiver's independently read scene and roster SHA-256s. Confirm that active providers and any app-layer hooks or archives do not already resolve these exact Lombard League FE48 names to an intentional asset. The generator checks the loose directory case-insensitively and rejects any matching basename, including DDS.

```text
python -B build_lombard_fe48.py --donor PATH_TO_PINNED_EMBLEM --receiver READ_ONLY_RECEIVER_ROOT --descriptor-sha256 SPRING_DESCRIPTOR_SHA --scene-sha256 SPRING_SCENE_SHA --output-new ABSENT_SCRATCH_DIR
```

Output must be outside the read-only receiver. The code checks the playable token, active scene block, roster declaration and existing same-owner loading-logo link. It checks all four fixed output hashes before creating the scratch directory. It never installs or opens the game. An incomplete scratch output is not a package. The operator must verify the four-file set against RELEASE.json before applying it.

Add only the four named paths to the verified, vacant receiver. Confirm that Sicily, the named Lombard League control and Scotland still select normally, and that the Lombard League shield appears in normal, hover and selected states. Only check disabled visually if the operator has a natural disabled state. A new campaign or a change of saves is unnecessary for the menu observation. Roll back by removing just these four files after verifying all four still equal their installed postimages. Leave any mismatched file in place for review.

## Offline checks

Set environment variable `DLVA_LOMBARD_EMBLEM` to the exact locally held TGA and run `python -B -m unittest -v test_lombard_fe48`. The test receiver is intentionally synthetic. The real selected source36 descriptor and scene separately passed the actual CLI twice with byte-identical output. These exact source receipts do not identify the current installed Spring build. The eight tests check output states/format, wrong source or donor, no overwrite, a competing case-variant DDS, wrong faction/eligibility, and exact inventory restoration after simulated application and rollback.
