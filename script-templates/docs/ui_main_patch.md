# ui/main.nut changes DLVA made to the stock M2EX file

DLVA keeps the stock `script/ui/main.nut` and changes three things. The stock file is M2EX's own, so
this is a patch description, not a copy.

1. Require Labels Redone (third-party, not included) and let it replace the native labels:
   ```
   let labels = require("ui.labels_redone.labels")
   hud.replaces("labels")
   ```
2. Keep the daRg scene alive in the classic UI, so script tool windows (the ::dlvaUI panels) draw
   even when no HD HUD is active:
   ```
   try { hud.keepScene(true) } catch (e) { println("ui.main: keepScene unavailable - " + e) }
   ```
3. Show labels whenever the campaign map is up, in the classic and HD UI alike:
   ```
   function onCampaignMap(now) {
     if (now == "campaign") return true
     try { return hud.campaignMap() } catch (e) { return false }
   }
   ```
   and in the per-frame `sync()`: `if (onMap) labels.sync()`, with `labels.view()` added to the
   returned children while `onMap` is true.

The overlay that script tools use is still `gui_scene.setOverlayRoot(tools.overlay)` from the stock file.
