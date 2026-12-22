local function lnameOf(st) { rcOf(st); try { return state.regionName[st.regionId] } catch (e) { return null } }
local function lregion(st) { try { return ::stratMap.region(st.regionId) } catch (e) { return null } }
local function sharesOf(s, n) {
    if (!(n in s.cult)) { if (!(n in REGION_RC)) return null; local t = {}; t[REGION_RC[n]] <- 100; s.cult[n] <- t }
    return s.cult[n]
}
local function faithShare(reg, rid) { try { local v = reg.religionHistory(rid, 0); return v == null ? 0.0 : v } catch (e) { return 0.0 } }
local function ownerFaithId(f) { try { return f.religionId } catch (e) { return -1 } }
local function setTags(reg, from, to) {
    if (reg == null) return false
    try {
        if (from != null && from in TAG) { reg.setHiddenResource(TAG[from][0], false); reg.setHiddenResource(TAG[from][1], false) }
        reg.setHiddenResource(TAG[to][0], true); reg.setHiddenResource(TAG[to][1], true)
        return true
    } catch (e) { log("tags failed: " + e); return false }
}
local function reapplyAdopted() {
    local s = lstore(); if (s == null) return
    local k = 0
    foreach (n, rc in s.adopted) {
        if (!(n in REGION_RC) || !(rc in TAG)) continue
        local reg = null; try { reg = ::stratMap.findRegion(n) } catch (e) {}
        if (setTags(reg, REGION_RC[n], rc)) k++
    }
    if (k > 0) log("re-applied " + k + " adopted cultures")
}
local function homeOf(f) {
    local c = null; try { c = f.capital } catch (e) {}
    return c == null ? null : rcOf(c)
}
local function adopt(s, n, reg, cur, home, f) {
    if (!setTags(reg, cur, home)) return
    if (home == REGION_RC[n]) { if (n in s.adopted) s.adopted.rawdelete(n) } else s.adopted[n] <- home
    state.regionName.clear()
    local town = n; try { town = reg.settlementName } catch (e) {}
    local line = town + " now counts itself " + RC[home].name + " (was " + (cur != null && cur in RC ? RC[cur].name : "?") + ")"
    log(line); s.news.append(line); while (s.news.len() > 12) s.news.remove(0)
    if (isPlayer(f)) try { ::dlvaUI.kit.toast(line + ".", 500) } catch (e) {}
}
local function driftTown(s, f, st, home) {
    local n = lnameOf(st); if (n == null) return
    local sh = sharesOf(s, n); if (sh == null) return
    if (held(st) < T4(LCFG.settleYears * 4)) return
    if (!(home in sh)) sh[home] <- 0
    if (sh[home] >= 100) return
    local cur = rcOf(st), rate = LCFG.perYear
    if (cur != null && cur in RC && RC[cur].family == RC[home].family) rate += LCFG.kin
    local lv = 0; try { lv = st.level } catch (e) {}
    if (lv >= 3) rate += LCFG.big
    local reg = lregion(st), fid = ownerFaithId(f)
    if (reg != null && fid >= 0 && faithShare(reg, fid) < 0.5) rate -= LCFG.faithGap
    if (rate <= 0) return
    if (rate > LCFG.max) rate = LCFG.max
    local donor = null, dv = 0
    foreach (k, v in sh) if (k != home && v > dv) { donor = k; dv = v }
    if (donor == null) return
    local m = rate < dv ? rate : dv
    sh[donor] -= m; sh[home] += m
    if (sh[donor] <= 0) sh.rawdelete(donor)
    if (sh[home] > LCFG.adoptAt && cur != home) adopt(s, n, reg, cur, home, f)
}
local function layersYear(t) {
    local s = lstore(); if (s == null) return
    local y = t / DLVA_TPY
    if (s.lastYear == y || t == 0) return
    s.lastYear = y
    local moved = 0
    foreach (f in factions()) {
        local fn = fname(f); if (fn == null || fn == "slave") continue
        local home = homeOf(f); if (home == null || !(home in RC)) continue
        foreach (st in settlements(f)) { try { driftTown(s, f, st, home); moved++ } catch (e) {} }
    }
    log("year " + y + ": " + moved + " towns weighed, " + s.adopted.len() + " regions under an adopted culture")
}
::events.on("campaignMapLoaded", function(...) { try { reapplyAdopted() } catch (e) { log("reapply failed: " + e) } })
::events.on("GameReloaded", function(...) { try { reapplyAdopted() } catch (e) { log("reapply failed: " + e) } })
try { reapplyAdopted() } catch (e) {}

