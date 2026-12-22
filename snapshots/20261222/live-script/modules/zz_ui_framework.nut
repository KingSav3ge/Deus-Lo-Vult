// ============================================================================
// modules/zz_ui_framework.nut - TEST INSTALL of the DLVA UI framework (one daRg UI for M2EX and REX).
// By KingSav3ge (T!DEMARCH Studios). MIT licence.
//
// Loads the framework's gameplay side (script/dlva) and its services on the daRg overlay
// (script/ui/dlva*), alongside DLVA's own modules. It uses its own names (::dlvaUIReg, ::dlvaMap,
// ::dlvaModel, ::dlvaBattle, ::uiTools.dlvaServices), so it touches nothing DLVA defines.
//
// On the campaign map: middle click for the context menu (settlement, army, mercenary panels and
// the last battle report), F10 for the dev overlay. A battle report opens after each battle.
// Console: sq ::dlvaUIReg.openPanel("battle")
//
// To remove: delete this file, script/dlva and script/ui/dlva.nut + script/ui/dlva.
// Log lines start with "[DLVAUI]".
// ============================================================================

foreach (name in ["dlva.ui_registry", "dlva.map_layers", "dlva.models", "dlva.battle_stats"]) {
    try { require(name); println("[DLVAUI] loaded " + name) }
    catch (e) { println("[DLVAUI] FAILED " + name + ": " + e) }
}
// Something has to be registered for the services to wake the scene; a settings page about the
// framework itself does that and gives the settings window a first tab.
try {
    ::dlvaUIReg.settings({ id = "dlva_ui", title = "UI framework", store = ::dlvaUIReg.prefs, items = [
        { type = "note", label = "Test install of the DLVA UI framework." }
        { id = "showBattleReport", type = "bool", label = "Open the battle report after each battle", default = true }
        { id = "nativeScrolls", type = "choice", label = "With the game's settlement scroll", options = ["keep", "follow", "replace"], default = "keep" }
    ] })
} catch (e) { println("[DLVAUI] settings page failed: " + e) }
