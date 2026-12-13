// ============================================================================
// DLVA Faiths - faith leaders, favour and holy wars for every faith, with a
// screen of their own. M2EX squi module: lives in <game>\script\modules\ and is
// required by script\main.nut once the campaign map is up.
//
// Catholic (Pope, Crusades) and Sunni Islam (Jihad) keep the engine's own holy
// wars; this module adds a leader seat, favour and scripted holy wars for the
// faiths the engine leaves out (Orthodox, Oriental, Shia, Ibadi, Tengri, Baltic
// and Finnic, African, Sun, Spirit), and shows all of them on one screen.
//
// Leader:   the faction of the faith that holds the first of its seats.
//           Its faction leader carries the faith's title trait (DLVA_FaithHead).
// Favour:   0-10 per faction with its faith leader (start 5). Joining and winning
//           holy wars raise it, failing lowers it, declaring war on the leader
//           costs 3. Faction leader and heir carry DLVA_FaithFavour
//           (1 Anathema, 2 Disfavoured, 3 Favoured, 4 Blessed).
// Holy war: declared by the faith leader on a holy city held by another faith.
//           Factions of that faith join; their generals near the target carry
//           DLVA_HolyWarrior. Taking the city wins (favour, money, DLVA_HolyVictor);
//           the timer running out loses (favour -1). Event counter
//           dlva_holy_war_<faith> is 1 while a war runs (for EDB recruit pools).
// Screen:   "Faiths" button on the campaign map (top right) or console
//           sq ::dlva_faiths_toggle().  Probe: sq ::dlva_faiths_probe()
// Log lines start with "[FAITHS]". Save state: ::persistent.dlvaFaiths.
// ============================================================================

local P = "[FAITHS] "
local function log(m) { try { println(P + m) } catch (e) {} }
local function S(v) { try { return v == null ? "" : v.tostring() } catch (e) { return "" } }
local function join(arr, sep) { local o = ""; foreach (i, v in arr) o += (i > 0 ? sep : "") + S(v); return o }
local ui = { canvas = 0, open = false, tab = 0, font = null, title = null, toast = null, toastFrames = 0, sel = 0, frame = 0, pending = null }

// ---------------------------------------------------------------- settings
local CFG = {
    holyWarTurns = 24,          // 6 years at 4 turns a year
    cooldownTurns = 16,         // per faith, after a holy war ends
    aiDeclareChance = 0.08,     // per turn, AI faith leader with a valid target
    aiJoinBase = 0.10,          // per turn, scaled by favour/10
    aiJoinAtWar = 0.30,         // extra if already at war with the target's owner
    warriorRange = 45,          // tiles from the target for DLVA_HolyWarrior
    victoryMoney = 5000,
    donateCost = 2000,          // florins per favour point (player button)
    startFavour = 5,
}

