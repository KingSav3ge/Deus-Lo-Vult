// ############################################################################
// TEMPLATE: natural_wonders.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: world
//
// WHAT IT DOES
//   The first time one of the player's family earns a "saw a natural wonder" trait, a message with a picture
//   tells the court about it. Once per wonder per save, at most one a season. Display only: the trait
//   carries any effect.
//
// NOT YET TESTED IN GAME (14 Dec 2026)
//
// CHANGE THESE FOR YOUR MOD
//   WONDERS (key = picture, title, text) and the trait prefix "DLVA_Saw_" in step().
//   Pictures are event pictures of your own; the names below are placeholders and no art is included.
//   Each key needs a trait in export_descr_character_traits.txt and a trigger that gives it, for example:
//       Trait DLVA_Saw_Etna
//           Characters family
//           Level DLVA_Saw_Etna_1
//               Description DLVA_Saw_Etna_1_desc
//               EffectsDescription DLVA_Saw_Etna_1_effects_desc
//               Threshold  1
//       Trigger dlva_saw_etna
//           WhenToTest CharacterTurnEnd
//           Condition AgentType = family
//                 and EndedInSettlement
//                 and SettlementName Your_Settlement
//                 and Trait DLVA_Saw_Etna < 1
//           Affects DLVA_Saw_Etna  1  Chance  100
//   and its names and descriptions in export_VnVs.txt.
//   If you rename a settlement or reuse its key, check these triggers: ours once fired in the wrong country.
//   Rename the dlva_ prefix, log prefix and console names (::dlva_*) to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\ (game root). See README, How to load a module.
//
// HOOKS:  onQuarter (from 01_event_engine); campaignTick (boot only)
//
// M2EX API USED
//   .character, .characterCount, .record, .traitLevel, ::events.on
//
// DEPENDS ON / SHARES:  ::dlvaInc (01_event_engine.nut)
// ############################################################################

// ============================================================================
// DLVA Wonders - the first time one of the player's family earns a "saw a
// natural wonder" trait (DLVA_Saw_*, given by export_descr_character_traits),
// the court hears of it and the painting is shown. Each wonder fires once per
// save. Display only: the trait itself carries the effect.
// Console: sq ::dlva_wonders_probe()          what has been seen
//          sq ::dlva_wonders_show("Etna")     show one painting now
// Log: "[WONDER]".
// ============================================================================

local P = "[WONDER] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }

// trait suffix: picture, title, text
local WONDERS = {
    Etna = { pic = "your_picture_etna", title = "The fire mountain", text = "Smoke by day and fire by night stand over Sicily. The people there say King Arthur sleeps beneath it." },
    Ararat = { pic = "your_picture_ararat", title = "Mount Ararat", text = "The Armenians point to the snow at the top and say that the Ark is there still." },
    // TEMPLATE-DATA: 19 more entries removed from the DLVA build; add yours in the same shape.
}

local function nameOf(c, r) {
    foreach (o in [r, c]) foreach (k in ["fullName", "displayName", "name"]) {
        try { local v = o[k]; if (v != null && v != "") return v.tostring() } catch (e) {}
    }
    return "One of your family"
}
local function reveal(p, who, w) {
    I().news(w.title, who + " has come home from the road with a tale to tell.\n\n" + w.text, [p.id], -1, w.pic)
}
local function step(q) {
    local p = I().player()
    if (p == null || !I().alive(p)) return
    local n = 0
    try { n = p.characterCount } catch (e) { return }
    for (local i = 0; i < n; i++) {
        local c = null, r = null
        try { c = p.character(i); r = c.record } catch (e) {}
        if (r == null) continue
        foreach (key, w in WONDERS) {
            if (I().done("wonder:" + key)) continue
            local lv = 0
            try { lv = r.traitLevel("DLVA_Saw_" + key) } catch (e) {}
            if (lv == null || lv < 1) continue
            if (I().once("wonder:" + key)) { reveal(p, nameOf(c, r), w); return }     // one a season
        }
    }
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    I().onQuarter(step)
    log("registered, " + WONDERS.len() + " wonders")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })

::dlva_wonders_probe <- function() {
    local seen = 0
    foreach (key, w in WONDERS) if (I().done("wonder:" + key)) { seen++; log("seen " + key) }
    return seen + " of " + WONDERS.len() + " wonders seen"
}
::dlva_wonders_show <- function(key) {
    if (!(key in WONDERS)) return "unknown wonder"
    local p = I().player()
    if (p == null) return "no player"
    reveal(p, "A traveller", WONDERS[key])
    return "shown"
}
log("loaded")
