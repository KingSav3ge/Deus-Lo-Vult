// ############################################################################
// TEMPLATE: union_of_krewo.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: faith
//
// WHAT IT DOES
//   A timed, conditional historical offer between two factions (Krewo-style union): proposer card or AI
//   auto-propose, answer card or AI 2-in-3 accept, second offer after refusal, outcome locked once and
//   saved.
//
// CHANGE THESE FOR YOUR MOD
//   Faction names, faiths, window quarters, odds, what acceptance does (set_religion, alliance,
//   conversion share). Needs 01_event_engine.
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
//   .diplomacyWith, .factionById, .religionId, .religionName, .runScriptCommand, .setEventCounter,
//   .setReligion, .setStance, .setStandingTowards, .settlement, .settlementCount, .standingTowards,
//   ::events.on, ::game.religionId, ::game.religionName, ::game.runScriptCommand, ::game.setEventCounter
//
// DEPENDS ON / SHARES:  ::dlvaInc
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Baptism - the Krewo compact (1385): Lithuania's conversion offer, on top
// of 01_event_engine (mechanic 1, historical windows). The pattern is the
// Kingdoms Teutonic campaign's (timed offer, the AI accepts two times in three,
// a second offer if refused), moved onto the 1180 map and made conditional.
//
//   Window 1380-Q3 to 1387-Q3. Needs Lithuania alive and still pagan, and
//   Poland alive, Catholic and not at war with Lithuania.
//   1 Poland proposes the union (Polish player: card; AI Poland: always).
//   2 Lithuania answers (Lithuanian player: card; AI: two times in three).
//   Accepted ("ratified"): Lithuania takes the Catholic faith, three quarters
//     of the pagans in its towns follow, Poland and Lithuania ally, standing up
//     both ways; event counter dlva_lithuania_baptised = 1.
//   Refused: one more offer three years later, until 1400-Q4; refused again,
//     or Poland unable to propose before the window closes: "separate".
//   Lithuania refusing while Poland proposes still leaves a military alliance
//   on the table: Poland may ally without the conversion ("alliance only").
// Every outcome is locked once and saved; nothing repeats after a reload.
// Console: sq ::dlva_baptism_probe()   sq ::dlva_baptism_force()
// Log: "[BAPTISM]".
// ============================================================================

local P = "[BAPTISM] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function I() { return ::dlvaInc }
local function st() { return I().store("baptism", { locks = {}, offers = 0, nextQ = -1, forced = false }) }
local function campaign() { try { return ::Campaign.current() } catch (e) { return null } }
local Q = function(y, s) { return y * 4 + s }
local KR = { id = "krewo", open = Q(1380, 2), last = Q(1387, 0), close = Q(1387, 2), retry = 12, final = Q(1400, 3) }
local CONVERT_PCT = 75
local AI_ACCEPT = 67

local function byName(n) {
    foreach (f in I().factions()) { try { if (f.name == n) return f } catch (e) {} }
    return null
}
local function faith(f) { try { return ::game.religionName(f.religionId).tolower() } catch (e) { return "" } }
local function dip(a, b) { try { return campaign().diplomacyWith(a.id, b.id) } catch (e) { return null } }
local function atWar(a, b) { local d = dip(a, b); try { return d != null && d.state == 600 } catch (e) { return false } }

local function lock(outcome, detail) {
    local S = st()
    if (KR.id in S.locks) return false
    S.locks[KR.id] <- { outcome = outcome, q = I().quarter(), detail = detail }
    log("lock " + KR.id + " = " + outcome + " (" + detail + ")")
    return true
}

local function ally(a, b) {
    local ok = false
    try { ok = campaign().setStance(::Enum.DiplomaticRelation.alliance, a, b) } catch (e) { log("setStance failed: " + e) }
    foreach (pair in [[a, b], [b, a]]) {
        try { local s = pair[0].standingTowards(pair[1]); if (s != null) pair[0].setStandingTowards(pair[1], s + 0.3 > 1.0 ? 1.0 : s + 0.3) } catch (e) {}
    }
    return ok
}

local function counter(name, v) {
    try { if (::game.setEventCounter(name, v) != false) return true } catch (e) {}
    try { return ::game.runScriptCommand("set_event_counter", name + " " + v) } catch (e) {}
    return false
}

local function baptise(lit) {
    local done = false
    try { done = ::game.runScriptCommand("set_religion", lit.name + " catholic") } catch (e) {}
    if (!done) { try { lit.religionId = ::game.religionId("catholic"); done = true } catch (e) { log("religion change failed: " + e) } }
    local moved = false
    try { moved = ::game.runScriptCommand("change_population_religion", lit.name + " catholic " + CONVERT_PCT + " pagan") } catch (e) {}
    if (!moved) {
        local cat = -1, pag = -1
        try { cat = ::game.religionId("catholic"); pag = ::game.religionId("pagan") } catch (e) {}
        if (cat >= 0 && pag >= 0) {
            for (local i = 0; i < lit.settlementCount; i++) {
                try {
                    local s = lit.settlement(i), c = s.religion(cat), p = s.religion(pag)
                    if (c != null && p != null) s.setReligion(cat, c + p * CONVERT_PCT / 100.0)
                } catch (e) {}
            }
        }
    }
    log("faith " + (done ? "changed" : "NOT changed") + ", people " + (moved ? "moved by script command" : "moved by settlement shares"))
    return done
}

