// ============================================================================
// Ranks of the nobility - every lord climbs a ladder: knight, baron, count,
// margrave, duke. Own M2EX script (DLVA, T!DEMARCH), free for other modders.
// Needs the event engine (::dlvaInc); reads court favour (::dlvaFavour) when present;
// the Ranks page needs the panel kit.
//   Who: every grown man of the ruling family and every general, in every realm.
//   Once a year a lord may rise one step, when he has served long enough, stands
//   well enough with the crown, and holds what the rank needs:
//     Baron     LADDER[1]: years of service and favour
//     Count     also governs a town
//     Margrave  also governs a castle (the marches were held from castles)
//     Duke      also governs a city of CFG.dukeLevel or more; at most one duke for
//               every CFG.dukePer towns of the realm
//   A lord who rises gains a point of loyalty. A count or higher who governs no town
//   for CFG.landless years asks for a fief: each further year he loses a point of loyalty.
//   Ranks are kept in the save; the ruler stands above them.
// Console: sq ::dlva_ranks_status()   Log: "[RANKS]".
// ============================================================================
local CFG = { dukeLevel = 3, dukePer = 8, landless = 2, frames = 60, rowH = 52 }
local LADDER = [
    { name = "Knight",   years = 0,  favour = 0,  needs = "" },
    { name = "Baron",    years = 3,  favour = 40, needs = "" },
    { name = "Count",    years = 6,  favour = 55, needs = "town" },
    { name = "Margrave", years = 8,  favour = 60, needs = "castle" },
    { name = "Duke",     years = 12, favour = 70, needs = "city" }
]
local function I() { return ::dlvaInc }
local function K() { return ::dlvaUI.kit }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }
local function log(m) { try { println("[RANKS] " + m) } catch (e) {} }
local function st() { return I().store("ranks", { lords = {}, year = -1 }) }
local function keyOf(f, r) { try { return f.name + "|" + r.shortName + "|" + r.birthYear + "|" + r.birthSeason } catch (e) { return "" } }
local function favourOf(r) { try { return ::dlvaFavour.of(r) } catch (e) { return 50 } }
local function fullName(r) { try { return r.shortName + (r.lastName == null || r.lastName == "" ? "" : " " + r.lastName) } catch (e) { return "?" } }
::dlvaRanks <- { LADDER = LADDER, function of(f, r) { local L = st().lords, k = keyOf(f, r); return k in L ? L[k].rank : 0 } }

local function lordsOf(f) {
    local out = []
    for (local i = 0; i < f.characterRecordCount; i++) {
        local r = f.characterRecord(i)
        try { if (r != null && r.isAlive && r.isMale && !r.isChild && !r.isLeader() && (r.isFamilyMember || r.character != null)) out.append(r) } catch (e) {}
    }
    return out
}
// What each lord governs: record key -> the best settlement he governs.
local function governed(f) {
    local out = {}
    for (local i = 0; i < f.settlementCount; i++) {
        local s = f.settlement(i)
        try {
            local g = s.governor
            if (g == null || g.record == null) continue
            local k = keyOf(f, g.record)
            if (!(k in out) || s.level > out[k].level) out[k] <- s
        } catch (e) {}
    }
    return out
}
local function meets(n, s) {
    local need = LADDER[n].needs
    if (need == "") return true
    if (s == null) return false
    try {
        if (need == "town") return true
        if (need == "castle") return s.isCastle
        if (need == "city") return s.level >= CFG.dukeLevel
    } catch (e) {}
    return false
}
local function step(q) {
    local S = st(), year = q / 4
    if (year == S.year || !wanted("ranks")) return
    S.year = year
    local p = I().player()
    foreach (f in I().factions()) {
        if (!I().alive(f) || f.name == "slave") continue
        local G = governed(f), dukes = 0, list = lordsOf(f)
        foreach (r in list) { local k = keyOf(f, r); if (k in S.lords && S.lords[k].rank == 4) dukes++ }
        local dukeCap = f.settlementCount / CFG.dukePer
        if (dukeCap < 1) dukeCap = 1
        foreach (r in list) {
            local k = keyOf(f, r)
            if (k == "") continue
            if (!(k in S.lords)) S.lords[k] <- { rank = 0, since = year, landless = 0 }
            local L = S.lords[k], seat = k in G ? G[k] : null, n = L.rank + 1
            if (n < LADDER.len() && year - L.since >= LADDER[n].years && favourOf(r) >= LADDER[n].favour && meets(n, seat) && (n < 4 || dukes < dukeCap)) {
                L.rank = n
                if (n == 4) dukes++
                try { local v = r.loyalty + 1; r.loyalty = v > 10 ? 10 : v } catch (e) {}
                local text = fullName(r) + " is raised to " + LADDER[n].name.tolower() + (seat == null ? "" : " of " + I().townName(seat)) + "."
                if (p != null && f.id == p.id && n >= 2) I().news("A lord rises", text, [p.id], seat == null ? -1 : seat.regionId)
                else I().chronicle(I().fname(f) + ": " + text)
            }
            if (L.rank >= 2 && seat == null) {
                L.landless++
                if (L.landless > CFG.landless) try { local v = r.loyalty - 1; r.loyalty = v < 0 ? 0 : v } catch (e) {}
            } else L.landless = 0
        }
    }
    // forget the dead, now and then
    if (year % 10 == 0) {
        local live = {}
        foreach (f in I().factions()) foreach (r in lordsOf(f)) live[keyOf(f, r)] <- true
        local gone = []
        foreach (k, v in S.lords) if (!(k in live)) gone.append(k)
        foreach (k in gone) S.lords.$rawdelete(k)
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })

// ---------------------------------------------------------------- the Ranks page
local cache = { age = 0, owner = -1, rows = [] }
local function rows(f) {
    local S = st(), G = governed(f), out = []
    foreach (r in lordsOf(f)) {
        local k = keyOf(f, r), L = k in S.lords ? S.lords[k] : { rank = 0, since = S.year, landless = 0 }
        out.append({ r = r, rank = L.rank, years = S.year - L.since, seat = k in G ? I().townName(G[k]) : "", landless = L.landless })
    }
    out.sort(@(a, b) b.rank <=> a.rank)
    return out
}
local function draw(a) {
    local k = K(), f = I().player()
    if (f == null) return
    if (cache.owner != f.id || cache.age-- <= 0) { cache.owner = f.id; cache.age = CFG.frames; cache.rows = rows(f) }
    local R = cache.rows
    k.label("Lords rise once a year by service, favour at court and the seats they govern. A count or higher left without a town for long grows disloyal.", a.x, a.y, a.w, 26, 15, k.C.muted, -1)
    local top = a.y + 40, h = a.h - 40, rowH = CFG.rowH
    if (R.len() == 0) { k.label("Your realm has no lords.", a.x, top, a.w, 28, 15, k.C.muted, -1); return }
    local first = k.scrolled("ranks", a.x, top, a.w, h, R.len(), rowH)
    for (local n = first; n < R.len() && (n - first + 1) * rowH <= h; n++) {
        local x = R[n], y = top + (n - first) * rowH, nx = x.rank + 1
        k.card(a.x, y, a.w - 36, rowH - 6)
        k.text(LADDER[x.rank].name + " " + fullName(x.r), a.x + 16, y + 6, 17, x.rank >= 2 ? k.C.gold : k.C.body)
        local next = nx < LADDER.len() ? "Next: " + LADDER[nx].name.tolower() + " (" + LADDER[nx].years + " years, favour " + LADDER[nx].favour + (LADDER[nx].needs == "" ? "" : ", a " + LADDER[nx].needs) + ")" : "Highest rank"
        k.label(x.years + " years, favour " + favourOf(x.r) + (x.seat != "" ? ", governs " + x.seat : (x.rank >= 2 ? ", without a fief" : "")) + ". " + next, a.x + 16, y + 27, a.w - 70, 20, 13, x.landless > CFG.landless ? k.C.warn : k.C.muted, -1)
    }
}
try {
    K().register({ id = "ranks", parent = "realm", page = "Ranks", name = "Ranks", title = "Ranks of the Nobility", subtitle = "Knights, barons, counts, margraves and dukes", order = 19, icon = "tab_realm",
        tip = "Ranks: how your lords climb from knight to duke", draw = draw })
} catch (e) { log("panel kit unavailable: " + e) }

::dlva_ranks_status <- function() {
    local f = I().player()
    if (f == null) { log("no player"); return "no player" }
    local c = [0, 0, 0, 0, 0]
    foreach (x in rows(f)) c[x.rank]++
    local r = f.name + ": knights " + c[0] + ", barons " + c[1] + ", counts " + c[2] + ", margraves " + c[3] + ", dukes " + c[4]
    log(r); return r
}
log("loaded")
