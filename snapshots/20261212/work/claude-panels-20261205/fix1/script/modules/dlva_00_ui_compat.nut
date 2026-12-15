// ============================================================================
// DLVA UI layer (2026-12-05, Religious War panels).
// The M2EX build of 2026-12-04 removed the old immediate-mode script UI (::UI). This module
// re-creates the part of that API the DLVA screens use as ::dlvaUI, and draws what they record
// on the daRg overlay layer through ::uiTools (script/ui/dlva_ui_compat.nut).
//
// ::dlvaUI.kit is the shared Religious War look: one launcher strip of bronze medallions on the
// right edge, one window at a time (bronze-framed umber panel, faith frieze under the title),
// plaque buttons and tabs, progress troughs, wrapped text, hover tooltips (the game's own tooltip
// box) and mouse-wheel scrolling. Screens register with kit.register({ id, title, tip, icon,
// order, draw = function(area) }) and draw inside area = { x, y, w, h }.
//
// Coordinates: a virtual screen 1080 pixels high; the overlay scales to the real screen.
// Art: data/ui_hd/dlva_panels/*.png (work/claude-panels-20261205/tools/make_art.py).
// Loads first (file name sorts before every other DLVA module). Log lines start with "[DLVAUI]".
// ============================================================================

local P = "[DLVAUI] "
local function log(m) { try { println(P + m) } catch (e) {} }

if (!("dlvaUI" in getroottable())) {
    local U = {
        fonts = { body = "body", title = "title" },
        Cap = { autoScaleCanvas = 1, autoScaleFonts = 2 },
        _frameFns = [], _drawFns = [], _cmds = [],
        _font = null, _size = 14, _fontStack = [],
        _x = 0, _y = 0,
        _clicks = {}, _hover = {}, _wheelAll = 0, _hot = null, _hotNext = null,
        _scale = 1.0, _w = 1920, _h = 1080,
        _nextCanvas = 1, _live = true, _errors = {}
    }
    U.pushFont <- function(f, sdf = false, size = 14) { U._fontStack.append([U._font, U._size]); U._font = f; U._size = size }
    U.popFont <- function() { if (U._fontStack.len() > 0) { local t = U._fontStack.pop(); U._font = t[0]; U._size = t[1] } }
    U.layoutAt <- function(x, y) { U._x = x; U._y = y }
    U.textColoured <- function(t, r, g, b, a = 255) {
        U._cmds.append(["t", U._x, U._y, U._font == null ? "body" : U._font, U._size, r, g, b, a, t == null ? "" : t.tostring()])
    }
    U.drawRect <- function(x, y, w, h, r, g, b, a = 255) { U._cmds.append(["r", x, y, w, h, r, g, b, a]) }
    // new primitives
    U.image <- function(path, x, y, w, h, tint = 0xFFFFFFFF) { U._cmds.append(["i", x, y, w, h, path, tint]) }
    U.box <- function(x, y, w, h, fill, border, bw = 1, radius = 0) { U._cmds.append(["b", x, y, w, h, fill, border, bw, radius]) }
    U.label <- function(t, x, y, w, h, font, size, col, align = 0) { U._cmds.append(["L", x, y, w, h, font, size, col, align, t == null ? "" : t.tostring()]) }
    U.para <- function(t, x, y, w, h, font, size, col) { U._cmds.append(["W", x, y, w, h, font, size, col, t == null ? "" : t.tostring()]) }
    U.hitRect <- function(x, y, w, h, tip = null) {
        local key = x + "," + y + "," + w + "," + h
        U._cmds.append(["h", x, y, w, h, key, tip == null ? "" : tip.tostring()])
        local clicked = (key in U._clicks)
        if (clicked) U._clicks.$rawdelete(key)
        local hov = (key in U._hover) && U._hover[key]
        if (hov) U._hotNext = [x + w / 2, y + h / 2]
        return { hovered = hov, clicked = clicked }
    }
    U.mouse <- { capture = function() {} }
    U.context <- function() { local v = 1; try { v = ::Enum.UiContext.campaignLive } catch (e) {} return U._live ? v : 0 }
    U.screenSize <- function() { return [U._w, U._h] }
    U.gamePanelSide <- function() { return -1 }
    U.canvas <- function(name, x, y, w, h) { local id = U._nextCanvas; U._nextCanvas++; return id }
    U.alive <- function(id) { return id != 0 }
    U.setWidgetStyle <- function(id, cap, v) {}
    U.raise <- function(id) {}
    U.onDraw <- function(id, fn) { U._drawFns.append([id, fn]) }
    U.onFrame <- function(fn) { U._frameFns.append(fn); return U._frameFns.len() }
    U._run <- function() {
        U._cmds = []; U._font = null; U._size = 14; U._fontStack = []
        U._hot = U._hotNext; U._hotNext = null
        foreach (i, fn in U._frameFns) {
            try { fn() } catch (e) { local k = "f" + i; if (!(k in U._errors)) { U._errors[k] <- true; log("frame callback " + i + ": " + e) } }
        }
        foreach (i, d in U._drawFns) {
            try { d[1]() } catch (e) { local k = "d" + i; if (!(k in U._errors)) { U._errors[k] <- true; log("draw callback " + i + ": " + e) } }
        }
        try { U.kit._draw() } catch (e) { if (!("kit" in U._errors)) { U._errors.kit <- true; log("kit: " + e) } }
        U._wheelAll = 0
        return U._cmds
    }
    ::dlvaUI <- U
    log("ready")
}

