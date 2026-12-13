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
