// ============================================================================
// DLVA Realm - the Bulgarian Brigade (DLV BB 4.36) campaign systems DLVA missed,
// rebuilt on M2EX. M2EX squi module: lives in <game>\script\modules\.
//
// Economy (player):  settlement and field costs, inflation (50k / 100k), an economy
//                    score (-5 depression .. +5 boom) moved by sector events that
//                    switch the EDB tokus_*_event_* counters, investments (10,000 a
//                    share, interest 0-20% by the economy, 5-10% total-loss risk),
//                    loans (10,000, same rates, 10% fee to repay), capital-move fee.
// State (player):    government and military points from what the realm does,
//                    levels at 100 / 300 / 600 / 1000. Levels drive DLV's existing
//                    building gates (gov_level_1..4, mil_level_1..4) for the player;
//                    AI turns see every gate open. Defence spending 1-5 drives the
//                    dlva_defense_N counters (wall and castle free upkeep and
//                    recruitment slots) and costs money each turn.
// War:               unit limit by realm size (recruit pools freeze when over),
//                    excommunicated Catholics lose military-order troops, crusade
//                    mercenaries disband 4 turns after the crusade, rebels besiege
//                    unhappy player towns, homeland and capital militia on siege.
// World:             the Black Death (1346-1349) and 32 turns of turmoil, trusted
//                    allies share sight of their towns, AI money relief every 10 years.
//
// Screen: "Realm" button under "Technology", or sq ::dlva_realm_toggle().
// Probe: sq ::dlva_realm_probe()   Force a turn: sq ::dlva_realm_force_turn()
// Log lines start with "[REALM]". Save state: ::persistent.dlvaRealm.
// ============================================================================

local P = "[REALM] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "null" : v.tostring() } catch (e) { return "?" } }
// random numbers: Quirrel keeps rand in the "math" module (no root ::rand on this build); fall back to a small LCG
local RNG = { f = null, seed = 12345 }
try { RNG.f = require("math").rand } catch (e) {}
local function RAND() {
    if (RNG.f != null) try { return RNG.f() } catch (e) {}
    try { return RAND() } catch (e) {}
    RNG.seed = (RNG.seed * 1103515245 + 12345) & 0x7FFFFFFF
    return RNG.seed >> 8
}

// ---------------------------------------------------------------- settings
local CFG = {
    gateTiers = true,                 // levels gate DLV's tier counters for the player (BB style)
    levels = [100, 300, 600, 1000],
    seedPerSettlement = 25, seedCap = 290,
    settlementCost = [0, 100, 200, 500, 1000, 2000],   // by settlement level 0 village .. 5 huge
    armyEnemyLands = 500, armyBesieging = 1000, armyBesiegingEnemy = 2000,
    spyCost = 500, envoyCost = 300,
    inflationHigh = 50000, inflationExtreme = 100000,
    share = 10000, shareFee = 1000, maxShares = 10,
    loan = 10000, loanFee = 1000, maxLoans = 10,
    capitalMoveFee = 10000,
    sectorTurns = 6, roadTurns = 4,
    capacityMargin = 10,
    rebelOrder = 70, rebelChance = 25, rebelCooldown = 12,
    militiaCooldown = 10,
    crusadeMercTurns = 4,
    turmoilTurns = 32,
    aiReliefEvery = 40, aiReliefBelow = 20000, aiReliefPerSettlement = 4000, aiReliefCap = 40000,
    slaveRelief = 10000
}
local SECTORS = [
    { id = "agri",    label = "Agriculture", chains = ["hinterland_farms"], p = 5,  turns = 6, fee = 0,    pos = "tokus_positive_event_agriculture", neg = "tokus_negative_event_agriculture" },
    { id = "trade",   label = "Markets",     chains = ["market"], p = 10, turns = 6, fee = 1000, pos = "tokus_positive_event_market", neg = "tokus_negative_event_market" },
    { id = "harbour", label = "Harbours",    chains = ["port", "castle_port"], p = 10, turns = 6, fee = 1000, pos = "tokus_positive_event_harbour", neg = "tokus_negative_event_harbour" },
    { id = "mines",   label = "Mines",       chains = ["hinterland_mines", "hinterland_castle_mines"], p = 10, turns = 6, fee = 1000, pos = "tokus_positive_event_mines", neg = "tokus_negative_event_mines" },
    { id = "roads",   label = "Roads",       chains = ["hinterland_roads", "hinterland_castle_roads"], p = 10, turns = 4, fee = 0, pos = null, neg = "tokus_negative_event_roads" }
]
local LOAN_CHAINS = ["bank", "guild_merchants_guild", "guild_templars_chapter_house"]
local ORDER_UNITS = {}
foreach (n in ["Knights Templar", "Knights Hospitaller", "Teutonic Knights", "Knights of Santiago", "Dismounted Crusader Knights",
    "Dismounted Knights Templar", "Dismounted Knights Hospitaller", "Dismounted Teutonic Knights", "Dismounted Knights of Santiago",
    "Dismounted Ritterbruder", "Ritterbruder", "Halbbruder", "Dismounted Halbbruder", "Canons of the Holy Sepulcher", "Templar Sergeant",
    "DLVA leon Knights of Santiago"]) ORDER_UNITS[n] <- true
local ORDER_FACTIONS = { teutonic_order = true }
local REBEL_NAMES = ["Rhesus", "Spartacus", "Satres", "Skilas", "Sautes", "Primus", "Secundus", "Pontius"]
local NEW_WORLD = { mesoamerican = true, nativeindian = true }
local ECON_NAMES = { [-5] = "Depression", [-4] = "Deep slump", [-3] = "Slump", [-2] = "Weak", [-1] = "Sluggish", [0] = "Steady",
    [1] = "Healthy", [2] = "Growing", [3] = "Thriving", [4] = "Boom", [5] = "Overheating boom" }

