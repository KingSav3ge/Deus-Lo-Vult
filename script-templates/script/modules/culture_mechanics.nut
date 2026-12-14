// ############################################################################
// TEMPLATE: culture_mechanics.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: culture
//
// WHAT IT DOES
//   One living mechanic per faction culture (tournaments, communes, boyars, court intrigue,
//   mamluks/iqta, trans-Saharan trade, monsoon trade, steppe tribute, etc.) with a 'Ways of Your People'
//   panel page.
//
// NOT YET TESTED IN GAME (14 Dec 2026)
//   Console commands are now confirmed in the game state before they count (see M2EX-NOTES.md, section 4).
//
// CHANGE THESE FOR YOUR MOD
//   Culture names (descr_cultures), trait names, costs, odds. Each culture's block is independent:
//   delete the ones you do not need.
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
//   .addTrait, .capital, .characterRecord, .createUnit, .cultureName, .diplomacyWith, .displayName,
//   .faction, .factionCount, .heir, .isPlayerControlled, .leader, .localFaction, .money, .population,
//   .religionId, .religionName, .removeTrait, .runConsoleCommand, .runScriptCommand, .settlement,
//   .settlementCount, .stratText, .traitLevel, .turmoil, .turnNumber,
//   ::Campaign.current().diplomacyWith, ::Campaign.current().turnNumber, ::events.on,
//   ::game.cultureName, ::game.faction, ::game.factionCount, ::game.localFaction, ::game.religionName,
//   ::game.runConsoleCommand, ::game.runScriptCommand, ::game.stratText, ::game.turnNumber,
//   ::persistent.dlvaCultures, ::persistent.dlvaFaiths
//
// DEPENDS ON / SHARES:  ::dlvaCulturesVolatile, ::dlvaUI, ::persistent.dlvaCultures, ::persistent.dlvaFaiths
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Cultures - one living mechanic per culture (design note, 2026-12-05: "anything
// that makes the game more alive and engaging"). M2EX squi module: lives in
// <game>\script\modules\ and is required by script\main.nut with the others.
//
// northern_european  Tournaments: host one at the capital (florins); up to four
//                    generals win DLVA_Tourney, the capital's unrest clears.
// southern_european  Communes: a rich city asks for a charter. Grant it (income
//                    every year, a little unrest) or refuse (unrest). Ports send
//                    merchant fleets: florins per port every year.
// eastern_european   Boyars: a new ruler must buy the boyars' goodwill or three
//                    towns stir. Frontier villages grow as settlers arrive.
// greek              Imperial court: an intrigue every ten years (a purple-born
//                    heir, or a schemer at court). Gold diplomacy: buy peace.
// middle_eastern     Mamluks: buy a regiment at the capital; too many and they may
//                    rise. Iqta: governors hold land grants (income, DLVA_Muqta).
// north_african +    Trans-Saharan trade: every peaceful north_african/african
// african            pair earns gold for both every year. North Africa: ribat
//                    volunteers (Mutatawwi'a) join a realm at war. West Africa:
//                    a Muslim ruler may make the Hajj (fame, piety, favour);
//                    griots sing a ruler's conquests (DLVA_GriotFame 1-3).
// east_african       Monsoon trade: ports earn twice a year. Ethiopian
//                    Christian rulers carry the Solomonic claim.
// steppe             Tribute: weaker settled neighbours at peace pay every two
//                    years (a player may refuse, which means war). Winter
//                    pastures: herds winter in steppe towns (population).
// mesoamerican       Tribute empire: subject towns pay every year. The New Fire:
//                    every 52 years (1195, 1247, 1299 ...) joy or dread.
// nativeindian       Confederacies: peoples of the culture take up a kinsman's
//                    war against an outsider. Autumn hunts feed small towns.
//
// Screen: "Culture" page of the panel kit, console sq ::dlva_cultures_toggle().
// Probe:  sq ::dlva_cultures_probe()   Log lines start with "[CULTURE]".
// Save state: ::persistent.dlvaCultures.
// ============================================================================

local P = "[CULTURE] "
// random numbers: Quirrel keeps rand in the "math" module; fall back to ::rand, then a small LCG
local RNG = { f = null, s = 1180 }
try { RNG.f = require("math").rand } catch (e) {}
local function dlvaRnd() {
    if (RNG.f != null) { try { return RNG.f() } catch (e) { RNG.f = null } }
    try { return ::rand() } catch (e) {}
    RNG.s = (RNG.s * 1103515245 + 12345) & 0x7fffffff
    return RNG.s >> 8
}
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }

