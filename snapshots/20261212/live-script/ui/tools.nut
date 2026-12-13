// Script tools' windows, on the layer over the native UI (main.nut sets it as the overlay root).
// In the classic UI the scene runs only while a tool keeps it: require("game.ui").hud.keepScene(true).
//
// A gameplay script registers a tool in ::uiTools, a plain table, so it can do that before this scene
// exists (and it survives the scene being rebuilt on a resolution change):
//
//   ::uiTools.myTool <- { module = "ui.my_tool", ctl = myController }
//
// ui/my_tool.nut returns function(ctl) -> component. It is called again for every new scene, so it
// makes its Watched state there; whatever must outlive the scene stays in ctl.

let { sw, sh } = require("daRg")
let { Behaviors, Watched } = require("ui.lib")

function registry() {
  try {
    return ::uiTools
  }
  catch (_e) {
    return null
  }
}

function keysOf(tools) {
  if (tools == null)
    return ""
  let keys = []
  foreach (k, _ in tools)
    keys.append(k)
  keys.sort()
  local out = ""
  foreach (k in keys)
    out += k + ","
  return out
}

let registered = Watched("")
let views = {}
local reportedMissing = false

function build() {
  let tools = registry()
  let out = []
  if (tools == null) {
    if (!reportedMissing)
      println("ui.tools: no tool has registered (::uiTools not found)")
    reportedMissing = true
    return out
  }
  foreach (key, tool in tools) {
    if (!(key in views)) {
      local view = null
      try {
        view = require(tool.module)(tool.ctl)
      }
      catch (e) {
        println($"ui.tools: {key} failed to load - {e}")
      }
      views[key] <- view
      if (view != null)
        println($"ui.tools: {key} loaded from {tool.module}")
    }
    if (views[key] != null)
      out.append(views[key])
  }
  return out
}

let frameSync = {
  behavior = Behaviors.RtPropUpdate
  update = function() {
    let now = keysOf(registry())
    if (now != registered.get())
      registered.set(now)
    return {}
  }
}

let overlay = @() {
  watch = registered
  size = [sw(100), sh(100)]
  children = [frameSync].extend(build())
}

return { overlay }
