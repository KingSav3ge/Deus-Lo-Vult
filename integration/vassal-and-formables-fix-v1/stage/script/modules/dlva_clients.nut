// ============================================================================
// DLVA orphaned vassals - watches for a vassal whose lord is dead. Own M2EX script (DLVA).
// The engine ends every vassal bond itself in the moment a realm dies, so there should be nothing to
// find. This looks once a turn and once on load, and writes what it finds to the log. It changes nothing.
//
// It does NOT prevent the end-turn crash of 17 December 2026. That one comes from the engine's "client"
// bond (client_of in descr_strat), which scripts can neither read nor end. After a battle fought on the
// battle map, the engine has lost its blank fog map, and the first client to part from its lord, by war or
// by the death of either, crashes the game. Only the engine can mend that.
//
// FactionDiplomacy.isProtectorate reads protectorates only (protectorate_of), not clients.
// Console: sq ::dlva_clients_probe()   what is there now
//          sq ::dlva_clients_free()    try to end the bonds found, by hand and on a saved game
// Log: "[CLIENTS]".
// ============================================================================

local RUN = { turn = -1 }
local function log(m) { try { println("[CLIENTS] " + m) } catch (e) {} }
local function camp() { try { return ::Campaign.current() } catch (e) { return null } }
local function scan() {     // [[vassal, dead lord], ...]
    local living = [], dead = [], found = [], c = camp()
    if (c == null) return found
    try {
        local n = ::game.factionCount()
        for (local i = 0; i < n; i++) {
            local f = ::game.faction(i)
            if (f == null || f.name == "slave") continue
            if (f.status == 0) living.append(f); else dead.append(f)
        }
    } catch (e) { log("factions: " + e); return found }
    foreach (o in dead) foreach (f in living) {
        try { local d = c.diplomacyWith(f.id, o.id); if (d != null && d.isProtectorate) found.append([f, o]) } catch (e) {}
    }
    return found
}
local function look() {
    local r = scan()
    foreach (x in r) log(x[0].name + " is still a vassal of dead " + x[1].name)
    return r
}
::dlva_clients_probe <- function() { local r = look(); log(r.len() + " orphaned vassals"); return r.len() }
::dlva_clients_free <- function() {     // returns how many were really freed
    local r = look(), n = 0
    foreach (x in r) {
        local ok = false
        try {
            camp().setStance(::Enum.DiplomaticRelation.peace, x[0], x[1])
            ok = !camp().diplomacyWith(x[0].id, x[1].id).isProtectorate
        } catch (e) { log("" + e) }
        log(x[0].name + (ok ? ": freed" : ": NOT freed"))
        if (ok) n++
    }
    return n
}

::events.on("FactionTurnStart", function(...) {
    local t = -1
    try { t = camp().turnNumber } catch (e) { return }
    if (t == RUN.turn) return
    RUN.turn = t
    try { look() } catch (e) { log("turn start: " + e) }
})
try { look() } catch (e) { log("start: " + e) }   // main.nut loads modules inside campaignMapLoaded
log("loaded")
