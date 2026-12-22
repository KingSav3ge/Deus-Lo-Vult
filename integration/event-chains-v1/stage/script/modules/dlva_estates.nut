// ============================================================================
// Estates of the realm - the clergy, the nobles and the towns each stand with the
// crown, from 0 to 100. Own M2EX script (DLVA, T!DEMARCH), free for other modders.
// Needs the event engine (::dlvaInc); the Estates page needs the panel kit.
//   Each year, for every realm, each estate moves towards what the crown gives it:
//     clergy  the ruler's piety (0..10 -> 0..100)
//     nobles  the lords' average loyalty (0..10 -> 0..100)
//     towns   low taxes and quiet streets (tax level and unrest across the towns)
//   by CFG.pull of the gap, plus anything the crown has done for them since.
//   Effects, once a year:
//     clergy high: the capital is calmer         low: the ruler loses a point of piety
//     nobles high: every lord gains loyalty      low: every lord loses loyalty
//     towns  high: CFG.townGold florins a town   low: the largest town grows restless
//   Demands: every CFG.askEvery years the estate lowest under CFG.low asks something
//   of the crown (a card): give it and the estate gains CFG.gain; refuse and it loses CFG.loss.
//   AI realms answer on their own.
// Console: sq ::dlva_estates_status()   Log: "[ESTATES]".
// ============================================================================
local CFG = {
    start = 50, pull = 25, high = 70, low = 30,
    townGold = 40, calm = 2, unrest = 2,
    askEvery = 6, gain = 20, loss = 10,
    gift = 500, feast = 600, lowerTax = 0, aiYes = 50, rowH = 150
}
local NAMES = { clergy = "The clergy", nobles = "The nobles", towns = "The towns" }
local ORDER = ["clergy", "nobles", "towns"]
local function I() { return ::dlvaInc }
local function K() { return ::dlvaUI.kit }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }
local function log(m) { try { println("[ESTATES] " + m) } catch (e) {} }
local function st() { return I().store("estates", { realms = {}, year = -1, asked = {} }) }
local function clamp(n) { return n < 0 ? 0 : (n > 100 ? 100 : n) }
local function of(f) {
    local R = st().realms
    if (!(f.name in R)) R[f.name] <- { clergy = CFG.start, nobles = CFG.start, towns = CFG.start }
    return R[f.name]
}
::dlvaEstates <- { function get(f, e) { return of(f)[e] }, function add(f, e, n) { local s = of(f); s[e] = clamp(s[e] + n) } }

// What each estate would settle at, 0..100.
local function aims(f) {
    local piety = 0, loyal = 0, lords = 0, tax = 0, unrest = 0, towns = f.settlementCount
    try { local r = f.leader; if (r != null) piety = r.piety } catch (e) {}
    for (local i = 0; i < f.characterRecordCount; i++) {
        local r = f.characterRecord(i)
        try { if (r != null && r.isAlive && r.isMale && !r.isChild && !r.isLeader()) { loyal += r.loyalty; lords++ } } catch (e) {}
    }
    for (local j = 0; j < towns; j++) {
        local s = f.settlement(j)
        try { tax += s.taxLevel; unrest += s.turmoil > 0 ? 1 : 0 } catch (e) {}
    }
    local t = towns == 0 ? 50 : 100 - (tax * 100) / (towns * 3) / 2 - (unrest * 50) / towns
    return { clergy = clamp(piety * 10), nobles = clamp(lords == 0 ? 50 : (loyal * 10) / lords), towns = clamp(t) }
}
local function largest(f) {
    local best = null, pop = -1
    for (local i = 0; i < f.settlementCount; i++) { local s = f.settlement(i); try { if (s.population > pop) { pop = s.population; best = s } } catch (e) {} }
    return best
}
local function lordsBy(f, n) {
    for (local i = 0; i < f.characterRecordCount; i++) {
        local r = f.characterRecord(i)
        try { if (r != null && r.isAlive && r.isMale && !r.isChild && !r.isLeader()) { local v = r.loyalty + n; r.loyalty = v < 0 ? 0 : (v > 10 ? 10 : v) } } catch (e) {}
    }
}
local function effects(f, s) {
    if (s.clergy >= CFG.high) try { local c = f.capital; if (c != null) c.turmoil = c.turmoil > CFG.calm ? c.turmoil - CFG.calm : 0 } catch (e) {}
    if (s.clergy <= CFG.low) try { local r = f.leader; if (r != null && r.piety > 0) r.piety = r.piety - 1 } catch (e) {}
    if (s.nobles >= CFG.high) lordsBy(f, 1)
    if (s.nobles <= CFG.low) lordsBy(f, -1)
    if (s.towns >= CFG.high) try { f.money = f.money + CFG.townGold * f.settlementCount } catch (e) {}
    if (s.towns <= CFG.low) try { local b = largest(f); if (b != null) b.turmoil = b.turmoil + CFG.unrest } catch (e) {}
}