// ---------------------------------------------------------------- state
local function store() {
    local s = null
    try {
        if (!("dlvaRealm" in ::persistent)) ::persistent.dlvaRealm <- {}
        s = ::persistent.dlvaRealm
    } catch (e) {
        if (!("dlvaRealmVolatile" in getroottable())) ::dlvaRealmVolatile <- {}
        s = ::dlvaRealmVolatile
    }
    local def = { init = false, lastTurn = -1, gov = 0, mil = 0, govL = 0, milL = 0, econ = 0, sectors = {}, shares = 0, loans = 0,
        defence = 2, inflation = 1, margin = CFG.capacityMargin, lv = {}, bw = 0, bl = 0, bc = 0, cap = -1, owned = {},
        startOwner = {}, siegeCd = {}, rebelCd = {}, merc = {}, crusOn = false, crusEnd = -1, bdYear = 0, bdTurn = -1,
        turmoilEnd = -1, turmoilDone = false, bill = {}, news = [], capacity = 0, usage = 0, frozen = false }
    foreach (k, v in def) if (!(k in s)) s[k] <- v
    foreach (sc in SECTORS) if (!(sc.id in s.sectors)) s.sectors[sc.id] <- { st = 0, t = 0 }
    return s
}
local function news(text, popup = false, title = "The Realm") {
    local s = store()
    s.news.insert(0, text)
    while (s.news.len() > 40) s.news.pop()
    log(text)
    if (popup) try { ::game.showHistoricEvent("points", title, text) } catch (e) { log("popup failed: " + e) }
}

// ---------------------------------------------------------------- game access
local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local function turnNow() {
    try { return ::Campaign.current().turnNumber } catch (e) {}
    try { return ::game.turnNumber() } catch (e) {}
    return 0
}
local function yearNow() {
    try { return ::Campaign.current().year.tointeger() } catch (e) {}
    return 1180 + turnNow() / 4
}
local function factions() {
    local out = []
    try { local n = ::game.factionCount(); for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null) out.append(f) } } catch (e) {}
    return out
}
local function fname(f) { try { return f.name } catch (e) { return null } }
local function isPlayer(f) { try { return f.isPlayerControlled == 1 || f.isPlayerControlled == true } catch (e) { return false } }
local function playerFaction() {
    try { local f = ::game.localFaction(); if (f != null) return f } catch (e) {}
    foreach (f in factions()) if (isPlayer(f)) return f
    return null
}
local function alive(f) { try { return f.valid && f.status == 0 && f.settlementCount > 0 } catch (e) { return false } }
local function money(f) { try { return f.money } catch (e) { return 0 } }
local function addMoney(f, n) {
    if (n == 0 || f == null) return
    try { f.money = f.money + n; return } catch (e) {}
    try { ::game.runConsoleCommand("add_money", fname(f) + " " + n) } catch (e) { log("add_money failed: " + e) }
}
// Reads the live counter first, so a campaign_script write in between is never missed.
local function setCounter(name, v) {
    try { if (::game.eventCounter(name) == v) return } catch (e) {}
    local ok = false
    try { ok = ::game.setEventCounter(name, v) } catch (e) {}
    if (!ok) try { ok = ::game.runScriptCommand("set_event_counter", name + " " + v) } catch (e) {}
}
local function factionById(id) {
    foreach (f in factions()) try { if (f.id == id) return f } catch (e) {}
    return null
}
local function religionName(f) {
    try { return ::game.religionName(f.religionId).tolower() } catch (e) {}
    return ""
}
local function cultureName(f) { try { return ::game.cultureName(f.cultureId) } catch (e) { return "" } }
local function settlements(f) {
    local out = []
    try { for (local i = 0; i < f.settlementCount; i++) { local st = f.settlement(i); if (st != null) out.append(st) } } catch (e) {}
    return out
}
local function armies(f) {
    local out = []
    try { for (local i = 0; i < f.armyCount; i++) { local a = f.army(i); if (a != null) out.append(a) } } catch (e) {}
    return out
}
local function units(a) {
    local out = []
    try { for (local i = 0; i < a.unitCount; i++) { local u = a.unit(i); if (u != null) out.append(u) } } catch (e) {}
    return out
}
local function chainAny(st, chains) {
    foreach (c in chains) try { if (st.buildingOfChain(c) != null) return true } catch (e) {}
    return false
}
local function realmHas(f, chains) { foreach (st in settlements(f)) if (chainAny(st, chains)) return true; return false }
local function rnd(pct) { return (RAND() % 100) < pct }
local function stName(st) {
    try { local t = ::game.stratText(st.name); if (t != null && t != "") return t } catch (e) {}
    try { return st.displayName } catch (e) {}
    try { return st.name } catch (e) {}
    return "?"
}
local function enumv(group, name, fallback) { try { return ::Enum[group][name] } catch (e) { return fallback } }

// ---------------------------------------------------------------- unit points (BB UnitTrained table)
local function unitPoints(u) {
    try { if (u.general != null) return 0 } catch (e) {}
    local t = null; try { t = u.type } catch (e) {}
    if (t == null) return 1
    local cat = -1, cls = -1
    try { cat = t.category } catch (e) {}
    try { cls = t.unitClass } catch (e) {}
    local C = function(n, d) { return enumv("UnitClass", n, d) }
    if (cat == enumv("UnitCategory", "infantry", 0)) {
        if (cls == C("spearmen", 4) || cls == C("missile", 2)) return 1
        return 2
    }
    if (cat == enumv("UnitCategory", "cavalry", 1)) {
        if (cls == C("heavy", 0)) return 4
        if (cls == C("skirmish", 3)) return 3
        return 2
    }
    return 1
}
local function realmUsage(f) {
    local n = 0
    foreach (a in armies(f)) foreach (u in units(a)) n += unitPoints(u)
    return n
}
local function realmSize(f) {
    local n = 0
    foreach (st in settlements(f)) { local l = 0; try { l = st.level } catch (e) {} n += 5 * (l + 1) }
    return n
}
local function capacity(f) {
    local s = store(), size = realmSize(f)
    local c = size + s.margin
    c = c * (10 + (s.defence - 2)) / 10          // defence 1: -10%, 3: +10%, 4: +20%, 5: +30%
    if (s.turmoilEnd > turnNow()) c -= 10 * (1 + size / 100 < 5 ? 1 + size / 100 : 5)
    return c
}

