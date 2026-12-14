// ############################################################################
// TEMPLATE: faith_yearly_practices.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: faith
//
// WHAT IT DOES
//   One yearly practice per faith (pilgrimage, monastic endowment, waqf, financiers, omens, sacred
//   groves, ...), with player cards and AI rules.
//
// NOT YET TESTED IN GAME (14 Dec 2026)
//   Console commands are now confirmed in the game state before they count (see M2EX-NOTES.md, section 4), and the Hindu and Buddhist practices were added.
//
// CHANGE THESE FOR YOUR MOD
//   Faith names (descr_religions), traits, costs, sites. Reads ::persistent.dlvaFaiths from faith_leaders_and_holy_wars.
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
//   .addTrait, .capital, .characterRecord, .diplomacyWith, .displayName, .faction, .factionCount,
//   .isPlayerControlled, .leader, .localFaction, .money, .population, .religionId, .religionName,
//   .removeTrait, .runConsoleCommand, .runScriptCommand, .settlement, .settlementCount, .stratText,
//   .traitLevel, .turmoil, .turnNumber, ::Campaign.current().diplomacyWith,
//   ::Campaign.current().turnNumber, ::events.on, ::game.faction, ::game.factionCount,
//   ::game.localFaction, ::game.religionName, ::game.runConsoleCommand, ::game.runScriptCommand,
//   ::game.stratText, ::game.turnNumber, ::persistent.dlvaFaithWays, ::persistent.dlvaFaiths
//
// DEPENDS ON / SHARES:  ::dlvaFaithWaysVolatile, ::dlvaUI, ::persistent.dlvaFaithWays, ::persistent.dlvaFaiths
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Faith Ways - one living practice per faith (design note, 2026-12-07: "make sure
// every culture, religion and group of peoples is fleshed out as much as
// possible"). Councils, leaders and holy wars stay in faith_leaders_and_holy_wars.nut; this
// module gives every faith something of its own to do, every year.
//
// catholic    Pilgrimage: the ruler goes to Rome, Compostela or Jerusalem
//             (DLVA_Pilgrim, favour +2).
// orthodox    Monastic endowment: endow a monastery in a town; it calms and
//             grows each spring for 20 years.
// oriental    Timkat: the tabot procession each spring calms every town.
// nestorian   Physicians and scribes: income from every non-Christian court
//             at peace nearby (they serve at those courts).
// islam       Waqf: endow a pious foundation in a town; its unrest falls each
//             spring for 20 years.
// shia        Ashura mourning each year binds the realm; Da'wa missionaries
//             stir unrest in an enemy's towns.
// ibadi       Kitman and zuhur: at peace the imamate prospers (income per
//             town); at war its towns stand firm (unrest falls).
// judaism     Financiers: borrow from the community's bankers, repay with
//             interest after five years. Radhanite trade pays each autumn.
// tengriism   Spring omens: the shamans read the sky (DLVA_SkyFavour for the
//             year, or an ill omen). Pay to have them read again.
// pagan       Midsummer at the sacred groves grows small towns; a sacrifice to
//             Perkunas blesses the generals for the year.
// african     The Ifa oracle: consult it for a harvest, peace, or a warning.
//             Ancestors bless a new ruler.
// sun         Festival of the Sun calms the realm each summer; dedicate a
//             temple at the capital (growth, favour).
// spirit      Vision quests: a young leader seeks a spirit guide
//             (DLVA_SpiritGuide).
// heretic     The Perfecti preach (towns grow), and Catholic neighbours
//             persecute: shelter the Perfecti or a town suffers.
// hinduism    Tirtha: pilgrims to the temple towns leave gifts each autumn.
// buddhism    Merit: gifts to the Sangha each spring calm every town.
// protestant  The printing press: large towns earn from pamphlets, and the
//             Reformation stirs a nearby Catholic town each year.
//
// Screen: "Faith" page of the panel kit (order 7). Console:
//   sq ::dlva_faithways_toggle()   sq ::dlva_faithways_probe()
// Log lines start with "[FAITHWAYS]". Save state: ::persistent.dlvaFaithWays.
// ============================================================================

local P = "[FAITHWAYS] "
local RNG = { f = null, s = 1213 }
try { RNG.f = require("math").rand } catch (e) {}
local function dlvaRnd() {
    if (RNG.f != null) { try { return RNG.f() } catch (e) { RNG.f = null } }
    try { return ::rand() } catch (e) {}
    RNG.s = (RNG.s * 1103515245 + 12345) & 0x7fffffff
    return RNG.s >> 8
}
local function log(m) { try { println(P + m) } catch (e) {} }
local function joinA(a) { local o = ""; foreach (i, v in a) o += (i > 0 ? ", " : "") + v; return o }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }

local CFG = {
    startYear = 1180, turnsPerYear = 4,
    pilgrimCost = 6000, pilgrimFavour = 2,
    monasteryCost = 3000, endowTurns = 80, endowGrowth = 2,
    timkatPerTown = 40,
    physicianIncome = 150, physicianMax = 5, physicianRange = 170,
    waqfCost = 4000,
    dawaCost = 2500, dawaTowns = 2, dawaTurmoil = 3, dawaCooldown = 12,
    kitmanIncome = 60,
    tirthaIncome = 60, meritPerTown = 40,
    loan = 10000, loanRepay = 12500, loanTurns = 20, radhanite = 90,
    shamanCost = 1000, skyGood = 60,
    groveGrowth = 3, groveMaxLevel = 2, perkunasCost = 2000, perkunasGenerals = 4,
    oracleCost = 1500, oracleCooldown = 8,
    festivalPerTown = 50, templeCost = 5000, templeGrowth = 5, templeFavour = 2, templeCooldown = 40,
    visionCooldown = 12,
    perfectiGrowth = 2, persecuteChance = 25, shelterCost = 1500,
    pamphletPop = 8000, pamphletIncome = 60, reformRange = 160,
}

local FAITH_NAME = { catholic = "Catholic", orthodox = "Orthodox", oriental = "Oriental Churches", islam = "Sunni Islam",
    shia = "Shia Islam", ibadi = "Ibadi Islam", tengriism = "Tengri", pagan = "Baltic and Finnic Old Faiths",
    african = "African Traditional Faiths", sun = "Sun Worship", spirit = "Local Spirit Traditions",
    judaism = "Judaism", heretic = "Cathars", nestorian = "Church of the East", protestant = "Protestant", hinduism = "Hindu and Jain Faiths", buddhism = "Buddhism" }
local FAITH_TEXT = {
    catholic   = ["Pilgrimage", "Your ruler may take the pilgrim's staff to Rome, Compostela or Jerusalem. He returns known for his piety, and the Pope looks on your realm with favour."],
    orthodox   = ["Monastic endowments", "Endow a monastery in one of your towns. The monks calm the town and draw settlers to it every spring for twenty years."],
    oriental   = ["Timkat", "Every spring the tabot, the image of the Ark, is carried in procession to the water. Every town that sees it forgets its grievances, for a small offering."],
    nestorian  = ["Physicians and scribes", "Your churchmen serve as physicians, scribes and astronomers at the courts of Muslim, Tengri and other non-Christian rulers. Every such court at peace near you pays for their service each year."],
    islam      = ["Waqf", "Endow a waqf, a pious foundation of mosques, schools and fountains, in one of your towns. Its unrest falls every spring for twenty years."],
    shia       = ["Ashura and the Da'wa", "Each year the mourning of Ashura binds your realm together. Your missionaries can be sent among an enemy's people to stir them against their rulers."],
    ibadi      = ["Kitman and zuhur", "In peace the imamate keeps its quiet ways and prospers: every town pays a little more. In war it comes into the open, and its towns stand firm."],
    judaism    = ["Financiers and the Radhanites", "The community's bankers will lend 10,000 florins, to be repaid with interest after five years. Radhanite merchants trade from Spain to China and pay each autumn."],
    tengriism  = ["Omens of the Eternal Sky", "Every spring the shamans read the sky. A good omen blesses your ruler for the year; an ill one unsettles the towns. A shaman can be paid to read again."],
    pagan      = ["Sacred groves", "At midsummer the people gather at the sacred groves, and the small towns grow. A sacrifice to Perkunas blesses your generals until the next spring."],
    african    = ["The Ifa oracle and the ancestors", "Consult the babalawo of Ifa: the oracle may promise a harvest, bring peace to your capital, or warn of what is to come. The ancestors bless each new ruler."],
    sun        = ["Festivals of the Sun", "Every summer the great festival of the Sun calms the realm, for an offering from each town. Dedicate a new temple at your capital for growth and the high priest's favour."],
    spirit     = ["Vision quests", "A young leader of your people goes alone into the wild to fast and seek a spirit guide. He returns with a name and a vision."],
    heretic    = ["The Perfecti", "The Perfecti preach in your towns and the faithful multiply. Catholic neighbours persecute them: shelter the Perfecti, or a town suffers."],
    hinduism   = ["Tirtha", "Pilgrims travel to the temples and river crossings of your realm. Each autumn every town gains a little from their gifts."],
    buddhism   = ["Merit and the Sangha", "Each spring your realm gives robes, food and lamp oil to the monasteries. For a small offering from each town, its people are calmed."],
    protestant = ["The printing press", "Large towns print books and pamphlets and pay for it. Each year the Reformation's preachers stir unrest in a nearby Catholic town."],
}
local SEASON_TRAITS = ["DLVA_SkyFavour", "DLVA_PerkunasBlessing"]
local PILGRIM_PLACE = ["Rome", "Santiago de Compostela", "Jerusalem"]

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaFaithWays" in ::persistent)) ::persistent.dlvaFaithWays <- {}
        local s = ::persistent.dlvaFaithWays
        foreach (k in ["cool", "endow", "loans", "rulers", "shelter"]) if (!(k in s)) s[k] <- {}
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) {}
    if (!("dlvaFaithWaysVolatile" in getroottable()))
        ::dlvaFaithWaysVolatile <- { cool = {}, endow = {}, loans = {}, rulers = {}, shelter = {}, news = [], lastTurn = -1 }
    return ::dlvaFaithWaysVolatile
}

