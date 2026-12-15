// ============================================================================
// DLVA Grain - slice 3 of MECHANICS-FROM-DONORS.md: one settlement's grain
// shortage and recovery (donor mechanics 4, 10, 15, 16; catalogue cards
// "The grain stores run low", "Did the contracted grain arrive?",
// "The town hears the failed grain contract").
//
// Scope: ONE settlement - the human player's capital when the module first
// runs (its region id is saved and kept even if the capital later moves).
//
// Clock: read from the engine every turn (Campaign.year / Campaign.season;
// season 0 winter = Q1, 1 spring = Q2, 2 summer = Q3, 3 autumn = Q4). The
// installed campaign starts in summer 1180 = 1180-Q3. Every step runs at most
// once per quarter, so ending the same turn again after a reload never
// repeats an observation or an effect.
//
// Rules
//  - Each quarter the region's harvest is observed once (Region.harvestSuccess:
//    0 poor .. 3 excellent) along with Region.famineThreat.
//  - A shortage opens when two of the last four observations were poor, or the
//    engine reports famine threat >= 1, and no incident ran in the last
//    10 quarters (cooldown counts from the incident's close).
//  - The player is asked once (accept / decline):
//      accept  = contract grain from merchants (pays CONTRACT_COST now; the
//                delivery result is drawn at signing and saved, so a reload
//                cannot re-roll it; it is revealed 1-2 quarters later)
//      decline = open the town reserve if one remains, otherwise ration
//    No answer by the next quarter = decline.
//  - Outcomes, one effect each, each written with a receipt:
//      reserve opened  : reserve -1, no penalty
//      rationing       : 1 turn of unrest (turmoil +1), population -1%
//      full delivery   : no penalty
//      partial delivery: 1 turn of unrest, population -1%, then a hearing
//      no delivery     : 2 turns of unrest, population -3%, then a hearing
//      hearing         : the merchants refund half the price (partial: a
//                        quarter). Notice only otherwise.
//  - Cutoff: no new shortage opens after 1699-Q4. A shipment or hearing
//    already running finishes on its own due date, even in 1700.
//  - Recovery: an excellent or good harvest refills the reserve by one (cap 2).
//    Losing the settlement closes an open incident as "authority lost" with no
//    effect.
//
// Console (sq ...):  ::dlva_grain_probe()            state to system.log
//                    ::dlva_grain_force()            open a shortage next check
//                    ::dlva_grain_force_result("partial")  set a signed
//                    contract's saved result: "full" | "partial" | "none"
//                    ::dlva_grain_tick()             run the quarterly check now
// Log lines start with "[GRAIN]". Save state: ::persistent.dlvaGrain.
// ============================================================================

local P = "[GRAIN] "
local LIVE = true
local MOD = "Deus_Lo_Vult_Ascendance_Beta_1180"
local CHOICE = "TOKUS_GREAT_FAMINE"        // event picture; also the choice counter key
local NOTICE = "TOKUS_GREAT_FAMINE"
local MERCHANT_PIC = "action_merchant"
local CONTRACT_COST = 600
local RESERVE_START = 1
local RESERVE_CAP = 2
local COOLDOWN = 10                         // quarters after an incident closes
local CHANCE_FULL = 60                      // percent; partial = next 25; none = rest
local CHANCE_PARTIAL = 25
local LAST_Q = 1699 * 4 + 3                 // no new shortage opens after 1699-Q4; open ones still finish

local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "null" : v.tostring() } catch (e) { return "?" } }

local RNG = { f = null, seed = 7919 }
try { RNG.f = require("math").rand } catch (e) {}
local function roll100() {
    if (RNG.f != null) { try { return RNG.f() % 100 } catch (e) {} }
    RNG.seed = (RNG.seed * 1103515245 + 12345) & 0x7FFFFFFF
    return (RNG.seed >> 8) % 100
}

// ---------------------------------------------------------------- state
// persistent rules: no nulls, no functions. -1 means "none".
local function store() {
    local s = null
    try {
        if (!("dlvaGrain" in ::persistent)) ::persistent.dlvaGrain <- {}
        s = ::persistent.dlvaGrain
    } catch (e) {
        if (!("dlvaGrainVolatile" in getroottable())) ::dlvaGrainVolatile <- {}
        s = ::dlvaGrainVolatile
    }
    local def = { regionId = -1, ownerId = -1, lastQ = -1, obs = [], reserve = RESERVE_START,
        cooldownUntil = -1, forced = false, seq = 0, inc = {}, receipts = {}, history = [] }
    foreach (k, v in def) if (!(k in s)) s[k] <- v
    return s
}
local function emptyIncident() {
    return { id = "", stage = "none", openedQ = -1, choiceBase = -1, declineBase = -1, askedQ = -1,
        cost = 0, result = "", dueQ = -1, closedQ = -1, outcome = "" }
}
local function incident() {
    local s = store()
    local d = emptyIncident()
    foreach (k, v in d) if (!(k in s.inc)) s.inc[k] <- v
    return s.inc
}
local function note(text) {
    local s = store()
    s.history.insert(0, text)
    while (s.history.len() > 30) s.history.pop()
    log(text)
}

