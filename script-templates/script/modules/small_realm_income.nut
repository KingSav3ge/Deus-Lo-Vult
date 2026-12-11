// ############################################################################
// TEMPLATE: small_realm_income.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: realm
//
// WHAT IT DOES
//   Income floor for tiny realms via Faction.kingsPurse (own purse + stipend), re-applied each quarter
//   and on load.
//
// CHANGE THESE FOR YOUR MOD
//   STIPEND by settlement count. Rebel faction name (slave).
//   Data tables marked TEMPLATE-DATA were cut to two example entries; DLVA names in them are examples only.
//   Rename the dlva_ prefix, log prefix, console names (::dlva_*) and ::persistent namespace to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  campaignTick
//
// M2EX API USED
//   .kingsPurse, .settlementCount, ::events.on
//
// DEPENDS ON / SHARES:  ::dlvaInc
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA small-realm purse - a royal income floor for realms of one to three
// settlements, so a one-town kingdom can keep its lord's household in the field.
// The 12-09 7-turn test: Ireland (1 town) earned ~1,550 a turn against 2,000
// upkeep and went broke from turn 4; Cilicia (1 town) ran ~200 short.
// descr_strat sets no king's purse, so small realms had nothing to fall back on.
//   1 settlement: +600 a turn   2: +400   3: +200   4 or more: nothing.
// Applied as Faction.kingsPurse = the realm's own purse + the stipend, re-applied
// every quarter and on load (the realm's own purse is remembered the first time).
// Rebels are excluded. Console: sq ::dlva_purse_probe()   Log: "[PURSE]".
// ============================================================================

local P = "[PURSE] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }
local function st() { return I().store("purse", { own = {}, given = {} }) }
local STIPEND = [0, 600, 400, 200]

local function apply() {
    local S = st(), n = 0
    foreach (f in I().factions()) {
        local name = "", towns = 0, cur = 0
        try { name = f.name; towns = f.settlementCount; cur = f.kingsPurse } catch (e) { continue }
        if (name == "slave" || name == "") continue
        local k = "f" + f.id
        local given = k in S.given ? S.given[k] : 0
        if (!(k in S.own)) S.own[k] <- cur - given
        local want = towns >= 1 && towns < STIPEND.len() ? STIPEND[towns] : 0
        if (want == given && cur == S.own[k] + given) continue
        try { f.kingsPurse = S.own[k] + want; S.given[k] <- want; n++ } catch (e) { log("set failed for " + name + ": " + e) }
    }
    if (n > 0) log("purse set for " + n + " realms")
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    I().onQuarter(function(q) { apply() })
    try { apply() } catch (e) { log("first apply: " + e) }
    log("registered")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })
::dlva_purse_probe <- function() {
    local S = st()
    foreach (f in I().factions()) {
        local k = "f" + f.id
        if (k in S.given && S.given[k] > 0) try { log(f.name + ": towns " + f.settlementCount + ", purse " + f.kingsPurse + " (+" + S.given[k] + ")") } catch (e) {}
    }
}
log("loaded")