// faith -> leader title, seats (regions, in priority order), holy cities (regions)
// native = the engine runs this faith's holy war (shown, not scripted)
local FAITHS = {
    catholic  = { title = "Pope", native = "crusade", seats = ["Rome_Province"],
                  holy = ["Jerusalem_Province", "Rome_Province", "Antioch_Province", "Alexandria_Province"] },
    islam     = { title = "Caliph", native = "jihad", seats = ["Baghdad_Province", "Cairo_Province"],
                  holy = ["Mecca_Province", "Medina_Province", "Jerusalem_Province"] },
    orthodox  = { title = "Ecumenical Patriarch", seats = ["Constantinople_Province", "Antioch_Province", "Vicus_Venedae_Province"],
                  holy = ["Constantinople_Province", "Jerusalem_Province", "Antioch_Province", "Alexandria_Province"] },
    oriental  = { title = "Catholicos", seats = ["Anazarbus_Province", "Olane_Province", "Alexandria_Province", "Axum_Province"],
                  holy = ["Jerusalem_Province", "Olane_Province", "Alexandria_Province", "Lalibela_Province"] },
    shia      = { title = "Imam", seats = ["Hilla_Province", "Qom_Province", "Qazvin_Province"],
                  holy = ["Hilla_Province", "Mecca_Province", "Medina_Province", "Qom_Province", "Jerusalem_Province"] },
    ibadi     = { title = "Imam of Oman", seats = ["Sohar_Province", "Rhegma_Province"],
                  holy = ["Sohar_Province", "Mecca_Province"] },
    tengriism = { title = "Great Khan", seats = ["DLVA9_East_Upper_Irtysh_Region", "Ojum_Province"],
                  holy = ["DLVA9_East_Upper_Irtysh_Region", "Ojum_Province"] },
    pagan     = { title = "Krivis", seats = ["Gepidae_Kome_Province", "Kaunas_Province"],
                  holy = ["Gepidae_Kome_Province", "Kaunas_Province"] },
    african   = { title = "Ooni of Ife", seats = ["DLVA8R_Ife_Core_Region", "DLVA8R_Benin_Core_Region"],
                  holy = ["DLVA8R_Ife_Core_Region", "DLVA8R_Benin_Core_Region"] },
    sun       = { title = "High Priest of Quetzalcoatl", seats = ["Amaxac_Tlalli_province", "Chiapan_Milli_province", "Holmul_Kax_province"],
                  holy = ["Amaxac_Tlalli_province", "Chiapan_Milli_province", "Holmul_Kax_province"] },
    spirit    = { title = "Great Sun", seats = ["Quarai_Bikeyand_province", "Quivira_Bikeyand_province", "Placetas_Lu_province"],
                  holy = ["Quarai_Bikeyand_province", "Quivira_Bikeyand_province", "Placetas_Lu_province"] },
}
local FAITH_ORDER = ["catholic", "orthodox", "oriental", "islam", "shia", "ibadi", "tengriism", "pagan", "african", "sun", "spirit"]
local FAITH_NAME = { catholic = "Catholic", orthodox = "Orthodox", oriental = "Oriental Churches", islam = "Sunni Islam",
    shia = "Shia Islam", ibadi = "Ibadi Islam", tengriism = "Tengri", pagan = "Baltic and Finnic Old Faiths",
    african = "African Traditional Faiths", sun = "Sun Worship", spirit = "Local Spirit Traditions",
    judaism = "Judaism", heretic = "Heresy", nestorian = "Church of the East", protestant = "Protestant" }

// ---------------------------------------------------------------- state
local function store() {
    try {
        if (!("dlvaFaiths" in ::persistent)) ::persistent.dlvaFaiths <- { favour = {}, wars = {}, cooldown = {}, leaders = {}, lastTurn = -1, news = [] }
        local s = ::persistent.dlvaFaiths
        foreach (k in ["favour", "wars", "cooldown", "leaders"]) if (!(k in s)) s[k] <- {}
        if (!("news" in s)) s.news <- []
        if (!("lastTurn" in s)) s.lastTurn <- -1
        return s
    } catch (e) { log("persistent unavailable: " + e) }
    if (!("dlvaFaithsVolatile" in getroottable())) ::dlvaFaithsVolatile <- { favour = {}, wars = {}, cooldown = {}, leaders = {}, lastTurn = -1, news = [] }
    return ::dlvaFaithsVolatile
}