// ---------------------------------------------------------------- game access
local function active() { try { return ::game.modName() == MOD } catch (e) { return true } }
local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local function quarterNow() {
    local c = campaign()
    if (c == null) return -1
    try { return c.year.tointeger() * 4 + c.season } catch (e) { return -1 }
}
local function qLabel(q) { return q < 0 ? "-" : S(q / 4) + "-Q" + S(q % 4 + 1) }
local function isPlayer(f) { try { return f.isPlayerControlled == 1 || f.isPlayerControlled == true } catch (e) { return false } }
local function playerFaction() {
    try { local f = ::game.localFaction(); if (f != null) return f } catch (e) {}
    try {
        local n = ::game.factionCount()
        for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null && isPlayer(f)) return f }
    } catch (e) {}
    return null
}
local function region() {
    local s = store()
    if (s.regionId < 0) return null
    try { return ::stratMap.region(s.regionId) } catch (e) { return null }
}
local function settlementOf(r) {
    if (r == null) return null
    try { return r.settlement } catch (e) { return null }
}
local function townName(st) {
    if (st == null) return "the town"
    try { return st.displayName } catch (e) {}
    try { return st.name } catch (e) {}
    return "the town"
}
local function ownerOf(st) { try { return st.owner } catch (e) { return null } }
local function counter(name) {
    try { local v = ::game.eventCounter(name); return v == null ? 0 : v } catch (e) { return 0 }
}
local function tell(pic, title, body, choice) {
    local st = settlementOf(region()), o = ownerOf(st)
    local ids = []
    try { if (o != null) ids.append(o.id) } catch (e) {}
    local x = -1, y = -1
    try { x = st.tileX; y = st.tileY } catch (e) {}
    try { if (campaign().raiseEvent(pic, title, body, choice, x, y, ids)) return true } catch (e) { log("raiseEvent failed: " + e) }
    if (!choice) try { ::game.showHistoricEvent(pic, title, body); return true } catch (e) { log("notice failed: " + e) }
    return false
}

// ---------------------------------------------------------------- effects (each once, by receipt)
local function receipt(key) {
    local s = store()
    if (key in s.receipts) return false
    s.receipts[key] <- quarterNow()
    return true
}
local function unrest(st, turns, popPct) {
    try { st.turmoil = st.turmoil + turns } catch (e) { log("turmoil failed: " + e) }
    if (popPct > 0) try { st.population = st.population - (st.population * popPct / 100) } catch (e) { log("population failed: " + e) }
}
local function pay(f, n) { try { f.money = f.money + n; return true } catch (e) { log("money failed: " + e) } return false }

local function close(inc, outcome) {
    local s = store(), q = quarterNow()
    inc.stage = "closed"
    inc.outcome = outcome
    inc.closedQ = q
    s.cooldownUntil = q + COOLDOWN
    note(qLabel(q) + " " + inc.id + " closed: " + outcome + ". Next shortage possible from " + qLabel(s.cooldownUntil) + ".")
}

