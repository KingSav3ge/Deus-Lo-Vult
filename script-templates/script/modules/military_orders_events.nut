// ############################################################################
// TEMPLATE: military_orders_events.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: faith
//
// WHAT IT DOES
//   Dated + conditional events for military orders (founding, merges, dissolution, emergence of an order
//   faction) that set event counters the EDB reads.
//
// NOT YET TESTED IN GAME (14 Dec 2026)
//   Console commands are now confirmed in the game state before they count (see M2EX-NOTES.md, section 4).
//
// CHANGE THESE FOR YOUR MOD
//   Event list (counter, year, condition), the order faction name, Kulm-style town grant rule.
//   Data tables marked TEMPLATE-DATA were cut to two example entries; DLVA names in them are examples only.
//   Rename the dlva_ prefix, log prefix, console names (::dlva_*) and ::persistent namespace to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  FactionTurnStart, turnChanged
//
// M2EX API USED
//   .changeOwner, .faction, .factionCount, .isPlayerControlled, .region, .regionCount, .religionId,
//   .religionName, .runConsoleCommand, .runScriptCommand, .settlement, .settlementAt, .settlementCount,
//   .showHistoricEvent, .spawnArmy, .stratText, .turnNumber, ::Campaign.current().turnNumber,
//   ::events.on, ::game.faction, ::game.factionCount, ::game.religionName, ::game.runConsoleCommand,
//   ::game.runScriptCommand, ::game.showHistoricEvent, ::game.stratText, ::game.turnNumber,
//   ::persistent.dlvaOrders, ::stratMap.region, ::stratMap.regionCount, ::units.indexOf
//
// DEPENDS ON / SHARES:  ::dlvaOrdersVolatile, ::persistent.dlvaOrders
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Orders - founding, dissolution and emergence events for the military
// orders. M2EX squi module: lives in <game>\script\modules\ next to faith_leaders_and_holy_wars.
//
// Every event fires once, on a date AND a condition, and sets an event counter
// that export_descr_buildings reads (chapter houses, recruit pools):
//   dlva_teutonic_hospital   1190+, a Catholic faction holds Acre
//   dlva_teutonic_founded    1198+, after the hospital: Teutonic chapter houses open
//   dlva_sword_brethren      1202+, a Catholic faction holds a Livonian town
//   dlva_teutonic_emerged    1226+, Kulm grant: the Teutonic Order faction takes a
//                            Catholic AI border town next to pagan Prussia
//   dlva_livonian_branch     1237+, Sword Brethren merge into the Teutonic Order
//   dlva_levant_lost         1250+, no Catholic faction holds a Levant city
//   tokus_end_knights_templar 1307+, France arrests the Templars (the counter the
//                            Templar recruit pools already check)
//   dlva_nizari_end          1256+, a Tengri or Mongol faction takes Qazvin
// Probe: sq ::dlva_orders_probe()   Force a turn: sq ::dlva_orders_force_turn()
// Test the Kulm grant on a throwaway save: sq ::dlva_orders_test_emerge()
// Log lines start with "[ORDERS]". Save state: ::persistent.dlvaOrders.
// ============================================================================

local P = "[ORDERS] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }

// ---------------------------------------------------------------- settings
local START_YEAR = 1180
local TURNS_PER_YEAR = 4                      // descr_strat timescale 0.25
local ACRE = ["Acre_Province"]
local LIVONIA = ["Region_269_province", "Region_316_province", "Tartu_Province"]   // Koknese, Tervete, Tartu
local PRUSSIA = ["Gepidae_Kome_Province"]                                            // Tvangste
local KULM_HOSTS = ["Bydgoszcz_Province", "Danzig_Province", "Calisia_Province", "Konigsberg_Province"]  // Bydgoszcz, Gdansk, Plock, Wizna
local LEVANT = ["Acre_Province", "Jerusalem_Province", "Tripolis_Syria_Province", "Tartus_Province", "Antioch_Province"]
local ALAMUT = ["Qazvin_Province"]
local TEUTONIC = "teutonic_order"
local KULM_GARRISON = [["Ritterbruder", 2], ["Halbbruder", 3], ["Dismounted Halbbruder", 2]]
local LEADER = ["Hermann", "Balk", 40]     // first Landmeister of Prussia
local LEADER_UNIT = "Ritterbruder"
local TEMPLAR_TREASURE = 8000                // to France: the debts Philip IV wiped out
local GIVE_UP_YEAR = 1260                     // the Kulm grant stops being tried

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaOrders" in ::persistent)) ::persistent.dlvaOrders <- { done = {}, lastTurn = -1, news = [] }
        local s = ::persistent.dlvaOrders
        if (!("done" in s)) s.done <- {}
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) { log("persistent unavailable: " + e) }
    if (!("dlvaOrdersVolatile" in getroottable())) ::dlvaOrdersVolatile <- { done = {}, lastTurn = -1, news = [] }
    return ::dlvaOrdersVolatile
}

