// DLVA UI overlay (script/ui/dlva_ui_compat.nut), loaded by ui/tools.nut for the tool that
// script/modules/dlva_00_ui_compat.nut registers in ::uiTools. Every frame it runs the DLVA screens
// through ::dlvaUI and draws what they recorded: rectangles, boxes, images, text (free, aligned or
// wrapped) and hot spots (click, hover tooltip in the game's own tooltip box, mouse wheel).
// The screens draw in a virtual screen 1080 px high; this scales it to the real screen.

let { sw, sh, Picture } = require("daRg")
let { Fonts, Behaviors, Watched, hud } = require("ui.lib")

function premul(r, g, b, a) {
  a = a < 0 ? 0 : a > 255 ? 255 : a
  return (a << 24) | ((r * a / 255) << 16) | ((g * a / 255) << 8) | (b * a / 255)
}
let col = @(c) premul(c[0], c[1], c[2], c[3])

function fontOf(name) {
  if (name == "title")
    return Fonts?.tnr ?? Fonts?.verdana ?? 0
  return Fonts?.verdana ?? Fonts?.verdana_sml ?? 0
}

let pictures = {}
function pic(path) {
  if (!(path in pictures))
    pictures[path] <- Picture(path)
  return pictures[path]
}

return function(ctl) {
  let k = sh(100) / 1080.0
  ctl._scale = k
  ctl._h = 1080
  ctl._w = (sw(100) / k).tointeger()
  let sig = Watched("")
  local cmds = []
  local reported = false
  local wheelLogged = false
  local tipShown = ""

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

  function wheelOf(evt) {
    foreach (f in ["button", "delta", "wheel", "value", "y"]) {
      try {
        let v = evt[f]
        if (typeof v == "integer" || typeof v == "float")
          return v
      }
      catch (e) {}
    }
    if (typeof evt == "integer" || typeof evt == "float")
      return evt
    if (!wheelLogged) {
      wheelLogged = true
      println($"[DLVAUI] wheel event not understood: {typeof evt}")
    }
    return 0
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
        foreach (v in c) {
          if (typeof v == "array")
            foreach (x in v)
              s += x + ","
          else
            s += v + "|"
        }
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
    let t = c[0]
    if (t == "r") {
      return {
        rendObj = ROBJ_SOLID
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        color = premul(c[5], c[6], c[7], c[8])
        stopMouse = false // Drawing only; the explicit hot-spot owns input.
      }
    }
    if (t == "i") {
      return {
        rendObj = ROBJ_IMAGE
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        image = pic(c[5])
        color = c[6]
        stopMouse = false // Drawing only; the explicit hot-spot owns input.
      }
    }
    if (t == "b") {
      return {
        rendObj = ROBJ_BOX
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        fillColor = col(c[5])
        borderColor = col(c[6])
        borderWidth = c[7] * k
        borderRadius = c[8] * k
      }
    }
    if (t == "t") {
      return {
        rendObj = ROBJ_TEXT
        pos = [c[1] * k, c[2] * k]
        text = c[9]
        font = fontOf(c[3])
        fontSize = c[4] * k
        color = premul(c[5], c[6], c[7], c[8])
      }
    }
    if (t == "L") {
      let txt = {
        rendObj = ROBJ_TEXT
        text = c[9]
        font = fontOf(c[5])
        fontSize = c[6] * k
        color = col(c[7])
      }
      if (c[8] < 0 || c[3] <= 0)
        return txt.__update({ pos = [c[1] * k, c[2] * k] })
      return {
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        halign = c[8] == 0 ? ALIGN_CENTER : ALIGN_RIGHT
        valign = ALIGN_CENTER
        children = txt
      }
    }
    if (t == "W") {
      return {
        pos = [c[1] * k, c[2] * k]
        size = [c[3] * k, c[4] * k]
        clipChildren = true
        children = {
          rendObj = ROBJ_TEXTAREA
          behavior = Behaviors.TextArea
          preformatted = FMT_KEEP_SPACES | FMT_IGNORE_TAGS
          text = c[8]
          size = [c[3] * k, SIZE_TO_CONTENT]
          font = fontOf(c[5])
          fontSize = c[6] * k
          color = col(c[7])
        }
      }
    }
    // "h": hot spot
    let key = c[5]
    let tip = c[6]
    return {
      key = key
      pos = [c[1] * k, c[2] * k]
      size = [c[3] * k, c[4] * k]
      behavior = Behaviors.Button
      stopMouse = true
      onElemState = function(s) {
        ctl._hover[key] <- (s & S_HOVER) != 0
      }
      onHover = function(on) {
        if (tip == "")
          return
        if (on) {
          tipShown = tip
          try { hud.tooltip(tip) } catch (e) {}
        }
        else if (tipShown == tip) {
          tipShown = ""
          try { hud.tooltip("") } catch (e) {}
        }
      }
      onClick = function(...) {
        ctl._clicks[key] <- true
      }
      onMouseWheel = function(evt) {
        let v = wheelOf(evt)
        if (v != 0)
          ctl._wheelAll = ctl._wheelAll + v
        return 1
      }
    }
  }

  return @() {
    watch = sig
    size = [sw(100), sh(100)]
    children = [frame].extend(cmds.map(element))
  }
}
