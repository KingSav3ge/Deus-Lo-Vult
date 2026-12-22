// ============================================================================
// DLVA orphaned clients - frees a client or protectorate whose overlord is dead.
// 12-17 crash: Byzantium died (pretender rising took its ruler), Antioch, Serbia and
// Hungary stayed clients of the dead realm, and the next war touching them crashed
// the game in DIPLOMACY_MANAGER::split_client_fog (the dead realm's fog table is null).
// Every turn end and on load, any living faction whose protectorId names a faction
// that is not alive gets protectorId = -1 (independent). Own M2EX script (DLVA).
// Console: sq ::dlva_clients_probe()   sq ::dlva_clients_free()   Log: "[CLIENTS]".
// ============================================================================

local function log(m) { try { println("[CLIENTS] " + m) } catch (e) {} }
local function all() {
    local out = []
    try { local n = ::game.factionCount(); for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null) out.append(f) } } catch (e) {}
    return out
}
local function scan(fix) {
    local F = all(), byId = {}, found = []
    foreach (f in F) { try { byId[f.id] <- f } catch (e) {} }
    foreach (f in F) {
        local p = -1, alive = false
        try { p = f.protectorId; alive = f.status == 0 } catch (e) { continue }
        if (!alive || p == null || p < 0) continue
        local o = p in byId ? byId[p] : null
        local oAlive = false
        try { oAlive = o != null && o.status == 0 && o.settlementCount + o.characterCount > 0 } catch (e) {}
        if (oAlive) continue
        local on = "?"; try { on = o == null ? ("id " + p) : o.name } catch (e) {}
        local line = f.name + " is a client of dead " + on
        if (fix) {
            local ok = false
            try { f.protectorId = -1; ok = f.protectorId == -1 } catch (e) { line += " (" + e + ")" }
            line += ok ? ": freed" : ": NOT freed"
        }
        found.append(line)
    }
    foreach (l in found) log(l)
    return found
}
::dlva_clients_probe <- function() { local r = scan(false); log(r.len() + " orphaned clients"); return r.len() }
::dlva_clients_free <- function() { local r = scan(true); log(r.len() + " orphaned clients handled"); return r.len() }

::events.on("FactionTurnEnd", function(...) { try { scan(true) } catch (e) { log("turn end: " + e) } })
::events.on("FactionTurnStart", function(...) { try { scan(true) } catch (e) { log("turn start: " + e) } })
::events.on("campaignMapLoaded", function(...) { try { scan(true) } catch (e) { log("load: " + e) } })
try { scan(true) } catch (e) { log("start: " + e) }   // main.nut loads modules inside campaignMapLoaded
log("loaded")
