// ############################################################################
// TEMPLATE: reformation_and_missions.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: faith
//
// WHAT IT DOES
//   A dated religious movement (Reformation-style) spreading through a zone once a technology is held,
//   AI adoption via set_religion, and colonial missions shifting held regions toward the owner's faith
//   up to a cap.
//
// NOT YET TESTED IN GAME (14 Dec 2026)
//   A refused script command is now logged and no longer counts as done.
//
// CHANGE THESE FOR YOUR MOD
//   Zone region lists, start year, turns, caps. Reads ::persistent.dlvaTech from technology_spread.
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
//   .cultureName, .faction, .factionCount, .isPlayerControlled, .region, .regionCount, .religionId,
//   .religionName, .runScriptCommand, .setReligion, .settlement, .settlementAt, .settlementCount,
//   .showHistoricEvent, .turnNumber, ::Campaign.current().turnNumber, ::events.on, ::game.cultureName,
//   ::game.faction, ::game.factionCount, ::game.religionName, ::game.runScriptCommand,
//   ::game.showHistoricEvent, ::game.turnNumber, ::persistent.dlvaMissions, ::persistent.dlvaTech,
//   ::stratMap.region, ::stratMap.regionCount
//
// DEPENDS ON / SHARES:  ::dlvaMissionsVolatile, ::persistent.dlvaMissions, ::persistent.dlvaTech
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Missions - the Reformation and colonial missions. M2EX squi module next
// to faith_leaders_and_holy_wars and technology_spread (it reads ::persistent.dlvaTech for the press).
//
// Reformation: once, from 1515, when a Catholic northern_european or
//   eastern_european faction holds tech_movable_type_press. For REFORM_TURNS
//   turns, Catholic regions of the Protestant zone (German, Czech, English,
//   Norse, Sami, Finnic and Baltic regional cultures) whose owner has the press
//   shift toward Protestantism. An AI Catholic faction whose own regions turn
//   mostly Protestant adopts it (set_religion); a player is told and can do so
//   with sq ::dlva_missions_convert().
// Colonial missions: an American region (by regional culture) held for
//   MISSION_TURNS turns by a faction of another faith shifts toward the owner's
//   faith each turn up to MISSION_CAP; past SYNCRETIC_AT it is marked syncretic
//   in script state (region counters do not exist).
// Probe: sq ::dlva_missions_probe()   Force a turn: sq ::dlva_missions_force_turn()
// Log lines start with "[MISSIONS]". Save state: ::persistent.dlvaMissions.
// Region lists are generated from regional-cultures-1180.csv by build_missions_stage.py.
// ============================================================================

local P = "[MISSIONS] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }

local START_YEAR = 1180
local TURNS_PER_YEAR = 4
local REFORM_YEAR = 1515
local REFORM_TURNS = 160          // 40 years of spread
local REFORM_STEP = 0.02          // Protestant share added per turn
local REFORM_CAP = 0.65
local REFORM_CAP_PROTESTANT_OWNER = 0.9
local CONVERT_AT = 0.5            // faction adopts Protestantism past this average share
local MISSION_TURNS = 10
local MISSION_STEP = 0.015
local MISSION_CAP = 0.7
local SYNCRETIC_AT = 0.3
local PRESS = "tech_movable_type_press"
local REFORM_CULTURES = ["northern_european", "eastern_european"]
local PROTESTANT_ZONE = [ "Agder_Province", "Aregelia_Province", /* TEMPLATE-DATA: 91 more removed */ ]
local AMERICAS = [ "Abaco_Lu_province", "Acoma_Bikeyand_province", /* TEMPLATE-DATA: 304 more removed */ ]

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaMissions" in ::persistent)) ::persistent.dlvaMissions <- { reform = null, held = {}, syncretic = {}, lastTurn = -1, news = [] }
        local s = ::persistent.dlvaMissions
        foreach (k in ["held", "syncretic"]) if (!(k in s)) s[k] <- {}
        if (!("reform" in s)) s.reform <- null
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) { log("persistent unavailable: " + e) }
    if (!("dlvaMissionsVolatile" in getroottable())) ::dlvaMissionsVolatile <- { reform = null, held = {}, syncretic = {}, lastTurn = -1, news = [] }
    return ::dlvaMissionsVolatile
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
local function faithId(f) { try { return f.religionId } catch (e) { return null } }
local function cultureOf(f) {
    try { local c = ::game.cultureName(f.cultureId); if (c != null && c != "") return c.tostring().tolower() } catch (e) {}
    try { local c = f.cultureName; if (c != null) return c.tostring().tolower() } catch (e) {}
    try { return ::game.cultureName(f.culture).tostring().tolower() } catch (e) {}
    return null
}
local function factionByName(name) {
    foreach (f in factions()) if (fname(f) == name) return f
    return null
}
local cache = { region = null, relId = {} }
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
local function ownerOf(st) { try { return st.owner } catch (e) { return null } }
local function religionId(name) {
    if (name in cache.relId) return cache.relId[name]
    for (local i = 0; i < 32; i++) {
        local n = null
        try { n = ::campaign.religionName(i) } catch (e) {}
        if (n == null) try { n = ::game.religionName(i) } catch (e) {}
        if (n == null) break
        if (n.tostring().tolower() == name) { cache.relId[name] <- i; return i }
    }
    cache.relId[name] <- null
    return null
}
// share of one religion in a settlement's region, 0..1 (null if the engine refuses every form)
local function shareOf(st, rid) {
    try { return st.religion(rid).tofloat() } catch (e) {}
    try { return st.religionShare(rid).tofloat() } catch (e) {}
    try { return st.getReligion(rid).tofloat() } catch (e) {}
    return null
}
local API = { setForm = null }
local function trySet(form, st, rid, x) {
    if (form == 0) st.setReligion(rid, x)
    else if (form == 1) st.setReligionShare(rid, x)
    else st.region.setReligion(rid, x)
}
local function setShare(st, rid, v) {
    local x = v < 0.0 ? 0.0 : (v > 1.0 ? 1.0 : v)
    if (API.setForm != null) { try { trySet(API.setForm, st, rid, x); return true } catch (e) { log("set share failed: " + e); return false } }
    for (local form = 0; form < 3; form++) { try { trySet(form, st, rid, x); API.setForm = form; log("religion share setter: form " + form); return true } catch (e) {} }
    log("no religion share setter accepted")
    return false
}
local function script(cmd, rest) { try { if (::game.runScriptCommand(cmd, rest) != false) return true; log(cmd + " refused: " + rest) } catch (e) { log(cmd + " failed: " + e) } return false }
local function techHas(fn, tid) {
    try { local h = ::persistent.dlvaTech.has; return (fn in h) && (tid in h[fn]) } catch (e) {}
    return false
}
local function news(text) {
    local s = store(); s.news.insert(0, S(yearNow()) + ": " + text)
    while (s.news.len() > 30) s.news.pop()
    log(text)
    try { if ("showHistoricEvent" in ::game) ::game.showHistoricEvent("points", "Faith and Mission", text) } catch (e) { log("popup failed: " + e) }
}

