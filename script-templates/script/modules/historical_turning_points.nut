// ############################################################################
// TEMPLATE: historical_turning_points.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: world
//
// WHAT IT DOES
//   Historical windows: a dated group opens early, tests the live map, and the first witnessed outcome
//   locks it; follow-ups stay tied to the same expedition. Example: a Fourth-Crusade-style route.
//
// CHANGE THESE FOR YOUR MOD
//   Window quarters, targets, odds, outcomes. Needs 01_event_engine.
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
//   .factionById, .region, .religionId, .religionName, ::events.on, ::game.religionName
//
// DEPENDS ON / SHARES:  ::dlvaGrantCharter, ::dlvaInc
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA History - donor mechanics 1, 2, 24 on top of 01_event_engine.
//    1 Historical windows: a dated group opens up to five years early, tests
//      the live map, and the first witnessed outcome locks the group.
//    2 Follow-ups keep the same expedition: an Egypt-bound crusade that takes
//      an Egyptian port opens a harbour charter for the lagoon republic only
//      for that expedition.
//   24 Crusade route: first group, the Fourth Crusade (reference 1203-Q1,
//      window 1198-Q1 to 1204-Q1). Outcomes:
//        constantinople  a crusade is running against Constantinople while
//                        its ruler is not Catholic and Venice's owner lives
//        egypt (near miss) a crusade is running against Alexandria/Damietta/Cairo
//        dissolved       the window ends with neither
//      If no crusade has been called by 1202-Q2, the papacy may call one
//      (18% per quarter, 35% in the last quarter), target weighted 55/35/10
//      among Constantinople, an Egyptian port and no call, using only targets
//      the live map allows. The lock is saved before anything is dispatched.
// Console: sq ::dlva_history_probe()   sq ::dlva_history_force("egypt")
// Log: "[HISTORY]".
// ============================================================================

local P = "[HISTORY] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }
local function st() { return I().store("history", { locks = {}, expedition = {}, forced = "" }) }
local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local function crusade() { try { return campaign().crusade } catch (e) { return null } }
local EGYPT = ["Alexandria_Province", "Damietta_Province", "Cairo_Province"]
local Q = function(y, s) { return y * 4 + s }
local FC = { id = "fourth_crusade", open = Q(1198, 0), call = Q(1202, 1), close = Q(1204, 0) }

local function ownerOf(rn) {
    local s = I().settlementOf(I().region(rn))
    if (s == null) return null
    try { return s.owner } catch (e) { return null }
}
local function faithName(f) { try { return ::game.religionName(f.religionId).tolower() } catch (e) { return "" } }
local function targetRegionName(c) { try { local t = c.target; return t == null ? "" : I().region(t.regionId).name } catch (e) { return "" } }
local function isEgypt(rn) { foreach (e in EGYPT) if (e == rn) return true; return false }

local function lock(outcome, detail) {
    local S = st()
    if (FC.id in S.locks) return false
    S.locks[FC.id] <- { outcome = outcome, q = I().quarter(), detail = detail }
    log("lock " + FC.id + " = " + outcome)
    return true
}

local function handlers() {
    I().handle("hist_harbour", {
        accept = function(d) {
            ::dlvaGrantCharter(d.region, d.venice, "The lagoon republic keeps a quarter, a warehouse and a share of dues at the harbour, under the town's own government.")
            I().news("A harbour charter", I().fname(I().factionById(d.fid)) + " grants Venice a quarter at " + d.place + ".", [d.fid, d.venice], d.region)
        },
        decline = function(d) { I().chronicle(I().fname(I().factionById(d.fid)) + " refused Venice a quarter at " + d.place + ".", d.region) },
        ai = function(d) { return true }
    })
}

