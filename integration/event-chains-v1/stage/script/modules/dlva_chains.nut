// ============================================================================
// Event chains - branching events: a choice can open a follow-up event some
// seasons later, and which one comes depends on the choice and on chance.
// Own M2EX script (DLVA, T!DEMARCH), free for other modders.
// Needs the event engine (::dlvaInc) for cards, news and the quarter clock.
//
//   CHAINS: each chain has a start test and a set of stages.
//     start  { from, to (years), chance (in 100, each year), factions ([] = any realm),
//              minTowns, player (true: the player only) }
//     stages { <id> = { title, text, yes = <choice>, no = <choice>, ai (in 100: AI says yes) } }
//     first  the id of the first stage.
//   A choice: { gold, loyal (every lord), calm (the capital: + calmer, - more unrest),
//               piety (the ruler), news (a line for the chronicle),
//               next = [[chance in 100, "stage"], ...], wait (seasons before it, default 4) }
//   The first entry of next whose roll falls in its share is taken; none, and the chain ends.
//   Text may use {realm}, {ruler}, {capital}.
//   A realm runs each chain once. The engine's card queue decides when the player sees it;
//   an unanswered card counts as "no".
// Console: sq ::dlva_chains_status()   sq ::dlva_chains_force("chain")   Log: "[CHAINS]".
// ============================================================================
local CFG = { perYear = 1, defaultWait = 4 }       // chains a realm may start in one year
local function I() { return ::dlvaInc }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }
local function log(m) { try { println("[CHAINS] " + m) } catch (e) {} }
local function st() { return I().store("chains", { run = {}, done = {}, year = {} }) }

// ---------------------------------------------------------------- data
local CHAINS = {
    disputed_will = {
        start = { from = 1180, to = 1699, chance = 4, factions = [], minTowns = 2, player = false },
        first = "will",
        stages = {
            will = { title = "A disputed will", ai = 50,
                text = "A great lord of {realm} has died and left his lands to the Church, passing over his nephews. The bishops ask {ruler} to uphold the will; the kin ask the crown to set it aside.\n\nAccept: uphold the will. The Church is pleased; the lords think the crown takes their lands lightly.\nDecline: give the lands to the kin.",
                yes = { piety = 1, loyal = -1, news = "The crown upheld a lord's will in favour of the Church.", next = [[40, "kin_rise"]], wait = 4 },
                no = { piety = -1, loyal = 1, news = "The crown gave a dead lord's lands to his kin, against his will.", next = [[50, "bishop_appeal"]], wait = 4 } },
            kin_rise = { title = "The nephews take up arms", ai = 60,
                text = "The passed-over nephews have gathered men near {capital} and demand their inheritance.\n\nAccept: buy them off with 600 florins.\nDecline: refuse them, and let the unrest run its course.",
                yes = { gold = -600, calm = 1, news = "The crown paid off the disinherited nephews." },
                no = { calm = -3, loyal = -1, news = "The disinherited nephews raised unrest near the capital." } },
            bishop_appeal = { title = "The bishop appeals", ai = 40,
                text = "The bishop whose church lost the bequest has appealed over the crown's head, and preaches against {ruler}.\n\nAccept: make amends with a gift of 400 florins.\nDecline: let him preach.",
                yes = { gold = -400, piety = 1, news = "The crown made amends to the Church over a disputed will." },
                no = { calm = -2, piety = -1, news = "A bishop preaches against the crown over a disputed will." } }
        }
    },
    merchant_charter = {
        start = { from = 1180, to = 1699, chance = 4, factions = [], minTowns = 3, player = false },
        first = "charter",
        stages = {
            charter = { title = "The merchants ask for a charter", ai = 60,
                text = "The merchants of {capital} offer 300 florins for a charter: their own court, and freedom from some tolls.\n\nAccept: grant the charter.\nDecline: keep the tolls.",
                yes = { gold = 300, calm = 1, news = "The crown granted the merchants of the capital a charter.", next = [[60, "guild_grows"], [40, "guild_bold"]], wait = 6 },
                no = { calm = -1, news = "The crown refused the merchants a charter." } },
            guild_grows = { title = "The chartered town thrives", ai = 80,
                text = "Trade in {capital} has grown under the charter. The merchants offer a loan of 800 florins, to be repaid in goodwill.\n\nAccept: take the loan.\nDecline: thank them and refuse.",
                yes = { gold = 800, loyal = -1, news = "The merchants of the capital lent the crown 800 florins." },
                no = { calm = 1 } },
            guild_bold = { title = "The guild oversteps", ai = 50,
                text = "The chartered merchants now refuse a levy, saying their charter frees them of it.\n\nAccept: let it pass.\nDecline: enforce the levy and take 500 florins, at the cost of unrest.",
                yes = { gold = -200, calm = 1, news = "The crown let the chartered merchants refuse a levy." },
                no = { gold = 500, calm = -2, news = "The crown enforced a levy on the chartered merchants." } }
        }
    },
    comet = {
        start = { from = 1180, to = 1699, chance = 2, factions = [], minTowns = 1, player = false },
        first = "seen",
        stages = {
            seen = { title = "A star with a tail", ai = 70,
                text = "A comet hangs over {realm}. Preachers call it a warning, and the people are afraid.\n\nAccept: order processions and alms, for 200 florins.\nDecline: let it pass.",
                yes = { gold = -200, calm = 2, piety = 1, news = "Processions were held in {realm} when the comet was seen." },
                no = { news = "A comet was seen over {realm}.", next = [[35, "panic"]], wait = 2 } },
            panic = { title = "Fear spreads", ai = 70,
                text = "The comet's warning has run through the towns. Some say the crown has brought it on them.\n\nAccept: give alms now, for 400 florins.\nDecline: wait for it to pass.",
                yes = { gold = -400, calm = 2, news = "The crown calmed the fear that followed the comet." },
                no = { calm = -2, piety = -1, news = "Fear followed the comet in {realm}." } }
        }
    }
}

