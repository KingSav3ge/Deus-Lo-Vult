"""Compile campaign scripts and exercise the shared kit and Papacy with mocked M2EX bindings."""

import os
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent
VM = ROOT / "vm"
sys.path.insert(0, str(VM))
dll_directory = os.add_dll_directory(str(VM / "squirrel_lang-0.3.1.data" / "platlib"))
import squirrel


modules = {}
for path in (ROOT / "candidate/script").rglob("*.nut"):
    for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), start=1):
        assert not re.search(r"\bdelete\s+(?:[\w.:]+)\[", line.partition("//")[0]), (path, number)
for path in sorted((ROOT / "candidate/script/modules").glob("*.nut")):
    candidate = path.read_text(encoding="utf-8-sig")
    if path.name != "dlva_00_ui_compat.nut":
        marker = "// ---------------------------------------------------------------- screen"
        baseline = (ROOT / "baseline/script/modules" / path.name).read_text(encoding="utf-8-sig")
        assert candidate.split(marker, 1)[0] == baseline.split(marker, 1)[0], path.name
    # The stock test VM uses rawdelete without the M2EX/Quirrel prefix.
    modules[path.stem] = candidate.replace(".$rawdelete(", ".rawdelete(")
    squirrel.compile(modules[path.stem], path.name)
print(f"Compiled {len(modules)} campaign scripts in the Squirrel VM.")


MOCKS = r'''
logs <- []
function println(text) { ::logs.append(text) }
events <- { on = function(name, handler) {} }
persistent <- {}
mine <- { id = 1, name = "test_catholic", displayName = "Your Realm", religionName = "catholic", isExcommunicated = false }
other <- { id = 2, name = "another_realm", displayName = "Another Realm" }
pope <- { displayName = "Alexander III", fullName = "fallback_name", isAlive = true, character = { x = 12, y = 34 } }
roster <- []
for (local i = 0; i < 13; i++) {
    roster.append({ factionId = i == 0 ? 1 : 2, isPreferati = i == 1,
        character = { record = { displayName = "Cardinal " + (i + 1), fullName = "record" } } })
}
college <- { pope = ::pope, inElection = false, maxCardinals = 13, cardinalCount = 13, cardinal = @(i) ::roster[i] }
world <- { college = ::college, crusade = { target = null }, jihad = { target = null } }
Campaign <- { current = @() ::world }
game <- {
    localFaction = @() ::mine,
    faction = @(id) id == 1 ? ::mine : ::other,
    crusade = @() null,
    jihad = @() null
}
camera <- null
stratMap <- {
    regionCount = @() 0,
    moveCamera = function(x, y) { ::camera = [x, y]; return true }
}
overview <- false
nativeOpen <- false
nativeSupported <- true
waitForOverview <- 0
openScroll <- { valid = true }
overviewButton <- { valid = true, press = function() { ::overview = true; return true } }
collegeButton <- { valid = true, press = function() { ::nativeOpen = true; return true } }
ui <- { element = function(name) {
    if (!::nativeSupported) return null
    if (name == "faction_button") return ::overviewButton
    if (name == "combined_overview_scroll" && ::overview) return ::openScroll
    if (name == "show_college_of_cardinals_button" && ::overview) {
        if (::waitForOverview > 0) { --::waitForOverview; return null }
        return ::collegeButton
    }
    if (name == "college_of_cardinals_scroll" && ::nativeOpen) return ::openScroll
    return null
} }
'''


CHECKS = r'''
local ctl = ::dlvaUI, k = ctl.kit
local function label(commands, value) {
    foreach (c in commands)
        if ((c[0] == "L" && c[9] == value) || (c[0] == "W" && c[8] == value)) return true
    return false
}
local function click(commands, tip) {
    foreach (c in commands) if (c[0] == "h" && c[6].find(tip) == 0) {
        ctl._clicks[c[5]] <- true
        ctl._run()
        return ctl._run()
    }
    throw "No control with tooltip " + tip
}
assert(label(ctl._run(), "Faiths"))
k.toggle("faiths")
local home = ctl._run()
assert(label(home, "Alexander III"))
assert(label(home, "In communion with Rome"))
assert(!label(home, "Send gifts  (500 florins)"))
local papacy = click(home, "See the Pope and the cardinals")
assert(label(papacy, "13 of 13 seats filled   |   1 from your faction"))
assert(label(papacy, "Your Realm") && !label(papacy, "Cardinal 6"))

ctl._wheel["faiths|papal_cardinals"] <- -1
assert(label(ctl._run(), "Cardinal 6"))
assert(k.scroll.papal_cardinals == 3)
ctl._wheel["unrelated|papal_cardinals"] <- -10
ctl._run()
assert(k.scroll.papal_cardinals == 3)
::college.cardinalCount = 2
ctl._run()
assert(k.scroll.papal_cardinals == 0)
::college.inElection = true
::mine.isExcommunicated = true
local election = ctl._run()
assert(label(election, "Papal election underway"))
assert(label(election, "Papal candidate"))
assert(label(election, "Excommunicated"))
assert(label(election, "Cast your faction's votes from the Papal Election notice in the campaign message list."))

local closed = click(election, "Open the game's College of Cardinals")
assert(::overview && ::nativeOpen && k.open == null)
assert(!label(closed, "College of Cardinals"))

::overview = false
::nativeOpen = false
::waitForOverview = 1
k.toggle("faiths")
click(ctl._run(), "Open the game's College of Cardinals")
assert(::overview && !::nativeOpen && k.open == null)
ctl._run()
assert(::nativeOpen)

k.toggle("faiths")
click(ctl._run(), "Centre the campaign map")
assert(::camera[0] == 12 && ::camera[1] == 34 && k.open == null)

::nativeSupported = false
k.toggle("faiths")
assert(label(click(ctl._run(), "Open the game's College of Cardinals"),
    "Open Faction Overview, then select Show College of Cardinals."))
::college.pope = null
assert(label(ctl._run(), "The See is vacant"))
::world.college = null
assert(label(ctl._run(), "The Papacy is unavailable in this campaign."))

local wars = click(ctl._run(), "Holy wars running now")
assert(label(wars, "No holy war is running. The faiths keep an uneasy peace, for now."))
::world.crusade.target = { name = "internal_jerusalem", displayName = "Jerusalem" }
assert(label(ctl._run(), "Crusade for Jerusalem"))
click(ctl._run(), "The Pope and the College of Cardinals")
::mine.religionName = "islam"
assert(label(ctl._run(), "Council"))
assert(label(ctl._run(), "Jihads are called by your imams."))
ctl._w = 1320
ctl._h = 1320
foreach (c in ctl._run()) if (c[0] == "h") {
    assert(c[1] >= 0 && c[2] >= 0 && c[1] + c[3] <= ctl._w && c[2] + c[4] <= ctl._h)
}
assert(ctl._errors.len() == 0)
'''


vm = squirrel.SQVM()
checks = re.sub(r"\bassert\((.*?)\)(?=\s*\n)", lambda m: f'assert({m[1]}, "Check line {CHECKS[:m.start()].count(chr(10)) + 1}")', CHECKS, flags=re.S)
vm.execute(MOCKS + modules["dlva_00_ui_compat"] + modules["dlva_faiths"] + checks)
print("Passed mocked Catholic and Sunni navigation, papal data, native controls, scroll isolation, and narrow-screen bounds.")