// the Faiths and Cultures page: every town, its people, its cultures and its faiths
local function faithRows(reg) {
    local out = []
    try {
        local n = ::game.religionCount()
        for (local i = 0; i < n; i++) { local v = faithShare(reg, i); if (v >= 0.05) out.append({ name = ::game.religionName(i), v = v }) }
    } catch (e) {}
    out.sort(@(a, b) b.v <=> a.v)
    return out
}
local function pretty(s) { s = S(s).tolower(); if (s.len() == 0) return s; local o = s.slice(0, 1).toupper() + s.slice(1); local r = ""; foreach (ch in o) r += ch == '_' ? " " : ch.tochar(); return r }
local function layerRows(me) {
    local s = lstore(), out = []
    foreach (st in settlements(me)) {
        local n = lnameOf(st); if (n == null || !(n in REGION_RC)) continue
        local sh = s == null ? null : sharesOf(s, n), cl = []
        if (sh != null) foreach (k, v in sh) if (k in RC) cl.append({ name = RC[k].name, v = v })
        cl.sort(@(a, b) b.v <=> a.v)
        local town = n; try { town = st.name } catch (e) {}
        try { town = lregion(st).settlementName } catch (e) {}
        out.append({ town = town, people = RC[REGION_RC[n]].name, cult = cl, faith = faithRows(lregion(st)) })
    }
    out.sort(@(a, b) a.town <=> b.town)
    return out
}
local lui = { rows = null, rowsTurn = -1 }
local function drawLayers(a) {
    local k = ::dlvaUI.kit, me = playerFaction()
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    if (lui.rows == null || lui.rowsTurn != turn()) { lui.rows = layerRows(me); lui.rowsTurn = turn() }
    local x = a.x, y = a.y, w = a.w, h = a.h
    k.text("Peoples, cultures and faiths", x, y, 19, k.C.gold, true)
    k.para("Every town keeps three layers: the people who first lived there, the cultures they now follow, and their faiths. After ten years of your rule a town slowly takes up the culture of your capital, faster among kin and in great towns, slower where your faith is not theirs. When most of it has, its traditions and regiment change with it.",
        x, y + 30, w, 64, 13, k.C.muted)
    local top = y + 100, rowH = 74, listH = h - 104
    if (lui.rows.len() == 0) { k.para("You rule no settled lands.", x, top, w, 30, 14, k.C.muted); return }
    local first = k.scrolled("layers", x, top, w, listH, lui.rows.len(), rowH)
    for (local i = first; i < lui.rows.len() && (i - first + 1) * rowH <= listH; i++) {
        local r = lui.rows[i], cy = top + (i - first) * rowH, cw = w - 34
        k.card(x, cy, cw, rowH - 6, false)
        k.label(r.town, x + 14, cy + 6, 260, 24, 16, k.C.gold, -1, true)
        k.label("People: " + r.people, x + cw - 330, cy + 6, 320, 24, 13, k.C.body, 1)
        local c = ""; foreach (j, e in r.cult) if (j < 3) c += (j > 0 ? ", " : "") + e.name + " " + e.v + "%"
        local f = ""; foreach (j, e in r.faith) if (j < 3) f += (j > 0 ? ", " : "") + pretty(e.name) + " " + (e.v * 100 + 0.5).tointeger() + "%"
        k.label("Culture: " + c, x + 14, cy + 30, cw - 28, 18, 12, k.C.body, -1)
        k.label("Faith: " + (f == "" ? "unknown" : f), x + 14, cy + 48, cw - 28, 18, 12, k.C.muted, -1)
    }
}
try {
    ::dlvaUI.kit.register({ id = "layers", name = "Cultures", title = "Peoples, Cultures and Faiths", subtitle = "Who lives in your towns, and what they believe", order = 7, icon = "tab_realm",
        tip = "Each town's founding people, its cultures and its faiths", draw = drawLayers })
} catch (e) { log("layers page unavailable: " + e) }
::dlvaLayersApi <- {
    version = 1
    peopleOf = function(region) { return region in REGION_RC ? REGION_RC[region] : null }
    cultureOf = function(region) { local a = adoptedOf(region); return a != null ? a : (region in REGION_RC ? REGION_RC[region] : null) }
    sharesOf = function(region) { local s = lstore(); if (s == null) return null; local sh = sharesOf(s, region); if (sh == null) return null; local o = {}; foreach (k, v in sh) o[k] <- v; return o }
    nameOf = function(rc) { return rc in RC ? RC[rc].name : null }
}
::dlva_layers_probe <- function() {   // on the root table, so the console can reach it
    local s = lstore(); if (s == null) return "no persistent"
    log("layers: " + s.cult.len() + " regions tracked, " + s.adopted.len() + " adopted, last year " + s.lastYear)
    foreach (n, rc in s.adopted) log("  " + n + " -> " + rc)
    foreach (l in s.news) log("  news: " + l)
    return "see system.log.txt"
}