// ---------------------------------------------------------------- game access
local function turnNow() {
    try { return ::game.turnNumber() } catch (e) {}
    try { return ::Campaign.current().turnNumber } catch (e) {}
    return 0
}
local function yearNow() { return START_YEAR + ((turnNow() + 2) / TURNS_PER_YEAR) }
local function factions() {
    local out = []
    try {
        local n = ::game.factionCount()
        for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null) out.append(f) }
    } catch (e) {}
    return out
}
local function fname(f) { try { return f.name } catch (e) { return null } }
local function alive(f) {
    if (f == null) return false
    try { if (!f.valid) return false } catch (e) {}
    try { if (f.isDead) return false } catch (e) {}
    try { return f.settlementCount > 0 } catch (e) {}
    return true
}
local function isPlayer(f) { try { return f.isPlayerControlled == 1 || f.isPlayerControlled == true } catch (e) { return false } }
local function faithOf(f) {
    if (f == null) return null
    try { local n = ::game.religionName(f.religionId); if (n != null && n != "") return n.tostring().tolower() } catch (e) {}
    try { local n = f.religionName; if (n != null) return n.tostring().tolower() } catch (e) {}
    try { return ::campaign.religionName(f.religion).tostring().tolower() } catch (e) {}
    return null
}
local function factionByName(name) {
    foreach (f in factions()) if (fname(f) == name) return f
    return null
}
local cache = { region = null }
local function regionByName(name) {
    if (cache.region == null) {
        cache.region = {}
        try {
            local n = ::stratMap.regionCount()
            for (local i = 0; i < n; i++) {
                local r = ::stratMap.region(i)
                if (r == null) continue
                try { cache.region[r.name] <- i } catch (e) {}
            }
        } catch (e) { log("region scan failed: " + e) }
    }
    if (!(name in cache.region)) return null
    try { return ::stratMap.region(cache.region[name]) } catch (e) { return null }
}
local function regionSettlement(r) {
    if (r == null) return null
    try { return r.settlement } catch (e) {}
    try { return r.settlementAt(0) } catch (e) {}
    return null
}
local function regionOwner(name) {
    local r = regionByName(name), st = regionSettlement(r)
    if (st != null) try { return st.owner } catch (e) {}
    try { return r.faction } catch (e) {}
    return null
}
local function regionLabel(name) {
    local st = regionSettlement(regionByName(name))
    if (st != null) {
        try { local t = ::game.stratText(st.name); if (t != null && t != "") return t } catch (e) {}
        try { return st.name } catch (e) {}
    }
    return name
}
local function atWar(a, b) {
    try { local d = ::Campaign.current().diplomacyWith(a.id, b.id); if (d != null) return d.state == 600 } catch (e) {}
    try { local st = ::Campaign.current().diplomacyWith(a, b); return st.stance == 2 || st.isAtWar } catch (e) {}
    return false
}
// runConsoleCommand returns the console's text, not a boolean: log it and let confirm() read the game state.
local function console(verb, rest, confirm = null) {
    local ran = false
    try {
        local said = ::game.runConsoleCommand(verb, rest); ran = true
        if (said != null && said != "") log(verb + " " + rest + ": " + said)
    } catch (e) {}
    if (ran && (confirm == null || confirm())) return true
    try { ran = ::game.runScriptCommand("console_command", verb + " " + rest) == true } catch (e) { ran = false }
    if (ran && (confirm == null || confirm())) return true
    log(verb + " " + rest + " did not take effect")
    return false
}
local function script(cmd, rest) { try { if (::game.runScriptCommand(cmd, rest) != false) return true; log(cmd + " refused: " + rest) } catch (e) { log(cmd + " failed: " + e) } return false }
local function setCounter(name, v) { script("set_event_counter", name + " " + v) }
local function heldBy(regions, test) {
    foreach (r in regions) { local o = regionOwner(r); if (o != null && test(o)) return r }
    return null
}
local function catholic(f) { return faithOf(f) == "catholic" }
local function news(text) {
    local s = store(); s.news.insert(0, S(yearNow()) + ": " + text)
    while (s.news.len() > 30) s.news.pop()
    log(text)
    try { if ("showHistoricEvent" in ::game) ::game.showHistoricEvent("points", "The Military Orders", text) } catch (e) { log("popup failed: " + e) }
}
local function fire(key, counter, text) {
    local s = store()
    if (key in s.done) return false
    s.done[key] <- yearNow()
    if (counter != null) setCounter(counter, 1)
    news(text)
    return true
}
local function done(key) { return key in store().done }

