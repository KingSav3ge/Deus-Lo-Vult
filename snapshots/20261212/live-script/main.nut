// The base script world's entry point. The HD UI loads from here again once it is rebuilt on
// daRg; until then this only stands up mod scripts.

local state = { mods = false }

// Requires every .nut under script/modules, once, on the first campaign map or battle frame -
// whichever comes first - so a mod script can read game state when it is required.
local function loadMods() {
    if (state.mods) return
    state.mods = true
    try {
        foreach (name in ::scripting.listModules("modules")) {
            try {
                require(name)
                println("script: mod loaded [" + name + "]")
            }
            catch (e) {
                println("script: MOD FAILED [" + name + "] " + e)
            }
        }
    }
    catch (e) {
        println("script: mod scan unavailable - " + e)
    }
}

::events.on("campaignMapLoaded", @(...) loadMods())
::events.on("battleTick", @(...) loadMods())
