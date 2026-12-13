// ---------------------------------------------------------------- progress for the screen
local function frac(a, b) { if (b <= 0) return 1.0; local v = a.tofloat() / b; return v > 1 ? 1.0 : (v < 0 ? 0.0 : v) }
local function progress(f) {
    local fn = fname(f), rows = []
    foreach (key, m in MACRO) {
        local held = countHeld(m.regions, fn)
        if (held == 0 && !hasWon(fn, "heg_" + key)) continue
        local need = (m.regions.len() * HEG.share + 0.999).tointeger()
        if (need < HEG.min) need = HEG.min
        if (need > m.regions.len()) need = m.regions.len()
        rows.append({ won = hasWon(fn, "heg_" + key), kind = "hegemony", label = m.title, sub = "Hold most of " + m.name,
                      value = held + " / " + need + " settlements", frac = frac(held, need), sort = need - held,
                      tip = "Hegemony: hold " + need + " of the " + m.regions.len() + " settlements of " + m.name + ". Reward " + CFG.reward.hegemony + " florins." })
    }
    foreach (key, c in CROWNS) {
        local held = countHeld(c.regions, fn)
        if (held == 0 && !hasWon(fn, "crown_" + key)) continue
        rows.append({ won = hasWon(fn, "crown_" + key), kind = "crown", label = c.title, sub = "Hold every seat of the crown",
                      value = held + " / " + c.regions.len() + " seats", frac = frac(held, c.regions.len()), sort = c.regions.len() - held,
                      tip = "Crown: hold all " + c.regions.len() + " seats. Reward " + CFG.reward.crown + " florins." })
    }
    local faith = faithOf(f), st = store().streak
    if (faith != null && (faith in HOLY)) {
        local k = fn + "|holy", held = countHeld(HOLY[faith], fn), turns = (k in st) ? st[k] : 0
        rows.append({ won = hasWon(fn, "holy_" + faith), kind = "holy", faith = faith, label = "Keeper of the Holy Cities", sub = "Hold every holy city of your faith",
                      value = held + " / " + HOLY[faith].len() + " cities, " + turns + " / " + CFG.holyTurns + " turns",
                      frac = held < HOLY[faith].len() ? frac(held, HOLY[faith].len()) * 0.5 : 0.5 + frac(turns, CFG.holyTurns) * 0.5, sort = 50,
                      tip = "Hold all " + HOLY[faith].len() + " holy cities for " + CFG.holyTurns + " turns in a row. Reward " + CFG.reward.holy + " florins." })
    }
    local kf = fn + "|faith", kt = fn + "|trade"
    local ft = (kf in st) ? st[kf] : 0, tt = (kt in st) ? st[kt] : 0, hubs = countHeld(HUBS.regions, fn), cash = money(f)
    rows.append({ won = hasWon(fn, "faith_" + S(faith)), kind = "faith", faith = faith, label = "Steward of the Faith", sub = "Lead your faith for ten years",
                  value = ft + " / " + CFG.faithTurns + " turns as faith leader", frac = frac(ft, CFG.faithTurns), sort = 60,
                  tip = "Hold your faith's leading seat for " + CFG.faithTurns + " turns in a row. Reward " + CFG.reward.faith + " florins." })
    rows.append({ won = hasWon(fn, "trade"), kind = "trade", label = "Master of the Trade Routes", sub = "Hold the great markets with a full treasury",
                  value = hubs + " / " + HUBS.min + " hubs, " + cash + " / " + HUBS.money + " florins, " + tt + " / " + HUBS.turns + " turns",
                  frac = (frac(hubs, HUBS.min) + frac(cash, HUBS.money) + frac(tt, HUBS.turns)) / 3.0, sort = 61,
                  tip = "Hold " + HUBS.min + " trading cities with " + HUBS.money + " florins for " + HUBS.turns + " turns. Reward " + CFG.reward.trade + " florins." })
    local now = dlva_victories_turn()
    rows.append({ won = hasWon(fn, "endurance"), kind = "endurance", label = "Survivor of the Age", sub = "Still stand in the year 1300",
                  value = "turn " + now + " / " + CFG.enduranceTurn, frac = frac(now, CFG.enduranceTurn), sort = 99,
                  tip = "Survive to turn " + CFG.enduranceTurn + ". Reward " + CFG.reward.endurance + " florins." })
    rows.sort(function(a, b) { if (a.won != b.won) return a.won ? -1 : 1; return a.sort <=> b.sort })
    return rows
}

