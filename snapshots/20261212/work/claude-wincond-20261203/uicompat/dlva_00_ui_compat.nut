// ============================================================================
// DLVA UI compatibility layer (2026-12-05).
// The M2EX build of 2026-12-04 removed the old immediate-mode script UI (::UI:
// pushFont, layoutAt, textColoured, drawRect, hitRect, canvas, onDraw, onFrame)
// that the DLVA Faiths, Victories and Technology screens were written against.
// This module re-creates the part of that API those screens use as ::dlvaUI, and
// draws what they record on the daRg overlay layer through ::uiTools
// (script/ui/dlva_ui_compat.nut). It is NOT published as ::UI, so stock modules
// that probe for ::UI (raze_settlement) keep their own fallbacks.
//
// Coordinates: screens draw in a virtual screen 1080 pixels high (screenSize()
// returns [width * k, 1080]); the overlay scales everything to the real screen.
// Loads first (file name sorts before every other DLVA module).
// Log lines start with "[DLVAUI]".
// ============================================================================

local P = "[DLVAUI] "
local function log(m) { try { println(P + m) } catch (e) {} }

if (!("dlvaUI" in getroottable())) {
    local U = {
        fonts = { body = "body", title = "title" },
        Cap = { autoScaleCanvas = 1, autoScaleFonts = 2 },
        // state
        _frameFns = [],
        _drawFns = [],          // [canvasId, fn]
        _cmds = [],             // recorded this frame
        _font = null, _size = 14, _fontStack = [],
        _x = 0, _y = 0,
        _clicks = {},           // hit key -> true (set by the overlay, read once)
        _hover = {},            // hit key -> bool
        _scale = 1.0,           // real px per virtual px (set by the overlay)
        _w = 1920, _h = 1080,   // virtual screen size
        _nextCanvas = 1,
        _live = true,
        _errors = {}
    }
    U.pushFont <- function(f, sdf = false, size = 14) { U._fontStack.append([U._font, U._size]); U._font = f; U._size = size }
    U.popFont <- function() { if (U._fontStack.len() > 0) { local t = U._fontStack.pop(); U._font = t[0]; U._size = t[1] } }
    U.layoutAt <- function(x, y) { U._x = x; U._y = y }
    U.textColoured <- function(t, r, g, b, a = 255) {
        U._cmds.append(["t", U._x, U._y, U._font == null ? "body" : U._font, U._size, r, g, b, a, t == null ? "" : t.tostring()])
    }
    U.drawRect <- function(x, y, w, h, r, g, b, a = 255) { U._cmds.append(["r", x, y, w, h, r, g, b, a]) }
    U.hitRect <- function(x, y, w, h) {
        local key = x + "," + y + "," + w + "," + h
        U._cmds.append(["h", x, y, w, h, key])
        local clicked = (key in U._clicks)
        if (clicked) U._clicks.$rawdelete(key)
        return { hovered = (key in U._hover) && U._hover[key], clicked = clicked }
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
    // called by the overlay once per frame; returns the recorded commands
    U._run <- function() {
        U._cmds = []; U._font = null; U._size = 14; U._fontStack = []
        foreach (i, fn in U._frameFns) {
            try { fn() } catch (e) { local k = "f" + i; if (!(k in U._errors)) { U._errors[k] <- true; log("frame callback " + i + ": " + e) } }
        }
        foreach (i, d in U._drawFns) {
            try { d[1]() } catch (e) { local k = "d" + i; if (!(k in U._errors)) { U._errors[k] <- true; log("draw callback " + i + ": " + e) } }
        }
        return U._cmds
    }
    ::dlvaUI <- U
    log("ready")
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