// ---------------------------------------------------------------- the Religious War kit
if (!("kit" in ::dlvaUI)) {
    local U = ::dlvaUI
    local ART = "data/ui_hd/dlva_panels/"
    local function rgba(c, a = 255) { return [c[0], c[1], c[2], a] }
    local K = {
        C = { body = [228, 214, 180], gold = [226, 186, 112], muted = [168, 150, 118], dim = [118, 104, 84],
              good = [156, 196, 104], bad = [222, 104, 78], warn = [230, 170, 80], ink = [24, 18, 12] },
        tabs = [], open = null, scroll = {}, pending = [], toastText = null, toastFrames = 0,
        win = { w = 1060, h = 740 }
    }
    local FAITH_ICON = { catholic = "faith_catholic", protestant = "faith_catholic", heretic = "faith_catholic",
        orthodox = "faith_orthodox", oriental = "faith_oriental", nestorian = "faith_oriental",
        islam = "faith_islam", shia = "faith_islam", ibadi = "faith_islam", judaism = "faith_judaism",
        tengriism = "faith_tengriism", pagan = "faith_pagan", sun = "faith_pagan", african = "faith_spirit", spirit = "faith_spirit",
        buddhism = "faith_dharmic", hinduism = "faith_dharmic", dharmic = "faith_dharmic" }

    K.art <- function(name) { return ART + name + ".png" }
    K.image <- function(name, x, y, w, h, tint = 0xFFFFFFFF) { U.image(K.art(name), x, y, w, h, tint) }
    K.faithIcon <- function(faith) { return (faith != null && (faith in FAITH_ICON)) ? FAITH_ICON[faith] : "faith_spirit" }
    K.nine <- function(nm, x, y, w, h, b, tint = 0xFFFFFFFF) {
        local xs = [x, x + b, x + w - b], ws = [b, w - 2 * b, b]
        local ys = [y, y + b, y + h - b], hs = [b, h - 2 * b, b]
        local rn = ["t", "m", "b"], cn = ["l", "c", "r"]
        for (local j = 0; j < 3; j++) for (local i = 0; i < 3; i++)
            if (ws[i] > 0 && hs[j] > 0) U.image(ART + nm + "_" + rn[j] + cn[i] + ".png", xs[i], ys[j], ws[i], hs[j], tint)
    }
    K.text <- function(t, x, y, size = 15, col = null, title = false) {
        local c = col == null ? K.C.body : col
        U.label(t, x, y, 0, 0, title ? "title" : "body", size, rgba(c), -1)
    }
    K.label <- function(t, x, y, w, h, size = 15, col = null, align = 0, title = false) {
        local c = col == null ? K.C.body : col
        U.label(t, x, y, w, h, title ? "title" : "body", size, rgba(c), align)
    }
    K.para <- function(t, x, y, w, h, size = 14, col = null) { U.para(t, x, y, w, h, "body", size, rgba(col == null ? K.C.body : col)) }
    K.hover <- function(x, y, w, h, tip = null) { local r = U.hitRect(x, y, w, h, tip); return r }
    K.card <- function(x, y, w, h, hot = false) {
        U.box(x, y, w, h, hot ? [58, 44, 30, 235] : [20, 16, 12, 200], hot ? [214, 172, 104, 255] : [112, 84, 48, 255], 1, 4)
    }
    K.rule <- function(x, y, w) { U.image(ART + "rule.png", x, y, w, 14) }
    K.bar <- function(x, y, w, h, frac, col = null) {
        if (frac < 0) frac = 0.0; if (frac > 1) frac = 1.0
        K.nine("bar9", x, y, w, h, h / 2 < 6 ? h / 2 : 6)
        local c = col == null ? K.C.gold : col
        local fw = ((w - 6) * frac).tointeger()
        if (fw > 0) U.box(x + 3, y + 3, fw, h - 6, [c[0], c[1], c[2], 230], [c[0], c[1], c[2], 0], 0, 2)
    }
    K.button <- function(label, x, y, w, h, enabled = true, tip = null, active = false) {
        local hit = U.hitRect(x, y, w, h, tip)
        local hov = enabled && hit.hovered
        K.nine(!enabled ? "plaque9_off" : (active ? "plaque9_on" : (hov ? "plaque9_hot" : "plaque9")), x, y, w, h, 10)
        local c = !enabled ? K.C.dim : (active ? K.C.ink : (hov ? [250, 236, 200] : K.C.body))
        U.label(label, x, y, w, h, "body", h >= 30 ? 16 : 14, rgba(c), 0)
        return enabled && hit.clicked
    }
    // a row of tabs; returns the index clicked, or -1
    K.tabRow <- function(labels, x, y, active, w = 180, h = 32, tips = null) {
        local got = -1
        foreach (i, l in labels) if (K.button(l, x + i * (w + 8), y, w, h, true, tips == null ? null : tips[i], i == active)) got = i
        return got
    }
    // a scrolled list: returns the first row to draw; wheel over the area or the arrows move it
    K.scrolled <- function(id, x, y, w, h, count, rowH) {
        if (!(id in K.scroll)) K.scroll[id] <- 0
        local per = h / rowH, maxFirst = count - per
        if (maxFirst < 0) maxFirst = 0
        U.hitRect(x, y, w, h, null)
        local hot = U._hot
        if (U._wheelAll != 0 && hot != null && hot[0] >= x && hot[0] <= x + w && hot[1] >= y && hot[1] <= y + h) {
            K.scroll[id] = K.scroll[id] - (U._wheelAll > 0 ? 3 : -3)
            U._wheelAll = 0
        }
        if (count > per) {
            if (K.button("^", x + w - 26, y, 26, 26, K.scroll[id] > 0, "Scroll up")) K.scroll[id] = K.scroll[id] - per
            if (K.button("v", x + w - 26, y + h - 26, 26, 26, K.scroll[id] < maxFirst, "Scroll down")) K.scroll[id] = K.scroll[id] + per
            local th = h - 60, frac = maxFirst > 0 ? K.scroll[id].tofloat() / maxFirst : 0.0
            U.box(x + w - 16, y + 30, 6, th, [16, 12, 9, 220], [96, 72, 42, 255], 1, 3)
            local kh = th * per / count; if (kh < 16) kh = 16
            U.box(x + w - 18, y + 30 + ((th - kh) * frac).tointeger(), 10, kh, [190, 150, 88, 255], [240, 214, 156, 255], 1, 3)
        }
        if (K.scroll[id] > maxFirst) K.scroll[id] = maxFirst
        if (K.scroll[id] < 0) K.scroll[id] = 0
        return K.scroll[id]
    }
    K.toast <- function(t, frames = 300) { K.toastText = t; K.toastFrames = frames }
    K.register <- function(tab) {
        foreach (i, t in K.tabs) if (t.id == tab.id) { K.tabs[i] = tab; return }
        K.tabs.append(tab)
        K.tabs.sort(function(a, b) { return a.order <=> b.order })
        log("panel registered: " + tab.id)
    }
    K.toggle <- function(id) { K.open = K.open == id ? null : id; return K.open == id }
    K.close <- function() { K.open = null }
    K.isOpen <- function(id) { return K.open == id }

    K._draw <- function() {
        local live = true
        try { live = (U.context() & ::Enum.UiContext.campaignLive) != 0 } catch (e) {}
        if (!live) return
        local sz = U.screenSize()
        // launcher: bronze medallions down the right edge
        local lx = sz[0] - 78, ly = 64
        foreach (t in K.tabs) {
            local on = K.open == t.id
            local hit = U.hitRect(lx, ly, 64, 64, t.tip)
            if (on || hit.hovered) U.box(lx - 2, ly - 2, 68, 68, [0, 0, 0, 0], [240, 214, 156, on ? 255 : 160], 2, 34)
            U.image(K.art(t.icon), lx, ly, 64, 64, on || hit.hovered ? 0xFFFFFFFF : 0xFFD8CCB8)
            if (hit.clicked) { local id = t.id; K.pending.append(function() { K.toggle(id) }) }
            ly += 72
        }
        if (K.toastFrames > 0 && K.toastText != null) {
            K.toastFrames--
            local tw = 760, tx = (sz[0] - tw) / 2
            K.nine("panel9", tx, 70, tw, 64, 22)
            K.label(K.toastText, tx + 24, 70, tw - 48, 64, 15, K.C.body, 0)
        }
        if (K.open == null) return
        local tab = null
        foreach (t in K.tabs) if (t.id == K.open) tab = t
        if (tab == null) return
        local w = K.win.w, h = K.win.h, x = (sz[0] - w) / 2 - 30, y = (sz[1] - h) / 2
        if (x < 10) x = 10
        U.hitRect(x, y, w, h, null)                                  // the window eats clicks meant for the map
        K.nine("panel9", x, y, w, h, 56)
        K.label(tab.title, x, y + 26, w, 40, 30, K.C.gold, 0, true)
        U.image(K.art("frieze"), x + (w - 640) / 2, y + 70, 640, 40)
        if (K.button("Close", x + w - 128, y + 30, 92, 32, true, "Close this window")) K.pending.append(function() { K.close() })
        try { tab.draw({ x = x + 44, y = y + 120, w = w - 88, h = h - 160 }) }
        catch (e) { K.label(tab.title + " screen error: " + e, x + 44, y + h - 60, w - 88, 24, 13, K.C.bad, -1) }
    }
    U.onFrame(function() {
        if (K.pending.len() == 0) return
        local p = K.pending; K.pending = []
        foreach (f in p) try { f() } catch (e) { log("kit action: " + e) }
    })
    ::dlvaUI.kit <- K
    log("kit ready")
}

// The Enum.UiContext test the screens use: campaignLive = 1 when the old enum is gone.
try { if (::Enum.UiContext.campaignLive == null) log("campaignLive is null") } catch (e) {
    try { if (!("Enum" in getroottable())) ::Enum <- {} } catch (x) {}
    try { if (!("UiContext" in ::Enum)) ::Enum.UiContext <- { campaignLive = 1 } } catch (x) { log("Enum.UiContext unavailable: " + x) }
}

try {
    if (!("uiTools" in getroottable())) ::uiTools <- {}
    ::uiTools.dlvaCompat <- { module = "ui.dlva_ui_compat", ctl = ::dlvaUI }
    log("overlay registered")
} catch (e) { log("uiTools unavailable: " + e) }
