// Shared helpers for the HD HUD. Sizes are in 1080p pixels: px(64) scales them to this screen.
// The HUD is 1920 wide, so the scale follows whichever of width and height runs out first.

let { sw, sh, flex, Fonts, Picture } = require("daRg")
let Behaviors = require("daRg.behaviors")
let { Watched } = require("frp")
let { hud } = require("game.ui")
let sound = require("game.sound")
let { min } = require("math")

let scale = min(sw(100) / 1920.0, sh(100) / 1080.0)
let px = @(v) (v * scale + 0.5).tointeger().tofloat()

// The HUD's words: a battle.txt entry of the running game by name, translated ("BMT_PAUSE"); `arg` fills its %S.
let tr = @(key, arg = "") hud.battleText(key, arg)

// The band's left edge on screen: wider screens centre it.
let bandLeft = ((sw(100) - px(1920)) / 2).tointeger()

let image = @(path, x, y, w, h, extra = {}) {
  rendObj = ROBJ_IMAGE
  image = Picture(path)
  pos = [px(x), px(y)]
  size = [px(w), px(h)]
}.__update(extra)

let text = @(str, extra = {}) {
  rendObj = ROBJ_TEXT
  text = str
  font = Fonts?.verdana_sml ?? 0
  fontSize = px(14)
  color = 0xFFF0E8D8
  fontFx = FFT_SHADOW
  fontFxColor = 0xFF000000
}.__update(extra)

// A clickable piece of art. `art` may be null for an invisible hot spot over baked-in art.
function button(o) {
  let state = Watched(0)
  let normal = o?.color ?? 0xFFD8D8D8
  let hover = o?.hoverColor ?? 0xFFFFFFFF
  let disabled = o?.disabled
  return @() {
    watch = disabled != null ? [state, disabled] : state
    pos = [px(o.x), px(o.y)]
    size = [px(o.w), px(o.h)]
    behavior = Behaviors.Button
    onElemState = @(sf) state.set(sf)
    onClick = function(evt) {
      if (disabled?.get())
        return
      if ((evt?.button ?? 0) == 1 && o?.onRightClick != null) {
        o.onRightClick()
        return
      }
      sound.playSound(o?.clickSound ?? "BUTTON_DOWN")
      o.onClick()
    }
    onHover = function(on) {
      if (o?.tip != null)
        hud.tooltip(on ? o.tip : "")
    }
    halign = ALIGN_CENTER
    valign = ALIGN_CENTER
    children = [
      o?.art == null ? null : {
        rendObj = ROBJ_IMAGE
        image = Picture(o.art)
        size = flex()
        color = disabled?.get() ? 0xFF707070 : (state.get() & S_HOVER) ? hover : normal
      }
      o?.label == null ? null : text(o.label, { fontSize = px(o?.labelSize ?? 13), color = o?.labelColor ?? 0xFFF0E8D8 })
      o?.children
    ]
  }
}

return { px, bandLeft, image, text, button, Fonts, Picture, flex, Behaviors, Watched, hud, tr }
