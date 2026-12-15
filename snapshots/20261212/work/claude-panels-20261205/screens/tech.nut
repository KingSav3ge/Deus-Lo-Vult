// ---------------------------------------------------------------- screen (Religious War kit, ::dlvaUI.kit)
if (!("tab" in ui)) ui.tab <- 0
local function K() { return ::dlvaUI.kit }
local function act(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local ERAS = [ { name = "High Middle Ages", to = 1250 }, { name = "Late Middle Ages", to = 1400 }, { name = "Age of Discovery", to = 9999 } ]
local function shortName(n) {
    if (n.len() <= 34) return n
    foreach (cut in [", ", " and "]) { local i = null; try { i = n.indexof(cut) } catch (e) { try { i = n.find(cut) } catch (x) {} }; if (i != null && i >= 12) return n.slice(0, i) }
    return n.slice(0, 32) + "..."
}
local function listOf(arr) { local o = ""; foreach (i, u in arr) o += (i > 0 ? ", " : "") + u; return o }
local function rows(me) {
    local fn = fname(me), out = [], y = yearNow()
    foreach (t in TECHS) {
        local e = eligible(fn, t)
        if (e == null) continue
        local has = hasTech(fn, t.id), val = "", p = 0.0, state = 0
        if (has) { val = "Learned " + (CFG.startYear + store().has[fn][t.id] / CFG.turnsPerYear); state = 0 }
        else if (y < t.year) { val = "Not before " + t.year; state = 2 }
        else {
            p = chance(fn, t); state = 1
            val = p <= 0 ? "Needs " + (t.contact > 0 ? "contact" : (t.gates.len() > 0 ? "a " + t.gates[0][0] + " building" : "a neighbour who knows it"))
                         : (((p * 1000 + 0.5).tointeger() / 10.0).tostring() + "% a turn")
        }
        local first = (t.id in store().first) ? store().first[t.id] : null
        local tip = t.name + " (" + t.year + "). " + t.desc
        if (t.unlocks.len() > 0) tip += " Brings: " + listOf(t.unlocks) + "."
        if (t.retires.len() > 0) tip += " Retires: " + listOf(t.retires) + "."
        if (t.unlocks.len() + t.retires.len() == 0) tip += " (Its buildings and units are still being made.)"
        if (first != null) tip += " First learned by " + first + "."
        if (e != "full") tip += " Your sphere learns this only from neighbours."
        out.append({ has = has, state = state, name = t.name, value = val, p = p, year = t.year, tip = tip })
    }
    out.sort(function(a, b) { return a.year <=> b.year })
    return out
}
// a small seal on learned cards
local function U_mark(k, x, y) { k.image("tab_tech", x, y, 22, 22) }
local function drawTechniques(a, me) {
    local k = K(), all = rows(me), gap = 14
    local cw = (a.w - gap * (ERAS.len() - 1)) / ERAS.len(), cardH = 74
    local from = 0
    foreach (ei, era in ERAS) {
        local list = []
        foreach (r in all) if (r.year >= from && r.year < era.to) list.append(r)
        local cx = a.x + ei * (cw + gap)
        local learned = 0; foreach (r in list) if (r.has) learned++
        k.label(era.name, cx, a.y, cw, 28, 18, k.C.gold, 0, true)
        k.label((from == 0 ? "to " + era.to : (era.to == 9999 ? "from " + from : from + " - " + era.to)) + "   " + learned + " / " + list.len() + " learned", cx, a.y + 28, cw, 20, 12, k.C.muted, 0)
        k.rule(cx + 20, a.y + 50, cw - 40)
        local top = a.y + 70, lh = a.h - 70
        local first = k.scrolled("tech_era" + ei, cx, top, cw, lh, list.len(), cardH)
        local sw = list.len() * cardH > lh ? 30 : 0
        for (local i = first; i < list.len() && (i - first + 1) * cardH <= lh; i++) {
            local r = list[i], cy = top + (i - first) * cardH, w = cw - sw
            local hit = k.hover(cx, cy, w, cardH - 8, r.tip)
            k.card(cx, cy, w, cardH - 8, hit.hovered)
            if (r.has) U_mark(k, cx + w - 30, cy + 8)
            k.label(shortName(r.name), cx + 10, cy + 4, w - 44, 26, 14, r.has ? k.C.gold : (r.state == 2 ? k.C.dim : k.C.body), -1, true)
            local col = r.has ? k.C.good : (r.state == 2 ? k.C.dim : (r.p <= 0 ? k.C.bad : k.C.muted))
            k.label(r.value, cx + 10, cy + 30, w - 20, 20, 12, col, -1)
            if (r.state == 1 && r.p > 0) k.bar(cx + 10, cy + 50, w - 20, 12, r.p * 10.0, k.C.gold)
            else if (r.has) k.bar(cx + 10, cy + 50, w - 20, 12, 1.0, k.C.good)
            else k.bar(cx + 10, cy + 50, w - 20, 12, 0.0)
        }
        from = era.to
    }
}
local function drawChronicle(a) {
    local k = K(), s = store()
    k.card(a.x, a.y, a.w, a.h)
    k.label("News of the world", a.x, a.y + 8, a.w, 30, 18, k.C.gold, 0, true)
    k.rule(a.x + 200, a.y + 40, a.w - 400)
    local rowH = 30, top = a.y + 56, lh = a.h - 64
    local first = k.scrolled("tech_news", a.x + 14, top, a.w - 28, lh, s.news.len(), rowH)
    for (local i = first; i < s.news.len() && (i - first + 1) * rowH <= lh; i++)
        k.label(s.news[i], a.x + 24, top + (i - first) * rowH, a.w - 90, rowH, 13, k.C.body, -1)
    if (s.news.len() == 0) k.label("No news yet.", a.x + 24, top, a.w - 48, 30, 14, k.C.muted, -1)
}
local function drawScreen(a) {
    local k = K()
    local me = playerFaction(), fn = fname(me)
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    local got = k.tabRow(["Techniques", "Chronicle"], a.x, a.y, ui.tab, 200, 34,
        ["The techniques of your sphere, by era. Hover a card for what it brings.", "Who learned what, and when"])
    if (got >= 0) act(function() { ui.tab = got })
    k.label("The year " + yearNow() + "   Sphere: " + S(sphereOf(fn)), a.x + 420, a.y, a.w - 420, 34, 14, k.C.muted, 1)
    local b = { x = a.x, y = a.y + 50, w = a.w, h = a.h - 50 }
    if (ui.tab == 1) drawChronicle(b)
    else drawTechniques(b, me)
}
try {
    ::dlvaUI.kit.register({ id = "tech", title = "Technology", order = 3, icon = "tab_tech",
        tip = "Technology: techniques of your sphere, their chances and what they bring", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }
function dlva_tech_toggle() { try { return ::dlvaUI.kit.toggle("tech") } catch (e) { return false } }