// ---------------------------------------------------------------- screen (Religious War kit, ::dlvaUI.kit)
local function K() { return ::dlvaUI.kit }
local function act(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local function iconFor(r) {
    local k = K()
    if (r.kind == "holy" || r.kind == "faith") return k.faithIcon(("faith" in r) ? r.faith : null)
    if (r.kind == "trade") return "tab_realm"
    return "tab_victories"
}
local function drawMine(a, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h
    local rows = progress(me), won = 0
    foreach (r in rows) if (r.won) won++
    k.label(won + " of " + rows.len() + " in reach won", x + w - 360, y - 46, 360, 34, 15, won > 0 ? k.C.good : k.C.muted, 1)
    local rowH = 76
    local first = k.scrolled("vic_mine", x, y, w, h, rows.len(), rowH)
    for (local i = first; i < rows.len() && (i - first + 1) * rowH <= h; i++) {
        local r = rows[i], ry = y + (i - first) * rowH, rw = w - 34
        local hit = k.hover(x, ry, rw, rowH - 8, r.tip)
        k.card(x, ry, rw, rowH - 8, hit.hovered)
        k.image(iconFor(r), x + 8, ry + 6, 56, 56, r.won ? 0xFFFFFFFF : 0xFFB8AC98)
        k.label(r.label, x + 76, ry + 6, 420, 28, 18, r.won ? k.C.gold : k.C.body, -1, true)
        k.label(r.sub, x + 76, ry + 36, 420, 22, 13, k.C.muted, -1)
        if (r.won) {
            k.label("WON", x + rw - 380, ry + 6, 360, 28, 18, k.C.good, 1, true)
            k.bar(x + rw - 380, ry + 38, 360, 18, 1.0, k.C.good)
        } else {
            k.label(r.value, x + rw - 380, ry + 8, 360, 24, 13, k.C.body, 1)
            k.bar(x + rw - 380, ry + 38, 360, 18, r.frac, r.frac >= 0.75 ? k.C.warn : k.C.gold)
        }
    }
}
local function drawWorld(a) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h, s = store()
    local lw = w - 340
    k.text("Victories won", x, y, 18, k.C.gold, true)
    local list = []
    foreach (fn, tbl in s.won) {
        local titles = []
        foreach (kk, v in tbl) titles.append(v.title)
        if (titles.len() > 0) list.append({ fn = fn, titles = titles })
    }
    list.sort(function(p, q) { return q.titles.len() <=> p.titles.len() })
    if (list.len() == 0) k.para("No one has won a prestige victory yet. The age is young.", x, y + 34, lw, 40, 15, k.C.muted)
    local rowH = 64, top = y + 32, lh = h - 32
    local first = k.scrolled("vic_world", x, top, lw, lh, list.len(), rowH)
    for (local i = first; i < list.len() && (i - first + 1) * rowH <= lh; i++) {
        local e = list[i], ry = top + (i - first) * rowH, rw = lw - 34
        local line = ""; foreach (j, t in e.titles) line += (j > 0 ? ", " : "") + t
        k.card(x, ry, rw, rowH - 8)
        k.image("tab_victories", x + 8, ry + 6, 44, 44)
        k.label(e.fn, x + 62, ry + 4, 300, 26, 16, k.C.gold, -1, true)
        k.label(e.titles.len() + (e.titles.len() == 1 ? " victory" : " victories"), x + rw - 160, ry + 4, 150, 26, 13, k.C.muted, 1)
        k.para(line, x + 62, ry + 30, rw - 72, 26, 12, k.C.body)
    }
    local nx = x + lw + 16, nw = w - lw - 16
    k.card(nx, y, nw, h)
    k.label("Chronicle", nx, y + 8, nw, 30, 18, k.C.gold, 0, true)
    k.rule(nx + 20, y + 40, nw - 40)
    local yy = y + 60
    foreach (n in s.news) { if (yy > y + h - 50) break; k.para(n, nx + 14, yy, nw - 28, 48, 12, k.C.body); yy += 50 }
    if (s.news.len() == 0) k.para("Nothing yet.", nx + 14, yy, nw - 28, 40, 13, k.C.muted)
}
local function drawScreen(a) {
    local k = K()
    local got = k.tabRow(["Your Realm", "The World"], a.x, a.y, ui.tab, 200, 34,
        ["Every victory in reach and how near you are", "Who has won what, and the chronicle"])
    if (got >= 0) act(function() { ui.tab = got })
    local b = { x = a.x, y = a.y + 50, w = a.w, h = a.h - 50 }
    if (ui.tab == 0) { local me = playerFaction(); if (me != null) drawMine(b, me) }
    else drawWorld(b)
}
try {
    ::dlvaUI.kit.register({ id = "victories", title = "Victories of the Age", order = 2, icon = "tab_victories",
        tip = "Victories: hegemonies, crowns, holy cities, trade and survival", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }
