// Plain form controls for script tools' windows (debug tools, editors): a movable window, labels,
// buttons, a text field, a number field, a checkbox and a drop-down list. They draw on the layer over
// the native UI (ui/tools.nut), in the classic and the HD UI alike. Sizes are 1080p pixels (px).
//
// Values are Watched: a control shows the Watched and sets it when the player changes it.
//
//   let { window, label, wrapped, button, textField, numberField, checkbox, select } = require("ui.forms")

let { flex, set_kb_focus } = require("daRg")
let { px, Fonts, Behaviors, Watched } = require("ui.lib")

// Colours are premultiplied (the UI blends premultiplied alpha).
function rgba(r, g, b, a) {
  return (a << 24) | ((r * a / 255) << 16) | ((g * a / 255) << 8) | (b * a / 255)
}

let C = {
  bg = rgba(28, 23, 18, 240)
  border = 0xFFB89A5A
  borderHot = 0xFFFFE0A0
  title = 0xFF3A2E20
  ink = 0xFFF0E8D8
  dim = 0xFFA89C88
  field = 0xFF0E0C0A
  button = 0xFF4A3C2A
  buttonHover = 0xFF6A5640
  buttonDown = 0xFF2A2018
  warn = 0xFFFFAA50
  popup = 0xFF16120E
  pick = 0xFF5A4630
}

let FONT = Fonts?.verdana_sml ?? 0
let FS = px(14)
let ROW = px(24)

function label(str, extra = {}) {
  return {
    rendObj = ROBJ_TEXT
    text = str
    font = FONT
    fontSize = FS
    color = C.ink
  }.__update(extra)
}

// Text that wraps at `width` and keeps its line breaks.
function wrapped(str, width, extra = {}) {
  return {
    rendObj = ROBJ_TEXTAREA
    behavior = Behaviors.TextArea
    preformatted = FMT_KEEP_SPACES | FMT_IGNORE_TAGS
    text = str
    size = [width, SIZE_TO_CONTENT]
    font = FONT
    fontSize = FS
    color = C.ink
  }.__update(extra)
}

function button(caption, onClick, extra = {}) {
  let sf = Watched(0)
  return @() {
    watch = sf
    rendObj = ROBJ_BOX
    size = [SIZE_TO_CONTENT, ROW]
    minWidth = px(60)
    padding = [0, px(10)]
    fillColor = (sf.get() & S_ACTIVE) ? C.buttonDown : (sf.get() & S_HOVER) ? C.buttonHover : C.button
    borderColor = (sf.get() & S_HOVER) ? C.borderHot : C.border
    borderWidth = px(1)
    borderRadius = px(3)
    behavior = Behaviors.Button
    onElemState = @(s) sf.set(s)
    onClick = @(...) onClick()
    halign = ALIGN_CENTER
    valign = ALIGN_CENTER
    children = label(caption)
  }.__update(extra)
}

// A one-line text field. `value` is a Watched string. o: width, maxChars, charMask, onReturn.
function textField(value, o = {}) {
  let input = @() {
    watch = value
    rendObj = ROBJ_TEXT
    behavior = Behaviors.TextInput
    size = flex()
    valign = ALIGN_CENTER
    font = FONT
    fontSize = FS
    color = C.ink
    text = value.get()
    maxChars = o?.maxChars ?? 64
    onChange = @(t) value.set(t)
    onReturn = function() {
      set_kb_focus(null)
      if (o?.onReturn != null)
        o.onReturn()
    }
    onEscape = @() set_kb_focus(null)
  }.__update(o?.charMask != null ? { charMask = o.charMask } : {})
  return {
    rendObj = ROBJ_BOX
    size = [o?.width ?? flex(), ROW]
    fillColor = C.field
    borderColor = C.border
    borderWidth = px(1)
    padding = [0, px(6)]
    clipChildren = true
    children = input
  }
}

// A whole number typed in, or stepped with - and +. `value` is a Watched string (so it can be
// empty while typing). o: width, min, max.
function numberField(value, o = {}) {
  let lo = o?.min ?? 0
  let hi = o?.max ?? 9999
  function step(by) {
    local n = lo
    try { n = value.get().tointeger() } catch (_e) {}
    n += by
    if (n < lo) n = lo
    if (n > hi) n = hi
    value.set(n.tostring())
  }
  return {
    flow = FLOW_HORIZONTAL
    gap = px(4)
    valign = ALIGN_CENTER
    children = [
      button("-", @() step(-1), { minWidth = ROW, padding = 0 })
      textField(value, { width = o?.width ?? px(70), maxChars = 6, charMask = "0123456789" })
      button("+", @() step(1), { minWidth = ROW, padding = 0 })
    ]
  }
}