// An offer that came to nothing (Poland held back, or Lithuania refused).
local function refused(d, byLithuania) {
    local S = st()
    S.offers = S.offers + 1
    local q = I().quarter()
    if (S.offers >= 2 || q + KR.retry > KR.final) {
        if (lock("separate", byLithuania ? "Lithuania refused baptism twice" : "no union was offered twice"))
            I().news("Lithuania keeps the old gods", "No union is made. The Grand Duchy and Poland go their own ways.", [d.lit, d.pol])
        return
    }
    S.nextQ = q + KR.retry
    if (byLithuania) I().news("Lithuania refuses baptism", "The Grand Duke refuses the Polish crown and the baptism that comes with it.", [d.lit, d.pol])
    else I().chronicle(I().fname(I().factionById(d.pol)) + " did not propose a union with Lithuania.")
}

local function handlers() {
    I().handle("bap_propose", {      // to Poland
        accept = function(d) {
            local lit = I().factionById(d.lit)
            if (lit == null || !I().alive(lit) || faith(lit) != "pagan") return
            I().ask("bap_answer", d.lit, "Poland offers its crown",
                "The Polish lords offer their queen's hand and the crown of Poland to the Grand Duke, if he and his people accept baptism in the Catholic faith.\n\n" +
                "Accept: Lithuania becomes Catholic, most of its pagans follow, and Poland and Lithuania stand allied.\n" +
                "Decline: Lithuania keeps the old gods. Poland may still offer a military alliance.", d)
        },
        decline = function(d) { refused(d, false) },
        ai = function(d) { return true }
    })
    I().handle("bap_answer", {       // to Lithuania
        accept = function(d) {
            local lit = I().factionById(d.lit), pol = I().factionById(d.pol)
            if (lit == null || pol == null) return
            if (!lock("ratified", "Lithuania accepts baptism and the Polish crown")) return
            baptise(lit)
            ally(pol, lit)
            counter("dlva_lithuania_baptised", 1)
            I().news("The Union of Krewo", "The Grand Duke of Lithuania accepts baptism and the crown of Poland. Lithuania turns to the Catholic faith, and the two realms stand together.", [d.lit, d.pol])
        },
        decline = function(d) {
            local lit = I().factionById(d.lit), pol = I().factionById(d.pol)
            refused(d, true)
            if (pol != null && lit != null && !atWar(pol, lit))
                I().ask("bap_alliance", d.pol, "An alliance without baptism",
                    "Lithuania refuses the crown, but its envoys still offer arms against common enemies.\n\nAccept: ally with pagan Lithuania.\nDecline: no alliance.", d)
        },
        ai = function(d) { return I().roll100() < AI_ACCEPT }
    })
    I().handle("bap_alliance", {     // to Poland, after a refusal
        accept = function(d) {
            local lit = I().factionById(d.lit), pol = I().factionById(d.pol)
            if (lit == null || pol == null) return
            ally(pol, lit)
            I().chronicle(I().fname(pol) + " and pagan Lithuania agree an alliance of arms only.")
        },
        decline = function(d) { I().chronicle(I().fname(I().factionById(d.pol)) + " declined an alliance with pagan Lithuania.") },
        ai = function(d) { return I().roll100() < 50 }
    })
}

local function propose(lit, pol) {
    if (!I().once("bap_offer:" + st().offers + ":" + I().quarter())) return
    st().nextQ = 999999                // waiting on the answer
    I().ask("bap_propose", pol.id, "A crown for the Grand Duke",
        "Poland's lords seek a husband for their young queen and a shield against the Teutonic Order. They could offer her hand and the Polish crown to the pagan Grand Duke of Lithuania, on condition of his baptism.\n\n" +
        "Accept: propose the union (Lithuania will answer).\nDecline: make no offer for now.",
        { lit = lit.id, pol = pol.id })
    log("offer " + (st().offers + 1) + " made")
}

local function step(q) {
    local S = st()
    if (KR.id in S.locks || q < KR.open) return
    local lit = byName("lithuania"), pol = byName("poland")
    local ready = lit != null && pol != null && I().alive(lit) && I().alive(pol)
    if (lit != null && I().alive(lit) && faith(lit) != "" && faith(lit) != "pagan") { lock("moot", "Lithuania is already " + faith(lit)); return }
    if (!ready) { if (q > KR.close && S.offers == 0) lock("separate", "Lithuania or Poland gone"); return }
    if (faith(pol) != "catholic" || atWar(pol, lit)) {
        if (q > KR.close && S.offers == 0 && lock("separate", "Poland could not propose in the window"))
            I().chronicle("No union was made between Poland and Lithuania.")
        return
    }
    if (S.offers == 0 && S.nextQ < 0) {
        if (q > KR.close) { lock("separate", "no offer in the window"); return }
        if (S.forced || q >= KR.last || I().roll100() < 25) { S.forced = false; propose(lit, pol) }
        return
    }
    if (S.nextQ >= 0 && q >= S.nextQ && S.nextQ < 999999) {
        if (q > KR.final) { lock("separate", "the second offer never came"); return }
        propose(lit, pol)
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
::dlva_baptism_probe <- function() {
    local S = st()
    foreach (k, v in S.locks) log("lock " + k + " = " + v.outcome + " at " + I().label(v.q) + " (" + v.detail + ")")
    local lit = byName("lithuania"), pol = byName("poland")
    log("offers " + S.offers + ", next " + S.nextQ + "; lithuania " + (lit == null ? "-" : faith(lit)) + ", poland " + (pol == null ? "-" : faith(pol)))
}
::dlva_baptism_force <- function() { st().forced = true; log("next quarter in the window proposes (call ::dlva_inc_tick())") }
log("loaded")
