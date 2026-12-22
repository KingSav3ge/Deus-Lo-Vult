// ============================================================================
// DLVA starting access - the marches that were open in 1180.
// descr_strat can make two realms allies or vassal and lord, but has no line for
// military access. On the first turn this script grants it, both ways, between
//   - every vassal and its lord, read from the campaign itself;
//   - the realms listed in PACTS.
// Realms at war are skipped, access that exists is left alone, and nothing is ever
// revoked, so diplomacy takes over from the second turn.
// Trade rights are left out on purpose: Campaign.setStance(trade) toggles, and the
// engine does not report trade rights set at the start, so it could cancel them.
// Console: sq ::dlva_access_probe()   Log: "[ACCESS]".
// ============================================================================

local PACTS = [
    // the Latin East: one host when the realm was summoned
    ["jerusalem", "tripoli"],
    ["jerusalem", "antioch"],
    ["tripoli", "antioch"],
    // the treaty of Ivry (1177): Henry II and Louis VII swore to keep the peace together
    ["england", "france"]
]
local LAST_TURN = 1     // highest turn number that still counts as the start
local WAR = 600         // FactionDiplomacy.state while at war

local P = "[ACCESS] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function camp() { try { return ::Campaign.current() } catch (e) { return null } }
local function byName(n) { try { return camp().factionByName(n) } catch (e) { return null } }
local function inPlay(f) { try { return f != null && f.settlementCount > 0 && f.name != "slave" } catch (e) { return false } }
local function look(a, b) { try { return camp().diplomacyWith(a.id, b.id) } catch (e) { return null } }
local function atWar(a, b) { local d = look(a, b); try { return d != null && d.state == WAR } catch (e) { return false } }

local function grant(a, b) {
    try {
        if (a.hasMilitaryAccess(b)) return 0
        a.setMilitaryAccess(b, true)
        if (a.hasMilitaryAccess(b)) return 1        // counted only when it can be read back
        log(a.name + " into " + b.name + ": the engine refused")
    } catch (e) { log("grant failed: " + e) }
    return 0
}
local function pact(a, b) {
    if (!inPlay(a) || !inPlay(b) || atWar(a, b)) return 0
    return grant(a, b) + grant(b, a)
}
local function realms() {
    local out = [], n = 0
    try { n = ::game.factionCount() } catch (e) {}
    for (local i = 0; i < n; i++) { try { local f = ::game.faction(i); if (inPlay(f)) out.append(f) } catch (e) {} }
    return out
}
local function apply() {
    local all = realms(), ties = 0, made = 0
    foreach (a in all) foreach (b in all) {
        if (a.id == b.id) continue
        local d = look(a, b), vassal = false
        try { vassal = d != null && d.isProtectorate } catch (e) {}
        if (!vassal) continue
        ties++
        made += pact(a, b)
    }
    foreach (p in PACTS) made += pact(byName(p[0]), byName(p[1]))
    log(ties + " vassal ties and " + PACTS.len() + " pacts read, " + made + " grants made")
}

local RUN = { turn = -1 }
::events.on("FactionTurnStart", function(e) {
    local t = -1
    try { t = camp().turnNumber } catch (x) { return }
    if (t == RUN.turn) return
    RUN.turn = t
    if (t <= LAST_TURN) try { apply() } catch (x) { log("failed: " + x) }
})
::dlva_access_probe <- function() {
    foreach (p in PACTS) {
        local a = byName(p[0]), b = byName(p[1])
        try { log(p[0] + " / " + p[1] + ": " + a.hasMilitaryAccess(b) + " / " + b.hasMilitaryAccess(a)) } catch (e) { log(p[0] + " / " + p[1] + ": not in play") }
    }
}
log("loaded")
