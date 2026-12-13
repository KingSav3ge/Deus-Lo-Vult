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
// Screen:   the faiths medallion on the right edge of the campaign map, or console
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
    log(text); try { ::dlvaUI.kit.toast(text, 600) } catch (e) {}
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

// ---------------------------------------------------------------- screen (Religious War kit, ::dlvaUI.kit)
local function K() { return ::dlvaUI.kit }
local function act(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local function favourCol(lv) {
    local k = K()
    return lv == 1 ? k.C.bad : (lv == 2 ? k.C.warn : (lv >= 3 ? k.C.good : k.C.gold))
}
local function drawFaithTab(a, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h
    local myFaith = faithOf(me)
    local d = (myFaith != null && myFaith in FAITHS) ? FAITHS[myFaith] : null
    local fnm = S((myFaith != null && (myFaith in FAITH_NAME)) ? FAITH_NAME[myFaith] : myFaith)
    // left column: emblem, faith name, office, favour
    k.card(x, y, 300, h)
    k.image(k.faithIcon(myFaith), x + 86, y + 18, 128, 128)
    k.label(fnm, x, y + 152, 300, 34, 24, k.C.gold, 0, true)
    if (d == null) { k.para("Your faith keeps no leader's seat, so it has no favour to win or lose.", x + 20, y + 196, 260, 80, 14, k.C.muted); return }
    local l = leaderOf(myFaith), s = store()
    local seat = (myFaith in s.leaders) ? s.leaders[myFaith].seat : null
    k.label(d.title, x, y + 188, 300, 24, 16, k.C.body, 0)
    k.label(l == null ? "the seat stands vacant" : (fname(l) + ", at " + regionLabel(seat)), x, y + 210, 300, 22, 14, k.C.muted, 0)
    k.rule(x + 30, y + 240, 240)
    local fv = favour(me), lv = favourLevel(fv)
    local amLeader = l != null && fname(l) == fname(me)
    if (amLeader) {
        k.label("You hold the office.", x, y + 262, 300, 26, 17, k.C.gold, 0, true)
        k.para("The faithful answer your call to holy war. Your leader carries the title of " + d.title + ".", x + 24, y + 296, 252, 80, 13, k.C.muted)
    } else {
        k.label("Favour with the " + d.title, x, y + 258, 300, 22, 14, k.C.muted, 0)
        k.bar(x + 30, y + 284, 240, 22, fv / 10.0, favourCol(lv))
        k.hover(x + 30, y + 284, 240, 22, "Favour " + fv + " of 10. Joining and winning holy wars raise it; failing lowers it; war on the " + d.title + " costs 3.")
        k.label(fv + " / 10  " + FAVOUR_WORD[lv], x, y + 310, 300, 26, 17, favourCol(lv), 0, true)
        if (l != null) {
            local can = money(me) >= CFG.donateCost && fv < 10
            if (k.button("Send gifts  (" + CFG.donateCost + " florins)", x + 30, y + 350, 240, 34, can,
                    can ? "+1 favour with the " + d.title : (fv >= 10 ? "Your favour is already full." : "Your treasury cannot spare " + CFG.donateCost + " florins.")))
                act(function() { addMoney(me, -CFG.donateCost); addFavour(me, 1); news(fname(me) + " sends gifts to the " + d.title + ".") })
        }
    }
    // right column: seats, holy cities, and the leader's call
    local rx = x + 320, rw = w - 320, cw = (rw - 20) / 3
    k.text("Seats of the " + d.title, rx, y, 17, k.C.gold, true)
    local cx = rx, cy = y + 28
    foreach (r in d.seats) {
        local o = regionOwner(r), held = o != null && faithOf(o) == myFaith
        k.card(cx, cy, cw, 50)
        k.label(regionLabel(r), cx + 10, cy + 4, cw - 20, 24, 15, held ? k.C.body : k.C.muted, -1)
        k.label(S(fname(o)), cx + 10, cy + 26, cw - 20, 20, 12, held ? k.C.good : k.C.bad, -1)
        cx += cw + 10; if (cx + cw > rx + rw) { cx = rx; cy += 58 }
    }
    if (cx != rx) cy += 58
    k.text("Holy cities", rx, cy + 6, 17, k.C.gold, true)
    cx = rx; cy += 34
    foreach (r in d.holy) {
        local o = regionOwner(r), held = o != null && faithOf(o) == myFaith
        k.card(cx, cy, cw, 50)
        k.label(regionLabel(r), cx + 10, cy + 4, cw - 20, 24, 15, held ? k.C.body : k.C.muted, -1)
        k.label(S(fname(o)) + (held ? "" : "  (" + S((faithOf(o) in FAITH_NAME) ? FAITH_NAME[faithOf(o)] : faithOf(o)) + ")"), cx + 10, cy + 26, cw - 20, 20, 12, held ? k.C.good : k.C.bad, -1)
        cx += cw + 10; if (cx + cw > rx + rw) { cx = rx; cy += 58 }
    }
    if (cx != rx) cy += 58
    cy += 10
    k.rule(rx, cy, rw); cy += 22
    if (d.rawin("native")) { k.para("Holy wars of this faith are the game's own " + (d.native == "crusade" ? "Crusades, called by the Pope." : "Jihads, called by imams."), rx, cy, rw, 60, 14, k.C.muted); return }
    if (!amLeader) { k.para("Only the " + d.title + " may call a holy war. When one is called, you may join it from the Holy Wars page.", rx, cy, rw, 60, 14, k.C.muted); return }
    local war = warFor(myFaith)
    if (war != null) { k.para("Your holy war for " + regionLabel(war.target) + " runs " + (war.end - dlva_faiths_turn()) + " more turns.", rx, cy, rw, 60, 15, k.C.body); return }
    local cd = (myFaith in s.cooldown) ? s.cooldown[myFaith] - dlva_faiths_turn() : 0
    if (cd > 0) { k.para("The faithful need " + cd + " more turns before another holy war.", rx, cy, rw, 60, 15, k.C.muted); return }
    k.text("Call a holy war on", rx, cy, 17, k.C.gold, true); cy += 30
    local targets = validTargets(myFaith)
    if (targets.len() == 0) { k.para("Every holy city is in faithful hands.", rx, cy, rw, 40, 14, k.C.muted); return }
    local rowH = 44, listH = y + h - cy
    local first = k.scrolled("faith_targets", rx, cy, rw, listH, targets.len(), rowH)
    for (local i = first; i < targets.len() && (i - first + 1) * rowH <= listH; i++) {
        local r = targets[i], yy = cy + (i - first) * rowH
        local hit = k.hover(rx, yy, rw - 34, rowH - 6, null)
        k.card(rx, yy, rw - 34, rowH - 6, hit.hovered)
        k.label(regionLabel(r), rx + 12, yy, 300, rowH - 6, 15, k.C.body, -1)
        k.label("held by " + S(fname(regionOwner(r))), rx + 260, yy, 260, rowH - 6, 13, k.C.muted, -1)
        if (k.button("Declare", rx + rw - 34 - 120, yy + 4, 110, rowH - 14, true, "Call the faithful to take " + regionLabel(r)))
            act(function() { dlva_faiths_declare(myFaith, r, me) })
    }
}
local function drawWarsTab(a, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h, s = store()
    local cards = []
    try { if (::game.crusade() != null) cards.append({ engine = "Crusade", text = "A Crusade is running. Join it with a general, as the game shows." }) } catch (e) {}
    try { if (::game.jihad() != null) cards.append({ engine = "Jihad", text = "A Jihad is running. Join it with a general, as the game shows." }) } catch (e) {}
    foreach (faith in FAITH_ORDER) { local wr = warFor(faith); if (wr != null) cards.append({ faith = faith, war = wr }) }
    local listW = w - 320
    k.text("Holy wars", x, y, 18, k.C.gold, true)
    if (cards.len() == 0) k.para("No holy war is running. The faiths keep an uneasy peace, for now.", x, y + 34, listW, 40, 15, k.C.muted)
    local rowH = 118, top = y + 32, listH = h - 32
    local first = k.scrolled("faith_wars", x, top, listW, listH, cards.len(), rowH)
    for (local i = first; i < cards.len() && (i - first + 1) * rowH <= listH; i++) {
        local c = cards[i], cy = top + (i - first) * rowH, cw = listW - 34
        k.card(x, cy, cw, rowH - 10)
        if ("engine" in c) {
            k.image(c.engine == "Crusade" ? "faith_catholic" : "faith_islam", x + 12, cy + 14, 80, 80)
            k.label(c.engine, x + 108, cy + 10, cw - 120, 30, 20, k.C.gold, -1, true)
            k.para(c.text, x + 108, cy + 44, cw - 120, 50, 14, k.C.muted)
            continue
        }
        local faith = c.faith, wr = c.war
        k.image(k.faithIcon(faith), x + 12, cy + 14, 80, 80)
        k.label(FAITH_NAME[faith] + " for " + regionLabel(wr.target), x + 108, cy + 8, cw - 300, 30, 19, k.C.gold, -1, true)
        local left = wr.end - dlva_faiths_turn()
        k.label(left + " turns left", x + cw - 180, cy + 8, 168, 30, 14, left <= 3 ? k.C.warn : k.C.muted, 1)
        k.label("Held by " + S(fname(regionOwner(wr.target))) + ".  Called by " + wr.declarer + ".", x + 108, cy + 38, cw - 120, 22, 13, k.C.body, -1)
        local names = []; foreach (n, _ in wr.participants) names.append(n)
        k.para("Joined: " + (names.len() == 0 ? "none yet" : join(names, ", ")), x + 108, cy + 62, cw - 260, 40, 12, k.C.muted)
        local mine = faithOf(me) == faith, joined = fname(me) in wr.participants
        if (mine && !joined && k.button("Join", x + cw - 140, cy + 64, 126, 34, true, "Take up the holy war. Winning raises your favour."))
            act(function() { dlva_faiths_join(faith, me) })
        if (mine && joined && fname(me) != wr.declarer && k.button("Abandon", x + cw - 140, cy + 64, 126, 34, true, "Leave the holy war. Your favour falls."))
            act(function() { dlva_faiths_leave(faith, me) })
    }
    // chronicle
    local nx = x + listW + 16, nw = 304
    k.card(nx, y, nw, h)
    k.label("Chronicle", nx, y + 8, nw, 30, 18, k.C.gold, 0, true)
    k.rule(nx + 20, y + 40, nw - 40)
    local yy = y + 60
    foreach (n in s.news) { if (yy > y + h - 50) break; k.para(n, nx + 14, yy, nw - 28, 48, 12, k.C.body); yy += 50 }
    if (s.news.len() == 0) k.para("Nothing yet.", nx + 14, yy, nw - 28, 40, 13, k.C.muted)
}
local function drawWorldTab(a, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h, s = store()
    local mine = faithOf(me)
    local cols = 3, gap = 12, cw = (w - gap * (cols - 1)) / cols, ch = 96
    foreach (i, faith in FAITH_ORDER) {
        local d = FAITHS[faith], l = leaderOf(faith)
        local seat = (faith in s.leaders) ? s.leaders[faith].seat : null
        local cx = x + (i % cols) * (cw + gap), cy = y + (i / cols) * (ch + gap)
        if (cy + ch > y + h) break
        local war = warFor(faith)
        local hit = k.hover(cx, cy, cw, ch, d.title + " of the " + FAITH_NAME[faith] + (war != null ? ". Holy war running for " + regionLabel(war.target) + "." : "."))
        k.card(cx, cy, cw, ch, hit.hovered || faith == mine)
        k.image(k.faithIcon(faith), cx + 10, cy + 12, 72, 72)
        k.label(FAITH_NAME[faith], cx + 92, cy + 8, cw - 100, 26, 16, faith == mine ? k.C.gold : k.C.body, -1, true)
        k.label(d.title + ": " + (l == null ? "vacant" : fname(l)), cx + 92, cy + 36, cw - 100, 22, 13, l == null ? k.C.dim : k.C.body, -1)
        k.label(seat == null ? "no seat held" : "at " + regionLabel(seat), cx + 92, cy + 58, cw - 100, 20, 12, k.C.muted, -1)
        if (war != null) k.image("tab_faiths", cx + cw - 40, cy + 8, 32, 32)
    }
}
local function drawScreen(a) {
    local k = K()
    local me = playerFaction()
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    local got = k.tabRow(["Your Faith", "Holy Wars", "World"], a.x, a.y, ui.tab, 200, 34,
        ["Your faith, its leader and your favour", "Holy wars running now, and the chronicle", "Every faith and who leads it"])
    if (got >= 0) act(function() { ui.tab = got })
    local b = { x = a.x, y = a.y + 50, w = a.w, h = a.h - 50 }
    if (ui.tab == 0) drawFaithTab(b, me)
    else if (ui.tab == 1) drawWarsTab(b, me)
    else drawWorldTab(b, me)
}
try {
    ::dlvaUI.kit.register({ id = "faiths", title = "Faiths of the World", order = 1, icon = "tab_faiths",
        tip = "Faiths: your faith, its leader, favour and holy wars", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }

// ---------------------------------------------------------------- console helpers
function dlva_faiths_toggle() { try { return ::dlvaUI.kit.toggle("faiths") } catch (e) { return false } }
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
