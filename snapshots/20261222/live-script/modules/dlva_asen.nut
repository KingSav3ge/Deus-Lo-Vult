// ============================================================================
// The Asen Rising - Bulgaria returns in 1185. Own M2EX script (DLVA, T!DEMARCH),
// free for other modders. Needs the event engine (::dlvaInc).
//   History: in autumn 1185 the brothers Theodore-Peter and Ivan Asen raised
//     Moesia against Constantinople over a new tax and an insult at court, took
//     Tarnovo and, with Cuman horsemen, founded the Second Bulgarian Empire.
//   Here: Bulgaria starts dead_until_resurrected with no land. From the autumn
//     of 1185 (quarter 22), while Tarnovo is held by the Romans or by rebels and
//     is not besieged, Bulgaria rises there: Petar Asen leads an army, his brother
//     Ivan Asen a second one, the town (and Varna, when the same lord holds it
//     and it is not his capital) passes to Bulgaria, war is declared on the old
//     lord and peace is made with the Cumans. It rises at once in the first
//     quarter it can, otherwise with RETRY_PCT each quarter until 1190.
//     If Tarnovo is held by anyone else the rising waits.
//   Playing it: the crown-switch script offers a newly risen realm with land and
//     a ruler, so the player is asked whether to take up Bulgaria.
// Console: sq ::dlva_asen_status()   sq ::dlva_asen_force()   Log: "[ASEN]".
// ============================================================================
local CFG = {
    faction = "bulgaria", home = "Tarnovo_Province", also = ["Varna_Province"],
    first = 22, last = 40,          // autumn 1185 .. end of 1189
    retryPct = 25, purse = 6000,
    leader = ["Petar", "Asen", 35], brother = ["Ivan", "Asen", 30],
    lords = { byzantine_empire = true, slave = true },
    friends = ["cumans"],
    army = ["Byzantine Spearmen", "Byzantine Spearmen", "Byzantine Spearmen", "Vlach Javelinmen", "Vlach Javelinmen",
            "Vlach Shepherds", "Vlach Shepherds", "S Peasant Archers", "S Peasant Archers", "Merchant Cavalry Militia", "Merchant Cavalry Militia"],
    second = ["Vlach Javelinmen", "Vlach Shepherds", "S Peasant Archers", "Merchant Cavalry Militia"]
}
local function I() { return ::dlvaInc }
local function wanted(id) { try { return ::dlvaOptionOn(id) } catch (e) { return true } }
local function log(m) { try { println("[ASEN] " + m) } catch (e) {} }
local function st() { return I().store("asen", { done = false, tried = -1 }) }
local function byName(n) { foreach (f in I().factions()) { try { if (f.name == n) return f } catch (e) {} } return null }
local function landless(f) { try { return f != null && f.settlementCount == 0 } catch (e) { return false } }
local function relate(a, b, word) {
    try { return ::Campaign.current().setStance(::Enum.DiplomaticRelation[word], a, b) } catch (e) { log(word + " failed: " + e) }
    return false
}
local RING = [[1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1], [2, 0], [-2, 0], [0, 2], [0, -2], [2, 2], [-2, -2], [3, 0], [-3, 0], [0, 3], [0, -3], [3, 3], [-3, -3]]
local function freeTile(s, skip) {
    foreach (d in RING) {
        local x = s.tileX + d[0], y = s.tileY + d[1]
        if (skip != null && skip[0] == x && skip[1] == y) continue
        try { if (::game.isTileFree(x, y) && ::game.tileRegionId(x, y) == s.regionId) return [x, y] } catch (e) {}
    }
    return null
}
local function town(region) { try { return I().settlementOf(I().region(region)) } catch (e) { return null } }
// Tarnovo, when Bulgaria may rise there now; else null.
local function ready() {
    local f = byName(CFG.faction), s = town(CFG.home)
    if (f == null || !landless(f) || s == null) return null
    try {
        if (!(s.owner.name in CFG.lords) || s.siegeCount > 0) return null
        if (s.owner.name != "slave" && s.isCapital) return null
    } catch (e) { return null }
    return s
}
local function spawn(f, s, who, units, tile, guard, ctype) {
    local army = null
    try { army = f.spawnArmy(who[0], who[1], ctype, "", "", tile[0], tile[1], who[2], true, 0, guard, 2, 0, 0, -1) } catch (e) { log("army " + who[0] + ": " + e) }
    if (army != null) foreach (u in units) { try { army.createUnit(u, 1, 0, 0, -1) } catch (e) { log(u + ": " + e) } }
    return army
}
local function rise() {
    local f = byName(CFG.faction), s = ready()
    if (s == null) return false
    local old = s.owner, tile = freeTile(s, null), guard = -1, ctype = 7, was = 2
    try { guard = ::units.generalUnit(f.id, false).index } catch (e) {}
    if (tile == null || guard < 0) { log("cannot rise now: no free tile or bodyguard"); return false }
    try { ctype = ::Enum.CharacterType.namedCharacter } catch (e) {}
    try { was = f.status; f.status = 0 } catch (e) { log("status: " + e); return false }
    local army = spawn(f, s, CFG.leader, CFG.army, tile, guard, ctype)
    if (army == null) { try { f.status = was } catch (e) {} log("no army, nothing changed"); return false }
    local given = false
    try { given = s.changeOwner(f, false) != false && s.owner.id == f.id } catch (e) { log("town: " + e) }
    if (!given) {
        try { army.leader.kill() } catch (e) {}
        try { f.status = was } catch (e) {}
        log("Tarnovo not handed over, undone")
        return false
    }
    try { if (army.leader != null) f.setLeader(army.leader.record, true) } catch (e) { log("leader: " + e) }
    local t2 = freeTile(s, tile)
    if (t2 != null) spawn(f, s, CFG.brother, CFG.second, t2, guard, ctype)
    local taken = [I().townName(s)]
    foreach (r in CFG.also) {
        local o = town(r)
        try {
            if (o != null && o.owner.id == old.id && !o.isCapital && o.siegeCount == 0 && o.changeOwner(f, false) != false) taken.append(I().townName(o))
        } catch (e) { log(r + ": " + e) }
    }
    try { f.money = CFG.purse } catch (e) {}
    if (old.name != "slave") relate(f, old, "war")
    foreach (n in CFG.friends) { local c = byName(n); if (c != null && !landless(c)) { relate(f, c, "peace"); try { f.setStandingTowards(c, 0.6); c.setStandingTowards(f, 0.6) } catch (e) {} } }
    st().done = true
    local list = ""
    foreach (i, n in taken) list += (i == 0 ? "" : (i == taken.len() - 1 ? " and " : ", ")) + n
    local text = "The brothers Petar and Ivan Asen have raised the Bulgarians and Vlachs of the Haemus against " +
        (old.name == "slave" ? "their masters" : I().fname(old)) + ". " + list + (taken.len() > 1 ? " have" : " has") +
        " gone over to them, and Petar has put on the red boots of a tsar. Bulgaria lives again."
    I().news("The Asen rising", text, [f.id, old.id], s.regionId)
    log(text)
    return true
}
I().onQuarter(function(q) {
    try {
        local S = st()
        if (S.done || q < CFG.first || q > CFG.last || !wanted("asen")) return
        if (ready() == null) return
        local firstTry = S.tried < 0
        S.tried = q
        if (firstTry || I().roll100() < CFG.retryPct) rise()
    } catch (e) { log("step: " + e) }
})
::dlva_asen_status <- function() {
    local S = st(), s = town(CFG.home), o = "?"
    try { o = s.owner.name } catch (e) {}
    local out = "risen " + S.done + ", Tarnovo held by " + o + ", ready " + (ready() != null) + ", quarter " + I().quarter()
    log(out); return out
}
::dlva_asen_force <- function() { return rise() ? "risen" : "failed, see the log" }
log("loaded")