// ---------------------------------------------------------------- game access
function dlva_faiths_turn() {
    try { return ::game.turnNumber() } catch (e) {}
    try { return ::Campaign.current().turnNumber } catch (e) {}
    return 0
}
local function news(text) {
    local s = store(); s.news.insert(0, "Turn " + S(dlva_faiths_turn()) + ": " + text)
    while (s.news.len() > 30) s.news.pop()
    log(text); ui.toast = text; ui.toastFrames = 600
}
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
    try { return f.settlementCount > 0 || f.characterRecordCount > 0 } catch (e) {}
    return true
}
local function isPlayer(f) { try { return f.isPlayerControlled == 1 || f.isPlayerControlled == true } catch (e) { return false } }
local function faithOf(f) {
    if (f == null) return null
    try { local n = f.religionName; if (n != null) return n.tostring().tolower() } catch (e) {}
    try { return ::campaign.religionName(f.religion).tostring().tolower() } catch (e) {}
    return null
}
local function factionByName(name) {
    foreach (f in factions()) if (fname(f) == name) return f
    return null
}
local function playerFaction() {
    try { local f = ::game.localFaction(); if (f != null) return f } catch (e) {}
    foreach (f in factions()) if (isPlayer(f)) return f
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
    local r = regionByName(name); local s = regionSettlement(r)
    if (s != null) try { return s.owner } catch (e) {}
    try { return r.faction } catch (e) {}
    return null
}
local function regionLabel(name) {
    local s = regionSettlement(regionByName(name))
    if (s != null) {
        try { local t = ::game.stratText(s.name); if (t != null && t != "") return t } catch (e) {}
        try { return s.name } catch (e) {}
    }
    return name
}
local function regionXY(name) {
    local s = regionSettlement(regionByName(name))
    try { return [s.x, s.y] } catch (e) { return null }
}
local function each_record(f, fn) {
    try {
        for (local i = 0; i < f.characterRecordCount; i++) {
            local rec = f.characterRecord(i)
            if (rec == null) continue
            try { if (!rec.valid) continue } catch (e) {}
            fn(rec)
        }
    } catch (e) {}
}
local function setTrait(rec, trait, level) {
    if (rec == null) return
    local cur = 0
    try { cur = rec.traitLevel(trait) } catch (e) {}
    if (cur == level) return
    try {
        if (level <= 0) rec.removeTrait(trait)
        else rec.addTrait(trait, level)
    } catch (e) { log("trait " + trait + " " + level + " failed: " + e) }
}
local function console(verb, rest) {
    try { ::game.runConsoleCommand(verb, rest); return true } catch (e) {}
    try { ::game.runScriptCommand("console_command", verb + " " + rest); return true } catch (e) {}
    return false
}
local function script(cmd, rest) { try { ::game.runScriptCommand(cmd, rest); return true } catch (e) { log(cmd + " failed: " + e) } return false }
local function atWar(a, b) {
    try { return ::campaign.diplomacyWith(a, b).isAtWar } catch (e) {}
    try { local st = ::Campaign.current().diplomacyWith(a, b); return st.stance == 2 || st.isAtWar } catch (e) {}
    return false
}
local function declareWar(a, b) { console("diplomatic_stance", fname(a) + " " + fname(b) + " war") }
local function money(f) { try { return f.money } catch (e) { return 0 } }
local function addMoney(f, amount) { console("add_money", fname(f) + " " + amount) }

// ---------------------------------------------------------------- favour
local function favour(f) {
    local s = store(), n = fname(f)
    if (n == null) return CFG.startFavour
    if (!(n in s.favour)) s.favour[n] <- CFG.startFavour
    return s.favour[n]
}
local function addFavour(f, d) {
    local s = store(), n = fname(f); if (n == null) return
    local v = favour(f) + d
    s.favour[n] = v < 0 ? 0 : (v > 10 ? 10 : v)
}
local function favourLevel(v) { return v <= 1 ? 1 : (v <= 3 ? 2 : (v >= 9 ? 4 : (v >= 7 ? 3 : 0))) }
local FAVOUR_WORD = ["Neutral", "Anathema", "Disfavoured", "Favoured", "Blessed"]