// ---------------------------------------------------------------- government and military
local function level(points) { local l = 0; foreach (t in CFG.levels) if (points >= t) l++; return l }
local function applyGates(f) {
    local s = store()
    local player = isPlayer(f)
    for (local i = 1; i <= 4; i++) {
        setCounter("gov_level_" + i, (!CFG.gateTiers || !player || s.govL >= i) ? 1 : 0)
        setCounter("mil_level_" + i, (!CFG.gateTiers || !player || s.milL >= i) ? 1 : 0)
    }
    if (player) for (local d = 1; d <= 5; d++) setCounter("dlva_defense_" + d, s.defence == d ? 1 : 0)
}
local function addPoints(kind, n, why) {
    if (n == 0) return
    local s = store()
    if (kind == "gov") { s.gov += n; if (s.gov < 0) s.gov = 0 } else { s.mil += n; if (s.mil < 0) s.mil = 0 }
    if (why != null && n >= 5) log(kind + " +" + n + " " + why)
}
local function checkLevels(f) {
    local s = store()
    local gl = level(s.gov), ml = level(s.mil)
    if (gl > s.govL) { s.govL = gl; news("Government level " + gl + ": your administration earns new trust (" + s.gov + " points).", true, "Government advances") }
    if (ml > s.milL) { s.milL = ml; news("Military level " + ml + ": your captains have learned their trade (" + s.mil + " points).", true, "Military advances") }
    applyGates(f)
}

// Diffs since the realm's last turn: upgrades, buildings, captures, battles, destroyed foes, crusade targets.
local function scoreTurn(f) {
    local s = store(), lv = {}, owned = {}, bc = 0, captured = 0
    foreach (st in settlements(f)) {
        local rid = "r" + st.regionId, l = 0
        try { l = st.level } catch (e) {}
        try { bc += st.buildingCount } catch (e) {}
        lv[rid] <- l
        owned[rid] <- true
        if (rid in s.lv) { if (l > s.lv[rid]) addPoints("gov", 8 * (l - s.lv[rid]), "upgrade " + stName(st)) }
        else if (s.init) {
            captured++
            addPoints("mil", [1, 3, 4, 5, 6, 10][l < 6 ? l : 5], "took " + stName(st))
            addPoints("gov", 2, null)
            try {
                local prev = factionById(st.previousOwnerId)
                if (prev != null && !alive(prev) && fname(prev) != "slave") { addPoints("mil", 15, "destroyed " + fname(prev)); news("The last stronghold of " + S(prev.displayName) + " has fallen to us.") }
            } catch (e) {}
            try { if (st.takenByCrusade != null) addPoints("mil", 10, "crusade target") } catch (e) {}
        }
    }
    foreach (rid, v in s.owned) if (!(rid in owned)) addPoints("gov", -5, "lost " + rid)
    if (s.init && bc > s.bc) addPoints("gov", bc - s.bc < 5 ? bc - s.bc : 5, null)
    local bw = 0, bl = 0
    try { bw = f.battlesWon; bl = f.battlesLost } catch (e) {}
    if (s.init) { if (bw > s.bw) addPoints("mil", 3 * (bw - s.bw), "battles won"); if (bl > s.bl) addPoints("mil", bl - s.bl, null) }
    // governance: governors at work, low defence spending, a heavy treasury
    local gov = 0
    foreach (st in settlements(f)) try { if (st.governor != null) gov++ } catch (e) {}
    addPoints("gov", gov < 5 ? gov : 5, null)
    if (s.defence == 1) addPoints("gov", 3, null)
    local m = money(f)
    if (m >= CFG.inflationExtreme) addPoints("gov", 2, null); else if (m >= CFG.inflationHigh) addPoints("gov", 1, null)
    s.lv = lv; s.owned = owned; s.bc = bc; s.bw = bw; s.bl = bl
}

// ---------------------------------------------------------------- costs
local function fieldCost(f) {
    local total = 0, armiesOut = 0, agents = 0
    local T = function(n, d) { return enumv("CharacterType", n, d) }
    try {
        for (local i = 0; i < f.characterCount; i++) {
            local c = f.character(i)
            if (c == null) continue
            local ty = -1, enemy = false, besieging = false
            try { ty = c.typeId } catch (e) {}
            try { enemy = c.inEnemyTerritory } catch (e) {}
            if (ty == T("namedCharacter", 7) || ty == T("general", 6)) {
                local a = null; try { a = c.army } catch (e) {}
                if (a == null) continue
                try { besieging = a.besiegedSettlement != null || a.besiegedFort != null } catch (e) {}
                if (besieging) { total += enemy ? CFG.armyBesiegingEnemy : CFG.armyBesieging; armiesOut++ }
                else if (enemy) { total += CFG.armyEnemyLands; armiesOut++ }
            } else if (enemy) {
                if (ty == T("spy", 1) || ty == T("assassin", 2)) { total += CFG.spyCost; agents++ }
                else if (ty == T("diplomat", 3) || ty == T("priest", 9) || ty == T("princess", 5)) { total += CFG.envoyCost; agents++ }
            }
        }
    } catch (e) { log("field cost: " + e) }
    return [total, armiesOut, agents]
}
local function defenceCost(usage, lvl) {
    local over = usage > 50 ? usage - 50 : 0
    local c = over * (100 + 10 * (lvl - 1)) / 10 + 500 * (lvl - 1)
    return (c + 250) / 500 * 500
}
local function rate() { return (store().econ + 5) * 2 }   // percent per turn on a share or a loan

