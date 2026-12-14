// ############################################################################
// TEMPLATE: succession_guard.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: characters
//
// WHAT IT DOES
//   Keeps a faction alive while it still has a grown lord. At each faction's turn start it names an heir if
//   there is none, and crowns the best living lord if there is no living leader. An heir already chosen by
//   the player or the engine is never replaced.
//
// NOT YET TESTED IN GAME
//   Written on 14 Dec 2026 and not launched since. Least certain: Faction.setLeader on a leaderless faction,
//   and whether the turn start comes before the engine removes that faction.
//
// CHANGE THESE FOR YOUR MOD
//   SKIP (factions to leave alone), MIN_AGE, BEST_AGE, KIN_WEIGHT.
//   There is no mod gate, so it runs under every mod you start with this engine. Add one if you do not want that.
//   Rename the dlva_ prefix, log prefix and console name (::dlva_*) to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  FactionTurnStart
//
// M2EX API USED
//   .character, .characterCount, .heir, .isGeneral, .leader, .markedForDeath, .parent, .record, .setAsHeir,
//   .setLeader, .settlementCount, .spouse, .status, ::events.on, ::game.faction, ::game.factionCount
//
// DEPENDS ON / SHARES:  nothing
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA succession - a realm does not fall while it still has a grown lord.
// 12-13 Venice test: the Doge (70) and his heir (73) died in the same season. The
// engine only falls back on the late leader's family, so it found nobody and
// killed the faction, although Pietro Ziani (26) was alive in Trieste.
//   - no living leader: the best living lord is crowned (Faction.setLeader).
//   - no living heir: the best living lord is named heir (setAsHeir).
// A heir the player or the engine has already chosen is never replaced.
// Best = blood of the leader first, then the one nearest 35 years old.
// Factions in SKIP are left alone: the rebels, and the Papacy, which elects its popes.
// Console: sq ::dlva_succession_probe()   Log: "[HEIR]".
// ============================================================================

// ---- settings ----
local SKIP = ["slave", "papal_states"]     // factions this script never touches
local MIN_AGE = 16, BEST_AGE = 35          // youngest lord to crown, and the age it likes best
local KIN_WEIGHT = 20                      // how many years of age one step of kinship is worth

local P = "[HEIR] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function nameOf(r) { try { return r.fullName } catch (e) { return "?" } }
local function fname(f) { try { return f.name } catch (e) { return "" } }

local function lives(r) {
    if (r == null) return false
    try { if (!r.isAlive || !r.isMale || r.isChild) return false } catch (e) { return false }
    local c = null
    try { c = r.character } catch (e) {}
    if (c == null) return false
    try { if (c.markedForDeath) return false } catch (e) {}
    return true
}
// A leader or heir may be off the map (captive, travelling), so only death counts against him.
local function holds(r) {
    if (r == null) return false
    try { if (!r.isAlive) return false } catch (e) { return false }
    local c = null
    try { c = r.character } catch (e) {}
    if (c != null) try { if (c.markedForDeath) return false } catch (e) {}
    return true
}
local function same(a, b) { try { return a != null && b != null && a.index == b.index && a.fullName == b.fullName } catch (e) { return false } }
local function isNamed(c) {
    try { return c.isGeneral() && c.typeName.tolower().indexof("named") != null } catch (e) { return false }
}
local function kin(r, L) {
    if (L == null) return 0
    try { if (same(r.parent, L)) return 2 } catch (e) {}
    try { if (r.parent != null && same(r.parent, L.parent)) return 1 } catch (e) {}
    try { if (r.spouse != null && same(r.spouse.parent, L)) return 1 } catch (e) {}
    return 0
}
local function best(f, L, skip) {
    local out = null, top = -100000, n = 0
    try { n = f.characterCount } catch (e) {}
    for (local i = 0; i < n; i++) {
        local c = null, r = null
        try { c = f.character(i) } catch (e) {}
        if (c == null || !isNamed(c)) continue
        try { r = c.record } catch (e) {}
        if (!lives(r) || same(r, skip)) continue
        local age = 99
        try { age = r.age } catch (e) {}
        if (age < MIN_AGE) continue
        local gap = age > BEST_AGE ? age - BEST_AGE : BEST_AGE - age
        local score = kin(r, L) * KIN_WEIGHT - gap
        if (score > top) { top = score; out = r }
    }
    return out
}

local function check(f) {
    local n = fname(f)
    if (n == "" || SKIP.indexof(n) != null) return
    try { if (f.status != 0 || f.settlementCount < 1) return } catch (e) { return }
    local L = null, H = null
    try { L = f.leader } catch (e) {}
    try { H = f.heir } catch (e) {}
    if (!holds(L)) {
        local pick = lives(H) ? H : best(f, L, null)
        if (pick == null) { log(n + ": no leader and no grown lord left"); return }
        local ok = false
        try { ok = f.setLeader(pick, true) } catch (e) { log(n + ": setLeader failed: " + e) }
        log(n + ": no living leader, crowned " + nameOf(pick) + " -> " + ok)
        if (!ok) return
        L = pick
        H = null
        try { H = f.heir } catch (e) {}
    }
    if (holds(H) && !same(H, L)) return
    local next = best(f, L, L)
    if (next == null) return
    try { next.setAsHeir(true); log(n + ": named heir " + nameOf(next)) } catch (e) { log(n + ": setAsHeir failed: " + e) }
}

::events.on("FactionTurnStart", function(e) {
    local f = null
    try { f = e.faction } catch (x) {}
    if (f != null) try { check(f) } catch (x) { log("turn: " + x) }
})
::dlva_succession_probe <- function() {
    local n = 0
    try { n = ::game.factionCount() } catch (e) {}
    for (local i = 0; i < n; i++) {
        local f = null
        try { f = ::game.faction(i) } catch (e) {}
        if (f == null) continue
        local L = null, H = null
        try { L = f.leader } catch (e) {}
        try { H = f.heir } catch (e) {}
        if (holds(L) && !holds(H)) log(fname(f) + ": " + nameOf(L) + " has no heir, best lord " + nameOf(best(f, L, L)))
    }
}
log("loaded")