// ---------------------------------------------------------------- leaders
local function resolveLeaders() {
    local s = store()
    foreach (faith, d in FAITHS) {
        local holder = null, seat = null
        foreach (r in d.seats) {
            local o = regionOwner(r)
            if (o != null && alive(o) && faithOf(o) == faith) { holder = o; seat = r; break }
        }
        local was = (faith in s.leaders) ? s.leaders[faith].faction : null
        local now = holder == null ? null : fname(holder)
        s.leaders[faith] <- { faction = now, seat = seat }
        if (was != now && dlva_faiths_turn() > 0) {
            if (now == null) news("The " + d.title + " (" + FAITH_NAME[faith] + ") has lost every seat; the office stands vacant.")
            else news("The " + d.title + " of the " + FAITH_NAME[faith] + " now sits at " + regionLabel(seat) + " under " + now + ".")
        }
    }
}
local function leaderOf(faith) {
    local s = store()
    if (!(faith in s.leaders) || s.leaders[faith].faction == null) return null
    return factionByName(s.leaders[faith].faction)
}
local function applyTitleAndFavourTraits() {
    local leaders = {}
    foreach (faith, d in FAITHS) { local l = leaderOf(faith); if (l != null) leaders[fname(l)] <- faith }
    foreach (f in factions()) {
        if (!alive(f)) continue
        local n = fname(f), faith = faithOf(f)
        if (faith == null || !(faith in FAITHS)) continue
        local head = n in leaders
        local lvl = head ? 4 : favourLevel(favour(f))
        if (head) store().favour[n] <- 10
        local leaderRec = null, heirRec = null
        try { leaderRec = f.leader } catch (e) {}
        try { heirRec = f.heir } catch (e) {}
        each_record(f, function(rec) {
            local isL = false, isH = false
            try { isL = rec.isFactionLeader } catch (e) { isL = leaderRec != null && rec == leaderRec }
            try { isH = rec.isFactionHeir } catch (e) { isH = heirRec != null && rec == heirRec }
            setTrait(rec, "DLVA_FaithHead", (isL && head) ? 1 : 0)
            setTrait(rec, "DLVA_FaithFavour", (isL || isH) && !head ? lvl : 0)
        })
    }
}

