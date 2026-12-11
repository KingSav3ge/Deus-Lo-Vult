// ############################################################################
// TEMPLATE: siege_reserves_pilot.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: world
//
// WHAT IT DOES
//   Pilot (written by Codex for DLVA): during a siege, a settlement's barracks levels raise extra
//   defenders from a per-level unit list, capped, then removed after the siege.
//
// CHANGE THESE FOR YOUR MOD
//   sites table (tile x/y, region, owner, chains/levels -> unit names, cap). Uses $rawdelete, never
//   delete (M2EX refuses delete).
//   Data tables marked TEMPLATE-DATA were cut to two example entries; DLVA names in them are examples only.
//   Rename the dlva_ prefix, log prefix, console names (::dlva_*) and ::persistent namespace to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  campaignTick, endSiege, startSiege
//
// M2EX API USED
//   .armyCount, .buildingOfChain, .createGarrisonArmy, .createUnit, .faction, .factionCount, .isOpen,
//   .kill, .modName, .region, .settlement, .siegeCount, .tile, .turnNumber, .unitCount,
//   ::Campaign.current().isOpen, ::Campaign.current().turnNumber, ::events.on, ::game.faction,
//   ::game.factionCount, ::game.modName, ::persistent.dlvaBuildingReservePilot, ::stratMap.region,
//   ::stratMap.tile
//
// DEPENDS ON / SHARES:  ::dlvaBuildingReservePilotOwns, ::persistent.dlvaBuildingReservePilot
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// DLVA building reserve pilot: Canterbury and Kerak only. Default is observation.
local LIVE = true
local MOD = "YOUR_MOD_FOLDER"
local sites = [
    { x=2347, y=1123, region="Kent_Province", owner="england", castle=false, key="Canterbury", cap=3,
      chains=[{ name="barracks", levels={
          town_watch=["Town Militia"], town_guard=["Town Militia","Archer Militia"],
          city_watch=["Town Militia","Archer Militia"], militia_drill_square=["Spear Militia","Archer Militia"],
          militia_barracks=["Spear Militia","Archer Militia"], army_barracks=["Spear Militia","Archer Militia"],
          royal_armoury=["Spear Militia","Archer Militia"] } }] },
    { x=2958, y=775, region="Karak_Province", owner="jerusalem", castle=true, key="Kerak", cap=3,
      chains=[{ name="castle_barracks", levels={
          mustering_hall=["Spear Militia"], garrison_quarters=["Sergeant Spearmen"],
          drill_square=["Sergeant Spearmen"], barracks=["Sergeant Spearmen"], armoury=["Sergeant Spearmen"] } },
          { name="missiles", levels={
          bowyer=[], practice_range=["Crossbowmen"], archery_range=["Crossbowmen"], marksmans_range=["Crossbowmen"] } }] }
]
local function log(s) { println("[DLVA building reserves] " + s) }
local function active() { return ::game.modName() == MOD }
local function siteAt(x,y) {
    foreach (p in sites) if (p.x == x && p.y == y) return p
    return null
}
local function settlement(p) {
    local tile = ::stratMap.tile(p.x, p.y)
    if (tile == null) return null
    local region = ::stratMap.region(tile.regionId)
    return region != null && region.name == p.region ? tile.settlement : null
}
local function validSite(st,p) {
    return st != null && st.owner != null && st.owner.name == p.owner && st.isCastle == p.castle
}
local function plan(st,p,count) {
    local out = [], groups = []
    if (!validSite(st,p)) return out
    foreach (r in p.chains) {
        local b = st.buildingOfChain(r.name)
        if (b != null && b.health == 100 && b.levelName in r.levels) groups.append(r.levels[b.levelName])
    }
    for (local i = 0; i < 2; ++i) {
        foreach (g in groups) {
            if (out.len() >= p.cap || count + out.len() >= 20) return out
            if (i < g.len()) out.append(g[i])
        }
    }
    return out
}
local function entries() {
    if (!("dlvaBuildingReservePilot" in ::persistent)) ::persistent.dlvaBuildingReservePilot <- {}
    return ::persistent.dlvaBuildingReservePilot
}
local function raise(x,y) {
    if (!active()) return
    local p = siteAt(x,y)
    if (p == null) return
    local st = settlement(p)
    if (!validSite(st,p)) return
    local a = st.army
    local desired = plan(st,p,a != null ? a.unitCount : 0)
    local report = ""
    foreach (name in desired) report += (report == "" ? "" : ", ") + name
    log(p.key + ": " + (report == "" ? "no eligible reserves" : report) + (LIVE ? "" : " (dry run)"))
    if (!LIVE || desired.len() == 0) return
    local e = entries()
    if (p.key in e) return
    local record = { units=[], turn=::Campaign.current().turnNumber, ownerId=st.owner.id, ended=false }
    e[p.key] <- record
    if (a == null) a = st.createGarrisonArmy()
    if (a == null || a.faction == null || a.faction.id != record.ownerId) return
    foreach (name in desired) {
        if (a.unitCount >= 20) break
        local u = a.createUnit(name,0,0,0,-1)
        if (u == null) continue
        local tag = "DLVA Reserve " + p.key + " " + u.id
        local tracked = false
        try {
            u.name = tag
            u.movePoints = 0
            if (u.name == tag && u.id > 0 && u.general == null) {
                record.units.append({ id=u.id, name=tag, type=name })
                tracked = true
            }
        } catch (err) { log("reserve identity error: " + err) }
        if (!tracked && u.valid && u.general == null) u.kill()
    }
}
local function endSiege(x,y) {
    if (!LIVE || !active()) return
    local p = siteAt(x,y), e = entries()
    if (p != null && p.key in e) e[p.key].ended = true
}
local function maintenance() {
    if (!LIVE || !active() || !::Campaign.current().isOpen) return
    local inBattle = false
    try { inBattle = ("Battle" in getroottable()) && ::Battle.current() != null } catch (e) {}
    if (inBattle) return
    local e = entries()
    foreach (p in sites) {
        if (!(p.key in e)) continue
        local r = e[p.key], st = settlement(p)
        local keep = !r.ended && validSite(st,p) && st.siegeCount > 0
        local n = ::game.factionCount()
        for (local fi=0; fi<n; ++fi) {
            local f = ::game.faction(fi)
            if (f == null) continue
            local kill = []
            for (local ai=0; ai<f.armyCount; ++ai) {
                local a = f.army(ai)
                if (a == null) continue
                for (local ui=0; ui<a.unitCount; ++ui) {
                    local u = a.unit(ui)
                    if (u == null || !u.valid || u.general != null || u.type == null) continue
                    foreach (identity in r.units) {
                        if (u.id != identity.id || u.name != identity.name || u.type.name != identity.type) continue
                        if (keep && a.tileX == p.x && a.tileY == p.y && f.id == r.ownerId) u.movePoints = 0
                        else kill.append(u)
                        break
                    }
                }
            }
            foreach (u in kill) if (u.valid && u.general == null) {
                if (!u.kill()) throw "could not remove verified reserve"
            }
        }
        if (!keep && ::Campaign.current().turnNumber != r.turn) e.$rawdelete(p.key)
    }
}
::dlvaBuildingReservePilotOwns <- function(st) {
    if (!LIVE || !active() || st == null) return false
    local p = siteAt(st.tileX,st.tileY)
    return p != null && validSite(st,p)
}
local ticks=0
::events.on("startSiege",function(x,y) { try { raise(x,y) } catch(e) { log("startSiege failed: "+e) } })
::events.on("endSiege",function(x,y) { try { endSiege(x,y) } catch(e) { log("endSiege failed: "+e) } })
::events.on("campaignTick",function(...) {
    if (!LIVE) return
    if (++ticks % 30 != 0) return
    try { maintenance() } catch(e) { log("cleanup failed: "+e) }
})