// Other modules add their own chains with ::dlvaChains.add("id", { start, first, stages }).
// They load after this file (names sort after dlva_chains.nut).
::dlvaChains <- { function add(id, ch) { CHAINS[id] <- ch } }

// ---------------------------------------------------------------- the running of a chain
local function fill(text, f) {
    local out = text, ruler = "the ruler", seat = "the capital"
    try { local r = f.leader; if (r != null) ruler = r.shortName } catch (e) {}
    try { local c = f.capital; if (c != null) seat = I().townName(c) } catch (e) {}
    foreach (pair in [["{realm}", I().fname(f)], ["{ruler}", ruler], ["{capital}", seat]]) {
        local done = "", rest = out, i = rest.indexof(pair[0])
        while (i != null) { done += rest.slice(0, i) + pair[1]; rest = rest.slice(i + pair[0].len()); i = rest.indexof(pair[0]) }
        out = done + rest
    }
    return out
}
local function apply(f, c) {
    if ("gold" in c && c.gold != 0) try { f.money = f.money + c.gold } catch (e) { log("gold: " + e) }
    if ("loyal" in c && c.loyal != 0) for (local i = 0; i < f.characterRecordCount; i++) {
        local r = f.characterRecord(i)
        try { if (r != null && r.isAlive && r.isMale && !r.isChild && !r.isLeader()) { local n = r.loyalty + c.loyal; r.loyalty = n < 0 ? 0 : (n > 10 ? 10 : n) } } catch (e) {}
    }
    if ("calm" in c && c.calm != 0) try {
        local s = f.capital
        if (s != null) { local n = s.turmoil - c.calm; s.turmoil = n < 0 ? 0 : n }
    } catch (e) { log("calm: " + e) }
    if ("piety" in c && c.piety != 0) try { local r = f.leader; if (r != null) { local n = r.piety + c.piety; r.piety = n < 0 ? 0 : (n > 10 ? 10 : n) } } catch (e) { log("piety: " + e) }
    if ("news" in c) I().chronicle(fill(c.news, f))
}
local function pickNext(c) {
    if (!("next" in c)) return null
    local roll = I().roll100(), at = 0
    foreach (n in c.next) { at += n[0]; if (roll < at) return n[1] }
    return null
}
local function raise(f, id, stage) {
    local ch = CHAINS[id], sg = ch.stages[stage]
    I().ask("chain", f.id, fill(sg.title, f), fill(sg.text, f), { chain = id, stage = stage, fid = f.id })
}
local function answer(d, yes) {
    if (!(d.chain in CHAINS)) return
    local f = I().factionById(d.fid), ch = CHAINS[d.chain]
    if (f == null || !I().alive(f) || !(d.stage in ch.stages)) return
    local c = yes ? ch.stages[d.stage].yes : ch.stages[d.stage].no
    apply(f, c)
    local nx = pickNext(c), key = f.name + ":" + d.chain, S = st()
    if (nx != null && nx in ch.stages) {
        local w = "wait" in c ? c.wait : CFG.defaultWait
        S.run[key] <- { fid = f.id, chain = d.chain, stage = nx, due = I().quarter() + w }
    } else {
        if (key in S.run) S.run.$rawdelete(key)
        S.done[key] <- I().quarter()
    }
    log(f.name + " " + d.chain + "/" + d.stage + ": " + (yes ? "yes" : "no") + (nx == null ? ", ends" : ", next " + nx))
}
I().handle("chain", {
    function accept(d) { answer(d, true) },
    function decline(d) { answer(d, false) },
    function ai(d) {
        try { local sg = CHAINS[d.chain].stages[d.stage]; return I().roll100() < ("ai" in sg ? sg.ai : 50) } catch (e) { return false }
    }
})
local function fits(f, s, year) {
    if (year < s.from || year > s.to || f.settlementCount < s.minTowns) return false
    if (s.player && !I().isPlayer(f)) return false
    if (s.factions.len() == 0) return true
    foreach (n in s.factions) if (n == f.name) return true
    return false
}
local function step(q) {
    if (!wanted("chains")) return
    local S = st(), year = q / 4, newYear = false
    // follow-ups that are due
    local due = []
    foreach (key, r in S.run) if (q >= r.due) due.append(key)
    foreach (key in due) {
        local r = S.run[key], f = I().factionById(r.fid)
        S.run.$rawdelete(key)
        if (f == null || !I().alive(f) || !(r.chain in CHAINS)) continue
        S.run[key] <- { fid = r.fid, chain = r.chain, stage = r.stage, due = 99999 }      // waiting on its answer
        raise(f, r.chain, r.stage)
    }
    // new chains, once a year per realm
    foreach (f in I().factions()) {
        if (!I().alive(f) || f.name == "slave") continue
        if (f.name in S.year && S.year[f.name] == year) continue
        S.year[f.name] <- year
        local started = 0
        foreach (id, ch in CHAINS) {
            if (started >= CFG.perYear) break
            local key = f.name + ":" + id
            if (key in S.done || key in S.run || !fits(f, ch.start, year)) continue
            if (I().roll100() >= ch.start.chance) continue
            S.run[key] <- { fid = f.id, chain = id, stage = ch.first, due = 99999 }
            raise(f, id, ch.first)
            started++
        }
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })

::dlva_chains_status <- function() {
    local S = st(), n = 0, d = 0
    foreach (k, v in S.run) n++
    foreach (k, v in S.done) d++
    local r = CHAINS.len() + " chains, " + n + " running, " + d + " finished"
    log(r); return r
}
::dlva_chains_force <- function(id) {
    local f = I().player()
    if (f == null || !(id in CHAINS)) return "no such chain"
    st().run[f.name + ":" + id] <- { fid = f.id, chain = id, stage = CHAINS[id].first, due = 99999 }
    raise(f, id, CHAINS[id].first)
    return "raised"
}
log("loaded")