// ---------------------------------------------------------------- holy wars
local function warFor(faith) { local s = store(); return (faith in s.wars) ? s.wars[faith] : null }
local function validTargets(faith) {
    local out = []
    foreach (r in FAITHS[faith].holy) {
        local o = regionOwner(r)
        if (o != null && faithOf(o) != faith && fname(o) != "slave") out.append(r)
        else if (o != null && fname(o) == "slave") out.append(r)
    }
    return out
}
local function setCounter(faith, v) { script("set_event_counter", "dlva_holy_war_" + faith + " " + v) }
function dlva_faiths_declare(faith, region, declarer) {
    if (!(faith in FAITHS) || FAITHS[faith].rawin("native")) return false
    if (warFor(faith) != null) return false
    local s = store(), t = dlva_faiths_turn()
    if ((faith in s.cooldown) && s.cooldown[faith] > t) return false
    local owner = regionOwner(region)
    s.wars[faith] <- { target = region, declarer = fname(declarer), start = t, end = t + CFG.holyWarTurns,
                       participants = { [fname(declarer)] = t }, owner = fname(owner) }
    setCounter(faith, 1)
    if (owner != null && fname(owner) != "slave" && !atWar(declarer, owner)) declareWar(declarer, owner)
    news("The " + FAITHS[faith].title + " calls a holy war of the " + FAITH_NAME[faith] + " for " + regionLabel(region) + " (" + S(fname(owner)) + "). " + CFG.holyWarTurns + " turns.")
    return true
}
function dlva_faiths_join(faith, f) {
    local w = warFor(faith); if (w == null || f == null || faithOf(f) != faith) return false
    local n = fname(f); if (n in w.participants) return false
    w.participants[n] <- dlva_faiths_turn(); addFavour(f, 2)
    local owner = regionOwner(w.target)
    if (owner != null && fname(owner) != "slave" && !atWar(f, owner)) declareWar(f, owner)
    news(n + " joins the holy war of the " + FAITH_NAME[faith] + " for " + regionLabel(w.target) + ".")
    return true
}
function dlva_faiths_leave(faith, f) {
    local w = warFor(faith); if (w == null || f == null) return false
    local n = fname(f); if (!(n in w.participants) || n == w.declarer) return false
    w.participants.rawdelete(n); addFavour(f, -3)
    each_record(f, @(rec) setTrait(rec, "DLVA_HolyWarrior", 0))
    news(n + " abandons the holy war of the " + FAITH_NAME[faith] + ".")
    return true
}
local function endWar(faith, won, capturer) {
    local s = store(), w = warFor(faith); if (w == null) return
    foreach (n, _ in w.participants) {
        local f = factionByName(n); if (f == null) continue
        addFavour(f, won ? 1 : -1)
        each_record(f, function(rec) {
            local had = 0; try { had = rec.traitLevel("DLVA_HolyWarrior") } catch (e) {}
            if (won && had > 0) setTrait(rec, "DLVA_HolyVictor", 1)
            setTrait(rec, "DLVA_HolyWarrior", 0)
        })
    }
    if (won && capturer != null) { addFavour(capturer, 3); addMoney(capturer, CFG.victoryMoney) }
    s.wars.rawdelete(faith); s.cooldown[faith] <- dlva_faiths_turn() + CFG.cooldownTurns
    setCounter(faith, 0)
    if (won) news("Victory: " + regionLabel(w.target) + " is taken for the " + FAITH_NAME[faith] + " by " + S(fname(capturer)) + ".")
    else news("The holy war of the " + FAITH_NAME[faith] + " for " + regionLabel(w.target) + " has failed.")
}
local function tickWar(faith) {
    local w = warFor(faith); if (w == null) return
    local owner = regionOwner(w.target)
    if (owner != null && faithOf(owner) == faith) { endWar(faith, true, owner); return }
    if (dlva_faiths_turn() >= w.end) { endWar(faith, false, null); return }
    local declarer = factionByName(w.declarer)
    if (declarer == null || !alive(declarer)) { endWar(faith, false, null); return }
    // holy warriors: generals of participants within range of the target
    local xy = regionXY(w.target)
    foreach (n, _ in w.participants) {
        local f = factionByName(n); if (f == null) continue
        each_record(f, function(rec) {
            local ch = null; try { ch = rec.character } catch (e) {}
            local near = false
            if (ch != null && xy != null) {
                try { local dx = ch.x - xy[0], dy = ch.y - xy[1]; near = dx * dx + dy * dy <= CFG.warriorRange * CFG.warriorRange } catch (e) {}
            }
            local gen = false; try { gen = ch != null && ch.army != null } catch (e) {}
            setTrait(rec, "DLVA_HolyWarrior", (near && gen) ? 1 : 0)
        })
    }
    // AI joins
    foreach (f in factions()) {
        if (!alive(f) || isPlayer(f) || faithOf(f) != faith || (fname(f) in w.participants)) continue
        local p = CFG.aiJoinBase * favour(f) / 10.0
        if (owner != null && atWar(f, owner)) p += CFG.aiJoinAtWar
        if (::rand() % 1000 < (p * 1000).tointeger()) dlva_faiths_join(faith, f)
    }
}
local function aiDeclare(faith) {
    if (FAITHS[faith].rawin("native") || warFor(faith) != null) return
    local s = store(); if ((faith in s.cooldown) && s.cooldown[faith] > dlva_faiths_turn()) return
    local l = leaderOf(faith); if (l == null || isPlayer(l)) return
    local ts = validTargets(faith); if (ts.len() == 0) return
    if (::rand() % 1000 >= (CFG.aiDeclareChance * 1000).tointeger()) return
    dlva_faiths_declare(faith, ts[::rand() % ts.len()], l)
}

// ---------------------------------------------------------------- turn
local function onTurn() {
    local s = store(), t = dlva_faiths_turn()
    if (s.lastTurn == t) return
    s.lastTurn = t
    cache.region = null
    try {
        resolveLeaders()
        foreach (faith in FAITH_ORDER) { if (faith in FAITHS) { tickWar(faith); aiDeclare(faith) } }
        applyTitleAndFavourTraits()
    } catch (e) { log("turn failed: " + e) }
}
::events.on("FactionTurnStart", function(e) { try { if (isPlayer(e.faction)) onTurn() } catch (x) { onTurn() } })
::events.on("turnChanged", @(...) onTurn())
::events.on("FactionWarDeclared", function(e) {
    try {
        local a = e.faction, b = e.targetFaction
        local faith = faithOf(a)
        if (faith != null && (faith in FAITHS)) { local l = leaderOf(faith); if (l != null && fname(l) == fname(b)) { addFavour(a, -3); news(fname(a) + " makes war on the " + FAITHS[faith].title + ": favour falls.") } }
    } catch (x) {}
})

