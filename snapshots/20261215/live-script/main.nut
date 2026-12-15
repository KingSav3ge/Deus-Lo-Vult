// The base script world's entry point. The HD UI loads from here again once it is rebuilt on
// daRg; until then this only stands up mod scripts.

local state = { mods = false }

// DLVA: this folder is shared by every mod, so a module named dlva_* is loaded only when the DLVA
// campaign itself is running. If the mod's name cannot be read, everything loads as before.
local DLVA_MOD = "Deus_Lo_Vult_Ascendance_Beta_1180"
local function belongsHere(name) {
    if (name.indexof("modules.dlva_") != 0) return true
    try { return ::game.modName() == DLVA_MOD } catch (e) { return true }
}

// Requires every .nut under script/modules, once, on the first campaign map or battle frame -
// whichever comes first - so a mod script can read game state when it is required.
local function loadMods() {
    if (state.mods) return
    state.mods = true
    try {
        foreach (name in ::scripting.listModules("modules")) {
            if (!belongsHere(name)) {
                println("script: mod skipped, another mod is running [" + name + "]")
                continue
            }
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
