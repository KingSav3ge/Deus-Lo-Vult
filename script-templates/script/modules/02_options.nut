// ############################################################################
// TEMPLATE: 02_options.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: ui
//
// WHAT IT DOES
//   Switches for optional scripts, saved with the campaign, on one panel page. Other scripts ask ::dlvaOptionOn("id").
//
// NOT YET TESTED IN GAME
//   Written on 14 Dec 2026.
//
// CHANGE THESE FOR YOUR MOD
//   OPTIONS rows; each id must be one your scripts ask for.
//   Rename the dlva_ prefix and log prefix to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\ (game root). See README, How to load a module.
//
// HOOKS:  the panel draw call
//
// M2EX API USED
//   none directly
//
// DEPENDS ON / SHARES:  ::dlvaInc (01_event_engine), ::dlvaUI.kit (00_panel_kit)
// ############################################################################
// ============================================================================
// Options - switches for the optional world scripts, saved with the campaign.
// Own M2EX script (DLVA, T!DEMARCH), free for other modders.
// Needs the event engine (::dlvaInc) and the panel kit (::dlvaUI.kit).
//   A script asks ::dlvaOptionOn("id") before it acts. Everything is on until the
//   player turns it off. Add a switch by adding a row to OPTIONS.
// Console: sq ::dlva_options_status()   Log: "[OPTIONS]".
// ============================================================================
local OPTIONS = [
    ["exiles", "Exiles rise on their own", "A fallen realm may return by itself in a restless town. Restoring one yourself is always possible."],
    ["ai_upgrades", "Other realms upgrade their veterans", "AI realms may turn veteran troops into better ones, at the same price you pay."],
    ["ai_unions", "Other realms unite their crowns", "Long-standing allies among the AI realms may become one realm."],
    ["tidings", "News of foreign realms", "Notices when a neighbour or ally rises, declines or has its capital taken. Switched off, they still go to the chronicle."],
    ["last_stands", "Last stands", "An AI realm that has lost most of its land raises its remaining men once."]
]
local function I() { return ::dlvaInc }
local function log(m) { try { println("[OPTIONS] " + m) } catch (e) {} }
local function st() { return I().store("options", { off = {} }) }
::dlvaOptionOn <- function(id) { try { return !(id in st().off) } catch (e) { return true } }
local function flip(id) {
    local off = st().off
    if (id in off) off.$rawdelete(id)
    else off[id] <- true
    log(id + (id in off ? " off" : " on"))
}
local function draw(a) {
    local k = ::dlvaUI.kit, y = a.y
    k.label("These switches are saved with this campaign and take effect at once.", a.x, y, a.w, 26, 15, k.C.muted, -1)
    y += 38
    foreach (o in OPTIONS) {
        local on = ::dlvaOptionOn(o[0]), id = o[0]
        k.card(a.x, y, a.w, 74)
        k.text(o[1], a.x + 16, y + 10, 18, on ? k.C.gold : k.C.muted)
        k.label(o[2], a.x + 16, y + 38, a.w - 180, 24, 14, k.C.body, -1)
        if (k.button(on ? "On" : "Off", a.x + a.w - 126, y + 19, 110, 36, true, on ? "Press to switch it off" : "Press to switch it on", on, "opt" + id))
            k.pending.append(function() { flip(id) })
        y += 82
    }
}
try {
    ::dlvaUI.kit.register({ id = "options", parent = "ledger", page = "Options", name = "Options", title = "Options", subtitle = "Switches for the living world",
        order = 11, icon = "tab_ledger", tip = "Options: switch the optional events of the world on or off", draw = draw })
} catch (e) { log("panel kit unavailable: " + e) }
::dlva_options_status <- function() {
    local r = ""
    foreach (o in OPTIONS) r += o[0] + "=" + (::dlvaOptionOn(o[0]) ? "on " : "off ")
    log(r); return r
}
log("loaded")
