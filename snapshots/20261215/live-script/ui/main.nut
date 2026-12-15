// The HD UI's entry point. The module's return value is the layer UNDER the native UI, so native scrolls
// and panels draw on top of the HUD. gui_scene.setOverlayRoot(component) would set the layer over it.
//
// In an HD army mode this script replaces the native battle and campaign HUDs; the minimal battle HUD
// stays native (hud.screen() is "none" there). Anything it does not replace stays native, and if it
// fails to load, the native HUD comes back.
//
// In the classic UI the scene runs only while a script tool keeps it (hud.keepScene), and then only
// the tools' windows draw (ui/tools.nut): hud.screen() is "none" there, so no HD HUD.
//
// DLVA build (M2EX 7c1e582c8): the stock file plus Labels Redone v2.9. DLVA plays in the classic UI
// (army_mode 0), so the scene is kept alive and the labels follow hud.campaignMap(), which is true on
// the campaign map in the classic and the HD UI alike.

let { sw, sh, gui_scene } = require("daRg")
let { Behaviors, Watched, hud } = require("ui.lib")
let battleHud = require("ui.battle_hud")
let campaignHud = require("ui.campaign_hud")
let tools = require("ui.tools")
// Labels Redone v2.9 (DLVA build): settlement and character labels on the campaign map.
let labels = require("ui.labels_redone.labels")

hud.replaces("labels")
hud.replaces("battleHud")
hud.replaces("campaignHud")

try { hud.keepScene(true) } catch (e) { println("ui.main: keepScene unavailable - " + e) }

local reportedNoCampaignMap = false
function onCampaignMap(now) {
  if (now == "campaign")
    return true
  try {
    return hud.campaignMap()
  }
  catch (e) {
    if (!reportedNoCampaignMap)
      println("ui.main: hud.campaignMap unavailable - " + e)
    reportedNoCampaignMap = true
  }
  return false
}

let screen = Watched("none")
let labelsOn = Watched(false)

// Runs once per frame. Rebuilds happen only when the diff finds a change.
function sync() {
  let now = hud.screen()
  if (now != screen.get())
    screen.set(now)
  let onMap = onCampaignMap(now)
  if (onMap != labelsOn.get())
    labelsOn.set(onMap)
  if (now == "battle")
    battleHud.sync()
  else if (now == "campaign")
    campaignHud.sync()
  if (onMap)
    labels.sync()
  return {}
}

// Script tools' windows, over the native UI.
gui_scene.setOverlayRoot(tools.overlay)

let frameSync = {
  behavior = Behaviors.RtPropUpdate
  update = sync
}

return @() {
  watch = [screen, labelsOn]
  size = [sw(100), sh(100)]
  children = [
    frameSync
    labelsOn.get() ? labels.view() : null
    screen.get() == "battle" ? battleHud.view()
      : screen.get() == "campaign" ? campaignHud.view()
      : null
  ]
}