// `value` is a Watched bool.
function checkbox(caption, value) {
  let sf = Watched(0)
  return @() {
    watch = [value, sf]
    flow = FLOW_HORIZONTAL
    gap = px(8)
    valign = ALIGN_CENTER
    size = [SIZE_TO_CONTENT, ROW]
    behavior = Behaviors.Button
    onElemState = @(s) sf.set(s)
    onClick = @(...) value.set(!value.get())
    children = [
      {
        rendObj = ROBJ_BOX
        size = [px(16), px(16)]
        fillColor = C.field
        borderColor = (sf.get() & S_HOVER) ? C.borderHot : C.border
        borderWidth = px(1)
        halign = ALIGN_CENTER
        valign = ALIGN_CENTER
        children = value.get() ? { rendObj = ROBJ_SOLID, size = [px(8), px(8)], color = C.border } : null
      }
      label(caption)
    ]
  }
}

// A drop-down list. `value` is a Watched index into `options` (strings). The list opens over the
// window below the box, in columns of `o.rows` (default 12). o: width.
function select(options, value, o = {}) {
  let isOpen = Watched(false)
  let rows = o?.rows ?? 12
  let width = o?.width ?? flex()
  let optionWidth = o?.optionWidth ?? px(150)

  function option(i) {
    let sf = Watched(0)
    return @() {
      watch = sf
      rendObj = ROBJ_SOLID
      size = [optionWidth, ROW]
      padding = [0, px(6)]
      valign = ALIGN_CENTER
      color = (sf.get() & S_HOVER) ? C.buttonHover : i == value.get() ? C.pick : C.popup
      behavior = Behaviors.Button
      onElemState = @(s) sf.set(s)
      onClick = function(...) {
        value.set(i)
        isOpen.set(false)
      }
      children = label(options[i])
    }
  }

  function popup() {
    let columns = []
    for (local start = 0; start < options.len(); start += rows) {
      let col = []
      for (local i = start; i < options.len() && i < start + rows; i++)
        col.append(option(i))
      columns.append({ flow = FLOW_VERTICAL, children = col })
    }
    return {
      rendObj = ROBJ_BOX
      pos = [0, ROW + px(2)]
      fillColor = C.popup
      borderColor = C.borderHot
      borderWidth = px(1)
      padding = px(2)
      flow = FLOW_HORIZONTAL
      zOrder = 50
      stopMouse = true
      hotkeys = [["Esc", @() isOpen.set(false)]]
      children = columns
    }
  }

  let sf = Watched(0)
  return @() {
    watch = [value, isOpen, sf]
    size = [width, ROW]
    children = [
      {
        rendObj = ROBJ_BOX
        size = flex()
        fillColor = (sf.get() & S_HOVER) ? C.buttonHover : C.field
        borderColor = isOpen.get() ? C.borderHot : C.border
        borderWidth = px(1)
        padding = [0, px(6)]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        behavior = Behaviors.Button
        onElemState = @(s) sf.set(s)
        onClick = @(...) isOpen.set(!isOpen.get())
        children = [
          label(options?[value.get()] ?? "", { size = [flex(), SIZE_TO_CONTENT] })
          label(isOpen.get() ? "^" : "v", { color = C.dim })
        ]
      }
      isOpen.get() ? popup() : null
    ]
  }
}

// A window: a title bar to drag it by (LMB), and its rows under it.
// o: title (string or Watched), pos (Watched [x, y], kept where the player drags it), width,
//    children (array), onClose (null = no close button), hotkeys.
function window(o) {
  let titleText = o.title
  return @() {
    watch = o.pos
    pos = o.pos.get()
    size = [o.width, SIZE_TO_CONTENT]
    rendObj = ROBJ_BOX
    fillColor = C.bg
    borderColor = C.border
    borderWidth = px(1)
    borderRadius = px(4)
    flow = FLOW_VERTICAL
    stopMouse = true
    hotkeys = o?.hotkeys
    children = [
      {
        rendObj = ROBJ_SOLID
        color = C.title
        size = [flex(), px(26)]
        padding = [0, px(4), 0, px(8)]
        flow = FLOW_HORIZONTAL
        valign = ALIGN_CENTER
        behavior = Behaviors.MoveResize
        moveResizeModes = MR_AREA
        onMoveResize = function(dx, dy, _dw, _dh) {
          let p = o.pos.get()
          o.pos.set([p[0] + dx, p[1] + dy])
          return {}
        }
        children = [
          typeof titleText == "string" ? label(titleText, { size = [flex(), SIZE_TO_CONTENT] })
            : @() label(titleText.get(), { watch = titleText, size = [flex(), SIZE_TO_CONTENT] })
          o?.onClose == null ? null : button("x", o.onClose, { minWidth = px(22), size = [px(22), px(20)], padding = 0 })
        ]
      }
      {
        size = [flex(), SIZE_TO_CONTENT]
        flow = FLOW_VERTICAL
        padding = px(8)
        gap = px(4)
        children = o.children
      }
    ]
  }
}

return { window, label, wrapped, button, textField, numberField, checkbox, select, rgba, colours = C, ROW }
