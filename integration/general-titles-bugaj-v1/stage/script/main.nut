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

// General Titles by bugaj (github.com/kbugajski/M2EX-General-Titles-Squirrel-Script), in
// script/generalTitles: a general holding a regional heraldry title shows it, with a Roman numeral,
// in his name. It sets itself up on newGameLoaded, which fires before the modules below are
// loaded, so it is required here, at start-up or at the main menu, and only for DLVA. If the mod's
// name cannot be read by then it stays off (logged), rather than run under another mod.
local titles = { decided = false }
local function loadTitles() {
    if (titles.decided) return
    local mod = null
    try { mod = ::game.modName() } catch (e) {}
    if (mod == null || mod == "") return
    titles.decided = true
    if (mod != DLVA_MOD) {
        println("script: general titles skipped, another mod is running")
        return
    }
    try {
        require("generalTitles/script")
        println("script: general titles loaded")
    }
    catch (e) {
        println("script: GENERAL TITLES FAILED " + e)
    }
}
try { loadTitles() } catch (e) { println("script: general titles not loaded at start-up - " + e) }
try { ::events.on("gameInit", @(...) loadTitles()) } catch (e) { println("script: no gameInit event - " + e) }

// Requires every .nut under script/modules, once, on the first campaign map or battle frame -
// whichever comes first - so a mod script can read game state when it is required.
local function loadMods() {
    if (state.mods) return
    state.mods = true
    if (!titles.decided) println("script: general titles not loaded - the mod's name could not be read before the campaign")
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