// ---------------------------------------------------------------- Kulm grant
// The order takes a Catholic AI town on the Prussian border (Konrad of Masovia's
// grant of Kulm, 1226-1230). A player's town is never taken: the grant waits for
// an AI host, and gives up in GIVE_UP_YEAR.
local function grantKulm(force) {
    local t = factionByName(TEUTONIC)
    if (t == null) { log("no faction " + TEUTONIC); return false }
    if (alive(t) && !force) return false
    local host = null
    foreach (r in KULM_HOSTS) {
        local o = regionOwner(r)
        if (o != null && catholic(o) && !isPlayer(o) && fname(o) != TEUTONIC) { host = r; break }
    }
    if (host == null) { log("Kulm grant: no Catholic AI host yet"); return false }
    local st = regionSettlement(regionByName(host)), giver = regionOwner(host)
    local sname = null
    try { sname = st.name } catch (e) {}
    local moved = false
    try { moved = st.changeOwner(t, true) != false } catch (e) { log("changeOwner failed: " + e) }
    if (!moved && sname != null) moved = console("give_settlement", TEUTONIC + " " + sname, @() fname(regionOwner(host)) == TEUTONIC)
    if (!moved) return false
    if (sname != null) foreach (u in KULM_GARRISON) console("create_unit", sname + " \"" + u[0] + "\" " + u[1])
    // a leader: the faction wakes with no characters, so give it its first Landmeister (Hermann Balk, 1230)
    local sx = null, sy = null
    try { sx = st.tileX; sy = st.tileY } catch (e) {}
    local unit = -1
    try { unit = ::units.indexOf(LEADER_UNIT) } catch (e) {}
    local ctype = null
    try { ctype = ::Enum.CharacterType.namedCharacter } catch (e) {}
    if (sx != null && ctype != null) {
        local led = false
        foreach (d in [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]) {
            try { if (t.spawnArmy(LEADER[0], LEADER[1], ctype, "dlva_teutonic_leader", "", sx + d[0], sy + d[1], LEADER[2], true, 0, unit, 1, 0, 0, -1) != null) { led = true; break } } catch (e) { log("spawnArmy failed: " + e) }
        }
        log("Kulm grant: leader " + (led ? "spawned" : "NOT spawned"))
    }
    local prus = regionOwner(PRUSSIA[0])
    if (prus != null && !catholic(prus)) console("diplomatic_stance", TEUTONIC + " " + fname(prus) + " war", @() atWar(t, prus))
    if (giver != null) console("diplomatic_stance", TEUTONIC + " " + fname(giver) + " alliance")
    log("Kulm grant: " + host + " from " + S(fname(giver)) + " alive now " + S(alive(t)))
    return true
}

