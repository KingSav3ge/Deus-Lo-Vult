// DLVA UI compatibility overlay (script/ui/dlva_ui_compat.nut), loaded by ui/tools.nut for the tool
// that script/modules/dlva_00_ui_compat.nut registers in ::uiTools. Every frame it runs the old-style
// screens (Faiths, Victories, Technology) through ::dlvaUI, and draws the rectangles, text and hot
// spots they recorded. The screens draw in a virtual screen 1080 px high; this scales it to the screen.

let { sw, sh } = require("daRg")
let { Fonts, Behaviors, Watched, hud } = require("ui.lib")

function premul(r, g, b, a) {
  a = a < 0 ? 0 : a > 255 ? 255 : a
  return (a << 24) | ((r * a / 255) << 16) | ((g * a / 255) << 8) | (b * a / 255)
}

function fontOf(name) {
  if (name == "title")
    return Fonts?.tnr ?? Fonts?.verdana ?? 0
  return Fonts?.verdana ?? Fonts?.verdana_sml ?? 0
}

return function(ctl) {
  let k = sh(100) / 1080.0
  ctl._scale = k
  ctl._h = 1080
  ctl._w = (sw(100) / k).tointeger()
  let sig = Watched("")
  local cmds = []
  local reported = false

  function onMap() {
    try {
      return hud.campaignMap()
    }
    catch (e) {
      if (!reported)
        println($"[DLVAUI] hud.campaignMap unavailable - {e}")
      reported = true
    }
    return true
  }

  let frame = {
    behavior = Behaviors.RtPropUpdate
    update = function() {
      ctl._live = onMap()
      local now = []
      if (ctl._live) {
        try {
          now = ctl._run()
        }
        catch (e) {
          if (!reported)
            println($"[DLVAUI] run failed - {e}")
          reported = true
        }
      }
      local s = ""
      foreach (c in now) {
        foreach (v in c)
          s += v + "|"
        s += ";"
      }
      if (s != sig.get()) {
        cmds = now
        sig.set(s)
      }
      return {}
    }
  }

  function element(c) {
    if (c[0] == "r") {
      return {
        rendObj = ROBJ_SOLID
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        color = premul(c[5], c[6], c[7], c[8])
        stopMouse = c[3] * c[4] >= 4000
      }
    }
    if (c[0] == "t") {
      return {
        rendObj = ROBJ_TEXT
        pos = [c[1] * k, c[2] * k]
        text = c[9]
        font = fontOf(c[3])
        fontSize = c[4] * k
        color = premul(c[5], c[6], c[7], c[8])
      }
    }
    let key = c[5]
    return {
      key = key
      pos = [c[1] * k, c[2] * k]
      size = [c[3] * k, c[4] * k]
      behavior = Behaviors.Button
      stopMouse = true
      onElemState = function(s) {
        ctl._hover[key] <- (s & S_HOVER) != 0
      }
      onClick = function(...) {
        ctl._clicks[key] <- true
      }
    }
  }

  return @() {
    watch = sig
    size = [sw(100), sh(100)]
    children = [frame].extend(cmds.map(element))
  }
}