// ---------------------------------------------------------------- screen
local function fonts() {
    if (ui.font != null) return
    try { ui.font = ::EX.fonts.body; ui.title = ::EX.fonts.title } catch (e) {}
    if (ui.title == null) ui.title = ui.font
}
local function text(t, x, y, size, r, g, b, title = false) {
    local f = title ? ui.title : ui.font
    try { if (f != null) ::UI.pushFont(f, false, size) } catch (e) { f = null }
    try { ::UI.layoutAt(x, y); ::UI.textColoured(t, r, g, b, 255) } catch (e) {}
    try { if (f != null) ::UI.popFont() } catch (e) {}
}
local function box(x, y, w, h, r, g, b, a) { try { ::UI.drawRect(x, y, w, h, r, g, b, a) } catch (e) {} }
local function frameBox(x, y, w, h) {
    box(x, y, w, h, 46, 34, 22, 238); box(x + 3, y + 3, w - 6, h - 6, 222, 205, 160, 246)
    box(x + 3, y + 3, w - 6, 1, 120, 85, 46, 255); box(x + 3, y + h - 4, w - 6, 1, 120, 85, 46, 255)
}
local function button(label, x, y, w, h, enabled = true) {
    local hit = null; try { hit = ::UI.hitRect(x, y, w, h) } catch (e) {}
    local hov = false; try { hov = hit.hovered } catch (e) {}
    box(x, y, w, h, 76, 25, 16, 255)
    box(x + 1, y + 1, w - 2, h - 2, enabled ? (hov ? 168 : 132) : 110, enabled ? (hov ? 52 : 31) : 96, enabled ? (hov ? 32 : 20) : 86, 255)
    text(label, x + 8, y + (h - 14) / 2, 14, 245, 232, 200)
    local clicked = false; try { clicked = enabled && hit.clicked } catch (e) {}
    if (clicked) try { ::UI.mouse.capture() } catch (e) {}
    return clicked
}
local function drawFaithTab(x, y, w, h, me) {
    local myFaith = faithOf(me)
    local d = (myFaith != null && myFaith in FAITHS) ? FAITHS[myFaith] : null
    text("Your faith: " + S((myFaith != null && (myFaith in FAITH_NAME)) ? FAITH_NAME[myFaith] : myFaith), x, y, 18, 60, 30, 15, true)
    if (d == null) { text("Your faith has no leader seat.", x, y + 30, 14, 60, 40, 25); return }
    local l = leaderOf(myFaith), s = store()
    local seat = (myFaith in s.leaders) ? s.leaders[myFaith].seat : null
    text(d.title + ": " + (l == null ? "vacant (no seat held by the faithful)" : (fname(l) + " at " + regionLabel(seat))), x, y + 30, 14, 60, 40, 25)
    local fv = favour(me), lv = favourLevel(fv)
    local amLeader = l != null && fname(l) == fname(me)
    text(amLeader ? "You hold the office." : ("Your favour: " + fv + "/10  (" + FAVOUR_WORD[lv] + ")"), x, y + 52, 14, 60, 40, 25)
    text("Seats: " + join(d.seats.map(regionLabel), ", "), x, y + 74, 13, 80, 60, 40)
    text("Holy cities: " + join(d.holy.map(function(r) { local o = regionOwner(r); return regionLabel(r) + " (" + S(fname(o)) + ")" }), ", "), x, y + 94, 13, 80, 60, 40)
    local by = y + 130
    if (!amLeader && l != null) {
        if (button("Donate " + CFG.donateCost + " florins (+1 favour)", x, by, 300, 26, money(me) >= CFG.donateCost && fv < 10))
            ui.pending = function() { addMoney(me, -CFG.donateCost); addFavour(me, 1); news(fname(me) + " sends gifts to the " + d.title + ".") }
        by += 34
    }
    if (d.rawin("native")) { text("Holy wars of this faith are the game's own (" + d.native + ").", x, by, 14, 60, 40, 25); return }
    if (amLeader) {
        local war = warFor(myFaith)
        if (war != null) { text("Holy war running for " + regionLabel(war.target) + ", " + (war.end - dlva_faiths_turn()) + " turns left.", x, by, 14, 60, 40, 25); return }
        local cd = (myFaith in s.cooldown) ? s.cooldown[myFaith] - dlva_faiths_turn() : 0
        if (cd > 0) { text("The faithful need " + cd + " more turns before another holy war.", x, by, 14, 60, 40, 25); return }
        text("Declare a holy war on:", x, by, 14, 60, 40, 25); by += 22
        foreach (r in validTargets(myFaith)) {
            local rr = r
            if (button(regionLabel(r) + "  (" + S(fname(regionOwner(r))) + ")", x, by, 360, 24))
                ui.pending = function() { dlva_faiths_declare(myFaith, rr, me) }
            by += 28
            if (by > y + h - 30) break
        }
    }
}
local function drawWarsTab(x, y, w, h, me) {
    local s = store(), any = false, yy = y
    try { if (::game.crusade() != null) { text("Crusade (engine): running", x, yy, 14, 60, 40, 25); yy += 22; any = true } } catch (e) {}
    try { if (::game.jihad() != null) { text("Jihad (engine): running", x, yy, 14, 60, 40, 25); yy += 22; any = true } } catch (e) {}
    foreach (faith in FAITH_ORDER) {
        local wr = warFor(faith); if (wr == null) continue
        any = true
        text(FAITH_NAME[faith] + ": " + regionLabel(wr.target) + "  (held by " + S(fname(regionOwner(wr.target))) + ")   " + (wr.end - dlva_faiths_turn()) + " turns left", x, yy, 15, 70, 30, 15, true)
        local names = []; foreach (n, _ in wr.participants) names.append(n)
        text("Called by " + wr.declarer + ".  Joined: " + join(names, ", "), x + 12, yy + 22, 13, 80, 60, 40)
        local mine = faithOf(me) == faith, joined = fname(me) in wr.participants, ff = faith
        if (mine && !joined && button("Join", x + w - 180, yy, 80, 24)) ui.pending = function() { dlva_faiths_join(ff, me) }
        if (mine && joined && fname(me) != wr.declarer && button("Abandon", x + w - 180, yy, 90, 24)) ui.pending = function() { dlva_faiths_leave(ff, me) }
        yy += 52
    }
    if (!any) text("No holy war is running.", x, yy, 14, 60, 40, 25)
    yy += 30
    text("Recent news", x, yy, 15, 70, 30, 15, true); yy += 22
    foreach (n in s.news) { if (yy > y + h - 18) break; text(n, x, yy, 12, 80, 60, 40); yy += 17 }
}
local function drawWorldTab(x, y, w, h, me) {
    local yy = y
    text("Faith", x, yy, 14, 70, 30, 15, true); text("Leader", x + 210, yy, 14, 70, 30, 15, true); text("Seat", x + 470, yy, 14, 70, 30, 15, true); yy += 24
    foreach (faith in FAITH_ORDER) {
        local d = FAITHS[faith], l = leaderOf(faith), s = store()
        local seat = (faith in s.leaders) ? s.leaders[faith].seat : null
        text(FAITH_NAME[faith], x, yy, 13, 60, 40, 25)
        text(d.title + ": " + (l == null ? "vacant" : fname(l)), x + 210, yy, 13, 60, 40, 25)
        text(seat == null ? "-" : regionLabel(seat), x + 470, yy, 13, 60, 40, 25)
        yy += 20
    }
}
local function render() {
    ui.frame++
    local live = true
    try { live = (::UI.context() & ::Enum.UiContext.campaignLive) != 0 } catch (e) {}
    if (!live) return
    fonts()
    local sz = [1280, 768]; try { sz = ::UI.screenSize() } catch (e) {}
    // launcher
    if (button("Faiths", sz[0] - 110, 64, 96, 26)) ui.pending = function() { ui.open = !ui.open }
    if (ui.toastFrames > 0 && ui.toast != null) {
        ui.toastFrames--
        frameBox(sz[0] / 2 - 320, 96, 640, 40); text(ui.toast, sz[0] / 2 - 306, 108, 13, 60, 30, 15)
    }
    if (!ui.open) return
    try { if (::UI.gamePanelSide() != -1) return } catch (e) {}
    local w = 760, h = 520, x = (sz[0] - w) / 2, y = (sz[1] - h) / 2
    frameBox(x, y, w, h)
    text("Faiths of the World", x + 20, y + 14, 22, 70, 30, 15, true)
    if (button("Close", x + w - 90, y + 12, 74, 26)) ui.pending = function() { ui.open = false }
    local tabs = ["Your Faith", "Holy Wars", "World"]
    for (local i = 0; i < tabs.len(); i++) {
        local ii = i
        if (button((ui.tab == i ? "> " : "") + tabs[i], x + 20 + i * 150, y + 50, 140, 26)) ui.pending = function() { ui.tab = ii }
    }
    local me = playerFaction()
    if (me == null) { text("No player faction.", x + 24, y + 96, 14, 60, 40, 25); return }
    try {
        if (ui.tab == 0) drawFaithTab(x + 24, y + 96, w - 48, h - 120, me)
        else if (ui.tab == 1) drawWarsTab(x + 24, y + 96, w - 48, h - 120, me)
        else drawWorldTab(x + 24, y + 96, w - 48, h - 120, me)
    } catch (e) { text("Faiths screen error: " + e, x + 24, y + h - 30, 12, 140, 20, 20) }
    try { ::UI.mouse.capture() } catch (e) {}
}
local function ensureCanvas() {
    if (ui.canvas != 0) { try { if (::UI.alive(ui.canvas)) return } catch (e) {} ui.canvas = 0 }
    try {
        ui.canvas = ::UI.canvas("dlva_faiths", 0, 0, 4, 4)
        if (ui.canvas == 0) return
        try { ::UI.setWidgetStyle(ui.canvas, ::UI.Cap.autoScaleCanvas, 0) } catch (e) {}
        ::UI.onDraw(ui.canvas, function() { try { render() } catch (e) { log("draw: " + e) } })
        ::UI.raise(ui.canvas)
        log("screen ready")
    } catch (e) { log("canvas failed: " + e) }
}
try {
    ::UI.onFrame(function() {
        ensureCanvas()
        if (ui.pending != null) { local p = ui.pending; ui.pending = null; try { p() } catch (e) { log("action failed: " + e) } }
    })
} catch (e) { log("onFrame unavailable: " + e) }

// ---------------------------------------------------------------- console helpers
function dlva_faiths_toggle() { ui.open = !ui.open; return ui.open }
function dlva_faiths_probe() {
    local me = playerFaction()
    log("player " + S(fname(me)) + " faith " + S(faithOf(me)) + " money " + S(money(me)) + " turn " + S(dlva_faiths_turn()))
    foreach (faith in FAITH_ORDER) {
        foreach (r in FAITHS[faith].seats) { local o = regionOwner(r); log(faith + " seat " + r + " -> " + (regionByName(r) == null ? "REGION NOT FOUND" : S(fname(o)) + " (" + S(faithOf(o)) + ")")) }
    }
    onTurn()
    return "see system.log.txt"
}
function dlva_faiths_force_turn() { store().lastTurn = -1; onTurn() }
log("loaded")