// ---------------------------------------------------------------- game access
local function turn() {
    try { return ::game.turnNumber() } catch (e) {}
    try { return ::Campaign.current().turnNumber } catch (e) {}
    return 0
}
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
local function near(a, b, range) { return dist2(xyOf(capital(a)), xyOf(capital(b))) <= range * range }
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
local function atWarAny(f) {
    foreach (o in factions()) if (alive(o) && fname(o) != fname(f) && fname(o) != "slave" && atWar(f, o)) return true
    return false
}
local function addTurmoil(s, n) { try { local v = s.turmoil + n; s.turmoil = v < 0 ? 0 : v } catch (e) {} }
local function turmoilOf(s) { try { return s.turmoil } catch (e) { return 0 } }
local function levelOf(s) { try { return s.level } catch (e) { return 9 } }
local function grow(s, pct) { try { local p = s.population; s.population = p + p * pct / 100 } catch (e) {} }
local function records(f) {
    local out = []
    try { for (local i = 0; i < f.characterRecordCount; i++) { local r = f.characterRecord(i); if (r == null) continue; try { if (!r.valid || !r.isAlive) continue } catch (e) {} out.append(r) } } catch (e) {}
    return out
}
local function traitLevel(rec, trait) { try { return rec.traitLevel(trait) } catch (e) { return 0 } }
local function setTrait(rec, trait, level) {
    if (rec == null) return
    if (traitLevel(rec, trait) == level) return
    try { if (level <= 0) rec.removeTrait(trait); else rec.addTrait(trait, level) } catch (e) { log("trait " + trait + " failed: " + e) }
}
local function leaderRec(f) { try { return f.leader } catch (e) { return null } }
local function recName(r) { try { return r.fullName } catch (e) {} try { return r.displayName } catch (e) {} return null }
local function ageOf(r) { try { return r.age } catch (e) { return 30 } }
local function generals(f) {
    local out = []
    foreach (r in records(f)) { local ch = null; try { ch = r.character } catch (e) {} local a = null; try { a = ch.army } catch (e) {} if (a != null) out.append(r) }
    return out
}
local function chance(pct) { return dlvaRnd() % 100 < pct }
local function pick(a) { return a.len() == 0 ? null : a[dlvaRnd() % a.len()] }
local function news(f, text) {
    local s = store(), me = playerFaction()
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
// favour with the faith's leader lives in faith_leaders_and_holy_wars (0..10)
local function addFavour(f, n) {
    try { local fs = ::persistent.dlvaFaiths.favour, k = fname(f); local v = ((k in fs) ? fs[k] : 5) + n; fs[k] <- v < 0 ? 0 : (v > 10 ? 10 : v) } catch (e) {}
}
local function worstTown(f) {
    local best = null, bt = -1
    foreach (st in settlements(f)) { local t = turmoilOf(st); if (t > bt) { bt = t; best = st } }
    return best
}
local function endowedTown(f) {
    local s = store(), n = fname(f), best = null, bt = -1
    foreach (st in settlements(f)) {
        if ((n + ":" + st.name) in s.endow) continue
        local t = turmoilOf(st); if (t > bt) { bt = t; best = st }
    }
    return best
}

// ---------------------------------------------------------------- actions (player buttons and AI)
function dlva_faithways_pilgrim(f) {
    local l = leaderRec(f)
    if (l == null || faithOf(f) != "catholic" || money(f) < CFG.pilgrimCost || traitLevel(l, "DLVA_Pilgrim") > 0) return false
    addMoney(f, -CFG.pilgrimCost); setTrait(l, "DLVA_Pilgrim", 1); addFavour(f, CFG.pilgrimFavour)
    news(null, S(recName(l)) + " of " + fname(f) + " returns from pilgrimage to " + pick(PILGRIM_PLACE) + ".")
    return true
}
function dlva_faithways_endow(f, kind) {
    local cost = kind == "waqf" ? CFG.waqfCost : CFG.monasteryCost
    if (money(f) < cost) return false
    local st = endowedTown(f); if (st == null) return false
    addMoney(f, -cost)
    store().endow[fname(f) + ":" + st.name] <- { kind = kind, until = turn() + CFG.endowTurns }
    addTurmoil(st, -2)
    news(f, kind == "waqf" ? "A waqf is endowed at " + label(st) + ": a mosque, a school and a fountain for the town." : "A monastery is endowed at " + label(st) + ". The monks begin to clear the land.")
    return true
}
function dlva_faithways_dawa(f, foe) {
    if (f == null || foe == null || !atWar(f, foe) || money(f) < CFG.dawaCost || !cool("dawa_" + fname(f), CFG.dawaCooldown)) return false
    addMoney(f, -CFG.dawaCost)
    local towns = settlements(foe), n = 0
    while (n < CFG.dawaTowns && towns.len() > 0) { local i = dlvaRnd() % towns.len(); addTurmoil(towns[i], CFG.dawaTurmoil); towns.remove(i); n++ }
    news(f, "Da'wa missionaries slip into " + n + " towns of " + fname(foe) + " and turn the people against their rulers.")
    return true
}
function dlva_faithways_loan(f) {
    local s = store(), n = fname(f)
    if (faithOf(f) != "judaism" || (n in s.loans)) return false
    addMoney(f, CFG.loan); s.loans[n] <- turn() + CFG.loanTurns
    news(f, "The bankers lend " + CFG.loan + " florins. " + CFG.loanRepay + " fall due in five years.")
    return true
}
local function readOmens(f, paid) {
    local l = leaderRec(f); if (l == null) return
    if (chance(CFG.skyGood)) {
        setTrait(l, "DLVA_SkyFavour", 1); foreach (st in settlements(f)) addTurmoil(st, -2)
        news(f, "The shamans of " + fname(f) + " read a fair sky: Tengri favours " + S(recName(l)) + " this year.")
    } else {
        setTrait(l, "DLVA_SkyFavour", 0); foreach (st in settlements(f)) addTurmoil(st, 1)
        news(f, "The shamans of " + fname(f) + " read an ill omen" + (paid ? " again" : "") + ". The towns are uneasy.")
    }
}
function dlva_faithways_shaman(f) {
    local l = leaderRec(f)
    if (l == null || money(f) < CFG.shamanCost || traitLevel(l, "DLVA_SkyFavour") > 0 || !cool("shaman_" + fname(f), 4)) return false
    addMoney(f, -CFG.shamanCost); readOmens(f, true)
    return true
}
function dlva_faithways_perkunas(f) {
    if (money(f) < CFG.perkunasCost || !cool("perkunas_" + fname(f), 4)) return false
    addMoney(f, -CFG.perkunasCost)
    local n = 0
    foreach (r in generals(f)) { if (n >= CFG.perkunasGenerals) break; setTrait(r, "DLVA_PerkunasBlessing", 1); n++ }
    news(f, "A white horse is given to Perkunas in the sacred grove. " + n + " commanders ride under the thunder god's eye until spring.")
    return true
}
function dlva_faithways_oracle(f) {
    if (money(f) < CFG.oracleCost || !cool("oracle_" + fname(f), CFG.oracleCooldown)) return false
    addMoney(f, -CFG.oracleCost)
    local r = dlvaRnd() % 3, c = capital(f)
    if (r == 0) { foreach (st in settlements(f)) grow(st, 3); news(f, "The babalawo casts the palm nuts: Ifa promises a rich harvest. The towns grow.") }
    else if (r == 1) { if (c != null) try { c.turmoil = 0 } catch (e) {} news(f, "Ifa counsels patience, and the capital is at peace.") }
    else { local w = worstTown(f); if (w != null) addTurmoil(w, -3); news(f, "Ifa warns of trouble at " + (w == null ? "home" : label(w)) + ". Sacrifices are made there in time.") }
    return true
}
function dlva_faithways_temple(f) {
    local c = capital(f)
    if (c == null || money(f) < CFG.templeCost || !cool("temple_" + fname(f), CFG.templeCooldown)) return false
    addMoney(f, -CFG.templeCost); grow(c, CFG.templeGrowth); addFavour(f, CFG.templeFavour)
    news(f, "A new temple to the Sun is dedicated at " + label(c) + ". Pilgrims crowd its steps.")
    return true
}
function dlva_faithways_vision(f) {
    if (!cool("vision_" + fname(f), CFG.visionCooldown)) return false
    local young = []
    foreach (r in records(f)) if (traitLevel(r, "DLVA_SpiritGuide") == 0 && ageOf(r) < 30) young.append(r)
    if (young.len() == 0) foreach (r in records(f)) if (traitLevel(r, "DLVA_SpiritGuide") == 0) young.append(r)
    local r = pick(young); if (r == null) return false
    setTrait(r, "DLVA_SpiritGuide", 1)
    news(f, S(recName(r)) + " returns from his vision quest with a spirit guide.")
    return true
}
function dlva_faithways_shelter(f) {
    local s = store()
    if (money(f) < CFG.shelterCost || ((fname(f) in s.shelter) && s.shelter[fname(f)] > turn())) return false
    addMoney(f, -CFG.shelterCost); s.shelter[fname(f)] <- turn() + 4
    news(f, "The Perfecti are hidden in castles and farmhouses. The persecutors find no one this year.")
    return true
}

// ---------------------------------------------------------------- yearly practices (all factions)
local function tickFaith(f, faith, newRuler, all) {
    local s = store(), n = fname(f), sea = season(), ai = !isPlayer(f)
    if (faith == "catholic") {
        if (ai && money(f) > CFG.pilgrimCost * 3 && chance(3)) dlva_faithways_pilgrim(f)
    } else if (faith == "orthodox" || faith == "islam") {
        if (ai && money(f) > (faith == "islam" ? CFG.waqfCost : CFG.monasteryCost) * 3 && chance(4)) dlva_faithways_endow(f, faith == "islam" ? "waqf" : "monastery")
    } else if (faith == "oriental") {
        if (sea == 0) {
            local cost = settlements(f).len() * CFG.timkatPerTown
            if (money(f) >= cost) { addMoney(f, -cost); foreach (st in settlements(f)) addTurmoil(st, -2); if (!ai) news(f, "Timkat: the tabot goes down to the water in every town. Offerings: " + cost + " florins.") }
        }
    } else if (faith == "nestorian") {
        if (sea == 2) {
            local k = 0
            foreach (o in all) {
                local of = faithOf(o)
                if (fname(o) == n || of == "catholic" || of == "orthodox" || of == "oriental" || of == "nestorian" || of == "protestant") continue
                if (!atWar(f, o) && near(f, o, CFG.physicianRange)) k++
            }
            if (k > CFG.physicianMax) k = CFG.physicianMax
            if (k > 0) { addMoney(f, k * CFG.physicianIncome); if (!ai) news(f, "Physicians and scribes at " + k + " foreign courts send home " + (k * CFG.physicianIncome) + " florins.") }
        }
    } else if (faith == "shia") {
        if (sea == 0) { foreach (st in settlements(f)) addTurmoil(st, -1); if (!ai) news(f, "Ashura: the realm mourns the Imam Husayn together.") }
        if (ai && money(f) > CFG.dawaCost * 3 && chance(5)) foreach (o in all) if (fname(o) != n && atWar(f, o) && faithOf(o) == "islam") { dlva_faithways_dawa(f, o); break }
    } else if (faith == "ibadi") {
        if (sea == 0) {
            if (atWarAny(f)) { foreach (st in settlements(f)) addTurmoil(st, -2); if (!ai) news(f, "Zuhur: the imamate stands openly in arms, and its towns stand with it.") }
            else { local g = settlements(f).len() * CFG.kitmanIncome; addMoney(f, g); if (!ai) news(f, "Kitman: the imamate keeps its quiet ways and prospers: " + g + " florins.") }
        }
    } else if (faith == "hinduism") {
        if (sea == 2) { local g = settlements(f).len() * CFG.tirthaIncome; addMoney(f, g); if (!ai) news(f, "Pilgrims fill the temple towns and leave gifts: " + g + " florins.") }
    } else if (faith == "buddhism") {
        if (sea == 0) {
            local cost = settlements(f).len() * CFG.meritPerTown
            if (money(f) >= cost) { addMoney(f, -cost); foreach (st in settlements(f)) addTurmoil(st, -2); if (!ai) news(f, "Gifts to the Sangha earn merit for the realm (" + cost + " florins). The towns are calm.") }
        }
    } else if (faith == "judaism") {
        if (sea == 2) { addMoney(f, settlements(f).len() * CFG.radhanite); if (!ai) news(f, "Radhanite merchants return from the East: " + (settlements(f).len() * CFG.radhanite) + " florins.") }
        if (ai && money(f) < 1000 && !(n in s.loans) && chance(20)) dlva_faithways_loan(f)
    } else if (faith == "tengriism") {
        if (sea == 0) readOmens(f, false)
    } else if (faith == "pagan") {
        if (sea == 1) { foreach (st in settlements(f)) if (levelOf(st) <= CFG.groveMaxLevel) grow(st, CFG.groveGrowth); if (!ai) news(f, "Midsummer fires burn in the sacred groves. The villages grow.") }
        if (ai && sea == 0 && money(f) > CFG.perkunasCost * 3 && atWarAny(f) && chance(30)) dlva_faithways_perkunas(f)
    } else if (faith == "african") {
        if (newRuler && turn() > 0) { local l = leaderRec(f); foreach (st in settlements(f)) addTurmoil(st, -2); news(f, "The ancestors are honoured at the installation of " + S(recName(l)) + ". The realm takes heart.") }
        if (ai && money(f) > CFG.oracleCost * 4 && chance(6)) dlva_faithways_oracle(f)
    } else if (faith == "sun") {
        if (sea == 1) {
            local cost = settlements(f).len() * CFG.festivalPerTown
            if (money(f) >= cost) { addMoney(f, -cost); foreach (st in settlements(f)) addTurmoil(st, -2); if (!ai) news(f, "The festival of the Sun fills every town with music and offerings (" + cost + " florins).") }
        }
        if (ai && money(f) > CFG.templeCost * 3 && chance(4)) dlva_faithways_temple(f)
    } else if (faith == "spirit") {
        if (ai && chance(6)) dlva_faithways_vision(f)
    } else if (faith == "heretic") {
        if (sea == 1) foreach (st in settlements(f)) grow(st, CFG.perfectiGrowth)
        if (sea == 3) {
            local persecutor = null
            foreach (o in all) if (fname(o) != n && faithOf(o) == "catholic" && near(f, o, CFG.reformRange)) { persecutor = o; break }
            if (persecutor != null && chance(CFG.persecuteChance)) {
                if ((n in s.shelter) && s.shelter[n] > turn()) news(f, fname(persecutor) + " sends inquisitors, but the Perfecti are hidden.")
                else { local st = pick(settlements(f)); if (st != null) { addTurmoil(st, 3); news(f, fname(persecutor) + " persecutes the Perfecti. " + label(st) + " is in uproar.") } }
            }
            if (ai && persecutor != null && money(f) > CFG.shelterCost * 3) dlva_faithways_shelter(f)
        }
    } else if (faith == "protestant") {
        if (sea == 0) {
            local k = 0
            foreach (st in settlements(f)) { local p = 0; try { p = st.population } catch (e) {} if (p >= CFG.pamphletPop) k++ }
            if (k > 0) { addMoney(f, k * CFG.pamphletIncome); if (!ai) news(f, "The presses of " + k + " towns pay " + (k * CFG.pamphletIncome) + " florins.") }
            foreach (o in all) if (fname(o) != n && faithOf(o) == "catholic" && near(f, o, CFG.reformRange)) {
                local st = pick(settlements(o)); if (st != null) { addTurmoil(st, 1); news(o, "Reformation preachers stir " + label(st) + ".") }
                break
            }
        }
    }
}
local function tickEndowments() {
    local s = store(), t = turn(), keep = {}
    foreach (key, e in s.endow) {
        if (e.until <= t) continue
        keep[key] <- e
        if (season() != 0) continue
        local cut = key.indexof(":"); if (cut == null) continue
        local f = factionByName(key.slice(0, cut)), sn = key.slice(cut + 1); if (f == null) continue
        foreach (st in settlements(f)) if (st.name == sn) { addTurmoil(st, -1); if (e.kind == "monastery") grow(st, CFG.endowGrowth) }
    }
    s.endow = keep
}
local function tickLoans() {
    local s = store(), t = turn(), keep = {}
    foreach (n, due in s.loans) {
        if (due > t) { keep[n] <- due; continue }
        local f = factionByName(n); if (f == null) continue
        addMoney(f, -CFG.loanRepay); news(f, "The bankers are repaid: " + CFG.loanRepay + " florins.")
    }
    s.loans = keep
}

// ---------------------------------------------------------------- turn
local function onTurn() {
    local s = store(), t = turn()
    if (s.lastTurn == t) return
    s.lastTurn = t
    try {
        local all = []
        foreach (f in factions()) if (alive(f) && fname(f) != "slave") all.append(f)
        // seasonal blessings lapse each spring before the new year's rites
        if (season() == 0) foreach (f in all) foreach (r in records(f)) foreach (tr in SEASON_TRAITS) if (traitLevel(r, tr) > 0) setTrait(r, tr, 0)
        foreach (f in all) {
            local n = fname(f), r = recName(leaderRec(f)), newRuler = (n in s.rulers) && r != null && s.rulers[n] != r
            if (r != null) s.rulers[n] <- r
            local faith = faithOf(f); if (faith == null) continue
            try { tickFaith(f, faith, newRuler, all) } catch (e) { log(n + " (" + faith + ") failed: " + e) }
        }
        tickEndowments()
        tickLoans()
        local seen = {}
        foreach (f in all) { local fa = faithOf(f); if (fa != null) seen[fa] <- ((fa in seen) ? seen[fa] : 0) + 1 }
        local parts = []; foreach (fa, n in seen) parts.append(fa + " " + n)
        log("turn " + t + " season " + season() + " | factions by faith: " + joinA(parts) + " | endowments " + s.endow.len() + ", loans " + s.loans.len())
    } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())

// ---------------------------------------------------------------- screen
local ui = { foes = null, foesTurn = -1 }
local function K() { return ::dlvaUI.kit }
local function act(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local function drawScreen(a) {
    local k = K(), me = playerFaction()
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    local s = store(), faith = faithOf(me), x = a.x, y = a.y, w = a.w, h = a.h, n = fname(me)
    local info = (faith != null && faith in FAITH_TEXT) ? FAITH_TEXT[faith] : null
    k.card(x, y, 340, h)
    k.label((faith != null && faith in FAITH_NAME) ? FAITH_NAME[faith] : S(faith), x, y + 16, 340, 34, 24, k.C.gold, 0, true)
    if (info == null) { k.para("Your faith has no special practice yet.", x + 20, y + 70, 300, 60, 14, k.C.muted); return }
    k.label(info[0], x, y + 52, 340, 26, 17, k.C.body, 0)
    k.rule(x + 30, y + 84, 280)
    k.para(info[1], x + 20, y + 100, 300, 180, 14, k.C.muted)
    local by = y + 290, bw = 300, l = leaderRec(me)
    if (faith == "catholic") {
        local done = traitLevel(l, "DLVA_Pilgrim") > 0
        if (k.button("Go on pilgrimage  (" + CFG.pilgrimCost + ")", x + 20, by, bw, 36, !done && money(me) >= CFG.pilgrimCost, done ? "Your ruler has made his pilgrimage." : "Piety for your ruler, favour with the Pope."))
            act(function() { dlva_faithways_pilgrim(me) })
    } else if (faith == "orthodox" || faith == "islam") {
        local kind = faith == "islam" ? "waqf" : "monastery", cost = faith == "islam" ? CFG.waqfCost : CFG.monasteryCost
        local cnt = 0; foreach (key, e in s.endow) if (key.indexof(n + ":") == 0) cnt++
        if (k.button((faith == "islam" ? "Endow a waqf" : "Endow a monastery") + "  (" + cost + ")", x + 20, by, bw, 36, money(me) >= cost, "Goes to your most restless town that has none yet."))
            act(function() { dlva_faithways_endow(me, kind) })
        k.label("Endowed towns: " + cnt, x, by + 46, 340, 22, 13, k.C.muted, 0)
    } else if (faith == "shia") {
        if (ui.foes == null || ui.foesTurn != turn()) {
            ui.foes = []; foreach (o in factions()) if (alive(o) && fname(o) != n && fname(o) != "slave" && atWar(me, o)) ui.foes.append(fname(o))
            ui.foesTurn = turn()
        }
        local left = coolLeft("dawa_" + n)
        k.label("Send the Da'wa (" + CFG.dawaCost + ")" + (left > 0 ? "  - ready in " + left + " turns" : ""), x, by, 340, 24, 15, k.C.gold, 0, true)
        local top = by + 30, listH = y + h - top - 12, rowH = 38
        local first = k.scrolled("faithways_foes", x + 20, top, bw, listH, ui.foes.len(), rowH)
        for (local i = first; i < ui.foes.len() && (i - first + 1) * rowH <= listH; i++) {
            local fo = ui.foes[i], yy = top + (i - first) * rowH
            if (k.button(fo, x + 20, yy, bw - 34, 32, left <= 0 && money(me) >= CFG.dawaCost, "Stir unrest in two towns of " + fo))
                act(function() { dlva_faithways_dawa(me, factionByName(fo)); ui.foesTurn = -1 })
        }
        if (ui.foes.len() == 0) k.para("You are at war with no one.", x + 20, top, bw, 30, 14, k.C.muted)
    } else if (faith == "judaism") {
        local owed = n in s.loans
        if (k.button("Borrow " + CFG.loan + " florins", x + 20, by, bw, 36, !owed, owed ? "Repay the current loan first (due in " + (s.loans[n] - turn()) + " turns)." : CFG.loanRepay + " fall due in five years."))
            act(function() { dlva_faithways_loan(me) })
    } else if (faith == "tengriism") {
        local fav = traitLevel(l, "DLVA_SkyFavour") > 0
        if (k.button("Pay a shaman to read again  (" + CFG.shamanCost + ")", x + 20, by, bw, 36, !fav && coolLeft("shaman_" + n) <= 0 && money(me) >= CFG.shamanCost, fav ? "The sky already favours your ruler." : "Once a season."))
            act(function() { dlva_faithways_shaman(me) })
    } else if (faith == "pagan") {
        if (k.button("Sacrifice to Perkunas  (" + CFG.perkunasCost + ")", x + 20, by, bw, 36, coolLeft("perkunas_" + n) <= 0 && money(me) >= CFG.perkunasCost, "Up to four commanders are blessed until spring."))
            act(function() { dlva_faithways_perkunas(me) })
    } else if (faith == "african") {
        local left = coolLeft("oracle_" + n)
        if (k.button("Consult Ifa  (" + CFG.oracleCost + ")", x + 20, by, bw, 36, left <= 0 && money(me) >= CFG.oracleCost, left > 0 ? "The oracle may be asked again in " + left + " turns." : "A harvest, peace, or a warning."))
            act(function() { dlva_faithways_oracle(me) })
    } else if (faith == "sun") {
        local left = coolLeft("temple_" + n)
        if (k.button("Dedicate a temple  (" + CFG.templeCost + ")", x + 20, by, bw, 36, left <= 0 && money(me) >= CFG.templeCost, left > 0 ? "Another temple in " + left + " turns." : "Your capital grows; the high priest's favour."))
            act(function() { dlva_faithways_temple(me) })
    } else if (faith == "spirit") {
        local left = coolLeft("vision_" + n)
        if (k.button("Send a youth on a vision quest", x + 20, by, bw, 36, left <= 0, left > 0 ? "Another quest in " + left + " turns." : "A young leader seeks a spirit guide."))
            act(function() { dlva_faithways_vision(me) })
    } else if (faith == "heretic") {
        local safe = (n in s.shelter) && s.shelter[n] > turn()
        if (k.button("Shelter the Perfecti  (" + CFG.shelterCost + ")", x + 20, by, bw, 36, !safe && money(me) >= CFG.shelterCost, safe ? "The Perfecti are hidden this year." : "No persecution this year."))
            act(function() { dlva_faithways_shelter(me) })
    }
    local rx = x + 360, rw = w - 360
    k.text("Chronicle of the faith", rx, y, 19, k.C.gold, true)
    k.feed("faithways_news", s.news, rx, y + 34, rw, h - 34)
}
try {
    ::dlvaUI.kit.register({ id = "faithways", name = "Faith", title = "Ways of the Faith", subtitle = "The practices of your faith", order = 7, icon = "tab_realm",
        tip = "Faith: the yearly practices of your faith, and what you can do", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }

// ---------------------------------------------------------------- console
function dlva_faithways_toggle() { try { return ::dlvaUI.kit.toggle("faithways") } catch (e) { return false } }
function dlva_faithways_probe() {
    local me = playerFaction(), counts = {}
    foreach (f in factions()) if (alive(f)) { local c = S(faithOf(f)); counts[c] <- ((c in counts) ? counts[c] : 0) + 1 }
    log("player " + S(fname(me)) + " faith " + S(faithOf(me)) + " turn " + turn() + " season " + season())
    foreach (c, n in counts) log("faith " + c + ": " + n + " factions" + ((c in FAITH_TEXT) ? "" : " (no practice)"))
    return "see system.log.txt"
}
function dlva_faithways_force_turn() { store().lastTurn = -1; onTurn() }
log("loaded")
