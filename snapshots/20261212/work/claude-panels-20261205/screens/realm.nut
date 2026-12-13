// ---------------------------------------------------------------- screen (Religious War kit, ::dlvaUI.kit)
local ui = { tab = 0 }
local function K() { return ::dlvaUI.kit }
local function later(fn) { try { K().pending.append(fn) } catch (e) { try { fn() } catch (x) { log("action failed: " + x) } } }
local function doAct(what) {
    later(function() {
        local r = act(what)
        if (r != "ok") try { K().toast("The Realm: " + r + ".", 240) } catch (e) {}
    })
}
local function levelFrac(points) {
    local lo = 0, hi = CFG.levels[0]
    foreach (i, t in CFG.levels) { if (points >= t) { lo = t; hi = i + 1 < CFG.levels.len() ? CFG.levels[i + 1] : t } }
    local f = hi > lo ? (points - lo).tofloat() / (hi - lo) : 1.0
    return [f > 1.0 ? 1.0 : f, hi]
}
local function statLine(k, label, value, x, y, w, col = null) {
    k.label(label, x, y, w, 24, 14, k.C.muted, -1)
    k.label(value, x, y, w, 24, 14, col == null ? k.C.body : col, 1)
}
local function drawTreasury(a, s, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h
    local m = money(me), b = s.bill, cw = (w - 16) / 2
    // left: purse and last bill
    k.card(x, y, cw, h)
    k.label("The Purse", x, y + 8, cw, 30, 20, k.C.gold, 0, true)
    k.rule(x + 30, y + 40, cw - 60)
    local yy = y + 56, lx = x + 24, lw = cw - 48
    statLine(k, "Gold", m + " florins", lx, yy, lw, k.C.gold); yy += 28
    statLine(k, "Inflation", (["", "none", "high: costs x2", "extreme: costs x3"])[s.inflation], lx, yy, lw, s.inflation > 1 ? k.C.warn : k.C.body); yy += 28
    statLine(k, "Economy", ECON_NAMES[s.econ] + " (" + s.econ + ")", lx, yy, lw, s.econ < 0 ? k.C.bad : (s.econ > 2 ? k.C.good : k.C.body)); yy += 24
    k.bar(lx, yy, lw, 14, (s.econ + 5) / 10.0, s.econ < 0 ? k.C.bad : k.C.good)
    k.hover(lx, yy, lw, 14, "The economy runs from -5 (depression) to +5 (boom). Interest on shares and loans is " + rate() + "% a turn.")
    yy += 30
    k.text("Last turn's bill", lx, yy, 16, k.C.gold, true); yy += 28
    if ("total" in b) {
        statLine(k, "Settlements", "-" + b.settlements, lx, yy, lw); yy += 24
        statLine(k, "Armies and agents abroad (" + b.armiesOut + " / " + b.agentsOut + ")", "-" + b.field, lx, yy, lw); yy += 24
        statLine(k, "Defence spending", "-" + b.defence, lx, yy, lw); yy += 24
        statLine(k, "Interest on credit", "-" + b.interest, lx, yy, lw); yy += 24
        statLine(k, "Returns on the depot", "+" + b.returns, lx, yy, lw, k.C.good); yy += 24
        k.rule(lx, yy + 2, lw); yy += 18
        statLine(k, "Total", (b.total >= 0 ? "+" : "") + b.total, lx, yy, lw, b.total < 0 ? k.C.bad : k.C.good)
    } else k.para("No bill yet: the realm's costs are paid at the start of each turn.", lx, yy, lw, 60, 14, k.C.muted)
    // right: depot, credit, sectors
    local rx = x + cw + 16
    k.card(rx, y, cw, h)
    k.label("Bankers and Merchants", rx, y + 8, cw, 30, 20, k.C.gold, 0, true)
    k.rule(rx + 30, y + 40, cw - 60)
    yy = y + 56; lx = rx + 24
    statLine(k, "Depot", (s.shares * CFG.share) + "  (" + s.shares + " of " + CFG.maxShares + " shares)", lx, yy, lw); yy += 32
    local bw = (lw - 12) / 2
    if (k.button("Invest " + CFG.share, lx, yy, bw, 34, s.shares < CFG.maxShares && m >= CFG.share + CFG.shareFee,
            "Buy a share for " + CFG.share + " plus a " + CFG.shareFee + " fee. It earns " + rate() + "% a turn but can be lost in a crash.")) doAct("invest")
    if (k.button("Sell depot", lx + bw + 12, yy, bw, 34, s.shares > 0, "Sell every share for " + (CFG.share - CFG.shareFee) + " each.")) doAct("sell")
    yy += 48
    statLine(k, "Credit", (s.loans * CFG.loan) + "  (" + s.loans + " of " + CFG.maxLoans + " loans)", lx, yy, lw, s.loans > 0 ? k.C.warn : k.C.body); yy += 32
    if (k.button("Borrow " + CFG.loan, lx, yy, bw, 34, s.loans < CFG.maxLoans,
            "Borrow " + CFG.loan + " (" + CFG.loanFee + " fee) at " + rate() + "% a turn. Needs a bank, a merchants' guild or a Templar house.")) doAct("borrow")
    if (k.button("Repay all", lx + bw + 12, yy, bw, 34, s.loans > 0, "Repay " + (s.loans * (CFG.loan + CFG.loanFee)) + " florins.")) doAct("repay")
    yy += 52
    k.text("Sectors of the economy", lx, yy, 16, k.C.gold, true); yy += 28
    foreach (sc in SECTORS) {
        local st = s.sectors[sc.id], word = (["quiet", "in crisis", "flourishing", "recovering"])[st.st]
        if (st.st == 1 || st.st == 2) word += ", " + (sc.turns - st.t) + " turns left"
        statLine(k, sc.label, word, lx, yy, lw, st.st == 1 ? k.C.bad : (st.st == 2 ? k.C.good : k.C.muted)); yy += 24
    }
}
local function drawState(a, s, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h, cw = (w - 16) / 2
    foreach (i, d in [{ name = "Government", pts = s.gov, lvl = s.govL, tip = "Government points come from buildings, governors, conquests and sound finances. Level 4 opens great markets and merchants' quarters." },
                     { name = "Military", pts = s.mil, lvl = s.milL, tip = "Military points come from battles, sieges and conquests. Level 3 opens castle barracks, level 4 armouries." }]) {
        local cx = x + i * (cw + 16)
        local hit = k.hover(cx, y, cw, 150, d.tip)
        k.card(cx, y, cw, 150, hit.hovered)
        k.label(d.name, cx, y + 8, cw, 30, 20, k.C.gold, 0, true)
        k.label("Level " + d.lvl, cx, y + 42, cw, 34, 26, k.C.body, 0, true)
        local lf = levelFrac(d.pts)
        k.bar(cx + 24, y + 86, cw - 48, 20, lf[0], k.C.gold)
        k.label(d.pts + " points" + (d.lvl < CFG.levels.len() ? ", next level at " + lf[1] : ", highest level"), cx, y + 112, cw, 24, 13, k.C.muted, 0)
    }
    local yy = y + 170
    k.card(x, yy, w, h - 170)
    k.label("Defence spending", x, yy + 8, w, 30, 20, k.C.gold, 0, true)
    k.label("Level " + s.defence + ", " + defenceCost(s.usage, s.defence) + " florins a turn", x, yy + 40, w, 24, 15, k.C.body, 0)
    local TIPS = ["Level 1: thrift. +3 government a turn, but 10% fewer troops.", "Level 2: ordinary upkeep of walls and garrisons.",
                  "Level 3: +1 free upkeep and +1 recruitment slot at walls and castles, 10% more troops.",
                  "Level 4: +2 free upkeep and +1 slot, 20% more troops.", "Level 5: +3 free upkeep and +2 slots, 30% more troops."]
    local bw = 150, bx = x + (w - (bw * 5 + 12 * 4)) / 2
    for (local l = 1; l <= 5; l++) {
        local L = l
        if (k.button("Level " + l, bx + (l - 1) * (bw + 12), yy + 76, bw, 38, true, TIPS[l - 1] + " Costs " + defenceCost(s.usage, l) + " a turn.", s.defence == l) && s.defence != l) doAct("d" + L)
    }
    k.para(TIPS[s.defence - 1], x + 60, yy + 130, w - 120, 50, 14, k.C.muted)
    if (s.turmoilEnd > turnNow()) k.label("Black Death turmoil: " + (s.turmoilEnd - turnNow()) + " turns left", x, yy + 186, w, 24, 15, k.C.bad, 0)
}
local function drawArmy(a, s, me) {
    local k = K(), x = a.x, y = a.y, w = a.w, h = a.h, cw = (w - 16) / 2
    k.card(x, y, cw, 200)
    k.label("Troops under arms", x, y + 8, cw, 30, 20, k.C.gold, 0, true)
    k.label(s.usage + " of " + s.capacity, x, y + 44, cw, 40, 30, s.frozen ? k.C.bad : k.C.body, 0, true)
    k.bar(x + 24, y + 96, cw - 48, 22, s.capacity > 0 ? s.usage.tofloat() / s.capacity : 0.0, s.frozen ? k.C.bad : k.C.gold)
    k.hover(x + 24, y + 96, cw - 48, 22, "Capacity grows with your settlements: 5 points for each level of each town. Over the limit, recruitment freezes.")
    k.para(s.frozen ? "The realm cannot feed more troops: recruitment is frozen until you are under the limit." : "Recruitment is open.", x + 24, y + 132, cw - 48, 60, 14, s.frozen ? k.C.bad : k.C.muted)
    local rx = x + cw + 16
    k.card(rx, y, cw, 200)
    k.label("Allies and the world", rx, y + 8, cw, 30, 20, k.C.gold, 0, true)
    local yy = y + 50
    k.para(("allyTowns" in s && s.allyTowns > 0) ? "Trusted allies share sight of " + s.allyTowns + " towns." : "No ally trusts you enough to share sight of their towns.", rx + 24, yy, cw - 48, 44, 14, k.C.body); yy += 50
    k.para(s.turmoilEnd > turnNow() ? "The Black Death has left " + (s.turmoilEnd - turnNow()) + " turns of turmoil." : "The world is free of plague, for now.", rx + 24, yy, cw - 48, 44, 14, k.C.body)
    // news
    local ny = y + 216, nh = h - 216
    k.card(x, ny, w, nh)
    k.label("News of the realm", x, ny + 6, w, 30, 18, k.C.gold, 0, true)
    local rowH = 26, top = ny + 40, lh = nh - 48
    local first = k.scrolled("realm_news", x + 14, top, w - 28, lh, s.news.len(), rowH)
    for (local i = first; i < s.news.len() && (i - first + 1) * rowH <= lh; i++)
        k.label(s.news[i], x + 24, top + (i - first) * rowH, w - 90, rowH, 13, k.C.body, -1)
    if (s.news.len() == 0) k.label("No news yet.", x + 24, top, w - 48, 26, 14, k.C.muted, -1)
}
local function drawScreen(a) {
    local k = K(), s = store(), me = playerFaction()
    if (me == null) { k.label("No player faction.", a.x, a.y, a.w, 30, 15, k.C.muted, -1); return }
    local got = k.tabRow(["Treasury", "State", "Army"], a.x, a.y, ui.tab, 200, 34,
        ["Gold, the bill, investments, loans and the economy", "Government and military levels, defence spending", "Troop limit, allies, and the realm's news"])
    if (got >= 0) later(function() { ui.tab = got })
    k.label("The year " + yearNow(), a.x + 640, a.y, a.w - 640, 34, 14, k.C.muted, 1)
    local b = { x = a.x, y = a.y + 50, w = a.w, h = a.h - 50 }
    if (ui.tab == 0) drawTreasury(b, s, me)
    else if (ui.tab == 1) drawState(b, s, me)
    else drawArmy(b, s, me)
}
try {
    ::dlvaUI.kit.register({ id = "realm", title = "The Realm", order = 4, icon = "tab_realm",
        tip = "Realm: treasury, government and military, defence spending, troop limit", draw = drawScreen })
} catch (e) { log("panel kit unavailable: " + e) }
function dlva_realm_toggle() { try { return ::dlvaUI.kit.toggle("realm") } catch (e) { return false } }
log("loaded")