local CFG = {
    tourneyCost = 3000, tourneyCooldown = 16, tourneyGenerals = 4,
    charterMinPop = 12000, charterChance = 12, charterIncome = 200, charterRefuseTurmoil = 4,
    portFleet = 80,
    boyarPerTown = 400, boyarMax = 6000, boyarTurmoil = 3,
    frontierMaxPop = 2500, frontierGrowth = 6,
    courtEvery = 40, peaceCost = 4000,
    mamlukCost = 2500, mamlukUnit = "Mamluks", mamlukCoupChance = 3,
    iqtaIncome = 80,
    saharaGold = 250, saharaPairsMax = 5,
    ribatUnit = "Mutatawwi'a", ribatChance = 6, ribatCooldown = 12,
    hajjCost = 15000, hajjFavour = 3,
    monsoon = 160,
    tributeEvery = 8, tribute = 400, tributeRange = 140,
    pastureGrowth = 3,
    subjectTribute = 70, newFireJoy = 70,
    confederacyChance = 25, confederacyRange = 150,
    huntGrowth = 5, huntMaxPop = 4000,
    startYear = 1180, turnsPerYear = 4,
}
// unit types each faction actually owns in export_descr_unit (built by tools/culture_units; a unit outside
// its ownership has no battle models for the faction). Factions missing here cannot buy or receive them.
local MAMLUK_UNIT = { abbasids = "Mamluks", ahmadilis = "Ghulams", ayyubids = "Mamluks", bavandids = "Ghulams", derbent = "Ghulams", ghurids = "Ghulams", hormuz = "Ghulams", kerman_seljuks = "Ghulams", khuzestan = "Ghulams", khwarezm = "Ghulams", kish = "Ghulams", nishapur = "Ghulams", persians = "Ghulams", salghurids = "Ghulams", shirvan = "Ghulams", uyunids = "Mamluks", uyunids_qatif = "Mamluks", yazd = "Ghulams" }
local RIBAT_UNIT = { almohads = "Mutatawwi'a", berbers = "Mutatawwi'a", fezzan = "Mutatawwi'a" }
local NEW_FIRE = [1195, 1247, 1299, 1351, 1403, 1455, 1507, 1559, 1611, 1663]
local CULTURE_NAME = { northern_european = "Northern European", southern_european = "Southern European",
    eastern_european = "Eastern European", greek = "Greek", middle_eastern = "Middle Eastern",
    north_african = "North African", african = "West African", east_african = "East African",
    steppe = "Steppe", mesoamerican = "Mesoamerican", nativeindian = "Native American" }
local CULTURE_TEXT = {
    northern_european = ["Tournaments", "Host a tournament at your capital. Up to four of your generals win renown in the lists (chivalry and command), and the capital forgets its grievances."],
    southern_european = ["Communes and merchant fleets", "Rich cities ask for charters: grant one for a yearly income at the price of a little unrest, or refuse and face the city's anger. Every port sends out merchant fleets each year."],
    eastern_european = ["Boyars and the frontier", "When a new ruler takes the throne the boyars expect gifts; refuse and three towns stir. Settlers flow into small frontier villages, which grow faster."],
    greek = ["The imperial court", "Every ten years the court stirs: a purple-born heir, or a schemer among your generals. Gold buys peace from an enemy."],
    middle_eastern = ["Mamluks and iqta", "Buy mamluk regiments at your capital, but a realm that leans on too many slave soldiers may see them rise. Governors hold iqta land grants: income, and a weaker loyalty."],
    north_african = ["Caravans and ribats", "Every West African realm you are at peace with sends caravans of gold each year, and you profit as much. In war, volunteers from the ribats come to fight."],
    african = ["Gold, griots and the Hajj", "Every North African realm you are at peace with trades salt for your gold each year. Griots sing your ruler's conquests. A Muslim ruler may make the Hajj."],
    east_african = ["The monsoon trade", "Your ports earn on the Indian Ocean winds twice a year. Christian rulers of Ethiopia carry the Solomonic claim."],
    steppe = ["Tribute and pastures", "Weaker settled neighbours at peace pay tribute every two years; one that refuses invites war. Herds winter in your towns."],
    mesoamerican = ["Tribute and the New Fire", "Subject towns pay tribute every year. Every 52 years the New Fire is drilled: joy if it catches, dread if the omens fail."],
    nativeindian = ["Confederacies and hunts", "When an outsider attacks one of your kin, other peoples of your culture may take up the war. Autumn hunts feed the small towns."],
}

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaCultures" in ::persistent)) ::persistent.dlvaCultures <- {}
        local s = ::persistent.dlvaCultures
        foreach (k in ["cool", "rulers", "reignStart", "charters", "mamluks", "pending", "confed"]) if (!(k in s)) s[k] <- (k == "pending" ? [] : {})
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) {}
    if (!("dlvaCulturesVolatile" in getroottable()))
        ::dlvaCulturesVolatile <- { cool = {}, rulers = {}, reignStart = {}, charters = {}, mamluks = {}, pending = [], confed = {}, news = [], lastTurn = -1 }
    return ::dlvaCulturesVolatile
}

