// ============================================================================
// Vassal duties - a lord can call his vassals to his wars. Own M2EX script (DLVA,
// T!DEMARCH), free for other modders. Needs the event engine (::dlvaInc).
//   Call to arms: when a lord is at war with a realm that its vassal is not at war
//   with, the lord may call the vassal in. Player lords get a card (at most one call
//   in CFG.wait seasons); AI lords call on their own at CFG.aiPct a year.
//   The vassal answers by how well it thinks of its lord: it joins at CFG.start plus
//   CFG.perStanding times its standing (in 100), never past CFG.most.
//     Joins:   the vassal declares war; its standing towards the lord rises by CFG.joined.
//     Refuses: its standing falls by CFG.refused (so it is harder to annex, as dlva_annex
//              needs standing); the refusal goes to the chronicle.
//   A vassal is never called against its own ally, against the player, or against
//   its lord's other vassals. The player's own realm, as a vassal, is never forced:
//   it gets a card instead.
//   Service: once a year a vassal that has been at war beside its lord gains CFG.service standing.
// Console: sq ::dlva_duties_status()   Log: "[DUTIES]".
// ============================================================================
local CFG = { wait = 8, aiPct = 10, start = 30, perStanding = 60, most = 90, joined = 0.10, refused = 0.15, service = 0.05 }
local function I() { return ::dlvaInc }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }
local function log(m) { try { println("[DUTIES] " + m) } catch (e) {} }
local function st() { return I().store("duties", { asked = {}, year = -1 }) }
local function camp() { return ::Campaign.current() }
local function atWar(a, b) { try { return camp().checkStance(::Enum.DiplomaticRelation.war, a, b) } catch (e) { return false } }
local function allied(a, b) { try { return camp().checkStance(::Enum.DiplomaticRelation.alliance, a, b) } catch (e) { return false } }
local function dip(v, lord) { try { return camp().diplomacyWith(v.id, lord.id) } catch (e) { return null } }
local function standing(v, lord) { try { return v.standingTowards(lord) } catch (e) { return 0.0 } }
local function nudge(v, lord, n) { local d = dip(v, lord); if (d != null) try { d.standing = d.standing + n } catch (e) {} }
// 12-22: Faction has no protectorId; the engine answers this through the pair's diplomacy.
local function isVassal(v, lord) { local d = dip(v, lord); try { return d != null && d.isProtectorate } catch (e) { return false } }
local function vassalsOf(lord) {
    local out = []
    foreach (f in I().factions()) try { if (f.id != lord.id && I().alive(f) && isVassal(f, lord)) out.append(f) } catch (e) {}
    return out
}
local function enemiesOf(lord, v) {
    local out = []
    foreach (f in I().factions()) {
        if (f.id == lord.id || f.id == v.id || !I().alive(f) || f.name == "slave") continue
        if (isVassal(f, lord)) continue
        if (atWar(lord, f) && !atWar(v, f) && !allied(v, f) && !I().isPlayer(f)) out.append(f)
    }
    return out
}
local function chance(v, lord) {
    local n = CFG.start + (standing(v, lord) * CFG.perStanding).tointeger()
    return n < 5 ? 5 : (n > CFG.most ? CFG.most : n)
}
local function join(v, lord, foe) {
    local ok = false
    try { ok = camp().setStance(::Enum.DiplomaticRelation.war, v, foe) } catch (e) { log("war: " + e) }
    if (!ok) return false
    nudge(v, lord, CFG.joined)
    I().news("A vassal answers the call", I().fname(v) + " has gone to war with " + I().fname(foe) + " at the call of " + I().fname(lord) + ".", [lord.id, v.id, foe.id])
    return true
}
local function call(v, lord, foe) {        // the AI vassal answers
    if (I().roll100() < chance(v, lord) && join(v, lord, foe)) return true
    nudge(v, lord, -CFG.refused)
    I().chronicle(I().fname(v) + " refused the call of " + I().fname(lord) + " to war with " + I().fname(foe) + ".")
    return false
}
// The player as lord: a card asking whether to call the vassal in.
I().handle("duty_call", {
    function accept(d) {
        local v = I().factionById(d.v), lord = I().factionById(d.lord), foe = I().factionById(d.foe)
        if (v == null || lord == null || foe == null || !I().alive(v) || !I().alive(foe)) return
        if (!call(v, lord, foe)) I().news("The call is refused", I().fname(v) + " will not go to war with " + I().fname(foe) + ". It thinks less of you, and you of it.", [lord.id])
    },
    function decline(d) {},
    function ai(d) { return true }
})
// The player as vassal: a card asking whether to answer the lord's call.
I().handle("duty_answer", {
    function accept(d) {
        local v = I().factionById(d.v), lord = I().factionById(d.lord), foe = I().factionById(d.foe)
        if (v == null || lord == null || foe == null || !I().alive(foe)) return
        if (!join(v, lord, foe)) I().news("War could not be declared", "Something prevents war with " + I().fname(foe) + ".", [v.id])
    },
    function decline(d) {
        local v = I().factionById(d.v), lord = I().factionById(d.lord)
        if (v == null || lord == null) return
        nudge(v, lord, -CFG.refused)
        I().chronicle(I().fname(v) + " refused its lord's call to war.")
    },
    function ai(d) { return false }
})
local function step(q) {
    if (!wanted("duties")) return
    local S = st(), year = q / 4, newYear = year != S.year
    S.year = year
    foreach (lord in I().factions()) {
        if (!I().alive(lord) || lord.name == "slave") continue
        foreach (v in vassalsOf(lord)) {
            local key = v.name + ">" + lord.name
            if (newYear) {           // service beside the lord
                local d = dip(v, lord)
                try { if (d != null && d.turnsAtWar > 0) foreach (f in I().factions()) if (f.id != lord.id && atWar(lord, f) && atWar(v, f)) { nudge(v, lord, CFG.service); break } } catch (e) {}
            }
            if (key in S.asked && q - S.asked[key] < CFG.wait) continue
            local foes = enemiesOf(lord, v)
            if (foes.len() == 0) continue
            local foe = foes[0]
            if (I().isPlayer(lord)) {
                S.asked[key] <- q
                I().ask("duty_call", lord.id, "Call " + I().fname(v) + " to war?",
                    "You are at war with " + I().fname(foe) + ". Your vassal " + I().fname(v) + " owes you service.\n\nAccept: call it to war. It joins at about " + chance(v, lord) + " in 100; a refusal sours it.\nDecline: leave it at peace.",
                    { v = v.id, lord = lord.id, foe = foe.id })
            } else if (I().isPlayer(v)) {
                S.asked[key] <- q
                I().ask("duty_answer", v.id, I().fname(lord) + " calls you to war",
                    "Your lord " + I().fname(lord) + " is at war with " + I().fname(foe) + " and calls on you to fight.\n\nAccept: declare war on " + I().fname(foe) + ". Your lord will think better of you.\nDecline: refuse. Your lord will think less of you.",
                    { v = v.id, lord = lord.id, foe = foe.id })
            } else if (newYear && I().roll100() < CFG.aiPct) {
                S.asked[key] <- q
                call(v, lord, foe)
            }
        }
    }
}
I().onQuarter(function(q) { try { step(q) } catch (e) { log("step: " + e) } })

::dlva_duties_status <- function() {
    local p = I().player(), n = 0, txt = ""
    if (p == null) { log("no player"); return "no player" }
    foreach (v in vassalsOf(p)) { n++; txt += (n > 1 ? ", " : "") + v.name + " " + chance(v, p) + "%" }
    local r = n + " vassals: " + txt
    log(r); return r
}
log("loaded")