// ---------------------------------------------------------------- economy
local function sectorStep(f) {
    local s = store()
    foreach (sc in SECTORS) {
        local st = s.sectors[sc.id]
        if (st.st == 3) { st.st = 0; continue }                 // one quiet turn after an event
        if (st.st == 1 || st.st == 2) {
            st.t++
            if (st.t >= sc.turns) {
                s.econ += st.st == 1 ? 1 : -1
                if (sc.neg != null) setCounter(sc.neg, 0)
                if (sc.pos != null) setCounter(sc.pos, 0)
                news(sc.label + ": things are back to normal.")
                st.st = 3; st.t = 0
            }
            continue
        }
        if (!realmHas(f, sc.chains)) continue
        if (rnd(sc.p)) {
            st.st = 1; st.t = 0; s.econ--
            if (sc.neg != null) setCounter(sc.neg, 1)
            if (sc.fee > 0) addMoney(f, -sc.fee)
            news(sc.label + " are in crisis" + (sc.fee > 0 ? " (" + sc.fee + " florins lost)" : "") + ". Income from them falls for " + sc.turns + " turns.", true, sc.label + " in crisis")
        } else if (sc.pos != null && rnd(sc.p)) {
            st.st = 2; st.t = 0; s.econ++
            setCounter(sc.pos, 1)
            news(sc.label + " are flourishing. Income from them rises for " + sc.turns + " turns.", true, sc.label + " flourishing")
        }
    }
    if (s.econ > 5) s.econ = 5
    if (s.econ < -5) s.econ = -5
}
local function treasuryStep(f) {
    local s = store(), bill = {}
    local m = money(f)
    local inf = m >= CFG.inflationExtreme ? 3 : (m >= CFG.inflationHigh ? 2 : 1)
    if (inf != s.inflation) {
        if (inf == 1) news("Prices are stable again.", true, "No inflation")
        else if (inf == 2) news("Money floods the realm: high inflation doubles settlement and field costs. Bring the treasury under 50,000.", true, "High inflation")
        else news("Inflation is exploding: settlement and field costs triple. Bring the treasury under 100,000.", true, "Extreme inflation")
        s.inflation = inf
    }
    local sc = 0
    foreach (st in settlements(f)) { local l = 0; try { l = st.level } catch (e) {} sc += CFG.settlementCost[l < 6 ? l : 5] }
    local fc = fieldCost(f)
    s.usage = realmUsage(f)
    local dc = defenceCost(s.usage, s.defence)
    local interest = s.loans * CFG.loan * rate() / 100
    local returns = s.shares * CFG.share * rate() / 100
    bill.settlements <- sc * inf
    bill.field <- fc[0] * inf
    bill.armiesOut <- fc[1]
    bill.agentsOut <- fc[2]
    bill.defence <- dc
    bill.interest <- interest
    bill.returns <- returns
    bill.inflation <- inf
    bill.total <- returns - bill.settlements - bill.field - dc - interest
    addMoney(f, bill.total)
    s.bill = bill
    // total loss of the depot: 5%, 10% in a boom or a depression
    if (s.shares > 0 && rnd(s.econ >= 4 || s.econ <= -4 ? 10 : 5)) {
        news("Your banker has fled with the whole depot of " + (s.shares * CFG.share) + " florins.", true, "Total loss of your depot!")
        s.shares = 0
    }
}

// ---------------------------------------------------------------- unit limit
local function limitStep(f) {
    local s = store()
    s.capacity = capacity(f)
    if (s.usage == 0) s.usage = realmUsage(f)
    local over = s.usage > s.capacity
    if (over != s.frozen) news(over ? "The realm cannot support more troops: recruitment pools stop refilling until the army shrinks or the realm grows." : "The realm can support new troops again.", over, "Unit limit")
    s.frozen = over
    foreach (st in settlements(f)) try { st.recruitPoolFrozen = over } catch (e) {}
}