local function applyOutcome(inc, what) {
    local st = settlementOf(region()), o = ownerOf(st), town = townName(st)
    if (!receipt(inc.id + ":" + what)) { log("receipt exists for " + inc.id + ":" + what + ", skipped"); return }
    local s = store()
    if (what == "reserve") {
        s.reserve = s.reserve - 1
        tell(NOTICE, "The reserve is opened", "The council of " + town + " releases the stored grain. Bread is short but the market stays calm. Reserve left: " + s.reserve + ".", false)
        close(inc, "reserve opened")
    } else if (what == "ration") {
        unrest(st, 1, 1)
        tell(NOTICE, "Grain is rationed", "With no reserve left, " + town + " rations what remains in the market. Some households leave for the countryside and the streets grow restless.", false)
        close(inc, "rationed")
    } else if (what == "full") {
        tell(MERCHANT_PIC, "The grain ships arrive", "The contracted cargo reaches " + town + " in full. The bakers are supplied and the shortage ends.", false)
        close(inc, "contract delivered in full")
    } else if (what == "partial") {
        unrest(st, 1, 1)
        inc.stage = "hearing"
        inc.dueQ = quarterNow() + 1
        tell(MERCHANT_PIC, "Only part of the cargo arrives", "Half the contracted grain reaches " + town + ". The rest is missing and the town wants its money back. The council will hear the case next season.", false)
        note(qLabel(quarterNow()) + " " + inc.id + ": partial delivery, hearing due " + qLabel(inc.dueQ))
    } else if (what == "none") {
        unrest(st, 2, 3)
        inc.stage = "hearing"
        inc.dueQ = quarterNow() + 1
        tell(MERCHANT_PIC, "The grain never comes", "The deadline passes and no cargo reaches " + town + ". Hunger spreads and the town demands the merchants answer for the contract. The council will hear the case next season.", false)
        note(qLabel(quarterNow()) + " " + inc.id + ": no delivery, hearing due " + qLabel(inc.dueQ))
    } else if (what == "hearing") {
        local back = inc.result == "partial" ? inc.cost / 4 : inc.cost / 2
        if (o != null) pay(o, back)
        tell(MERCHANT_PIC, "The town hears the grain contract", "The merchants answer before the council of " + town + " and repay " + back + " florins of the unfulfilled contract.", false)
        close(inc, "hearing: " + back + " florins refunded")
    }
}

// ---------------------------------------------------------------- steps
local function bind() {
    local s = store()
    if (s.regionId >= 0) return true
    local f = playerFaction()
    if (f == null) return false
    local cap = null
    try { cap = f.capital } catch (e) {}
    if (cap == null) return false
    try { s.regionId = cap.regionId; s.ownerId = f.id } catch (e) { return false }
    note("bound to " + townName(cap) + " (region " + s.regionId + ", " + S(f.name) + ") at " + qLabel(quarterNow()))
    return true
}

local function observe(q) {
    local s = store(), r = region()
    if (r == null) return
    local h = 1, ft = 0
    try { h = r.harvestSuccess } catch (e) {}
    try { ft = r.famineThreat } catch (e) {}
    s.obs.insert(0, { q = q, h = h, f = ft })
    while (s.obs.len() > 4) s.obs.pop()
    local st = incident().stage
    if (h >= 2 && s.reserve < RESERVE_CAP && (st == "none" || st == "closed")) {
        s.reserve = s.reserve + 1
        note(qLabel(q) + " good harvest: reserve refilled to " + s.reserve)
    }
    log(qLabel(q) + " harvest " + h + " famine " + ft + " reserve " + s.reserve)
}

local function shortageNow(q) {
    local s = store()
    if (s.forced) return true
    if (q < s.cooldownUntil) return false
    local poor = 0
    foreach (o in s.obs) if (o.q > q - 4 && o.h == 0) poor++
    if (poor >= 2) return true
    if (s.obs.len() > 0 && s.obs[0].f >= 1) return true
    return false
}

local function openIncident(q) {
    local s = store(), st = settlementOf(region()), o = ownerOf(st)
    if (st == null || o == null) return
    s.forced = false
    s.seq = s.seq + 1
    local inc = emptyIncident()
    inc.id = "grain-" + s.regionId + "-" + qLabel(q) + "-" + s.seq
    inc.stage = "asked"
    inc.openedQ = q
    inc.askedQ = q
    // Save the counter baselines first, so the answer is read as a change.
    inc.choiceBase = counter(CHOICE + "_accepted")
    inc.declineBase = counter(CHOICE + "_declined")
    s.inc = inc
    local town = townName(st)
    local fallback = s.reserve > 0 ? "open the town reserve (" + s.reserve + " left)" : "ration the market (the reserve is empty)"
    note(qLabel(q) + " " + inc.id + " opened at " + town)
    if (isPlayer(o)) {
        tell(CHOICE, "The grain stores run low",
            "Both village growers and the bakers of " + town + " ask how much grain the council can release.\n\n" +
            "Accept: contract grain from merchants for " + CONTRACT_COST + " florins. Relief comes only if the ships arrive, in one or two seasons.\n\n" +
            "Decline: " + fallback + ".", true)
    } else {
        // An AI owner: draw the choice at the catalogue's AI offer rate shape (contract when it can pay).
        local m = 0
        try { m = o.money } catch (e) {}
        inc.stage = m >= CONTRACT_COST * 3 ? "ai_accept" : "ai_decline"
    }
}