// ---------------------------------------------------------------- demands
local ASKS = {
    clergy = { title = "The clergy ask for a gift", text = "The bishops of {realm} say the crown has forgotten the Church. They ask for " + CFG.gift + " florins for their churches.\n\nAccept: give the gift.\nDecline: refuse them.", cost = CFG.gift },
    nobles = { title = "The nobles ask for their due", text = "The great lords of {realm} complain that the crown rewards them poorly. They ask for a feast and gifts worth " + CFG.feast + " florins.\n\nAccept: hold the feast.\nDecline: refuse them.", cost = CFG.feast },
    towns = { title = "The towns ask for lower taxes", text = "The burghers of {realm} say they are taxed beyond bearing. They ask that no town pay more than the normal rate.\n\nAccept: lower every high tax to normal.\nDecline: keep the taxes.", cost = 0 }
}
local function grant(f, e) {
    local a = ASKS[e]
    if (a.cost > 0) { if (f.money < a.cost) return false; f.money = f.money - a.cost }
    if (e == "towns") for (local i = 0; i < f.settlementCount; i++) { local s = f.settlement(i); try { if (s.taxLevel > 1) s.taxLevel = 1 } catch (e2) {} }
    return true
}
I().handle("estate", {
    function accept(d) {
        local f = I().factionById(d.fid)
        if (f == null || !I().alive(f)) return
        if (grant(f, d.e)) { ::dlvaEstates.add(f, d.e, CFG.gain); I().chronicle(I().fname(f) + ": the crown met a demand of " + NAMES[d.e].tolower() + ".") }
        else { ::dlvaEstates.add(f, d.e, -CFG.loss); I().news("The treasury is short", "There was not enough gold to meet the demand of " + NAMES[d.e].tolower() + ".", [f.id]) }
    },
    function decline(d) {
        local f = I().factionById(d.fid)
        if (f == null || !I().alive(f)) return
        ::dlvaEstates.add(f, d.e, -CFG.loss)
        I().chronicle(I().fname(f) + ": the crown refused a demand of " + NAMES[d.e].tolower() + ".")
    },
    function ai(d) { return I().roll100() < CFG.aiYes }
})
local function fill(text, f) { local i = text.indexof("{realm}"); return i == null ? text : text.slice(0, i) + I().fname(f) + text.slice(i + 7) }

local function step(q) {
    local S = st(), year = q / 4
    if (year == S.year || !wanted("estates")) return
    S.year = year
    foreach (f in I().factions()) {
        if (!I().alive(f) || f.name == "slave") continue
        local s = of(f), aim = aims(f)
        foreach (e in ORDER) s[e] = clamp(s[e] + ((aim[e] - s[e]) * CFG.pull) / 100)
        effects(f, s)
        local last = f.name in S.asked ? S.asked[f.name] : -99
        if (year - last < CFG.askEvery) continue
        local low = null
        foreach (e in ORDER) if (s[e] < CFG.low && (low == null || s[e] < s[low])) low = e
        if (low == null) continue
        S.asked[f.name] <- year
        I().ask("estate", f.id, ASKS[low].title, fill(ASKS[low].text, f), { fid = f.id, e = low })
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })

// ---------------------------------------------------------------- the Estates page
local function draw(a) {
    local k = K(), f = I().player()
    if (f == null) return
    local s = of(f), aim = aims(f), y = a.y
    k.label("Each estate drifts each year towards what the crown gives it. Above " + CFG.high + " it helps the realm, below " + CFG.low + " it hurts it and makes demands.", a.x, y, a.w, 26, 15, k.C.muted, -1)
    y += 40
    local why = { clergy = "Follows the ruler's piety. Above: a calmer capital. Below: the ruler loses piety.",
                  nobles = "Follows your lords' loyalty. Above: every lord gains loyalty. Below: every lord loses it.",
                  towns = "Follows low taxes and quiet streets. Above: " + CFG.townGold + " florins a town each year. Below: the largest town grows restless." }
    foreach (e in ORDER) {
        local v = s[e], col = v >= CFG.high ? k.C.good : (v <= CFG.low ? k.C.warn : k.C.body)
        k.card(a.x, y, a.w, CFG.rowH - 14)
        k.text(NAMES[e], a.x + 16, y + 12, 19, k.C.gold)
        k.label(v + " of 100, moving towards " + aim[e], a.x + a.w - 420, y + 14, 400, 24, 16, col, 1)
        k.bar(a.x + 16, y + 50, a.w - 32, 18, v / 100.0, col)
        k.label(why[e], a.x + 16, y + 82, a.w - 32, 24, 14, k.C.body, -1)
        y += CFG.rowH
    }
}
try {
    K().register({ id = "estates", parent = "realm", page = "Estates", name = "Estates", title = "The Estates", subtitle = "Clergy, nobles and towns", order = 18, icon = "tab_realm",
        tip = "Estates: how the clergy, the nobles and the towns stand with the crown", draw = draw })
} catch (e) { log("panel kit unavailable: " + e) }

::dlva_estates_status <- function() {
    local f = I().player()
    if (f == null) { log("no player"); return "no player" }
    local s = of(f), r = f.name + ": clergy " + s.clergy + ", nobles " + s.nobles + ", towns " + s.towns
    log(r); return r
}
log("loaded")