// ---------------------------------------------------------------- war
local function excommunicationStep(f) {
    local ex = false
    try { ex = f.isExcommunicated } catch (e) {}
    if (!ex || (fname(f) in ORDER_FACTIONS)) return
    local gone = 0
    foreach (a in armies(f)) foreach (u in units(a)) {
        local n = null; try { n = u.type.name } catch (e) {}
        if (n != null && (n in ORDER_UNITS)) { try { u.soldiers = 0; gone++ } catch (e) {} }
    }
    if (gone > 0 && isPlayer(f)) news("Excommunicated: " + gone + " units of the military orders have left your service.", true, "The orders leave you")
}
local function crusadeStep(f) {
    local s = store(), c = null
    try { c = ::Campaign.current().crusade } catch (e) {}
    if (c == null) return
    local on = false; try { on = c.target != null } catch (e) {}
    local fn = fname(f)
    if (on) {
        if (!(fn in s.merc)) s.merc[fn] <- []
        foreach (a in armies(f)) foreach (u in units(a)) {
            local m = false, cr = false, id = 0
            try { m = u.isMercenary; cr = u.isCrusading; id = u.id } catch (e) {}
            if (m && cr && id != 0 && s.merc[fn].indexof(id) == null) s.merc[fn].append(id)
        }
        return
    }
    if (!(fn in s.merc) || s.merc[fn].len() == 0) return
    if (s.crusEnd < 0 || turnNow() - s.crusEnd < CFG.crusadeMercTurns) return
    local ids = {}; foreach (i in s.merc[fn]) ids[i] <- true
    local gone = 0
    foreach (a in armies(f)) foreach (u in units(a)) {
        local id = 0; try { id = u.id } catch (e) {}
        if (id in ids) { try { u.soldiers = 0; gone++ } catch (e) {} }
    }
    s.merc[fn] = []
    if (gone > 0 && isPlayer(f)) news(gone + " crusade mercenaries have gone home now the crusade is over.", true, "Crusaders go home")
}
local function crusadeWatch() {
    local s = store(), c = null
    try { c = ::Campaign.current().crusade } catch (e) {}
    local on = false; try { on = c != null && c.target != null } catch (e) {}
    if (s.crusOn && !on) s.crusEnd = turnNow()
    s.crusOn = on
}
local function slave() { foreach (f in factions()) if (fname(f) == "slave") return f; return null }
local function garrisonTypes(st) {
    local out = []
    local a = null; try { a = st.army } catch (e) {}
    if (a != null) foreach (u in units(a)) { local n = null; try { if (u.general == null) n = u.type.name } catch (e) {} if (n != null && out.indexof(n) == null) out.append(n) }
    return out
}
local function rebelStep(f) {
    local s = store(), sl = slave(), t = turnNow()
    if (sl == null) return
    foreach (st in settlements(f)) {
        local lvl = 0, order = 100, sieged = 0
        try { lvl = st.level; order = st.publicOrderLastTurn; sieged = st.siegeCount } catch (e) { continue }
        if (lvl < 2 || order >= CFG.rebelOrder || sieged > 0) continue
        local key = "r" + st.regionId
        if ((key in s.rebelCd) && t - s.rebelCd[key] < CFG.rebelCooldown) continue
        if (!rnd(CFG.rebelChance)) continue
        local types = garrisonTypes(st)
        if (types.len() == 0) continue
        local x = st.tileX, y = st.tileY, army = null, sub = 0
        try { if (st.subFactionId >= 0) sub = st.subFactionId } catch (e) {}
        local idx = -1; try { idx = ::units.indexOf(types[0]) } catch (e) {}
        foreach (d in [[2, 0], [-2, 0], [0, 2], [0, -2], [2, 2], [-2, -2], [2, -2], [-2, 2], [1, 0], [0, 1]]) {
            if (army != null) break
            try { if (!::game.isTileFree(x + d[0], y + d[1])) continue } catch (e) {}
            try { army = sl.spawnArmy(REBEL_NAMES[RAND() % REBEL_NAMES.len()], "", enumv("CharacterType", "namedCharacter", 7), "", "", x + d[0], y + d[1], 30 + RAND() % 15, false, sub, idx, 3, 0, 0, -1) } catch (e) { log("rebel spawn: " + e) }
        }
        if (army == null) continue
        local n = 3 + lvl
        for (local i = 0; i < n; i++) try { army.createUnit(types[i % types.len()], 2 + RAND() % 2, 0, 0, -1) } catch (e) {}
        try { army.besiegeSettlement(st, false) } catch (e) { log("rebel siege: " + e) }
        s.rebelCd[key] <- t
        news("Discontent boils over: rebels rise and besiege " + stName(st) + ".", true, "Rebellion")
    }
}
local function militiaStep(f) {
    local s = store(), t = turnNow(), fn = fname(f)
    local cap = null; try { cap = f.capital } catch (e) {}
    foreach (st in settlements(f)) {
        local sieged = 0; try { sieged = st.siegeCount } catch (e) {}
        if (sieged <= 0) continue
        local key = "r" + st.regionId
        if ((key in s.siegeCd) && t - s.siegeCd[key] < CFG.militiaCooldown) continue
        local isCap = false; try { isCap = cap != null && cap.regionId == st.regionId } catch (e) {}
        local home = (key in s.startOwner) && s.startOwner[key] == fn
        if (!isCap && !home) continue
        local types = garrisonTypes(st)
        if (types.len() == 0) continue
        local a = null; try { a = st.army } catch (e) {}
        if (a == null) try { a = st.createGarrisonArmy() } catch (e) {}
        if (a == null) continue
        local n = isCap ? 6 : 4, made = 0
        for (local i = 0; i < n; i++) try { if (a.createUnit(types[i % types.len()], 2, 0, 0, -1) != null) made++ } catch (e) {}
        s.siegeCd[key] <- t
        if (made > 0 && isPlayer(f)) news("The people of " + stName(st) + " take up arms against the besiegers: " + made + " units of militia.", true, "The town rises")
    }
}

// ---------------------------------------------------------------- world
local function neighboursAtWar(a, b) {
    try { return ::Campaign.current().checkStance(enumv("DiplomaticRelation", "war", 4), a, b) } catch (e) {}
    return false
}
local function blackDeath() {
    local s = store(), y = yearNow(), t = turnNow()
    if (s.bdYear == 0) s.bdYear = 1346 + RAND() % 4
    if (s.bdTurn >= 0 || y < s.bdYear) return
    s.bdTurn = t
    s.turmoilEnd = t + CFG.turmoilTurns
    local hit = 0, all = factions()
    foreach (f in all) {
        if (!alive(f) || (cultureName(f) in NEW_WORLD)) continue
        foreach (st in settlements(f)) {
            local port = false; try { port = st.hasPort } catch (e) {}
            if (port && rnd(30)) try { st.plagued = true; hit++ } catch (e) {}
        }
    }
    // the end of days: neighbours turn on each other
    foreach (a in all) {
        if (!alive(a) || isPlayer(a) || (cultureName(a) in NEW_WORLD)) continue
        foreach (b in all) {
            if (a == b || !alive(b) || fname(b) == "slave") continue
            local nb = false; try { nb = a.isNeighbourFaction(b) } catch (e) {}
            if (!nb) continue
            try { local d = ::Campaign.current().diplomacyWith(a.id, b.id); if (d != null && d.standing > -0.4) d.standing = d.standing - 0.4 } catch (e) {}
        }
    }
    news("The Black Death has come: plague breaks out in " + hit + " ports. For eight years the realm can support fewer troops and old rivals turn on each other.", true, "The Black Death")
}
local function turmoilEnd() {
    local s = store()
    if (s.turmoilDone || s.turmoilEnd < 0 || turnNow() < s.turmoilEnd) return
    s.turmoilDone = true
    local all = factions(), made = 0
    foreach (a in all) {
        if (!alive(a) || isPlayer(a) || fname(a) == "slave") continue
        foreach (b in all) {
            if (a.id >= b.id || !alive(b) || isPlayer(b) || fname(b) == "slave") continue
            local nb = false; try { nb = a.isNeighbourFaction(b) } catch (e) {}
            if (!nb || !neighboursAtWar(a, b) || !rnd(50)) continue
            try { if (::Campaign.current().setStance(enumv("DiplomaticRelation", "peace", 1), a, b)) made++ } catch (e) {}
        }
    }
    news("The time of terror is over. Exhausted, " + made + " pairs of warring neighbours make peace.", true, "The End of Days are over!")
}
local function trustedAllies(me) {
    local c = campaign(), seen = 0
    if (c == null || me == null) return
    foreach (f in factions()) {
        if (f == me || !alive(f)) continue
        local allied = false, standing = 0.0
        try { allied = c.checkStance(enumv("DiplomaticRelation", "alliance", 0), f, me) } catch (e) {}
        if (!allied) continue
        try { standing = c.diplomacyWith(f.id, me.id).standing } catch (e) {}
        if (standing <= 0.4) continue
        foreach (st in settlements(f)) {
            local x = st.tileX, y = st.tileY
            for (local dx = -3; dx <= 3; dx++) for (local dy = -3; dy <= 3; dy++) try { me.revealTile(x + dx, y + dy) } catch (e) {}
            seen++
        }
    }
    store().allyTowns <- seen
}
local function aiRelief(f) {
    local t = turnNow()
    if (fname(f) == "slave") { if (money(f) < 0) addMoney(f, CFG.slaveRelief); return }
    if (t == 0 || t % CFG.aiReliefEvery != 0 || money(f) >= CFG.aiReliefBelow) return
    local g = CFG.aiReliefPerSettlement * f.settlementCount
    addMoney(f, g < CFG.aiReliefCap ? g : CFG.aiReliefCap)
}

