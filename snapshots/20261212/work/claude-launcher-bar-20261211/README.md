# Top-right launcher bar (12-11). STAGED

Ian asked for the campaign-screen medallion buttons to sit in an intuitive bar in the top-right corner, without the block behind each one.

The change is in `script/modules/dlva_00_ui_compat.nut`, in `K._draw` only:
- **Layout:** the vertical column of dark 124x68 cards on the right edge becomes one slim translucent bar in the top-right corner. Each entry is 88 px wide; the bar is 62 px high and sits 8 px from the top.
- **Entries:** each shows its medallion (38 px) with its name under it. Hover brightens the medallion and its name; the open screen has a gold name and a gold underline. Tooltips are unchanged.
- **Windows:** panel windows are now centred on screen and kept below the bar. Toasts appear under the bar.
- **Fix:** the Peoples panel registers no `name`, so the old launcher threw on it. It now falls back to the panel's title.

The live file is e5304780 and the stage is a6047a54. The lint is clean. Install with the game closed: `py -3.13 tools/install_bar.py [--dry]`. Roll back with `--rollback <backup>`.

`launcher-bar-preview.png` is a mockup drawn with the real icons; the in-game font may differ.