local function sign(inc) {
    local st = settlementOf(region()), o = ownerOf(st)
    if (!receipt(inc.id + ":contract")) return
    local r = roll100()
    inc.result = r < CHANCE_FULL ? "full" : (r < CHANCE_FULL + CHANCE_PARTIAL ? "partial" : "none")
    inc.cost = CONTRACT_COST
    inc.dueQ = quarterNow() + 1 + (roll100() % 2)
    inc.stage = "shipment"
    if (o != null) pay(o, -CONTRACT_COST)
    note(qLabel(quarterNow()) + " " + inc.id + ": contract signed, " + CONTRACT_COST + " florins, due " + qLabel(inc.dueQ) + " (saved result " + inc.result + ")")
    tell(MERCHANT_PIC, "Grain is contracted", "Merchants agree to ship grain to " + townName(st) + " by " + qLabel(inc.dueQ) + ". The price is paid; relief comes only when the cargo arrives.", false)
}

local function decline(inc) {
    local s = store()
    applyOutcome(inc, s.reserve > 0 ? "reserve" : "ration")
}

// Reads the choice counters. Safe to call any number of times.
local function readChoice() {
    if (!LIVE || !active()) return
    local inc = incident()
    if (inc.stage == "ai_accept") { sign(inc); return }
    if (inc.stage == "ai_decline") { decline(inc); return }
    if (inc.stage != "asked") return
    if (counter(CHOICE + "_accepted") > inc.choiceBase) { log("player accepted"); sign(inc); return }
    if (counter(CHOICE + "_declined") > inc.declineBase) { log("player declined"); decline(inc); return }
}

local function quarterly() {
    if (!LIVE || !active()) return
    local c = campaign()
    if (c == null) return
    try { if (!c.isOpen) return } catch (e) {}
    local s = store(), q = quarterNow()
    if (q < 0 || q == s.lastQ) return
    s.lastQ = q
    if (!bind()) return
    local inc = incident()
    local st = settlementOf(region()), o = ownerOf(st)
    // Authority check: an open incident ends if its town changes hands.
    if (inc.stage != "none" && inc.stage != "closed") {
        local oid = -1
        try { oid = o.id } catch (e) {}
        if (oid != s.ownerId) { close(inc, "authority lost"); }
    }
    try { if (o != null) s.ownerId = o.id } catch (e) {}
    observe(q)
    inc = incident()
    readChoice()
    if (inc.stage == "asked" && q > inc.askedQ) { log("no answer by " + qLabel(q) + ", treated as decline"); decline(inc) }
    else if (inc.stage == "shipment" && q >= inc.dueQ) applyOutcome(inc, inc.result)
    else if (inc.stage == "hearing" && q >= inc.dueQ) applyOutcome(inc, "hearing")
    if ((inc.stage == "none" || inc.stage == "closed") && q <= LAST_Q && shortageNow(q)) openIncident(q)
}

// ---------------------------------------------------------------- hooks
local ticks = 0
::events.on("turnChanged", function(...) { try { quarterly() } catch (e) { log("turn failed: " + e) } })
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) quarterly() } catch (x) { log("turn start failed: " + x) } })
::events.on("campaignTick", function(...) {
    if (++ticks % 30 != 0) return
    try { readChoice() } catch (e) { log("choice check failed: " + e) }
})

// ---------------------------------------------------------------- console helpers
::dlva_grain_probe <- function() {
    local s = store(), inc = incident()
    log("now " + qLabel(quarterNow()) + " region " + s.regionId + " (" + townName(settlementOf(region())) + ") reserve " + s.reserve +
        " cooldown until " + qLabel(s.cooldownUntil) + " forced " + S(s.forced))
    foreach (o in s.obs) log("  obs " + qLabel(o.q) + " harvest " + o.h + " famine " + o.f)
    log("  incident " + inc.id + " stage " + inc.stage + " result " + inc.result + " due " + qLabel(inc.dueQ) + " outcome " + inc.outcome)
    log("  counters accepted " + counter(CHOICE + "_accepted") + " declined " + counter(CHOICE + "_declined"))
    foreach (k, v in s.receipts) log("  receipt " + k + " at " + qLabel(v))
    foreach (h in s.history) log("  " + h)
}
::dlva_grain_force <- function() {
    local s = store()
    s.forced = true
    s.lastQ = -1
    log("shortage forced; it opens on the next quarterly check (call ::dlva_grain_tick() to run it now)")
}
::dlva_grain_force_result <- function(r) {
    local inc = incident()
    if (inc.stage != "shipment") { log("no signed contract to set"); return }
    if (r != "full" && r != "partial" && r != "none") { log("use full, partial or none"); return }
    inc.result = r
    inc.dueQ = quarterNow()
    store().lastQ = -1
    log("contract result set to " + r + ", due now; call ::dlva_grain_tick()")
}
::dlva_grain_tick <- function() { store().lastQ = -1; quarterly() }

log("loaded" + (LIVE ? "" : " (dry run)"))