// ---------------------------------------------------------------- turn
local function firstRun(me) {
    local s = store()
    foreach (f in factions()) foreach (st in settlements(f)) try { s.startOwner["r" + st.regionId] <- fname(f) } catch (e) {}
    local n = 0; try { n = me.settlementCount } catch (e) {}
    s.gov = n * CFG.seedPerSettlement < CFG.seedCap ? n * CFG.seedPerSettlement : CFG.seedCap
    s.mil = s.gov
    s.govL = level(s.gov); s.milL = level(s.mil)
    local use = realmUsage(me), size = realmSize(me)
    s.margin = use - size + CFG.capacityMargin > CFG.capacityMargin ? use - size + CFG.capacityMargin : CFG.capacityMargin
    try { s.cap = me.capital.regionId } catch (e) {}
    if (!("firstTurn" in s)) s.firstTurn <- turnNow()
    scoreTurn(me)
    s.init = true
    log("first run: " + n + " settlements, points " + s.gov + "/" + s.mil + ", units " + use + ", size " + size + ", margin " + s.margin)
}
local function playerTurn(me) {
    local s = store(), t = turnNow()
    if (s.lastTurn == t) return
    s.lastTurn = t
    if (!s.init) firstRun(me)
    else scoreTurn(me)
    // capital moved while the old one is still ours
    local cap = -1; try { cap = me.capital.regionId } catch (e) {}
    if (cap != s.cap) log("capital region " + s.cap + " -> " + cap)
    // the engine may settle the capital during the opening turns: no fee for the first two
    local settled = ("firstTurn" in s) && t > s.firstTurn + 1
    if (settled && s.cap >= 0 && cap >= 0 && cap != s.cap && (("r" + s.cap) in s.owned)) {
        addMoney(me, -CFG.capitalMoveFee)
        news("The court moves to a new capital at a cost of " + CFG.capitalMoveFee + " florins.", true, "A new capital")
    }
    s.cap = cap
    crusadeWatch()
    foreach (step in [sectorStep, treasuryStep, limitStep, excommunicationStep, crusadeStep, rebelStep, militiaStep]) try { step(me) } catch (e) { log("step failed: " + e) }
    try { blackDeath() } catch (e) { log("black death: " + e) }
    try { turmoilEnd() } catch (e) { log("turmoil end: " + e) }
    try { trustedAllies(me) } catch (e) { log("allies: " + e) }
    checkLevels(me)
}
local function aiTurn(f) {
    applyGates(f)
    foreach (step in [excommunicationStep, crusadeStep, militiaStep, aiRelief]) try { step(f) } catch (e) { log("ai step failed for " + S(fname(f)) + ": " + e) }
}
::events.on("FactionTurnStart", function(e) {
    local f = null; try { f = e.faction } catch (x) {}
    if (f == null) return
    try { if (isPlayer(f)) playerTurn(f); else aiTurn(f) } catch (x) { log("turn: " + x) }
})
::events.on("campaignMapLoaded", function(...) {

    local me = playerFaction(), cur = null
    try { cur = ::Campaign.current().currentFaction } catch (e) {}
    if (me != null && (cur == null || cur.id == me.id)) try { applyGates(me) } catch (e) {}
})

