import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from build_community_homelands import AI, DATA, EDB, GAME, MODULE, PROFILES, STAGED, STRAT, WORK, to_nut


sys.path.insert(0, str(WORK.parent / "codex-building-garrison-pilot-20261207/tooling/runtime"))
import squirrel


def validate_native_files():
    receipt = WORK / "COMMUNITY-HOMELANDS-INSTALL-RECEIPT.json"
    original = GAME
    if receipt.is_file():
        installed = json.loads(receipt.read_text(encoding="utf-8"))
        original = Path(installed["backup"])
        for path, hashes in installed["files"].items():
            assert hashlib.sha256((GAME / path).read_bytes()).hexdigest() == hashes["after"], path
            if hashes["before"] is not None:
                assert hashlib.sha256((original / path).read_bytes()).hexdigest() == hashes["before"], path
    old_scene = (original / STRAT).read_bytes()
    new_scene = (STAGED / STRAT).read_bytes()
    changes = 0
    for previous, current in zip(old_scene.splitlines(), new_scene.splitlines(), strict=True):
        if previous != current:
            assert previous.startswith(b"ai_label") and current.startswith(b"ai_label")
            assert current.split()[-1] in {b"asc_dlva_" + name.encode() for name in PROFILES}
            changes += 1
    assert changes == len(PROFILES)
    regions = (GAME / DATA / "world/maps/base/descr_regions.txt").read_bytes().splitlines()
    owners = (WORK / "REGIONAL-OWNERSHIP.csv").read_text(encoding="utf-8-sig")
    new_ai = ET.parse(STAGED / AI)
    old_ai = ET.parse(original / AI)
    for element in old_ai.getroot():
        if element.tag == "faction_ai_label":
            name = element.attrib["name"]
            installed = new_ai.find(f"./faction_ai_label[@name='{name}']")
            element.tail = installed.tail = None
            assert ET.tostring(element) == ET.tostring(installed)
    edb = (STAGED / EDB).read_bytes()
    for faction, profile in PROFILES.items():
        assert re.search(rb"bonus \d+ requires factions \{ " + faction.encode() + rb", \}", edb)
        for x, y, region in [profile["home"], *profile["goal"].get("seats", [])]:
            assert region.encode() in regions
            assert f'{region},' in owners and f'"{x},{y}"' in owners
        for partner in profile["goal"].get("partners", []):
            assert re.search(rb"^faction " + partner.encode() + rb",", old_scene, re.MULTILINE)


def validate_runtime():
    script = (STAGED / MODULE).read_text(encoding="utf-8")
    assert "delete " not in script
    squirrel.compile(script, str(MODULE))
    prelude = r'''
handlers <- {}
persistent <- {}
events <- { on = function(name, callback) { ::handlers[name] <- callback } }
popups <- 0
game <- {
    modName = function() { return "Deus_Lo_Vult_Ascendance_Beta_1180" }
    showHistoricEvent = function(icon, title, details) { ++::popups }
}
function println(message) { throw message }
tiles <- {}
regions <- {}
stratMap <- {
    tile = function(x, y) { return ::tiles.rawget(x + "," + y) }
    region = function(id) { return ::regions.rawget(id) }
}
local world = {
    year = 1249.0
    season = 0
    trade = false
    factionByName = function(name) { return { id = 2, settlementCount = 1 } }
    diplomacyWith = function(first, second) { return { hasTradeRights = trade } }
}
::world <- world
Campaign <- { current = function() { return ::world } }
function place(seat, faction, rules) {
    local buildings = {}
    foreach (chain in rules) buildings[chain] <- { health = 100 }
    local home = {
        owner = faction, army = { unitCount = 4 }, siegeCount = 0, buildings = buildings
        buildingOfChain = function(chain) { return chain in buildings ? buildings[chain] : null }
    }
    local tile = { regionId = seat[2], settlement = home }
    ::tiles[seat[0] + "," + seat[1]] <- tile
    ::regions[seat[2]] <- { name = seat[2] }
    return home
}
function turn(faction) {
    ::handlers.FactionTurnStart({ faction = faction })
}
'''
    checks = r'''
local n = 0
foreach (name, p in expected) {
    local faction = { name = name, id = 1, money = 1000, isPlayerControlled = true }
    local rival = { id = 2 }
    ::world.year = 1249.0
    ::world.season = p.annual.season
    ::world.trade = false
    local home = ::place(p.home, rival, p.goal.buildings)
    foreach (seat in ("seats" in p.goal ? p.goal.seats : [])) ::place(seat, rival, [])
    ::turn(faction)
    assert(faction.money == 1000)
    home.owner = faction
    home.siegeCount = 1
    ::turn(faction)
    assert(faction.money == 1000)
    home.siegeCount = 0
    local building = home.buildingOfChain(p.annual.buildings[0])
    building.health = 30
    ::turn(faction)
    assert(faction.money == 1000)
    building.health = 100
    local amount = 1000
    if ("reserve" in p.annual || "partners" in p.annual) {
        ::turn(faction)
        assert(faction.money == amount)
        amount = 3000
        faction.money = amount
    }
    if ("garrison" in p.annual) {
        home.army.unitCount = p.annual.garrison - 1
        ::turn(faction)
        assert(faction.money == amount)
        home.army.unitCount = 4
    }
    ::world.trade = true
    local gated = "year" in p.goal
    if (gated) ::place(p.goal.seats[0], faction, [])
    ::turn(faction)
    amount += p.annual.reward + (gated ? 0 : p.goal.reward)
    assert(faction.money == amount)
    local records = clone ::persistent.dlvaCommunityHomelands
    records[name] = clone records[name]
    ::persistent.dlvaCommunityHomelands = records
    ::turn(faction)
    assert(faction.money == amount)
    ::world.year = 1250.0
    ::world.season = (p.annual.season + 1) % 4
    ::turn(faction)
    if (gated) amount += p.goal.reward
    assert(faction.money == amount)
    ::world.season = p.annual.season
    ::turn(faction)
    assert(faction.money == amount + p.annual.reward)
    n++
}
local ai = { name = "aztalan_communities", id = 1, money = 500, isPlayerControlled = false }
local p = expected[ai.name]
::place(p.home, ai, p.goal.buildings)
::world.year = 1251.0
::world.season = p.annual.season
local before = ::popups
::turn(ai)
assert(ai.money == 500 + p.annual.reward && ::popups == before)
return n
'''
    profiles = {key: {name: data[name] for name in ("home", "annual", "goal")}
                for key, data in PROFILES.items()}
    vm = squirrel.SQVM()
    assert vm.execute(prelude + script + "\nlocal expected = " + to_nut(profiles) + checks) == 9
    vm = squirrel.SQVM()
    assert vm.execute(prelude.replace("Deus_Lo_Vult_Ascendance_Beta_1180", "other") +
                      script + '\nreturn !("FactionTurnStart" in ::handlers)') is True


if __name__ == "__main__":
    validate_native_files()
    validate_runtime()
    print("Nine campaign bindings, scoped native data, and all nine runtime profiles passed")
