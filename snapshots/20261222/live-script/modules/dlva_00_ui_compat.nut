// ============================================================================
// modules/dlva_00_ui_compat.nut - DLVA's look for the shared panel kit (::dlvaUI).
// By KingSav3ge (T!DEMARCH Studios). MIT licence.
//
// The kit itself is script/dlva/panel_kit.nut, drawn by script/ui/panel_kit_renderer.nut: the same two
// files M2EX and REX mods use. This file only holds what is DLVA's own: art folder, colours, scroll
// names, faith icons and how the screens sit on the launcher bar. It keeps its old name so it still
// loads before every other DLVA module.
//
// Art: data/ui_hd/dlva_panels/*.png. Log lines start with "[DLVAUI]".
// ============================================================================

::dlvaUIArt <- {
    engine = "m2ex"
    dir = "data/ui_hd/dlva_panels/"
    colours = { body = [245, 230, 200], gold = [246, 204, 131], muted = [205, 186, 153], dim = [162, 143, 116],
                good = [185, 221, 141], bad = [245, 153, 127], warn = [249, 195, 115], ink = [32, 23, 15] }
    window = { w = 1136, h = 792 }
    // The launcher ledge: this skin's HUD piece has stray dark pixels in its top row, so leave that row off.
    dock = { skip = 1 }
    // The game's large scrolls: the launcher bar gives way while one is open, unless a DLVA screen is.
    scrolls = ["faction_summary_scroll", "combined_overview_scroll", "combined_listview_scroll", "diplomacy_overview_scroll",
        "diplomacy_scroll", "pope_overview_scroll", "college_of_cardinals_scroll", "finance_scroll", "trade_summary_scroll",
        "family_tree_scroll", "faction_ranking_scroll", "faction_events_scroll", "missions_scroll", "own_settlement_info_scroll",
        "enemy_settlement_info_scroll", "advanced_settlement_info_scroll", "building_browser_scroll", "building_info_scroll",
        "unit_info_scroll", "own_army_info_scroll", "enemy_army_info_scroll", "own_garrison_info_scroll", "own_navy_info_scroll",
        "own_named_character_info_scroll", "enemy_character_info_scroll", "own_agent_info_scroll", "agent_info_scroll",
        "fort_info_scroll", "landmark_info_scroll", "field_construction_scroll", "help_scroll"]
    icons = { catholic = "faith_catholic", protestant = "faith_catholic", heretic = "faith_catholic",
        orthodox = "faith_orthodox", oriental = "faith_oriental", nestorian = "faith_oriental",
        islam = "faith_islam", shia = "faith_islam", ibadi = "faith_islam", judaism = "faith_judaism",
        tengriism = "faith_tengriism", pagan = "faith_pagan", sun = "faith_pagan", african = "faith_spirit", spirit = "faith_spirit",
        buddhism = "faith_dharmic", hinduism = "faith_dharmic", dharmic = "faith_dharmic" }
    fallbackIcon = "faith_spirit"
    shelf = {
        faiths = { name = "Faith", page = "Faiths of the World", tip = "Faith: your faith's leader, favour, holy wars and yearly practices" },
        faithways = { parent = "faiths", page = "Ways of the Faith" },
        cultures = { icon = "tab_culture" },
        peoples = { icon = "tab_peoples" },
        regiments = { icon = "tab_regiments" }
    }
    caps = { faiths = true, cultures = true, finance = true, missions = true, settlementLabels = true, nativeRadarToggle = true }
}

require("dlva.panel_kit")