// ---------------------------------------------------------------- actions (screen and console)
local function act(what) {
    local s = store(), me = playerFaction()
    if (me == null) return "no player faction"
    if (what == "invest") {
        if (s.shares >= CFG.maxShares) return "the depot is full"
        if (money(me) < CFG.share + CFG.shareFee) return "not enough money"
        addMoney(me, -(CFG.share + CFG.shareFee)); s.shares++; addPoints("gov", 1, null)
        news("Invested " + CFG.share + " florins (" + CFG.shareFee + " fee). Depot: " + s.shares * CFG.share + ".")
    } else if (what == "sell") {
        if (s.shares == 0) return "nothing to sell"
        local back = s.shares * (CFG.share - CFG.shareFee)
        addMoney(me, back); news("Sold the depot for " + back + " florins."); s.shares = 0
    } else if (what == "borrow") {
        if (s.loans >= CFG.maxLoans) return "credit line exhausted"
        if (!realmHas(me, LOAN_CHAINS)) return "needs a bank, a merchants' guild or a Templar house"
        addMoney(me, CFG.loan - CFG.loanFee); s.loans++
        news("Borrowed " + CFG.loan + " florins (" + CFG.loanFee + " fee). Credit: " + s.loans * CFG.loan + ".")
    } else if (what == "repay") {
        if (s.loans == 0) return "no credit"
        local due = s.loans * (CFG.loan + CFG.loanFee)
        if (money(me) < due) return "not enough money"
        addMoney(me, -due); s.loans = 0; news("Repaid the whole credit: " + due + " florins.")
    } else if (what.len() == 2 && what[0] == 'd') {
        local l = what.slice(1).tointeger()
        if (l < 1 || l > 5) return "bad level"
        s.defence = l; applyGates(me); news("Defence spending set to level " + l + ".")
    } else return "unknown action"
    return "ok"
}
function dlva_realm_act(what) { return act(what) }
function dlva_realm_force_turn() { store().lastTurn = -1; local me = playerFaction(); if (me != null) playerTurn(me); return "ok" }
function dlva_realm_probe() {
    local s = store(), me = playerFaction()
    log("turn " + turnNow() + " year " + yearNow() + " player " + S(fname(me)) + " init " + S(s.init))
    log("gov " + s.gov + " L" + s.govL + "  mil " + s.mil + " L" + s.milL + "  econ " + s.econ + "  shares " + s.shares + "  loans " + s.loans + "  defence " + s.defence)
    if (me != null) log("usage " + realmUsage(me) + " size " + realmSize(me) + " capacity " + capacity(me) + " margin " + s.margin + " frozen " + S(s.frozen))
    foreach (k, v in s.bill) log("  bill " + k + " " + S(v))
    foreach (sc in SECTORS) log("  sector " + sc.id + " state " + s.sectors[sc.id].st + " t " + s.sectors[sc.id].t)
    log("black death year " + s.bdYear + " struck turn " + s.bdTurn + " turmoil to " + s.turmoilEnd)
    return "see [REALM] lines in the log"
}

