# Provisional DLVA runtime overlay

This is the exact local adapter set accompanying the corrected canonical map. **Campaign start crashes in faction-status initialization. It is not a playable release.** Keep it separate from the source `Ascendance_Editing` scenario.

`files/` contains 41 recorded runtime files: native compatibility overrides, the provisional `imperial_campaign`, matching advice/English dependencies, the adapted model database and launch configuration. `OVERLAY.json` pins their bytes and hashes. `ASSET-DEPENDENCIES.json` records the required original DLV and exact KU input paths without redistributing their visual assets. Supply legally available local donor collections with these hashes; the tool stops on a mismatch rather than substituting art.

Check the packaged overlay:

```sh
python tools/prepare_runtime_overlay.py --check-overlay
```

Prepare a new staging directory outside this repository and the donor folders:

```sh
python tools/prepare_runtime_overlay.py --dlv-data "PATH/TO/DLV/data" --ku-data "PATH/TO/KU" --stage "PATH/TO/NEW/dlv_ascendance"
```

The KU path is the directory containing `unit_models` and `unit_sprites`. The DLV path is the directory containing its `models_strat`, `DLV_ext`, `unit_models` and other data. `--verify-donors-only` validates inputs without writing a staging directory. All donor and canonical input hashes are checked before staging. Existing output directories are rejected. The tool does not deploy, delete a template, download files, run an executable or change engine settings.

The sandbox uses all 547 source ownership assignments, 1297 provisional rebel towns, 65 generic leaders and 71 starting units. It does not certify an 1180 historical bookmark, provide new faction-specific art/recruitment or port the held DLV/BB event and character systems. Native tab delimiters are required in the generated character/unit records. See `docs/RUNTIME_VALIDATION.md` and `reports/runtime/` for evidence and limits.

No original or modified M2EX executable, `.rwm`, saves, backups or raw debugger dumps are published. `tools/prepare_m2ex_stack_copy.py` reproduces only the exact inspected separate stack-reserve test copy; it never changes the original or launches it. That copy still encounters the campaign-start recursion.