// ---------------------------------------------------------------- events
local function tick() {
    local y = yearNow()

    // Teutonic Order: hospital at Acre (1190), military order (1198)
    if (y >= 1190 && !done("hospital") && heldBy(ACRE, catholic) != null)
        fire("hospital", "dlva_teutonic_hospital", "German crusaders found the Hospital of Saint Mary of the Germans at " + regionLabel(ACRE[0]) + ".")
    if (y >= 1198 && done("hospital") && !done("teutonic"))
        fire("teutonic", "dlva_teutonic_founded", "The German hospital at Acre becomes a military order: the Teutonic Knights.")

    // Sword Brethren at Riga (1202)
    if (y >= 1202 && !done("sword") && heldBy(LIVONIA, catholic) != null)
        fire("sword", "dlva_sword_brethren", "Bishop Albert founds the Livonian Brothers of the Sword to hold the Daugava.")

    // Kulm grant (1226-1230), while Prussia is still pagan
    if (y >= 1226 && y < GIVE_UP_YEAR && done("teutonic") && !done("kulm")) {
        local prus = regionOwner(PRUSSIA[0])
        if (prus != null && !catholic(prus) && grantKulm(false))
            fire("kulm", "dlva_teutonic_emerged", "The Golden Bull of Rimini: the Teutonic Order receives Kulm and turns on pagan Prussia.")
    }

    // Livonian merger (1237): the Sword Brethren become the Teutonic Order's Livonian branch
    if (y >= 1237 && done("sword") && !done("livonian") && alive(factionByName(TEUTONIC))) {
        if (fire("livonian", "dlva_livonian_branch", "After Saule the Sword Brethren join the Teutonic Order as its Livonian branch."))
            setCounter("dlva_sword_brethren", 0)
    }

    // Fall of Acre: no Catholic Levant city left (1250 or later)
    if (y >= 1250 && !done("levant") && heldBy(LEVANT, catholic) == null)
        fire("levant", "dlva_levant_lost", "The last crusader cities have fallen. The orders take their houses west.")

    // Arrest of the Templars (1307)
    if (y >= 1307 && !done("templars")) {
        local fr = factionByName("france")
        if (fr != null && alive(fr) && catholic(fr)) {
            if (fire("templars", "tokus_end_knights_templar", "Friday the 13th: King Philip of France has the Templars arrested. The Pope dissolves the order."))
{
                local before = null
                try { before = fr.money } catch (e) {}
                if (!console("add_money", "france " + TEMPLAR_TREASURE, @() before == null || fr.money != before)) try { fr.money = before + TEMPLAR_TREASURE } catch (e) { log("money failed: " + e) }
            }
        }
    }

    // Nizari Alamut falls to the Mongols (1256)
    if (y >= 1256 && !done("nizari")) {
        local o = regionOwner(ALAMUT[0]), f = faithOf(o)
        if (o != null && (f == "tengriism" || fname(o) == "mongols"))
            fire("nizari", "dlva_nizari_end", "Alamut falls to the Mongols. The Nizari fortresses of Persia are gone.")
    }
}

local function onTurn() {
    local s = store(), t = turnNow()
    if (s.lastTurn == t) return
    s.lastTurn = t
    cache.region = null
    try { tick() } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())

// ---------------------------------------------------------------- console helpers
function dlva_orders_probe() {
    log("turn " + S(turnNow()) + " year " + S(yearNow()) + " done " + S(store().done.len()))
    foreach (k, v in store().done) log("  fired " + k + " in " + S(v))
    foreach (list in [ACRE, LIVONIA, PRUSSIA, KULM_HOSTS, LEVANT, ALAMUT])
        foreach (r in list) { local o = regionOwner(r); log("  " + r + " -> " + (regionByName(r) == null ? "REGION NOT FOUND" : regionLabel(r) + " " + S(fname(o)) + " (" + S(faithOf(o)) + ")")) }
    local t = factionByName(TEUTONIC)
    log("  " + TEUTONIC + " found " + S(t != null) + " alive " + S(alive(t)))
    return "see system.log.txt"
}
function dlva_orders_force_turn() { store().lastTurn = -1; onTurn() }
function dlva_orders_test_emerge() { local ok = grantKulm(true); return ok ? "granted, check the map and system.log.txt" : "no grant, see system.log.txt" }
log("loaded")