// ---------------------------------------------------------------- screen
local ui = { canvas = 0, open = false, font = null, title = null, pending = null, msg = null, msgFrames = 0 }
local function fonts() {
    if (ui.font != null) return
    try { ui.font = ::dlvaUI.fonts.body; ui.title = ::dlvaUI.fonts.title } catch (e) {}
    if (ui.title == null) ui.title = ui.font
}
local function text(t, x, y, size, r, g, b, title = false) {
    local f = title ? ui.title : ui.font
    try { if (f != null) ::dlvaUI.pushFont(f, false, size) } catch (e) { f = null }
    try { ::dlvaUI.layoutAt(x, y); ::dlvaUI.textColoured(t, r, g, b, 255) } catch (e) {}
    try { if (f != null) ::dlvaUI.popFont() } catch (e) {}
}
local function box(x, y, w, h, r, g, b, a) { try { ::dlvaUI.drawRect(x, y, w, h, r, g, b, a) } catch (e) {} }
local function frameBox(x, y, w, h) {
    box(x, y, w, h, 46, 34, 22, 238); box(x + 3, y + 3, w - 6, h - 6, 222, 205, 160, 246)
    box(x + 3, y + 3, w - 6, 1, 120, 85, 46, 255); box(x + 3, y + h - 4, w - 6, 1, 120, 85, 46, 255)
}
local function button(label, x, y, w, h, enabled = true) {
    local hit = null; try { hit = ::dlvaUI.hitRect(x, y, w, h) } catch (e) {}
    local hov = false; try { hov = hit.hovered } catch (e) {}
    box(x, y, w, h, 76, 25, 16, 255)
    box(x + 1, y + 1, w - 2, h - 2, enabled ? (hov ? 168 : 132) : 110, enabled ? (hov ? 52 : 31) : 96, enabled ? (hov ? 32 : 20) : 86, 255)
    text(label, x + 8, y + (h - 14) / 2, 14, 245, 232, 200)
    local clicked = false; try { clicked = enabled && hit.clicked } catch (e) {}
    if (clicked) try { ::dlvaUI.mouse.capture() } catch (e) {}
    return clicked
}
local function bar(x, y, w, points) {
    local lo = 0, hi = CFG.levels[0]
    foreach (i, t in CFG.levels) { if (points >= t) { lo = t; hi = i + 1 < CFG.levels.len() ? CFG.levels[i + 1] : t } }
    local frac = hi > lo ? (points - lo).tofloat() / (hi - lo) : 1.0
    if (frac > 1.0) frac = 1.0
    box(x, y, w, 10, 110, 90, 60, 255); box(x + 1, y + 1, ((w - 2) * frac).tointeger(), 8, 140, 40, 25, 255)
}
local function doAct(what) { ui.pending = function() { ui.msg = act(what); if (ui.msg == "ok") ui.msg = null; ui.msgFrames = 240 } }
local function render() {
    local live = true
    try { live = (::dlvaUI.context() & ::Enum.UiContext.campaignLive) != 0 } catch (e) {}
    if (!live) return
    fonts()
    local sz = [1280, 768]; try { sz = ::dlvaUI.screenSize() } catch (e) {}
    if (button("Realm", sz[0] - 110, 156, 96, 26)) ui.pending = function() { ui.open = !ui.open }
    if (!ui.open) return
    try { if (::dlvaUI.gamePanelSide() != -1) return } catch (e) {}
    local s = store(), me = playerFaction()
    local w = 860, h = 600, x = (sz[0] - w) / 2, y = (sz[1] - h) / 2
    frameBox(x, y, w, h)
    text("The Realm - " + yearNow(), x + 20, y + 14, 22, 70, 30, 15, true)
    if (button("Close", x + w - 90, y + 12, 74, 26)) ui.pending = function() { ui.open = false }
    local dk = [60, 40, 25], hd = [70, 30, 15]
    try {
        local m = money(me), b = s.bill
        // left column: treasury
        local lx = x + 24, yy = y + 56
        text("Treasury", lx, yy, 16, hd[0], hd[1], hd[2], true); yy += 24
        text("Gold: " + m + "    Inflation: " + (["", "none", "high (x2)", "extreme (x3)"])[s.inflation], lx, yy, 13, dk[0], dk[1], dk[2]); yy += 18
        text("Economy: " + ECON_NAMES[s.econ] + " (" + s.econ + "), interest " + rate() + "% a turn", lx, yy, 13, dk[0], dk[1], dk[2]); yy += 18
        if ("total" in b) {
            text("Last turn: settlements -" + b.settlements + ", field -" + b.field + " (" + b.armiesOut + " armies, " + b.agentsOut + " agents)", lx, yy, 12, dk[0], dk[1], dk[2]); yy += 16
            text("defence -" + b.defence + ", interest -" + b.interest + ", returns +" + b.returns + "  =  " + b.total, lx, yy, 12, dk[0], dk[1], dk[2]); yy += 20
        } else { text("No bill yet: costs are paid at the start of each turn.", lx, yy, 12, dk[0], dk[1], dk[2]); yy += 36 }
        text("Depot: " + s.shares * CFG.share + " (" + s.shares + "/" + CFG.maxShares + ")    Credit: " + s.loans * CFG.loan + " (" + s.loans + "/" + CFG.maxLoans + ")", lx, yy, 13, dk[0], dk[1], dk[2]); yy += 22
        if (button("Invest 10,000", lx, yy, 130, 26, s.shares < CFG.maxShares && m >= CFG.share + CFG.shareFee)) doAct("invest")
        if (button("Sell depot", lx + 140, yy, 110, 26, s.shares > 0)) doAct("sell")
        if (button("Borrow 10,000", lx + 260, yy, 130, 26, s.loans < CFG.maxLoans)) doAct("borrow")
        if (button("Repay", lx + 400, yy, 70, 26, s.loans > 0)) doAct("repay")
        yy += 34
        text("Sectors", lx, yy, 16, hd[0], hd[1], hd[2], true); yy += 22
        foreach (sc in SECTORS) {
            local st = s.sectors[sc.id], word = (["quiet", "in crisis", "flourishing", "recovering"])[st.st]
            if (st.st == 1 || st.st == 2) word += ", " + (sc.turns - st.t) + " turns left"
            text(sc.label + ": " + word, lx, yy, 12, st.st == 1 ? 140 : dk[0], st.st == 2 ? 90 : dk[1], dk[2]); yy += 16
        }
        // right column: state, defence, army
        local rx = x + 460; yy = y + 56
        text("Government and army", rx, yy, 16, hd[0], hd[1], hd[2], true); yy += 24
        text("Government level " + s.govL + " - " + s.gov + " points", rx, yy, 13, dk[0], dk[1], dk[2]); yy += 17; bar(rx, yy, 360, s.gov); yy += 18
        text("Military level " + s.milL + " - " + s.mil + " points", rx, yy, 13, dk[0], dk[1], dk[2]); yy += 17; bar(rx, yy, 360, s.mil); yy += 18
        text("Levels at 100 / 300 / 600 / 1000. Gov 4 opens great markets; mil 3 castle barracks, mil 4 armouries.", rx, yy, 11, dk[0], dk[1], dk[2]); yy += 26
        text("Defence spending: level " + s.defence + " (" + defenceCost(s.usage, s.defence) + " a turn)", rx, yy, 13, dk[0], dk[1], dk[2]); yy += 20
        for (local l = 1; l <= 5; l++) { local L = l; if (button((s.defence == l ? "[" + l + "]" : " " + l + " "), rx + (l - 1) * 52, yy, 46, 24, s.defence != l)) doAct("d" + L) }
        yy += 30
        text("1: +3 gov a turn, -10% troops. 3-5: more free upkeep, slots, troops.", rx, yy, 11, dk[0], dk[1], dk[2]); yy += 24
        text("Troops: " + s.usage + " of " + s.capacity + (s.frozen ? "  - recruitment frozen" : ""), rx, yy, 13, s.frozen ? 140 : dk[0], dk[1], dk[2]); yy += 18
        if (s.turmoilEnd > turnNow()) { text("Black Death turmoil: " + (s.turmoilEnd - turnNow()) + " turns left", rx, yy, 12, 140, dk[1], dk[2]); yy += 16 }
        if ("allyTowns" in s && s.allyTowns > 0) { text("Trusted allies share sight of " + s.allyTowns + " towns.", rx, yy, 12, dk[0], dk[1], dk[2]); yy += 16 }
        // news
        yy = y + h - 150
        text("News of the realm", x + 24, yy, 14, hd[0], hd[1], hd[2], true); yy += 20
        foreach (n in s.news) { if (yy > y + h - 20) break; text(n, x + 24, yy, 12, dk[0], dk[1], dk[2]); yy += 16 }
        if (ui.msg != null && ui.msgFrames > 0) { ui.msgFrames--; text(ui.msg, x + 24, y + 40, 12, 140, 20, 20) }
    } catch (e) { text("Realm screen error: " + e, x + 24, y + h - 30, 12, 140, 20, 20) }
    try { ::dlvaUI.mouse.capture() } catch (e) {}
}
local function ensureCanvas() {
    if (ui.canvas != 0) { try { if (::dlvaUI.alive(ui.canvas)) return } catch (e) {} ui.canvas = 0 }
    try {
        ui.canvas = ::dlvaUI.canvas("dlva_realm", 0, 0, 4, 4)
        if (ui.canvas == 0) return
        try { ::dlvaUI.setWidgetStyle(ui.canvas, ::dlvaUI.Cap.autoScaleCanvas, 0) } catch (e) {}
        ::dlvaUI.onDraw(ui.canvas, function() { try { render() } catch (e) { log("draw: " + e) } })
        ::dlvaUI.raise(ui.canvas)
        log("screen ready")
    } catch (e) { log("canvas failed: " + e) }
}
function dlva_realm_toggle() { ui.open = !ui.open; return ui.open }
try {
    ::dlvaUI.onFrame(function() {
        ensureCanvas()
        if (ui.pending != null) { local p = ui.pending; ui.pending = null; try { p() } catch (e) { log("action failed: " + e) } }
    })
} catch (e) { log("onFrame unavailable: " + e) }
log("loaded")
