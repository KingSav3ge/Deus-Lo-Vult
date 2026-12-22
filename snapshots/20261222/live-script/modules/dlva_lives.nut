// ============================================================================
// The Ruler's Campaign - for a few realms the great ruler of the start must live
// to see his work done, after Rome's "Alexander lives" goal. Own M2EX script
// (DLVA, T!DEMARCH), free for other modders. Needs the event engine (::dlvaInc).
//   Player only. When you play a realm listed in CAMPAIGNS and its ruler at the
//   start is the named man, a card sets out his campaign: the places to hold and
//   the year to hold them by. Won while he lives and still rules: a prestige
//   victory, a sum for the treasury and a line in the chronicle. If he dies, loses
//   the crown, or the year passes first, the campaign is lost and the game goes on.
//   A row whose realm is not in play, or whose ruler is someone else, never starts.
// Console: sq ::dlva_lives_status()   Log: "[LIVES]".
// ============================================================================
local CAMPAIGNS = [
    { id = "saladin", faction = "ayyubids", ruler = "Salah", by = 1193, money = 8000, title = "Sultan of Syria and Egypt",
      hold = ["Cairo_Province", "Damascus_Province", "Aleppo_Province", "Mosul_Province", "Jerusalem_Province", "Acre_Province"],
      text = "Salah ad-Din would join Egypt and Syria under one hand and take Jerusalem back from the Franks." },
    { id = "barbarossa", faction = "holy_roman_empire", ruler = "Friedrich", by = 1190, money = 8000, title = "Restorer of the Empire",
      hold = ["Milan_Province", "Rome_Province", "Konya_Province"],
      text = "Friedrich Barbarossa would bend Lombardy and Rome to the Empire, then carry the cross as far as Iconium." },
    // Later campaigns: never starts in 1180, where the Mongols do not yet stand.
    { id = "temujin", faction = "mongols", ruler = "Tem", by = 1227, money = 12000, title = "Khan of All Who Live in Felt Tents",
      hold = [], count = 30,
      text = "Temujin would unite the steppe peoples and rule thirty lands before he dies." }
]
local function I() { return ::dlvaInc }
local function log(m) { try { println("[LIVES] " + m) } catch (e) {} }
local function st() { return I().store("lives", { runs = {} }) }   // id -> { key, state, faction }
local function nameOf(r) { try { return r.displayName } catch (e) {} try { return r.shortName } catch (e) {} return "?" }
local function keyOf(r) { try { return r.shortName + "|" + r.birthYear + "|" + r.birthSeason } catch (e) { return "" } }
local function leader(f) { try { local r = f.leader; return r != null && r.isAlive ? r : null } catch (e) { return null } }
local function holds(f, c) {
    if ("count" in c) return f.settlementCount >= c.count
    foreach (k in c.hold) if (I().ownerId(I().settlementOf(I().region(k))) != f.id) return false
    return true
}
local function goal(c) {
    if ("count" in c) return c.count + " towns"
    local out = ""
    foreach (i, k in c.hold) {
        local s = I().settlementOf(I().region(k))
        out += (i == 0 ? "" : (i == c.hold.len() - 1 ? " and " : ", ")) + (s == null ? k : I().townName(s))
    }
    return out
}
local function year() { try { return ::Campaign.current().year.tointeger() } catch (e) { return 0 } }
local function finish(f, c, run, won, why) {
    run.state = won ? "won" : "lost"
    local r = leader(f), who = run.name
    if (won) {
        f.money = f.money + c.money
        I().show("POINTS", c.title, who + " has lived to see it done: " + goal(c) + " are held. " + c.money + " florins come to the treasury.", false, -1, -1, [f.id])
        I().chronicle(who + " of " + I().fname(f) + " is hailed " + c.title + ".")
        try { ::dlvaUI.kit.toast("Victory: " + c.title, 600) } catch (e) {}
    } else {
        I().show("POINTS", "The campaign of " + who + " is over", why + " The great design is left unfinished, but the realm goes on.", false, -1, -1, [f.id])
        I().chronicle("The campaign of " + who + " ended unfinished: " + why)
    }
    log(c.id + " " + run.state + (why == "" ? "" : ": " + why))
}
local function step(q) {
    local p = I().player()
    if (p == null) return
    local S = st().runs
    foreach (c in CAMPAIGNS) {
        if (c.faction != p.name) continue
        if (!(c.id in S)) {
            local r = leader(p)
            if (r == null || (nameOf(r).indexof(c.ruler) == null && r.shortName.indexof(c.ruler) == null)) { S[c.id] <- { key = "", state = "never", name = "" }; continue }
            S[c.id] <- { key = keyOf(r), state = "open", name = nameOf(r) }
            I().show("POINTS", "The campaign of " + nameOf(r), c.text + "\n\nHold " + goal(c) + " by " + c.by + " while " + nameOf(r) + " lives and rules. " +
                "If he dies first, the campaign is lost, though the realm goes on.", false, -1, -1, [p.id])
            log(c.id + " started for " + nameOf(r))
            continue
        }
        local run = S[c.id]
        if (run.state != "open") continue
        local r = leader(p)
        if (r == null || keyOf(r) != run.key) { finish(p, c, run, false, run.name + " no longer rules."); continue }
        if (holds(p, c)) { finish(p, c, run, true, ""); continue }
        if (year() > c.by) finish(p, c, run, false, "The year " + c.by + " has passed.")
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })
::dlva_lives_status <- function() {
    local out = ""
    foreach (id, run in st().runs) out += id + " " + run.state + (run.name == "" ? "" : " (" + run.name + ")") + "; "
    if (out == "") out = "no campaign started"
    log(out); return out
}
log("loaded: " + CAMPAIGNS.len() + " campaigns")
