// 1180 Imperial community objectives. Profile tables are added by the installer.
local function controlledSeat(seat, faction) {
    local tile = ::stratMap.tile(seat[0], seat[1])
    if (tile == null || tile.settlement == null) return null
    local region = ::stratMap.region(tile.regionId)
    if (region == null || region.name != seat[2]) return null
    local settlement = tile.settlement
    return settlement.owner != null && settlement.owner.id == faction.id ? settlement : null
}

local function hasPartner(campaign, faction, partners) {
    foreach (name in partners) {
        local partner = campaign.factionByName(name)
        if (partner == null || partner.settlementCount == 0) continue
        local diplomacy = campaign.diplomacyWith(faction.id, partner.id)
        if (diplomacy != null && diplomacy.hasTradeRights) return true
    }
    return false
}

local function qualifies(rule, campaign, faction, home) {
    foreach (chain in rule.buildings) {
        local building = home.buildingOfChain(chain)
        if (building == null || building.health < 75) return false
    }
    if ("garrison" in rule && (home.army == null || home.army.unitCount < rule.garrison)) return false
    if ("reserve" in rule && faction.money < rule.reserve) return false
    if ("partners" in rule && !hasPartner(campaign, faction, rule.partners)) return false
    if ("seats" in rule) {
        foreach (seat in rule.seats) if (controlledSeat(seat, faction) != null) return true
        return false
    }
    return true
}

local function credit(faction, amount) {
    local before = faction.money
    faction.money = before + amount
    return faction.money == before + amount
}

local function notice(rule, summary) {
    try {
        ::game.showHistoricEvent("points", rule.title, summary + " +" + rule.reward + " florins.")
    } catch (error) {
        ::println("[Community Homelands] Event display failed: " + error)
    }
}

local function updateFaction(faction) {
    if (faction == null || !(faction.name in profiles)) return
    local profile = profiles[faction.name]
    local campaign = ::Campaign.current()
    if (campaign == null || campaign.year == null || campaign.season == null) return
    local home = controlledSeat(profile.home, faction)
    if (home == null || home.siegeCount > 0) return

    if (!("dlvaCommunityHomelands" in ::persistent)) ::persistent.dlvaCommunityHomelands <- {}
    local records = ::persistent.dlvaCommunityHomelands
    if (!(faction.name in records)) records[faction.name] <- { lastYear = -1, completed = false }
    local record = records[faction.name]
    local year = campaign.year.tointeger()
    local player = faction.isPlayerControlled
    local goal = profile.goal
    if (player && !record.completed && (!("year" in goal) || year >= goal.year) &&
        qualifies(goal, campaign, faction, home) && credit(faction, goal.reward)) {
        record.completed = true
        notice(goal, "Home objective complete.")
    }

    local annual = profile.annual
    if (record.lastYear < year && campaign.season == annual.season &&
        qualifies(annual, campaign, faction, home) && credit(faction, annual.reward)) {
        record.lastYear = year
        if (player) notice(annual, "Seasonal return.")
    }
}

if (::game.modName() == "Deus_Lo_Vult_Ascendance_Beta_1180") {
    ::events.on("FactionTurnStart", function(event) {
        try {
            updateFaction(event.faction)
        } catch (error) {
            ::println("[Community Homelands] Faction turn failed: " + error)
        }
    })
}
