// ############################################################################
// TEMPLATE: minimap_zoom_on_load.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: ui
// Licence: MIT (see LICENSE).
//
// WHAT IT DOES
//   Presses the campaign minimap's own zoom-in button once when the campaign map loads, so a large map does not
//   open fully zoomed out. The player can still zoom out. Changes nothing else.
//
// NOT YET TESTED IN GAME (installed 14 Dec 2026, not launched since)
//   Check after a battle: campaignMapLoaded fires again when the map comes back, so the button is pressed again then.
//
// CHANGE THESE FOR YOUR MOD
//   STEPS (presses; 0 turns it off), SETTLE and GIVE_UP (map ticks).
//   "radar_zoom_in_button" is the name of the stock button; change it if your interface renames it.
//   There is no mod gate, so it runs under every mod. Rename the console name (::dlva_*) and log prefix to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\ (game root). See README, How to load a module.
//
// HOOKS:  campaignTick, campaignMapLoaded
//
// M2EX API USED
//   ::ui.element, .valid, .width, .press, require("game.ui").hud.zoomRadar, ::events.on
//
// DEPENDS ON / SHARES:  nothing
// ############################################################################

// ============================================================================
// DLVA Minimap - opens the campaign with the minimap already zoomed in.
// Presses the game's own "+" button once, each time the campaign map loads.
// The player can still zoom out with "-".
// Console: sq ::dlva_minimap_zoom()   zoom in one step now
// Log: "[MINIMAP]".
// ============================================================================
local STEPS = 1         // presses of "+"; 0 turns the module off
local SETTLE = 10       // map ticks to wait once the button is on screen
local GIVE_UP = 3000    // map ticks before it stops looking

local function log(m) { try { println("[MINIMAP] " + m) } catch (e) {} }

local state = { armed = STEPS > 0, ticks = 0, seen = 0 }

local function zoomButton() {
    try {
        local e = ::ui.element("radar_zoom_in_button")
        if (e != null && e.valid == true && e.width > 0) return e
    } catch (x) {}
    return null
}

local function zoomIn() {
    local b = zoomButton()
    if (b != null) {
        try { if (b.press() == true) return "button" } catch (x) { log("button press failed: " + x) }
    }
    try { require("game.ui").hud.zoomRadar(true); return "hud call" } catch (x) { log("hud call failed: " + x) }
    return null
}

::dlva_minimap_zoom <- function() { local how = zoomIn(); log(how == null ? "could not zoom" : "zoomed in by " + how); return how != null }

local function onTick() {
    if (!state.armed) return
    state.ticks++
    if (zoomButton() != null) state.seen++
    if (state.seen < SETTLE && state.ticks < GIVE_UP) return
    state.armed = false
    if (state.seen == 0) log("zoom button not found on the map screen; trying the hud call")
    for (local i = 0; i < STEPS; i++) ::dlva_minimap_zoom()
}

try { ::events.on("campaignTick", function(...) { onTick() }) } catch (e) { log("no campaignTick hook: " + e) }
try { ::events.on("campaignMapLoaded", function(...) { state.armed = STEPS > 0; state.ticks = 0; state.seen = 0 }) } catch (e) { log("no campaignMapLoaded hook: " + e) }
log("loaded")