local function callCrusade(q) {
    local c = crusade()
    if (c == null) return
    local options = []
    local con = I().settlementOf(I().region("Constantinople_Province")), vo = ownerOf("Venice_Province")
    if (con != null && vo != null && faithName(con.owner) != "catholic") options.append(["constantinople", 55, con])
    foreach (rn in EGYPT) {
        local s = I().settlementOf(I().region(rn))
        if (s != null && faithName(s.owner) != "catholic") { options.append(["egypt", 35, s]); break }
    }
    options.append(["none", 10, null])
    local S = st()
    local pick = null
    if (S.forced != "") { foreach (o in options) if (o[0] == S.forced) pick = o; S.forced = "" }
    if (pick == null) {
        local total = 0
        foreach (o in options) total += o[1]
        local r = I().roll100() * total / 100, acc = 0
        foreach (o in options) { acc += o[1]; if (pick == null && r < acc) pick = o }
    }
    if (pick == null || pick[0] == "none") { if (lock("dissolved", "no crusade was called")) I().news("No crusade", "The Pope's call finds no army willing to sail. The planned expedition dissolves.", []); return }
    try {
        if (c.start(pick[2], 8, null)) I().news("A crusade is called", "The Pope calls a crusade against " + I().townName(pick[2]) + ".", [I().ownerId(pick[2])], pick[2].regionId)
        else log("crusade start refused")
    } catch (e) { log("crusade start failed: " + e) }
}

local function step(q) {
    local S = st(), c = crusade()
    if (!(FC.id in S.locks) && q >= FC.open) {
        local tn = c == null ? "" : targetRegionName(c)
        if (tn == "Constantinople_Province" && ownerOf("Venice_Province") != null) {
            if (lock("constantinople", "crusade against Constantinople")) {
                S.expedition = { route = "constantinople", start = c.startTurn }
                I().news("The crusade turns on Constantinople", "Bound to Venice by debts for its fleet, the crusade sails for Constantinople instead of the Holy Land.", [I().ownerId(I().settlementOf(I().region("Constantinople_Province")))])
            }
        } else if (isEgypt(tn)) {
            if (lock("egypt", "crusade against Egypt")) {
                S.expedition = { route = "egypt", start = c.startTurn, target = tn }
                I().news("The crusade sails for Egypt", "The crusade keeps to its plan and sails for Egypt, the key to Jerusalem.", [])
            }
        } else if (q > FC.close) {
            lock("dissolved", "window closed")
            I().chronicle("The Fourth Crusade never formed; its window has passed.")
        } else if (tn == "" && q >= FC.call && I().once("fc_call:" + q)) {
            local chance = q >= FC.close - 1 ? 35 : 18
            if (S.forced != "" || I().roll100() < chance) callCrusade(q)
        }
    }
    // Follow-up (mechanic 2): the same Egypt expedition takes a port.
    if ("route" in S.expedition && S.expedition.route == "egypt" && !I().done("hist_harbour")) {
        foreach (rn in EGYPT) {
            local s = I().settlementOf(I().region(rn))
            if (s == null) continue
            if (faithName(s.owner) != "catholic") continue          // taken from its Muslim ruler during this expedition
            local vo = ownerOf("Venice_Province")
            if (vo == null || vo.id == s.owner.id) continue
            if (!I().once("hist_harbour")) break
            I().ask("hist_harbour", s.owner.id, "Venice asks for a harbour quarter",
                "The crusade holds " + I().townName(s) + ". Venice, whose ships carried it, asks for a quarter, a warehouse and a share of the harbour dues.\n\nAccept: grant the charter (Venice pays dues for its rights).\nDecline: refuse.",
                { fid = s.owner.id, venice = vo.id, region = s.regionId, place = I().townName(s) })
            break
        }
        // The expedition ends when the crusade does without a port.
        local ended = false
        try { ended = c != null && c.target == null } catch (e) {}
        if (ended && !I().done("hist_harbour") && I().once("fc_expedition_end")) {
            S.expedition = {}
            I().chronicle("The Egyptian expedition has ended without holding a port.")
        }
    }
}

local BOOT = { done = false }
local function boot() {
    if (BOOT.done || !("dlvaInc" in getroottable())) return
    BOOT.done = true
    handlers()
    I().onQuarter(step)
    log("registered")
}
boot()
::events.on("campaignTick", function(...) { if (!BOOT.done) try { boot() } catch (e) { log("boot failed: " + e) } })
::dlva_history_probe <- function() {
    foreach (k, v in st().locks) log("lock " + k + " = " + v.outcome + " at " + I().label(v.q) + " (" + v.detail + ")")
    local c = crusade()
    log("crusade target " + (c == null ? "-" : targetRegionName(c)) + ", expedition " + ("route" in st().expedition ? st().expedition.route : "none"))
}
::dlva_history_force <- function(route) { st().forced = route; log("next crusade call will choose " + route + " (call ::dlva_inc_tick() after 1202-Q2, or move the year)") }
log("loaded")