// ---------------------------------------------------------------- game access
local function turn() {
    try { return ::game.turnNumber() } catch (e) {}
    try { return ::Campaign.current().turnNumber } catch (e) {}
    return 0
}
local function year() { return CFG.startYear + turn() / CFG.turnsPerYear }
local function season() { return turn() % CFG.turnsPerYear }   // 0 spring 1 summer 2 autumn 3 winter
local function factions() {
    local out = []
    try { local n = ::game.factionCount(); for (local i = 0; i < n; i++) { local f = ::game.faction(i); if (f != null) out.append(f) } } catch (e) {}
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
local function playerFaction() {
    try { local f = ::game.localFaction(); if (f != null) return f } catch (e) {}
    foreach (f in factions()) if (isPlayer(f)) return f
    return null
}
local function factionByName(n) { foreach (f in factions()) if (fname(f) == n) return f; return null }
local function cultureOf(f) {
    local id = null
    try { id = f.cultureId } catch (e) {}
    if (id == null) try { id = f.record.cultureId } catch (e) {}
    if (id == null) return null
    try { return ::game.cultureName(id).tolower() } catch (e) { return null }
}
local function faithOf(f) {
    try { local n = ::game.religionName(f.religionId); if (n != null && n != "") return n.tostring().tolower() } catch (e) {}
    try { local n = f.religionName; if (n != null) return n.tostring().tolower() } catch (e) {}
    try { return ::campaign.religionName(f.religion).tostring().tolower() } catch (e) {}
    return null
}
local function settlements(f) {
    local out = []
    try { for (local i = 0; i < f.settlementCount; i++) { local s = f.settlement(i); if (s != null) out.append(s) } } catch (e) {}
    return out
}
local function capital(f) { try { local c = f.capital; if (c != null) return c } catch (e) {} local a = settlements(f); return a.len() > 0 ? a[0] : null }
local function xyOf(s) { try { return [s.tileX, s.tileY] } catch (e) { return null } }
local function dist2(a, b) { if (a == null || b == null) return 999999999; local dx = a[0] - b[0], dy = a[1] - b[1]; return dx * dx + dy * dy }
local function label(s) {
    try { local t = ::game.stratText(s.name); if (t != null && t != "") return t } catch (e) {}
    try { return s.name } catch (e) { return "?" }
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
local function money(f) { try { return f.money } catch (e) { return 0 } }
local function addMoney(f, n) {
    if (f == null || n == 0) return
    // one direct write: a console call that shows up late could otherwise be repeated and pay twice
    try { f.money = f.money + n } catch (e) { log("money failed: " + e) }
}
local function atWar(a, b) {
    try { local d = ::Campaign.current().diplomacyWith(a.id, b.id); if (d != null) return d.state == 600 } catch (e) {}
    try { local st = ::Campaign.current().diplomacyWith(a, b); return st.stance == 2 || st.isAtWar } catch (e) {}
    return false
}
local function setStance(a, b, st) { console("diplomatic_stance", fname(a) + " " + fname(b) + " " + st, st == "war" ? @() atWar(a, b) : null) }
local function createUnit(s, unit) {
    try {
        local a = s.army, before = a == null ? 0 : a.unitCount
        if (a != null && a.createUnit(unit, 0, 0, 0, -1) != null && a.unitCount > before) return true
    } catch (e) { log("create_unit: " + e) }
    log("create_unit " + unit + " at " + S(s.name) + " failed")
    return false
}
local function addTurmoil(s, n) { try { local v = s.turmoil + n; s.turmoil = v < 0 ? 0 : v } catch (e) {} }
local function grow(s, pct, maxPop) {
    try { local p = s.population; if (maxPop != null && p > maxPop) return; s.population = p + p * pct / 100 } catch (e) {}
}
local function records(f) {
    local out = []
    try { for (local i = 0; i < f.characterRecordCount; i++) { local r = f.characterRecord(i); if (r == null) continue; try { if (!r.valid || !r.isAlive) continue } catch (e) {} out.append(r) } } catch (e) {}
    return out
}
local function setTrait(rec, trait, level) {
    if (rec == null) return
    local cur = 0; try { cur = rec.traitLevel(trait) } catch (e) {}
    if (cur == level) return
    try { if (level <= 0) rec.removeTrait(trait); else rec.addTrait(trait, level) } catch (e) { log("trait " + trait + " failed: " + e) }
}
local function leaderRec(f) { try { return f.leader } catch (e) { return null } }
local function recName(r) { try { return r.fullName } catch (e) {} try { return r.displayName } catch (e) {} return null }
local function generals(f) {
    local out = []
    foreach (r in records(f)) { local ch = null; try { ch = r.character } catch (e) {} local a = null; try { a = ch.army } catch (e) {} if (a != null) out.append(r) }
    return out
}
local function chance(pct) { return dlvaRnd() % 100 < pct }
local function news(f, text) {
    local s = store(); local me = playerFaction()
    local mine = me != null && f != null && fname(me) == fname(f)
    if (mine || f == null) { s.news.insert(0, "Turn " + turn() + ": " + text); while (s.news.len() > 30) s.news.pop(); try { ::dlvaUI.kit.toast(text, 600) } catch (e) {} }
    log(text)
}
local function cool(key, turns) {
    local s = store(), t = turn()
    if ((key in s.cool) && s.cool[key] > t) return false
    s.cool[key] <- t + turns; return true
}
local function coolLeft(key) { local s = store(); return (key in s.cool) ? s.cool[key] - turn() : 0 }
local function pend(f, kind, data) {
    local s = store()
    foreach (p in s.pending) if (p.kind == kind && p.faction == fname(f)) return
    data.kind <- kind; data.faction <- fname(f); data.turn <- turn()
    s.pending.append(data)
}

// ---------------------------------------------------------------- northern_european: tournaments
function dlva_cultures_tourney(f) {
    if (f == null || money(f) < CFG.tourneyCost || !cool("tourney_" + fname(f), CFG.tourneyCooldown)) return false
    addMoney(f, -CFG.tourneyCost)
    local gs = generals(f), n = 0
    foreach (r in gs) { if (n >= CFG.tourneyGenerals) break; setTrait(r, "DLVA_Tourney", 1); n++ }
    local c = capital(f); if (c != null) try { c.turmoil = 0 } catch (e) {}
    news(f, fname(f) + " holds a tournament at " + (c == null ? "court" : label(c)) + ". " + n + " knights win renown in the lists.")
    return true
}
local function tickNorthern(f) {
    if (isPlayer(f)) return
    if (money(f) > 15000 && chance(6)) dlva_cultures_tourney(f)
}

// ---------------------------------------------------------------- southern_european: communes, fleets
function dlva_cultures_charter(f, sname, grant) {
    local s = store(), key = fname(f) + ":" + sname
    foreach (st in settlements(f)) {
        if (st.name != sname) continue
        if (grant) { s.charters[key] <- true; addTurmoil(st, 1); news(f, label(st) + " receives its charter. The commune will pay its dues each year.") }
        else { addTurmoil(st, CFG.charterRefuseTurmoil); news(f, label(st) + " is refused a charter. The streets are angry.") }
        return true
    }
    return false
}
local function tickSouthern(f) {
    local s = store(), ports = 0, chartered = 0
    foreach (st in settlements(f)) {
        local p = null; try { p = st.port } catch (e) {}
        if (p != null) ports++
        if ((fname(f) + ":" + st.name) in s.charters) chartered++
    }
    if (season() == 0) {
        local gain = ports * CFG.portFleet + chartered * CFG.charterIncome
        if (gain > 0) { addMoney(f, gain); if (isPlayer(f)) news(f, "Merchant fleets and chartered communes bring in " + gain + " florins.") }
    }
    if (dlvaRnd() % 100 >= CFG.charterChance || !cool("charter_" + fname(f), 8)) return
    local cap = capital(f)
    foreach (st in settlements(f)) {
        local pop = 0; try { pop = st.population } catch (e) {}
        if (pop < CFG.charterMinPop || (cap != null && st.name == cap.name) || ((fname(f) + ":" + st.name) in s.charters)) continue
        if (isPlayer(f)) { pend(f, "charter", { settlement = st.name, text = label(st) + " asks for a charter of liberties." }); news(f, label(st) + " asks for a charter. Answer on the Culture page.") }
        else { local lvl = 0; try { lvl = st.level } catch (e) {} dlva_cultures_charter(f, st.name, lvl >= 4) }
        return
    }
}

// ---------------------------------------------------------------- eastern_european: boyars, frontier
local function boyarPrice(f) { local p = settlements(f).len() * CFG.boyarPerTown; return p > CFG.boyarMax ? CFG.boyarMax : p }
function dlva_cultures_boyars(f, pay) {
    if (pay) { local p = boyarPrice(f); addMoney(f, -p); news(f, "The boyars accept " + p + " florins and kiss the new ruler's hand."); return true }
    local all = settlements(f), n = 0
    while (n < 3 && all.len() > 0) { local i = dlvaRnd() % all.len(); addTurmoil(all[i], CFG.boyarTurmoil); all.remove(i); n++ }
    news(f, "The boyars are refused their gifts. " + n + " towns stir against the new ruler.")
    return true
}
local function tickEastern(f, newRuler) {
    if (newRuler && turn() > 0) {
        if (isPlayer(f)) { pend(f, "boyars", { price = boyarPrice(f), text = "The boyars expect " + boyarPrice(f) + " florins from the new ruler." }); news(f, "The boyars wait on the new ruler. Answer on the Culture page.") }
        else dlva_cultures_boyars(f, money(f) > boyarPrice(f) * 2)
    }
    if (season() == 1) foreach (st in settlements(f)) { local lvl = 9; try { lvl = st.level } catch (e) {} if (lvl <= 1) grow(st, CFG.frontierGrowth, CFG.frontierMaxPop) }
}

// ---------------------------------------------------------------- greek: court, gold diplomacy
function dlva_cultures_buy_peace(f, foe) {
    if (f == null || foe == null || !atWar(f, foe) || money(f) < CFG.peaceCost) return false
    addMoney(f, -CFG.peaceCost); addMoney(foe, CFG.peaceCost); setStance(f, foe, "neutral")
    news(f, fname(f) + " pays " + CFG.peaceCost + " florins in gold and silk; " + fname(foe) + " makes peace.")
    return true
}
local function tickGreek(f) {
    if (cool("court_" + fname(f), CFG.courtEvery) && turn() > 0) {
        local heir = null; try { heir = f.heir } catch (e) {}
        if (heir != null && chance(50)) { setTrait(heir, "DLVA_Porphyrogennetos", 1); news(f, "The court hails " + S(recName(heir)) + " as born in the purple.") }
        else {
            local gs = generals(f), l = leaderRec(f), cand = []
            foreach (r in gs) if (r != l) cand.append(r)
            if (cand.len() > 0) { local r = cand[dlvaRnd() % cand.len()]; setTrait(r, "DLVA_CourtSchemer", 1); news(f, "Whispers at court: " + S(recName(r)) + " schemes for the throne.") }
        }
    }
    if (isPlayer(f) || money(f) < CFG.peaceCost * 2 || !chance(8)) return
    local mine = settlements(f).len()
    foreach (o in factions()) if (alive(o) && fname(o) != fname(f) && fname(o) != "slave" && atWar(f, o) && settlements(o).len() > mine) { dlva_cultures_buy_peace(f, o); return }
}

// ---------------------------------------------------------------- middle_eastern: mamluks, iqta
function dlva_cultures_mamluks(f) {
    local c = capital(f); if (c == null || money(f) < CFG.mamlukCost) return false
    local unit = (fname(f) in MAMLUK_UNIT) ? MAMLUK_UNIT[fname(f)] : null
    if (unit == null || !createUnit(c, unit)) return false
    addMoney(f, -CFG.mamlukCost)
    local s = store(), n = fname(f); s.mamluks[n] <- ((n in s.mamluks) ? s.mamluks[n] : 0) + 1
    news(f, "A regiment of mamluks is bought for " + label(c) + ".")
    return true
}
local function tickMiddleEastern(f) {
    local s = store(), n = fname(f), m = (n in s.mamluks) ? s.mamluks[n] : 0
    local towns = settlements(f).len()
    if (!isPlayer(f) && (n in MAMLUK_UNIT) && money(f) > 12000 && m < towns / 3 && chance(5)) dlva_cultures_mamluks(f)
    if (m > towns / 2 + 1 && chance(CFG.mamlukCoupChance)) {
        local c = capital(f); if (c != null) addTurmoil(c, 6)
        s.mamluks[n] <- m / 2
        news(f, "The mamluks of " + fname(f) + " rise in the capital and must be bought back.")
    }
    if (season() == 0) {
        local g = 0
        foreach (st in settlements(f)) {
            local gov = null; try { gov = st.governor } catch (e) {}
            if (gov == null) continue
            g++; try { setTrait(gov.record, "DLVA_Muqta", 1) } catch (e) {}
        }
        if (g > 0) { addMoney(f, g * CFG.iqtaIncome); if (isPlayer(f)) news(f, g + " iqta holders send in " + (g * CFG.iqtaIncome) + " florins.") }
    }
}

// ---------------------------------------------------------------- north_african / african: Sahara, ribats, Hajj, griots
local function tickSahara(byCulture) {
    if (season() != 2) return
    local north = ("north_african" in byCulture) ? byCulture.north_african : [], south = ("african" in byCulture) ? byCulture.african : []
    local count = {}
    foreach (a in north) foreach (b in south) {
        if (atWar(a, b)) continue
        foreach (f in [a, b]) { local n = fname(f); count[n] <- ((n in count) ? count[n] : 0) + 1 }
    }
    foreach (n, c in count) {
        local f = factionByName(n); if (f == null) continue
        local k = c > CFG.saharaPairsMax ? CFG.saharaPairsMax : c
        addMoney(f, k * CFG.saharaGold)
        if (isPlayer(f)) news(f, "Caravans cross the Sahara: " + (k * CFG.saharaGold) + " florins from " + c + " trading partners.")
    }
}
local function tickNorthAfrican(f) {
    local war = false
    foreach (o in factions()) if (alive(o) && fname(o) != fname(f) && fname(o) != "slave" && atWar(f, o)) { war = true; break }
    if (!war || !chance(CFG.ribatChance) || !cool("ribat_" + fname(f), CFG.ribatCooldown)) return
    local all = settlements(f); if (all.len() == 0) return
    local st = all[dlvaRnd() % all.len()]
    local unit = (fname(f) in RIBAT_UNIT) ? RIBAT_UNIT[fname(f)] : null
    if (unit != null && createUnit(st, unit)) news(f, "Volunteers from the ribats come to " + label(st) + " to fight.")
}
function dlva_cultures_hajj(f) {
    local l = leaderRec(f)
    if (l == null || faithOf(f) != "islam" && faithOf(f) != "ibadi" && faithOf(f) != "shia") return false
    if (money(f) < CFG.hajjCost) return false
    try { if (l.traitLevel("DLVA_Hajji") > 0) return false } catch (e) {}
    addMoney(f, -CFG.hajjCost); setTrait(l, "DLVA_Hajji", 1)
    try { local fs = ::persistent.dlvaFaiths.favour, n = fname(f); local v = ((n in fs) ? fs[n] : 5) + CFG.hajjFavour; fs[n] <- v > 10 ? 10 : v } catch (e) {}
    news(null, S(recName(l)) + " of " + fname(f) + " makes the Hajj, scattering gold all the way to Mecca.")
    return true
}
local function tickWestAfrican(f, newRuler) {
    local s = store(), n = fname(f), l = leaderRec(f)
    if (newRuler || !(n in s.reignStart)) s.reignStart[n] <- settlements(f).len()
    local gained = settlements(f).len() - s.reignStart[n]
    local lvl = gained >= 10 ? 3 : (gained >= 5 ? 2 : (gained >= 2 ? 1 : 0))
    if (l != null && lvl > 0) { local had = 0; try { had = l.traitLevel("DLVA_GriotFame") } catch (e) {} if (lvl > had) { setTrait(l, "DLVA_GriotFame", lvl); news(f, "The griots sing of " + S(recName(l)) + "'s conquests.") } }
    if (!isPlayer(f) && money(f) > CFG.hajjCost * 2 && chance(3)) dlva_cultures_hajj(f)
}

// ---------------------------------------------------------------- east_african: monsoon, Solomonic claim
local function tickEastAfrican(f) {
    if (season() == 0 || season() == 2) {
        local ports = 0
        foreach (st in settlements(f)) { local p = null; try { p = st.port } catch (e) {} if (p != null) ports++ }
        if (ports > 0) { addMoney(f, ports * CFG.monsoon); if (isPlayer(f)) news(f, "The monsoon fills your harbours: " + (ports * CFG.monsoon) + " florins.") }
    }
    local l = leaderRec(f)
    local n = fname(f)
    if (l != null && faithOf(f) == "oriental" && (n == "zagwe" || n == "shewa" || n == "damot")) setTrait(l, "DLVA_Solomonic", 1)
}

// ---------------------------------------------------------------- steppe: tribute, pastures
function dlva_cultures_tribute(payer, khan, pay) {
    if (pay) { addMoney(payer, -CFG.tribute); addMoney(khan, CFG.tribute); news(payer, fname(payer) + " pays " + CFG.tribute + " florins in tribute to " + fname(khan) + "."); news(khan, fname(payer) + " pays tribute to " + fname(khan) + ".") }
    else { setStance(khan, payer, "war"); news(payer, fname(payer) + " refuses tribute. " + fname(khan) + " rides to war."); news(khan, fname(payer) + " refuses tribute: war.") }
    return true
}
local function tickSteppe(f) {
    if (season() == 3) foreach (st in settlements(f)) grow(st, CFG.pastureGrowth, null)
    if (!cool("tribute_" + fname(f), CFG.tributeEvery) || turn() == 0) return
    local c = xyOf(capital(f)), mine = settlements(f).len(), near = []
    foreach (o in factions()) {
        if (!alive(o) || fname(o) == fname(f) || fname(o) == "slave" || cultureOf(o) == "steppe" || atWar(f, o)) continue
        if (settlements(o).len() >= mine || dist2(xyOf(capital(o)), c) > CFG.tributeRange * CFG.tributeRange) continue
        near.append(o)
    }
    if (near.len() > 0) {
        local o = near[(turn() / CFG.tributeEvery) % near.len()]
        if (isPlayer(o)) { pend(o, "tribute", { khan = fname(f), text = fname(f) + " demands " + CFG.tribute + " florins in tribute." }); news(o, fname(f) + " demands tribute. Answer on the Culture page.") }
        else dlva_cultures_tribute(o, f, money(o) > CFG.tribute * 3 || chance(50))
    }
}

// ---------------------------------------------------------------- mesoamerican: tribute empire, New Fire
local function tickMeso(f) {
    if (season() == 0) {
        local cap = capital(f), n = 0
        foreach (st in settlements(f)) if (cap == null || st.name != cap.name) n++
        if (n > 0) { addMoney(f, n * CFG.subjectTribute); if (isPlayer(f)) news(f, n + " subject towns send tribute: " + (n * CFG.subjectTribute) + " florins.") }
    }
    if (season() != 0) return
    local y = year()
    foreach (fy in NEW_FIRE) if (fy == y && cool("newfire_" + fname(f) + "_" + y, 8)) {
        if (chance(CFG.newFireJoy)) { foreach (st in settlements(f)) { try { st.turmoil = 0 } catch (e) {} grow(st, 5, null) } news(f, "The New Fire catches on the Hill of the Star. The world will last another 52 years: " + fname(f) + " rejoices.") }
        else { foreach (st in settlements(f)) addTurmoil(st, 3); news(f, "The New Fire is slow to catch. Dread spreads through the towns of " + fname(f) + ".") }
    }
}

// ---------------------------------------------------------------- nativeindian: confederacies, hunts
local function tickNative(f, byCulture) {
    if (season() == 2) foreach (st in settlements(f)) grow(st, CFG.huntGrowth, CFG.huntMaxPop)
    local s = store(), kin = byCulture.nativeindian, c = xyOf(capital(f))
    foreach (o in factions()) {
        if (!alive(o) || fname(o) == "slave" || !atWar(f, o)) continue
        local oc = cultureOf(o); if (oc == "nativeindian") continue
        foreach (k in kin) {
            if (fname(k) == fname(f) || isPlayer(k) || atWar(k, o) || atWar(k, f)) continue
            local key = fname(k) + ">" + fname(o); if (key in s.confed) continue
            if (dist2(xyOf(capital(k)), c) > CFG.confederacyRange * CFG.confederacyRange) continue
            s.confed[key] <- turn()
            if (chance(CFG.confederacyChance)) { setStance(k, o, "war"); news(null, fname(k) + " takes up the war of its kin " + fname(f) + " against " + fname(o) + ".") }
        }
    }
}

function dlva_cultures_resolve(p, yes) {
    local f = factionByName(p.faction); if (f == null) return
    if (p.kind == "charter") dlva_cultures_charter(f, p.settlement, yes)
    else if (p.kind == "boyars") dlva_cultures_boyars(f, yes && money(f) >= p.price)
    else if (p.kind == "tribute") { local k = factionByName(p.khan); if (k != null) dlva_cultures_tribute(f, k, yes && money(f) >= CFG.tribute) }
}
// ---------------------------------------------------------------- turn
local function onTurn() {
    local s = store(), t = turn()
    if (s.lastTurn == t) return
    s.lastTurn = t
    try {
        local byCulture = {}
        foreach (f in factions()) {
            if (!alive(f) || fname(f) == "slave") continue
            local c = cultureOf(f); if (c == null) continue
            if (!(c in byCulture)) byCulture[c] <- []
            byCulture[c].append(f)
        }
        if (!("nativeindian" in byCulture)) byCulture.nativeindian <- []
        foreach (c, list in byCulture) foreach (f in list) {
            local n = fname(f), r = recName(leaderRec(f)), newRuler = (n in s.rulers) && r != null && s.rulers[n] != r
            if (r != null) s.rulers[n] <- r
            try {
                if (c == "northern_european") tickNorthern(f)
                else if (c == "southern_european") tickSouthern(f)
                else if (c == "eastern_european") tickEastern(f, newRuler)
                else if (c == "greek") tickGreek(f)
                else if (c == "middle_eastern") tickMiddleEastern(f)
                else if (c == "north_african") tickNorthAfrican(f)
                else if (c == "african") tickWestAfrican(f, newRuler)
                else if (c == "east_african") tickEastAfrican(f)
                else if (c == "steppe") tickSteppe(f)
                else if (c == "mesoamerican") tickMeso(f)
                else if (c == "nativeindian") tickNative(f, byCulture)
            } catch (e) { log(n + " (" + c + ") failed: " + e) }
        }
        tickSahara(byCulture)
        // stale player decisions lapse after 8 turns (refusal)
        local keep = []
        foreach (p in s.pending) if (t - p.turn < 8) keep.append(p); else dlva_cultures_resolve(p, false)
        s.pending = keep
    } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())

// ---------------------------------------------------------------- screen
local ui = { peaceList = null, peaceTurn = -1 }
local function K() { return ::dlvaUI.kit }
local function act(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local function drawScreen(a) {
    local k = K(), me = playerFaction()
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    local s = store(), c = cultureOf(me), x = a.x, y = a.y, w = a.w, h = a.h
    local info = (c != null && c in CULTURE_TEXT) ? CULTURE_TEXT[c] : null
    // left: the culture and its ways
    k.card(x, y, 340, h)
    k.label((c != null && c in CULTURE_NAME) ? CULTURE_NAME[c] : S(c), x, y + 16, 340, 34, 24, k.C.gold, 0, true)
    if (info == null) { k.para("Your culture has no special ways yet.", x + 20, y + 70, 300, 60, 14, k.C.muted); return }
    k.label(info[0], x, y + 52, 340, 26, 17, k.C.body, 0)
    k.rule(x + 30, y + 84, 280)
    k.para(info[1], x + 20, y + 100, 300, 180, 14, k.C.muted)
    local by = y + 290, bw = 300
    if (c == "northern_european") {
        local left = coolLeft("tourney_" + fname(me)), can = left <= 0 && money(me) >= CFG.tourneyCost
        if (k.button("Host a tournament  (" + CFG.tourneyCost + ")", x + 20, by, bw, 36, can, left > 0 ? "The lists are ready again in " + left + " turns." : "Up to four generals win renown."))
            act(function() { dlva_cultures_tourney(me) })
    } else if (c == "middle_eastern") {
        local n = fname(me), m = (n in s.mamluks) ? s.mamluks[n] : 0
        local mu = (fname(me) in MAMLUK_UNIT) ? MAMLUK_UNIT[fname(me)] : null
        if (k.button("Buy mamluks  (" + CFG.mamlukCost + ")", x + 20, by, bw, 36, mu != null && money(me) >= CFG.mamlukCost, mu == null ? "No slave-soldier regiments serve your realm." : "A regiment of " + mu + " at your capital. Bought so far: " + m + "; more than half your town count risks a rising."))
            act(function() { dlva_cultures_mamluks(me) })
        k.label("Mamluk regiments bought: " + m, x, by + 46, 340, 22, 13, m > settlements(me).len() / 2 ? k.C.warn : k.C.muted, 0)
    } else if (c == "african") {
        local l = leaderRec(me), done = false; try { done = l.traitLevel("DLVA_Hajji") > 0 } catch (e) {}
        local muslim = faithOf(me) == "islam" || faithOf(me) == "ibadi" || faithOf(me) == "shia"
        if (k.button("Make the Hajj  (" + CFG.hajjCost + ")", x + 20, by, bw, 36, muslim && !done && money(me) >= CFG.hajjCost,
                !muslim ? "Only a Muslim ruler makes the Hajj." : (done ? "Your ruler has made the Hajj." : "Fame, piety and favour with your faith's leader.")))
            act(function() { dlva_cultures_hajj(me) })
    } else if (c == "greek") {
        if (ui.peaceList == null || ui.peaceTurn != turn()) {
            ui.peaceList = []; foreach (o in factions()) if (alive(o) && fname(o) != fname(me) && fname(o) != "slave" && atWar(me, o)) ui.peaceList.append(fname(o))
            ui.peaceTurn = turn()
        }
        k.label("Buy peace (" + CFG.peaceCost + " florins)", x, by, 340, 24, 15, k.C.gold, 0, true)
        local top = by + 30, listH = y + h - top - 12, rowH = 38
        local first = k.scrolled("culture_peace", x + 20, top, bw, listH, ui.peaceList.len(), rowH)
        for (local i = first; i < ui.peaceList.len() && (i - first + 1) * rowH <= listH; i++) {
            local n = ui.peaceList[i], yy = top + (i - first) * rowH
            if (k.button(n, x + 20, yy, bw - 34, 32, money(me) >= CFG.peaceCost, "Gold and silk for peace with " + n))
                act(function() { dlva_cultures_buy_peace(me, factionByName(n)); ui.peaceTurn = -1 })
        }
        if (ui.peaceList.len() == 0) k.para("You are at war with no one.", x + 20, top, bw, 30, 14, k.C.muted)
    }
    // right: decisions and chronicle
    local rx = x + 360, rw = w - 360
    local mine = []; foreach (p in s.pending) if (p.faction == fname(me)) mine.append(p)
    k.text("Decisions (" + mine.len() + ")", rx, y, 19, k.C.gold, true)
    local top = y + 32, rowH = 86
    local listH = rowH * (mine.len() < 3 ? mine.len() : 3)
    if (mine.len() == 0) {
        k.para("No decisions awaiting your response.", rx, top, rw, 30, 15, k.C.muted)
        listH = 40
    }
    local first = k.scrolled("culture_decisions", rx, top, rw, listH, mine.len(), rowH)
    for (local i = first; i < mine.len() && (i - first + 1) * rowH <= listH; i++) {
        local p = mine[i], cy = top + (i - first) * rowH, cw = rw - 34
        k.card(rx, cy, cw, rowH - 8)
        k.para(p.text, rx + 12, cy + 8, cw - 262, 41, 14)
        k.label((8 - (turn() - p.turn)) + " turns to respond", rx + 12, cy + 50, cw - 262, 20, 13, k.C.warn, -1)
        local yesL = p.kind == "charter" ? "Grant" : "Pay", noL = "Refuse"
        local decision = p.kind + "|" + p.turn + "|" + p.text
        local accepted = k.button(yesL, rx + cw - 232, cy + 22, 104, 34, true, null, false, decision)
        local refused = k.button(noL, rx + cw - 116, cy + 22, 104, 34, true, null, false, decision)
        if (accepted || refused) act(function() {
            foreach (j, pending in s.pending) {
                if (pending != p) continue
                dlva_cultures_resolve(p, accepted)
                s.pending.remove(j)
                break
            }
        })
    }
    local cy = top + listH + 4
    k.rule(rx, cy + 4, rw - 10); cy += 24
    k.text("Chronicle", rx, cy, 18, k.C.gold, true); cy += 30
    k.feed("culture_news", s.news, rx, cy, rw, y + h - cy)
}
try {
    ::dlvaUI.kit.register({ id = "cultures", name = "Culture", title = "Ways of Your People", subtitle = "Cultural traditions, decisions, and news", order = 5, icon = "tab_realm",
        tip = "Culture: the ways of your people, and what waits on your decision", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }

// ---------------------------------------------------------------- console
function dlva_cultures_toggle() { try { return ::dlvaUI.kit.toggle("cultures") } catch (e) { return false } }
function dlva_cultures_probe() {
    local me = playerFaction(), counts = {}
    foreach (f in factions()) { local c = S(cultureOf(f)); counts[c] <- ((c in counts) ? counts[c] : 0) + 1 }
    log("player " + S(fname(me)) + " culture " + S(cultureOf(me)) + " turn " + turn() + " year " + year() + " season " + season())
    foreach (c, n in counts) log("culture " + c + ": " + n + " factions")
    return "see system.log.txt"
}
function dlva_cultures_force_turn() { store().lastTurn = -1; onTurn() }
log("loaded")
