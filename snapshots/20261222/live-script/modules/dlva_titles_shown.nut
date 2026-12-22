// dlva_titles_shown.nut - a lord who holds a town lordship or provincial office shows it in his name:
// "John Smith, Lord of York". Idea from bugaj's General Titles script (13.12.2026), with thanks. The code is our own.
//
// Only CharacterRecord.displayName is written, never the real first name, surname or label, so nothing that
// identifies a lord by name is affected. The engine does not save displayName, so names are set again on every load.
//   - a provincial office outranks a town lordship
//   - rulers, former rulers and heirs keep the names the engine gives them
//   - titles renamed by dlva_titles / dlva_provinces, or lost with a town, are put right at the faction's next turn
// The file name sorts after dlva_provinces and dlva_titles, so its turn handler runs after theirs.
// Console: dlva_titles_shown_off() takes the titles out of the names until the game is restarted.
local MOD = "Deus_Lo_Vult_Ascendance_Beta_1180"
local FORMAT = "<name>, <title>"                     // <name> is the full name: first name and surname or epithet
local RANK = { dlva_title = 1, dlva_province = 2 }   // ancillary types shown, highest wins
local WROTE = {}                                     // names written this session -> the plain name
local RUN = { done = false, off = false }

local function log(m) { println("[TITLES-SHOWN] " + m) }
local function active() { try { return !RUN.off && ::game.modName() == MOD } catch (e) { return false } }

// The same name the engine builds for a lord: an epithet replaces the surname.
local function plain(r) {
    local n = r.displayFirstName, ep = r.displayEpithet, sn = r.displayLastName
    if (ep != null && ep != "") return n + " " + ep
    return (sn != null && sn != "") ? n + " " + sn : n
}
local function titleOf(r) {
    local best = null, top = 0
    for (local i = 0; i < r.ancillaryCount; i++) {
        local a = r.getAncillary(i)
        if (a == null || !(a.type in RANK) || RANK[a.type] <= top) continue
        local t = a.displayName
        if (t != null && t != "") { best = t; top = RANK[a.type] }
    }
    return best
}
local function show(r) {
    if (r == null || !r.isAlive || r.isLeader() || r.isHeir() || r.wasLeader) return false
    local now = r.displayName, t = titleOf(r)
    if (t == null) {
        if (now in WROTE) r.displayName = plain(r)
        return false
    }
    local p = plain(r), want = FORMAT.replace("<title>", t).replace("<name>", p)
    WROTE[want] <- p
    if (now != want) r.displayName = want
    return true
}
local function faction(f) {
    if (f == null || f.name == "slave") return 0
    local n = 0
    for (local i = 0; i < f.characterRecordCount; i++)
        try { if (show(f.characterRecord(i))) n++ } catch (e) { log(f.name + " record " + i + ": " + e) }
    return n
}
local function everyone() {
    local n = 0
    for (local i = 0; i < ::game.factionCount(); i++) n += faction(::game.faction(i))
    return n
}
local function boot() {
    if (RUN.done || !active()) return
    local c = ::Campaign.current()
    if (c == null || !c.isOpen) return
    RUN.done = true
    log("showing titles for " + everyone() + " lords")
}
local function start() { try { boot() } catch (e) { log("start failed: " + e) } }

::events.on("campaignMapLoaded", function(...) { RUN.done = false; start() })
::events.on("campaignTick", function(...) { if (!RUN.done) start() })
::events.on("FactionTurnStart", function(e) {
    if (!active()) return
    try { faction(e.faction) } catch (x) { log("turn: " + x) }
})
local function one(e) {
    if (!active()) return
    try { show(e.characterRecord) } catch (x) { log("lord: " + x) }
}
::events.on("AcquiredAncillary", one)
::events.on("CeasedFactionHeir", one)

::dlva_titles_shown_off <- function() {
    RUN.off = true
    for (local i = 0; i < ::game.factionCount(); i++) {
        local f = ::game.faction(i)
        for (local j = 0; j < f.characterRecordCount; j++) {
            local r = f.characterRecord(j)
            if (r.displayName in WROTE) r.displayName = plain(r)
        }
    }
    log("off until the game is restarted")
}
start()
log("loaded")