// ---------------------------------------------------------------- Reformation
local function reformStart() {
    local s = store()
    if (s.reform != null || yearNow() < REFORM_YEAR) return
    local first = null, hre = null
    foreach (f in factions()) {
        if (!alive(f) || faithOf(f) != "catholic" || !techHas(fname(f), PRESS)) continue
        local c = cultureOf(f), ok = false
        foreach (rc in REFORM_CULTURES) if (rc == c) ok = true
        if (!ok) continue
        if (first == null) first = f
        if (fname(f) == "holy_roman_empire") hre = f
    }
    local o = hre != null ? hre : first
    if (o == null) return
    s.reform = { start = turnNow(), origin = fname(o) }
    news(hre != null ? "A monk at Wittenberg posts ninety-five theses. The printing presses carry them across the Empire: the Reformation has begun."
                     : "Printed pamphlets attacking Rome spread through the lands of the " + S(fname(o)) + ": the Reformation has begun.")
}
local function reformTick() {
    local s = store()
    if (s.reform == null || turnNow() - s.reform.start > REFORM_TURNS) return
    local prot = religionId("protestant"), cath = religionId("catholic")
    if (prot == null || cath == null) { log("protestant or catholic religion id not found"); return }
    local byFaction = {}
    foreach (rn in PROTESTANT_ZONE) {
        local st = regionSettlement(regionByName(rn)), o = ownerOf(st)
        if (st == null || o == null) continue
        local fn = fname(o), pr = shareOf(st, prot)
        if (pr == null) continue
        local fa = faithOf(o)
        if ((fa == "catholic" || fa == "protestant") && techHas(fn, PRESS)) {
            local cap = fa == "protestant" ? REFORM_CAP_PROTESTANT_OWNER : REFORM_CAP
            if (pr < cap) { setShare(st, prot, pr + REFORM_STEP); pr += REFORM_STEP }
        }
        if (!(fn in byFaction)) byFaction[fn] <- [0.0, 0]
        byFaction[fn][0] += pr; byFaction[fn][1] += 1
    }
    foreach (fn, v in byFaction) {
        local f = factionByName(fn)
        if (f == null || faithOf(f) != "catholic" || v[1] == 0 || v[0] / v[1] < CONVERT_AT) continue
        if (isPlayer(f)) {
            if (!(("told_" + fn) in s.held)) { s.held["told_" + fn] <- 1; news("Most of your people now follow the reformed faith. To adopt it, type sq ::dlva_missions_convert() in the console.") }
        } else if (script("set_religion", fn + " protestant")) news("The " + fn + " break with Rome and adopt the reformed faith.")
    }
}

// ---------------------------------------------------------------- colonial missions
local function missionTick() {
    local s = store(), t = turnNow()
    foreach (rn in AMERICAS) {
        local st = regionSettlement(regionByName(rn)), o = ownerOf(st)
        if (st == null || o == null) continue
        local fn = fname(o), key = rn
        if (!(key in s.held) || s.held[key][0] != fn) { s.held[key] <- [fn, t]; continue }
        if (t - s.held[key][1] < MISSION_TURNS) continue
        local rid = faithId(o)
        if (rid == null) continue
        local sh = shareOf(st, rid)
        if (sh == null || sh >= MISSION_CAP) continue
        setShare(st, rid, sh + MISSION_STEP)
        if (sh + MISSION_STEP >= SYNCRETIC_AT && !(rn in s.syncretic)) {
            s.syncretic[rn] <- [fn, faithOf(o), yearNow()]
            log(rn + " syncretic: " + S(faithOf(o)) + " under " + fn)
        }
    }
}

local function onTurn() {
    local s = store(), t = turnNow()
    if (s.lastTurn == t) return
    s.lastTurn = t
    cache.region = null
    try { reformStart(); reformTick(); missionTick() } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())

// ---------------------------------------------------------------- console helpers
function dlva_missions_probe() {
    log("turn " + S(turnNow()) + " year " + S(yearNow()) + " zone " + PROTESTANT_ZONE.len() + " americas " + AMERICAS.len())
    local prot = religionId("protestant"), cath = religionId("catholic")
    log("religion ids: protestant " + S(prot) + " catholic " + S(cath))
    local rn = PROTESTANT_ZONE.len() > 0 ? PROTESTANT_ZONE[0] : null
    local st = rn == null ? null : regionSettlement(regionByName(rn))
    log("sample " + S(rn) + " found " + S(st != null) + " catholic share " + S(st == null ? null : shareOf(st, cath)) + " protestant share " + S(st == null ? null : shareOf(st, prot)))
    log("reform " + S(store().reform == null ? "not started" : store().reform.origin) + ", syncretic regions " + store().syncretic.len())
    return "see system.log.txt"
}
function dlva_missions_force_turn() { store().lastTurn = -1; onTurn() }
function dlva_missions_convert() {
    local me = null
    foreach (f in factions()) if (isPlayer(f)) { me = f; break }
    if (me == null) return "no player faction"
    return script("set_religion", fname(me) + " protestant") ? "converted" : "failed, see log"
}
log("loaded")
