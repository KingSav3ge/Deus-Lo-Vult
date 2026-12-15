local format = require("string").format

local BattleHud = class (::EX.HudPane) {
    // Pixels against the 1920x540 pane at 1080p, scaled once by pane.w / paneWidth; gap and bottom are from the named edges.
    metrics = {
        paneWidth  = 1920,
        paneHeight = 540,

        leftW      = 320,
        leftH      = 255,
        rightW     = 320,
        rightH     = 255,
        midW       = 1280,
        midH       = 224,
        cardsW     = 1280,
        cardsH     = 214,
        overflowW  = 182,
        overflowH  = 340,

        // Array order is draw order; sprite is the BSD_ symbol with the prefix stripped, off UI.PAGE_BATTLE.
        buttons = [
            { id = "halt", cmd = ::Enum.UnitCommand.halt, sprite = "HALT_BUTTON_IMAGE_SELECTED",                w = 53,  h = 53,  edge = "right", gap = 165, bottom = 16 },
            { id = "withdraw", cmd = ::Enum.UnitCommand.withdraw, sprite = "WITHDRAW_BUTTON_IMAGE_SELECTED",            w = 53,  h = 53,  edge = "right", gap = 213, bottom = 36 },
            { id = "guard", cmd = ::Enum.UnitCommand.guard, sprite = "GUARD_BUTTON_IMAGE",                        w = 53,  h = 53,  edge = "right", gap = 232, bottom = 83 },
            { id = "skirmish", cmd = ::Enum.UnitCommand.skirmish, sprite = "SKIRMISH_BUTTON_IMAGE",                     w = 53,  h = 53,  edge = "right", gap = 213, bottom = 131 },
            { id = "fireAtWill", cmd = ::Enum.UnitCommand.fireAtWill, sprite = "AUTOFIRE_BUTTON_IMAGE",                     w = 53,  h = 53,  edge = "right", gap = 165, bottom = 151 },
            { id = "run", cmd = ::Enum.UnitCommand.run, sprite = "WALK_BUTTON_IMAGE",                         w = 53,  h = 53,  edge = "right", gap = 117, bottom = 131 },
            { id = "closeFormation", cmd = ::Enum.UnitCommand.closeFormation, sprite = "FORMATION_TIGHTNESS_BUTTON_IMAGE_SELECTED", w = 53,  h = 53,  edge = "right", gap = 98,  bottom = 83 },
            { id = "specialAbility", cmd = ::Enum.UnitCommand.specialAbility, sprite = "NO_SPECIAL_ABILITY_BUTTON_IMAGE",           w = 53,  h = 53,  edge = "right", gap = 117, bottom = 36 },
            { id = "flashUnits", art = "portrait",  w = 78,  h = 78,  edge = "right", gap = 153, bottom = 71 },
            { art = "hoop",      w = 188, h = 188, edge = "right", gap = 98,  bottom = 16, placeholder = true },
            { id = "group", cmd = ::Enum.UnitCommand.group, sprite = "GROUP_BUTTON_IMAGE",                        w = 44,  h = 44,  edge = "right", gap = 24,  bottom = 24 },
            { id = "groupAi", cmd = ::Enum.UnitCommand.group, sprite = "AI_CONTROL_BUTTON_IMAGE",                   w = 44,  h = 44,  edge = "right", gap = 24,  bottom = 87 },
            { id = "formations", sprite = "SHOW_GROUP_FORMATIONS_BUTTON_IMAGE", w = 44, h = 44, edge = "right", gap = 24,  bottom = 150 },
            { id = "timeSlow", art = "timeSlow",  w = 18,  h = 24,  edge = "left",  gap = 228, bottom = 10 },
            { id = "timeSpeed", art = "timeSpeed", w = 18,  h = 24,  edge = "left",  gap = 268, bottom = 10 },
            { id = "playPause", art = "playPause", w = 38,  h = 38,  edge = "left",  gap = 238, bottom = 56 },
            { gauge = "time", art = "hourglass", w = 38,  h = 38,  edge = "left",  gap = 238, bottom = 127 },
            { art = "zoomOut",   w = 22,  h = 22,  edge = "left",  gap = 61,  bottom = 218, placeholder = true },
            { art = "zoomIn",    w = 22,  h = 22,  edge = "left",  gap = 22,  bottom = 218, placeholder = true },
            { gauge = "power", art = "powerBar",  w = 73,  h = 11,  edge = "left",  gap = 127, bottom = 241 },
        ]

        formationW = 44, formationH = 44, formationGap = 4,
        formationEdgeGap = 96, formationBottom = 200,

        speedTextGap = 248, speedTextBottom = 118,
        speedSliderGap = 236, speedSliderBottom = 236,
        speedSliderW = 444, speedSliderH = 20,
        speedGrabW = 20,

        minimal = {
            panels = [
                { art = "miniLeft",   x = 308, y = 0, w = 128, h = 52 },
                { art = "miniMiddle", x = 436, y = 0, w = 153, h = 49 },
                { art = "miniRight",  x = 589, y = 0, w = 127, h = 52 },
                { art = "miniFrame",  x = 796, y = 0, w = 228, h = 200 },
            ],

            buttons = [
                { id = "halt", cmd = ::Enum.UnitCommand.halt, sprite = "HALT_BUTTON_IMAGE_SELECTED",                x = 325, y = 1,   w = 35, h = 35 },
                { id = "withdraw", cmd = ::Enum.UnitCommand.withdraw, sprite = "WITHDRAW_BUTTON_IMAGE_SELECTED",            x = 363, y = 1,   w = 35, h = 35 },
                { id = "group", cmd = ::Enum.UnitCommand.group, sprite = "GROUP_BUTTON_IMAGE",                        x = 402, y = 3,   w = 32, h = 32 },
                { id = "guard", cmd = ::Enum.UnitCommand.guard, sprite = "GUARD_BUTTON_IMAGE",                        x = 438, y = 1,   w = 35, h = 35 },
                { id = "skirmish", cmd = ::Enum.UnitCommand.skirmish, sprite = "SKIRMISH_BUTTON_IMAGE",                     x = 476, y = 1,   w = 35, h = 35 },
                { id = "run", cmd = ::Enum.UnitCommand.run, sprite = "WALK_BUTTON_IMAGE",                         x = 513, y = 1,   w = 35, h = 35 },
                { id = "closeFormation", cmd = ::Enum.UnitCommand.closeFormation, sprite = "FORMATION_TIGHTNESS_BUTTON_IMAGE_SELECTED", x = 552, y = 1,   w = 35, h = 35 },
                { id = "groupAi", cmd = ::Enum.UnitCommand.group, sprite = "AI_CONTROL_BUTTON_IMAGE",                   x = 591, y = 3,   w = 32, h = 32 },
                { id = "fireAtWill", cmd = ::Enum.UnitCommand.fireAtWill, sprite = "AUTOFIRE_BUTTON_IMAGE",                     x = 626, y = 1,   w = 35, h = 35 },
                { id = "specialAbility", cmd = ::Enum.UnitCommand.specialAbility, sprite = "NO_SPECIAL_ABILITY_BUTTON_IMAGE",           x = 665, y = 1,   w = 35, h = 35 },
                { art = "zoomOut",   x = 825, y = 5,   w = 25, h = 28, placeholder = true },
                { art = "zoomIn",    x = 802, y = 5,   w = 25, h = 28, placeholder = true },
                { gauge = "time", art = "hourglass", x = 807, y = 41,  w = 39, h = 39 },
                { id = "timeSlow", art = "timeSlow",  x = 808, y = 115, w = 17, h = 26 },
                { id = "timeSpeed", art = "timeSpeed", x = 829, y = 115, w = 17, h = 26 },
                { id = "playPause", art = "playPause", x = 808, y = 147, w = 38, h = 39 },
                { gauge = "power", art = "powerBar",  x = 900, y = 177, w = 73, h = 11 },
            ],

            formationX = [367, 411, 445, 479, 513, 547, 581, 624],
            formationY = 45, formationW = 33, formationH = 35,

            speedTextX = 817, speedTextY = 91,
            speedSliderX = 900, speedSliderY = 192, speedSliderW = 90, speedSliderH = 20,
            speedGrabW = 12,
            speedFontSize = 11,
        },
    }

    style = {
        leftImage      = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/L-bottomUI.png",
        rightImage     = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/R-bottomUI.png",
        midImage       = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M-bottomUI.png",
        cardsImage     = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/unitcardsUI.png",
        overflowLeft   = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/L-overflow.png",
        overflowRight  = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/R-overflow.png",
        radialImage    = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_radialbutton.png",
        portraitImage  = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_charbutton.png",
        hoopImage      = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_hoopoverlay.png",
        groupImage     = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_groupbutton.png",
        timeSlowImage  = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_timeslow.png",
        timeSpeedImage = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_timespeed.png",
        playPauseImage = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_playbutton.png",
        hourglassImage = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_hourglass.png",
        zoomInImage    = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_zoomin.png",
        zoomOutImage   = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_zoomout.png",
        powerBarImage  = "data/ui_hd/M2ex layout proj/M2ex layout proj/M2ex_UI_mock_images/M2EX_powerbar.png",
        imageFilter    = 0,
        showOverflow   = true,
        showButtons    = true,
        showPlaceholders = false,   // the bottom-right cluster is white stand-in art, not the real sprites
        disabledTint     = 110,     // wash for a dead button the engine ships no dead art for
        hoverLighten     = 12,      // how much a hovered button brightens
        pressDarken      = 20,      // how much a held button darkens
        pressOffset      = 1,       // px a held button sinks
        hoverAlpha       = 205,     // alpha a hovered button fades to
        pressAlpha       = 150,
        // The engine's own time ladder, fastest rung last.
        speedSteps       = [0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 8.0, 10.0, 12.0],
        flamingSiegeAs   = 90,      // a siege engine's flaming shot uses its own art, keyed off this stand-in ordinal
        showFormations   = false,
        showTooltips     = true,
        showSpeed        = true,
        speedStepFine    = 0.1,   // what the slider moves in, against the button ladder's rungs
        speedCapBefore   = 1.0,   // nothing runs faster than this until the fighting starts
        speedInk         = [255, 245, 139],
        speedFontSize    = 14,
        maxStrikes       = 8,

        // The game's own slider art: a track, two end buttons and the handle, off the shared page.
        speedTrackSprite  = "SLIDER_HORIZ",
        speedLeftSprite   = "SLIDER_LEFT",
        speedRightSprite  = "SLIDER_RIGHT",
        speedHandleSprite = "SLIDER_HANDLE",

        miniLeftSprite   = "MINI_UI_LEFT",
        miniMiddleSprite = "MINI_UI_MIDDLE",
        miniRightSprite  = "MINI_UI_RIGHT",
        miniFrameSprite  = "MINI_UI_MAP_FRAME",

        // battle.txt keys for the two gauges' readouts.
        timeKeys     = { none = "BMT_NO_TIME_LIMIT", hour = "BMT_1_HOUR_REMAINING",
                         hours = "BMT_TIME_REMAINING_HOURS", minute = "BMT_1_MIN_REMAINING",
                         minutes = "BMT_TIME_REMAINING_MINS" },
        strengthKeys = { allies = "BMT_PERCENTAGE_ALLIES_KILLED",
                         enemies = "BMT_PERCENTAGE_ENEMIES_KILLED" },

        // battle.txt keys in Enum.CombatStatus order, 0 not-in-combat .. 7 being wiped out.
        combatKeys = ["", "BMT_COM_WIN_BIG", "BMT_COM_WIN", "BMT_COM_WIN_SLIGHT", "BMT_COM_EVEN",
                      "BMT_COM_LOSE_SLIGHT", "BMT_COM_LOSE", "BMT_COM_LOSE_BIG"],

        // The eight group formations, in the engine's own button order.
        formationSprites = ["GROUP_FORMATION_BUTTON_IMAGE_SINGLE", "GROUP_FORMATION_BUTTON_IMAGE_SORTED_SINGLE",
                            "GROUP_FORMATION_BUTTON_IMAGE_DOUBLE", "GROUP_FORMATION_BUTTON_IMAGE_SORTED_DOUBLE",
                            "GROUP_FORMATION_BUTTON_IMAGE_4", "GROUP_FORMATION_BUTTON_IMAGE_5",
                            "GROUP_FORMATION_BUTTON_IMAGE_6", "GROUP_FORMATION_BUTTON_IMAGE_COLUMN"],

        // Each toggle's selected art, so a lit button swaps picture rather than only tint.
        selectedSprites = { guard = "GUARD_BUTTON_IMAGE_SELECTED",
                            skirmish = "SKIRMISH_BUTTON_IMAGE_SELECTED",
                            fireAtWill = "AUTOFIRE_BUTTON_IMAGE_SELECTED",
                            closeFormation = "FORMATION_TIGHTNESS_BUTTON_IMAGE",
                            run = "RUN_BUTTON_IMAGE",
                            formations = "SHOW_GROUP_FORMATIONS_BUTTON_IMAGE_SELECTED",
                            group = "GROUP_BUTTON_IMAGE_SELECTED",
                            groupAi = "AI_CONTROL_BUTTON_IMAGE_SELECTED" },

        // The artist-drawn dead state for each button.
        disabledSprites = { halt = "HALT_BUTTON_IMAGE_DISABLED",
                            withdraw = "WITHDRAW_BUTTON_IMAGE_DISABLED",
                            guard = "GUARD_BUTTON_IMAGE_DISABLED",
                            skirmish = "SKIRMISH_BUTTON_IMAGE_DISABLED",
                            fireAtWill = "AUTOFIRE_BUTTON_IMAGE_DISABLED",
                            run = "RUN_BUTTON_IMAGE_DISABLED",
                            closeFormation = "FORMATION_TIGHTNESS_BUTTON_IMAGE_DISABLED",
                            group = "GROUP_BUTTON_IMAGE_DISABLED",
                            groupAi = "AI_CONTROL_BUTTON_IMAGE_DISABLED" },

        // battle.txt keys, not text: off is the tooltip while the state is not set, on while it is.
        tooltips = { halt = { off = ["BMT_HALT"] },
                     withdraw = { off = ["BMT_WITHDRAW"] },
                     guard = { off = ["BMT_TOGGLE_DEFEND_ON"], on = ["BMT_TOGGLE_DEFEND_OFF"] },
                     skirmish = { off = ["BMT_TOGGLE_SKIRMISH_ON"], on = ["BMT_TOGGLE_SKIRMISH_OFF"] },
                     fireAtWill = { off = ["BMT_TOGGLE_FIRE_ON"], on = ["BMT_TOGGLE_FIRE_OFF"] },
                     run = { off = ["BMT_RUN"], on = ["BMT_WALK"] },
                     closeFormation = { off = ["BMT_TOGGLE_FORMATION_TIGHT"],
                                        on = ["BMT_TOGGLE_FORMATION_LOOSE"] },
                     group = { off = ["BMT_GROUP"], on = ["BMT_UNGROUP"] },
                     groupAi = { off = ["BMT_ENABLE_AI_GROUPING"], on = ["BMT_DISABLE_AI_GROUPING"] },
                     formations = { off = ["BMT_SHOW_GROUP_FORMATIONS"],
                                    on = ["BMT_HIDE_GROUP_FORMATIONS"] },
                     playPause = { off = ["BMT_PAUSE"], on = ["BMT_NEW_PLAY", "BMT_PAUSE"] },
                     timeSpeed = { off = ["BMT_FASTER", "BMT_DOUBLE"] },
                     timeSlow = { off = ["BMT_SLOWER"] },   // Rome ships no slower key at all
                     flashUnits = { off = ["BMT_FLASH_UNITS"] },
                     specialAbility = { off = ["BMT_NO_SPECIAL_ABILITY"] } },
        formationTooltip = "BMT_GROUP_FORMATION_",   // the eight are keyed by position, 1-based

        // battle.txt keys, off the same ability ordinal the art is keyed by.
        abilityTooltips = {
            [::Enum.SpecialAbility.testudo] = "BMT_TURTLE",
            [::Enum.SpecialAbility.phalanx] = "BMT_PHALANX",
            [::Enum.SpecialAbility.wedge] = "BMT_WEDGE_SPECIAL",
            [::Enum.SpecialAbility.dropEngines] = "BMT_DROP_SIEGE_EQUIPMENT",
            [::Enum.SpecialAbility.flamingAmmo] = "BMT_FLAMING_AMMO_SPECIAL",
            [::Enum.SpecialAbility.warcry] = "BMT_WARCRY_SPECIAL",
            [::Enum.SpecialAbility.chant] = "BMT_CHANT_SPECIAL",
            [::Enum.SpecialAbility.curse] = "BMT_CURSE_SPECIAL",
            [::Enum.SpecialAbility.beserk] = "BMT_BERSERK_SPECIAL",
            [::Enum.SpecialAbility.rally] = "BMT_RALLY_SPECIAL",
            [::Enum.SpecialAbility.killElephants] = "BMT_KILL_ELEPHANTS_SPECIAL",
            [::Enum.SpecialAbility.cantabrianCircle] = "BMT_CANTABRIAN_CIRCLE_SPECIAL",
            [::Enum.SpecialAbility.shieldWall] = "BMT_SHIELD_WALL_SPECIAL",
            [::Enum.SpecialAbility.stealth] = "BMT_STEALTH_SPECIAL",
            [::Enum.SpecialAbility.feignedRout] = "BMT_FEIGNED_ROUT_SPECIAL",
            [::Enum.SpecialAbility.schiltrom] = "BMT_SCHILTROM",
        },

        factionSymbolPath = "data/ui/faction_symbols/",   // loose art, keyed by the faction's internal name

        abilitySprites = {
            [::Enum.SpecialAbility.testudo] = ["SPECIAL_FORMATION_BUTTON_IMAGE", "SPECIAL_FORMATION_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.phalanx] = ["SPECIAL_FORMATION_PHALANX_BUTTON_IMAGE", "SPECIAL_FORMATION_PHALANX_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.wedge] = ["SPECIAL_FORMATION_WEDGE_BUTTON", "SPECIAL_FORMATION_WEDGE_BUTTON_SELECTED"],
            [::Enum.SpecialAbility.dropEngines] = ["DROP_EQUIPMENT_BUTTON_IMAGE", "DROP_EQUIPMENT_BUTTON_IMAGE_INACTIVE"],
            [::Enum.SpecialAbility.flamingAmmo] = ["SPECIAL_FORMATION_FLAMING_ARROW_BUTTON_IMAGE", "SPECIAL_FORMATION_FLAMING_ARROW_BUTTON_IMAGE_SELECTED"],
            [90] = ["SPECIAL_FORMATION_FLAMING_SHOT_BUTTON_IMAGE", "SPECIAL_FORMATION_FLAMING_SHOT_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.warcry] = ["WARCRY_BUTTON_IMAGE_INACTIVE", "SPECIAL_FORMATION_WARCRY_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.chant] = ["SPECIAL_FORMATION_DRUIDIC_CHANT_BUTTON_IMAGE", "SPECIAL_FORMATION_DRUIDIC_CHANT_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.curse] = ["SPECIAL_FORMATION_SCREECHING_WOMEN_BUTTON_IMAGE", "SPECIAL_FORMATION_SCREECHING_WOMEN_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.beserk] = ["AI_CONTROL_BUTTON_IMAGE", "AI_CONTROL_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.rally] = ["RALLY_BUTTON_IMAGE_INACTIVE", "SPECIAL_FORMATION_RALLY_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.killElephants] = ["KILL_ELEPHANTS_BUTTON_IMAGE_INACTIVE", "SPECIAL_FORMATION_KILL_ELEPHANTS_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.cantabrianCircle] = ["SPECIAL_FORMATION_CANTABRIAN_CIRCLE_BUTTON_IMAGE", "SPECIAL_FORMATION_CANTABRIAN_CIRCLE_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.shieldWall] = ["SHIELD_WALL_BUTTON_IMAGE", "SHIELD_WALL_BUTTON_IMAGE_SELECTED"],
            [::Enum.SpecialAbility.stealth] = ["AI_CONTROL_BUTTON_IMAGE", "AI_CONTROL_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.feignedRout] = ["AI_CONTROL_BUTTON_IMAGE", "AI_CONTROL_BUTTON_IMAGE"],
            [::Enum.SpecialAbility.schiltrom] = ["SCHILTROM_BUTTON_IMAGE", "SCHILTROM_BUTTON_IMAGE_SELECTED"],

            // A hero ability's art is keyed by its descr_hero_abilities name; vanilla defines none.
        },
    }

    feature     = ::Enum.HdFeature.battleHud
    art         = null
    selection   = null
    buttonRects = null
    abilityArt  = null
    selectedArt = null
    disabledArt = null
    formationRects = null
    timeFull    = -1
    lastSpeed   = 1.0
    speedSlider = null
    symbolFor   = -1
    pieces      = null
    layout      = null
    minimalUi   = false
    formationsInline = false
    speedRect   = null
    speedTextAt = null
    state       = { verified = false, down = false, strikes = 0 }

    function open() {
        this.minimalUi = !::options.isNormalHud()

        local scale = this.openPane(false, { paneWidth = true, paneHeight = true })
        local virt = ::UI.virtualScale()
        local vx = virt[0]
        local vy = virt[1]

        this.px = {
            leftW = (this.metrics.leftW * scale).tointeger(),
            leftH = (this.metrics.leftH * scale).tointeger(),
            rightW = (this.metrics.rightW * scale).tointeger(),
            rightH = (this.metrics.rightH * scale).tointeger(),
            midW = (this.metrics.midW * scale).tointeger(),
            midH = (this.metrics.midH * scale).tointeger(),
            cardsW = (this.metrics.cardsW * scale).tointeger(),
            cardsH = (this.metrics.cardsH * scale).tointeger(),
            overflowW = (this.metrics.overflowW * scale).tointeger(),
            overflowH = (this.metrics.overflowH * scale).tointeger(),
            speedTextGap = (this.metrics.speedTextGap * scale).tointeger(),
            speedTextBottom = (this.metrics.speedTextBottom * scale).tointeger(),
            speedSliderGap = (this.metrics.speedSliderGap * scale).tointeger(),
            speedSliderBottom = (this.metrics.speedSliderBottom * scale).tointeger(),
            speedSliderW = (this.metrics.speedSliderW * scale).tointeger(),
            speedSliderH = (this.metrics.speedSliderH * scale).tointeger(),
            speedGrabW = (this.metrics.speedGrabW * scale).tointeger(),
            speedFontSize = (this.style.speedFontSize * scale).tointeger(),
        }

        this.symbolFor = -1

        this.art = { left = ::UI.loadTexture(this.style.leftImage),
                     right = ::UI.loadTexture(this.style.rightImage),
                     mid = ::UI.loadTexture(this.style.midImage),
                     cards = ::UI.loadTexture(this.style.cardsImage),
                     overflowLeft = ::UI.loadTexture(this.style.overflowLeft),
                     overflowRight = ::UI.loadTexture(this.style.overflowRight),
                     radial = ::UI.loadTexture(this.style.radialImage),
                     portrait = ::UI.loadTexture(this.style.portraitImage),
                     hoop = ::UI.loadTexture(this.style.hoopImage),
                     group = ::UI.loadTexture(this.style.groupImage),
                     timeSlow = ::UI.loadTexture(this.style.timeSlowImage),
                     timeSpeed = ::UI.loadTexture(this.style.timeSpeedImage),
                     playPause = ::UI.loadTexture(this.style.playPauseImage),
                     hourglass = ::UI.loadTexture(this.style.hourglassImage),
                     zoomIn = ::UI.loadTexture(this.style.zoomInImage),
                     zoomOut = ::UI.loadTexture(this.style.zoomOutImage),
                     powerBar = ::UI.loadTexture(this.style.powerBarImage),
                     miniLeft = ::UI.loadSprite(this.style.miniLeftSprite, ::UI.PAGE_SHARED),
                     miniMiddle = ::UI.loadSprite(this.style.miniMiddleSprite, ::UI.PAGE_SHARED),
                     miniRight = ::UI.loadSprite(this.style.miniRightSprite, ::UI.PAGE_SHARED),
                     miniFrame = ::UI.loadSprite(this.style.miniFrameSprite, ::UI.PAGE_SHARED) }

        this.selectedArt = {}
        foreach (id, name in this.style.selectedSprites) {
            this.selectedArt[id] <- ::UI.loadSprite(name, ::UI.PAGE_BATTLE)
        }
        this.disabledArt = {}
        foreach (id, name in this.style.disabledSprites) {
            this.disabledArt[id] <- ::UI.loadSprite(name, ::UI.PAGE_BATTLE)
        }

        this.abilityArt = {}
        foreach (ability, pair in this.style.abilitySprites) {
            this.abilityArt[ability] <- [::UI.loadSprite(pair[0], ::UI.PAGE_BATTLE),
                                         ::UI.loadSprite(pair[1], ::UI.PAGE_BATTLE)]
        }

        local mini = this.metrics.minimal
        this.formationsInline = this.minimalUi
        this.formationRects = []
        for (local i = 0; i < this.style.formationSprites.len(); i++) {
            local r = null
            if (this.minimalUi) {
                r = { w = (mini.formationW * vx).tointeger(), h = (mini.formationH * vy).tointeger(),
                      x = (mini.formationX[i] * vx).tointeger(), y = (mini.formationY * vy).tointeger() }
            } else {
                local w = (this.metrics.formationW * scale).tointeger()
                local h = (this.metrics.formationH * scale).tointeger()
                local gap = (this.metrics.formationEdgeGap * scale).tointeger()
                local step = w + (this.metrics.formationGap * scale).tointeger()
                r = { w = w, h = h,
                      x = (this.pane.x + this.pane.w - gap - w - i * step).tointeger(),
                      y = (this.pane.y + this.pane.h
                           - (this.metrics.formationBottom * scale).tointeger() - h).tointeger() }
            }
            r.index <- i
            r.image <- ::UI.loadSprite(this.style.formationSprites[i], ::UI.PAGE_BATTLE)
            r.dead <- ::UI.loadSprite(this.style.formationSprites[i] + "_DISABLED", ::UI.PAGE_BATTLE)
            this.formationRects.append(r)
        }

        this.pieces = []
        this.buttonRects = []
        if (this.minimalUi) {
            this.layout = mini.buttons
            foreach (p in mini.panels) {
                this.pieces.append({ image = this.art[p.art],
                                     x = (p.x * vx).tointeger(), y = (p.y * vy).tointeger(),
                                     w = (p.w * vx).tointeger(), h = (p.h * vy).tointeger() })
            }
            foreach (b in mini.buttons) {
                local art = ("sprite" in b) ? ::UI.loadSprite(b.sprite, ::UI.PAGE_BATTLE) : this.art[b.art]
                this.buttonRects.append({ image = art, placeholder = ("placeholder" in b),
                                          gauge = ("gauge" in b) ? b.gauge : null,
                                          id = ("id" in b) ? b.id : null, cmd = ("cmd" in b) ? b.cmd : null,
                                          w = (b.w * vx).tointeger(), h = (b.h * vy).tointeger(),
                                          x = (b.x * vx).tointeger(), y = (b.y * vy).tointeger() })
            }
            this.speedRect = { x = (mini.speedSliderX * vx).tointeger(),
                               y = (mini.speedSliderY * vy).tointeger(),
                               w = (mini.speedSliderW * vx).tointeger(),
                               h = (mini.speedSliderH * vy).tointeger() }
            this.speedTextAt = { x = (mini.speedTextX * vx).tointeger(),
                                 y = (mini.speedTextY * vy).tointeger() }
            this.px.speedFontSize = (mini.speedFontSize * vy).tointeger()
            this.px.speedGrabW = (mini.speedGrabW * vx).tointeger()
        } else {
            this.layout = this.metrics.buttons
            local bottom = this.pane.y + this.pane.h
            local midX = this.pane.x + (this.pane.w - this.px.midW) / 2
            if (this.style.showOverflow && this.pane.w < ::UI.screenSize()[0]) {
                local wingY = bottom - this.px.overflowH
                this.pieces.append({ image = this.art.overflowLeft, x = this.pane.x - this.px.overflowW,
                                     y = wingY, w = this.px.overflowW, h = this.px.overflowH })
                this.pieces.append({ image = this.art.overflowRight, x = this.pane.x + this.pane.w,
                                     y = wingY, w = this.px.overflowW, h = this.px.overflowH })
            }
            this.pieces.append({ image = this.art.left, x = this.pane.x, y = bottom - this.px.leftH,
                                 w = this.px.leftW, h = this.px.leftH })
            this.pieces.append({ image = this.art.right, x = this.pane.x + this.pane.w - this.px.rightW,
                                 y = bottom - this.px.rightH, w = this.px.rightW, h = this.px.rightH })
            this.pieces.append({ image = this.art.mid, x = midX, y = bottom - this.px.midH,
                                 w = this.px.midW, h = this.px.midH })
            this.pieces.append({ image = this.art.cards, x = midX, y = bottom - this.px.cardsH,
                                 w = this.px.cardsW, h = this.px.cardsH })

            foreach (b in this.metrics.buttons) {
                local w = (b.w * scale).tointeger()
                local h = (b.h * scale).tointeger()
                local gap = (b.gap * scale).tointeger()
                local x = b.edge == "left" ? this.pane.x + gap : this.pane.x + this.pane.w - gap - w
                local y = this.pane.y + this.pane.h - (b.bottom * scale).tointeger() - h
                local art = ("sprite" in b) ? ::UI.loadSprite(b.sprite, ::UI.PAGE_BATTLE) : this.art[b.art]
                this.buttonRects.append({ image = art, placeholder = ("placeholder" in b),
                                          gauge = ("gauge" in b) ? b.gauge : null,
                                          id = ("id" in b) ? b.id : null, cmd = ("cmd" in b) ? b.cmd : null,
                                          w = w, h = h, x = x.tointeger(), y = y.tointeger() })
            }
            this.speedRect = { x = this.pane.x + this.px.speedSliderGap,
                               y = this.pane.y + this.pane.h - this.px.speedSliderBottom
                                   - this.px.speedSliderH,
                               w = this.px.speedSliderW, h = this.px.speedSliderH }
            this.speedTextAt = { x = this.pane.x + this.px.speedTextGap,
                                 y = this.pane.y + this.pane.h - this.px.speedTextBottom }
        }

        if (this.speedSlider != null) {
            ::UI.setWidgetStyle(this.speedSlider, ::UI.Metric.grabMinSize, this.px.speedGrabW)
        }

        this.timeFull = -1
    }

    // Live when the selection would accept the order, spelled as the native hud spells each rule.
    function commandLive(id, cmd) {
        // These act on the battle, not the selection, so they are live whenever one is running.
        if (id == "playPause" || id == "timeSpeed" || id == "timeSlow" || id == "flashUnits"
            || id == "formations") {
            return true
        }

        local cards = ::ui.cardManager()
        if (this.selection.len() == 0) {
            return false
        }

        // AI-link follows the GROUPS in the selection, not the units, and is barred in multiplayer.
        if (id == "groupAi") {
            return cards.selectedGroupCount > 0 && !::battle.isNetworkBattle()
        }

        // Every selected unit must share one ability, or already be in it, before the button offers it.
        if (id == "specialAbility") {
            local ability = -1
            local allActive = true
            for (local i = 0; i < this.selection.len(); i++) {
                local unit = this.selection[i]
                if (unit == null) return false
                if (!unit.specialAbilityActive) allActive = false
                if (ability < 0) ability = unit.specialAbility
                else if (ability != unit.specialAbility) ability = -2
            }
            if (ability == ::Enum.SpecialAbility.none || (ability == -2 && !allActive)) {
                return false
            }
        }

        if (cmd == null) {
            return false
        }
        for (local i = 0; i < this.selection.len(); i++) {
            local unit = this.selection[i]
            if (unit != null && unit.orderAllowed(cmd)) {
                return true
            }
        }
        return false
    }

    // Lit when every unit that CAN hold the state has it; a unit that cannot hold it is not a vote against.
    function commandLit(id) {
        // These two describe the battle and the hud, not the selection, so they answer first.
        if (id == "playPause") {
            return ::battle.current().localSpeed <= 0.0
        }
        if (id == "formations") {
            return this.style.showFormations
        }

        local cards = ::ui.cardManager()
        if (this.selection.len() == 0) {
            return false
        }

        if (id == "groupAi") {
            if (cards.selectedGroupCount == 0) {
                return false
            }
            for (local i = 0; i < cards.selectedGroupCount; i++) {
                local group = cards.selectedGroup(i)
                if (group == null || !group.isAutomated) return false
            }
            return true
        }

        // The group button reads as 'clicking will ungroup' only when the whole selection is one group.
        if (id == "group") {
            if (cards.selectedGroupCount != 1) {
                return false
            }
            for (local i = 0; i < this.selection.len(); i++) {
                local unit = this.selection[i]
                if (unit == null || unit.group == null) return false
            }
            return true
        }

        local capable = 0
        for (local i = 0; i < this.selection.len(); i++) {
            local unit = this.selection[i]
            if (unit == null) return false

            if (id == "guard") {
                if (!unit.orderAllowed(::Enum.UnitCommand.guard)) continue
                if (!unit.hasBattleProperty(::Enum.UnitBattleProperty.guardMode)) return false
            } else if (id == "skirmish") {
                if (!unit.orderAllowed(::Enum.UnitCommand.skirmish)) continue
                if (!unit.hasBattleProperty(::Enum.UnitBattleProperty.skirmish)) return false
            } else if (id == "fireAtWill") {
                if (!unit.orderAllowed(::Enum.UnitCommand.fireAtWill)) continue
                if (!unit.hasBattleProperty(::Enum.UnitBattleProperty.fireAtWill)) return false
            } else if (id == "run") {
                if (!unit.orderAllowed(::Enum.UnitCommand.run)) continue
                if (!unit.isRunning) return false
            } else if (id == "closeFormation") {
                if (!unit.isCloseFormation) return false
            } else if (id == "specialAbility") {
                if (!unit.specialAbilityActive) return false
            } else {
                return false
            }
            capable++
        }
        return capable > 0
    }

    // The native button orders, each acting on the whole selection; a toggle flips the units' current state.
    function runCommand(id) {
        this.readSelection()
        local sel = ::battle.selection
        local lit = this.commandLit(id)
        if (id == "halt") {
            sel.halt()
        } else if (id == "withdraw") {
            sel.withdraw()
        } else if (id == "guard") {
            sel.setMeleeState(::Enum.UnitBattleProperty.guardMode, !lit)
        } else if (id == "skirmish") {
            sel.setMeleeState(::Enum.UnitBattleProperty.skirmish, !lit)
        } else if (id == "fireAtWill") {
            sel.setMeleeState(::Enum.UnitBattleProperty.fireAtWill, !lit)
        } else if (id == "run") {
            sel.setRunning(!lit)
        } else if (id == "closeFormation") {
            sel.setCloseFormation(!lit)
        } else if (id == "specialAbility") {
            sel.useSpecialAbility(!lit)
        } else if (id == "group") {
            sel.group()
        } else if (id == "groupAi") {
            sel.setGroupAi(!lit)
        } else if (id == "playPause") {
            local rate = ::battle.current().localSpeed
            if (rate > 0.0) { this.lastSpeed = rate }
            ::battle.current().localSpeed = rate > 0.0 ? 0.0 : this.lastSpeed
        } else if (id == "timeSpeed") {
            this.stepSpeed(1)
        } else if (id == "timeSlow") {
            this.stepSpeed(-1)
        } else if (id == "flashUnits") {
            ::battle.current().flashUnitMarkers()
        } else if (id == "formations") {
            this.style.showFormations = !this.style.showFormations
        }
    }

    // One rung along the engine's ladder, clamped to the ends.
    function stepSpeed(direction) {
        local steps = this.style.speedSteps
        local rate = ::battle.current().localSpeed
        if (direction > 0) {
            for (local i = 0; i < steps.len(); i++) {
                if (steps[i] > rate) { ::battle.current().localSpeed = steps[i]; return }
            }
            ::battle.current().localSpeed = steps[steps.len() - 1]
            return
        }
        for (local i = steps.len() - 1; i >= 0; i--) {
            if (steps[i] < rate) {
                if (steps[i] > 0.0) { this.lastSpeed = steps[i] }
                ::battle.current().localSpeed = steps[i]
                return
            }
        }
    }

    // The local faction's symbol - the same loose file the native players-army button opens, not a page sprite.
    function refreshFactionSymbol() {
        local b = ::battle.current()
        local army = b != null && b.playerArmyCount > 0 ? b.playerArmy(0) : null
        local mine = army != null ? army.faction : null
        if (mine == null || mine.id == this.symbolFor) {
            return
        }
        local symbol = ::UI.loadTexture(this.style.factionSymbolPath + mine.name + ".tga")
        if (symbol == null || symbol.img == 0) {
            return
        }
        this.symbolFor = mine.id
        this.art.portrait = symbol
        foreach (r in this.buttonRects) {
            if (r.id == "flashUnits") { r.image = symbol }
        }
    }

    // How long the battle has left, in the game's own hours-then-minutes wording.
    function timeText(seconds) {
        if (seconds < 0) {
            return ::scripting.textTable(this.style.timeKeys.none, ::Enum.StringTable.battle)
        }
        local minutes = seconds / 60
        if (minutes >= 60) {
            local hours = minutes / 60
            local key = hours == 1 ? this.style.timeKeys.hour : this.style.timeKeys.hours
            return ::scripting.textTable(key, ::Enum.StringTable.battle) + " " + hours.tostring()
        }
        local key = minutes == 1 ? this.style.timeKeys.minute : this.style.timeKeys.minutes
        return ::scripting.textTable(key, ::Enum.StringTable.battle) + " " + minutes.tostring()
    }

    // What the strength bar says: how much of each side is down, and who is winning.
    function strengthText(side) {
        local s = ::battle.sideStrength(side.index)
        local ours = s.deployed > 0 ? 100 - (s.remaining * 100 / s.deployed) : 0
        local theirs = s.enemyDeployed > 0 ? 100 - (s.enemyRemaining * 100 / s.enemyDeployed) : 0
        local text = ::scripting.textTable(this.style.strengthKeys.allies, ::Enum.StringTable.battle)
                   + " " + ours.tostring() + "%   -   "
                   + ::scripting.textTable(this.style.strengthKeys.enemies, ::Enum.StringTable.battle)
                   + " " + theirs.tostring() + "%"
        local state = side.combatStatus
        if (state > 0 && state < this.style.combatKeys.len()) {
            local status = ::scripting.textTable(this.style.combatKeys[state], ::Enum.StringTable.battle)
            if (status != "") { text += "\n" + status }
        }
        return text
    }

    // The speed slider is a real widget over the strip, one rung of the ladder per step.
    function buildSpeedSlider() {
        if (this.speedSlider != null) {
            return
        }
        local self = this
        local top = this.style.speedSteps[this.style.speedSteps.len() - 1]
        this.speedSlider = ::UI.slider("###battleSpeed", 0.0, top, this.style.speedStepFine,
                                       this.px.speedSliderW, this.px.speedSliderH)
        ::UI.placeAbsolute(this.speedSlider)
        // The chrome is built after this, and a canvas hands the mouse to its last-created child
        // first, so without this the left panel eats the slider's first rungs.
        ::UI.raise(this.speedSlider)

        // Per-widget styling for this slider alone: no border, no read-out.
        ::UI.setWidgetStyle(this.speedSlider, {
            [::UI.Cap.autoScaleAbsolute] = 0,
            [::UI.Cap.sliderArrows] = 1,
            [::UI.Cap.sliderFill] = 0,
            [::UI.Metric.grabMinSize] = this.px.speedGrabW,
            [::UI.Metric.borderFrame] = 0,
            [::UI.Colour.border] = [0, 0, 0, 0],
            [::UI.Colour.text] = [0, 0, 0, 0] })

        // Each part is applied on its own, and one that failed to load is skipped.
        foreach (part in [[::UI.Surface.sliderTrack, this.style.speedTrackSprite],
                          [::UI.Surface.sliderArrowStart, this.style.speedLeftSprite],
                          [::UI.Surface.sliderArrowEnd, this.style.speedRightSprite],
                          [::UI.Surface.sliderGrabber, this.style.speedHandleSprite]]) {
            local art = ::UI.loadSprite(part[1], ::UI.PAGE_SHARED)
            if (art != null && art.img != 0) {
                ::UI.setWidgetStyle(this.speedSlider, part[0], art)
            }
        }
        ::UI.sliderChange(this.speedSlider, function (value) {
            local rate = value < 0.0 ? 0.0 : (value > top ? top : value)
            if (rate > 0.0) { self.lastSpeed = rate }
            ::battle.current().localSpeed = rate
        })
    }

    // The slider follows the battle's own rate, and is capped to a walk until the fighting starts.
    function trackSpeed() {
        local b = ::battle.current()
        local top = this.style.speedSteps[this.style.speedSteps.len() - 1]
        if (b.phase < ::Enum.BattleState.conflict) {
            top = this.style.speedCapBefore
        }
        ::UI.sliderRange(this.speedSlider, 0.0, top)

        // The grab owns the value while it is being dragged - the battle reports last tick.
        if (::UI.state.drag(this.speedSlider)) return

        ::UI.sliderValue(this.speedSlider, b.localSpeed > top ? top : b.localSpeed)
    }

    // The rate the player is running at, in the game's own x notation.
    function speedText() {
        return format("%.1f", ::battle.current().localSpeed)
    }

    // A card riding the cursor owns the release, so no button takes it as a click.
    function dragging() {
        return "battleCards" in ::EX && ::EX.battleCards.dragLive()
    }

    // The button's own localised tooltip, in whichever state it is in; "" when no key resolves.
    function tooltipText(id, lit) {
        if (id == "specialAbility") {
            local selected = ::ui.cardManager().selectedUnitCount > 0
                           ? ::ui.cardManager().selectedUnit(0) : null
            local ability = selected != null ? selected.specialAbility : ::Enum.SpecialAbility.none
            if (ability in this.style.abilityTooltips) {
                local key = this.style.abilityTooltips[ability]
                local text = lit ? ::scripting.textTable(key + "_OFF", ::Enum.StringTable.battle) : ""
                return text != "" ? text : ::scripting.textTable(key, ::Enum.StringTable.battle)
            }
        }
        if (!(id in this.style.tooltips)) {
            return ""
        }
        local entry = this.style.tooltips[id]
        foreach (key in lit && ("on" in entry) ? entry.on : entry.off) {
            local text = ::scripting.textTable(key, ::Enum.StringTable.battle)
            if (text != "") {
                return text
            }
        }
        return ""
    }

    // Right-click on a state button means OFF, never on - the native buttons treat it that way.
    function forceOff(id) {
        local sel = ::battle.selection
        if (id == "guard") {
            sel.setMeleeState(::Enum.UnitBattleProperty.guardMode, false)
        } else if (id == "skirmish") {
            sel.setMeleeState(::Enum.UnitBattleProperty.skirmish, false)
        } else if (id == "fireAtWill") {
            sel.setMeleeState(::Enum.UnitBattleProperty.fireAtWill, false)
        } else if (id == "run") {
            sel.setRunning(false)
        } else if (id == "closeFormation") {
            sel.setCloseFormation(false)
        }
    }

    // The group formations, which act on the selected control GROUPS and draw no lit state.
    function renderFormations() {
        local live = ::ui.cardManager().selectedGroupCount > 0
        local formations = ::battle.groupFormationCount()
        foreach (f in this.formationRects) {
            if (f.index >= formations) {
                continue
            }
            local art = live ? f.image : (f.dead != null && f.dead.img != 0 ? f.dead : f.image)
            if (art == null || art.img == 0) {
                continue
            }
            local hit = live ? ::UI.imageButton("##form" + f.index, art, f.w, f.h, f.x, f.y)
                             : ::UI.image(art.img, f.w, f.h, f.x, f.y)
            if (this.style.showTooltips) {
                local text = ::scripting.textTable(this.style.formationTooltip + (f.index + 1),
                                              ::Enum.StringTable.battle)
                if (text != "") {
                    ::UI.tooltipAt(f.x, f.y, f.w, f.h)
                    ::UI.tooltip(0, text)
                }
            }
            if (live && hit.clicked && !this.dragging()) {
                ::battle.selection.setGroupFormation(f.index)
            }
        }
    }

    // The selection every button and shortcut asks about, read once instead of once per question.
    function readSelection() {
        local cards = ::ui.cardManager()
        this.selection = []
        for (local i = 0; i < cards.selectedUnitCount; i++) {
            this.selection.append(cards.selectedUnit(i))
        }
    }

    function verify() {
        if (this.pane == null || this.px == null || this.art == null) {
            return false
        }
        foreach (key in ["speedSliderGap", "speedSliderBottom", "speedSliderW", "speedSliderH",
                         "speedGrabW", "speedTextGap", "speedTextBottom", "speedFontSize"]) {
            if (!(key in this.px)) {
                return false
            }
        }
        if (this.pieces == null || this.pieces.len() == 0) {
            return false
        }
        if (this.layout == null || this.buttonRects == null
            || this.buttonRects.len() != this.layout.len()) {
            return false
        }
        if (this.speedRect == null || this.speedTextAt == null) {
            return false
        }
        if (this.formationRects == null
            || this.formationRects.len() != this.style.formationSprites.len()) {
            return false
        }
        if (this.abilityArt == null || this.selectedArt == null || this.disabledArt == null) {
            return false
        }
        if (this.style.speedSteps.len() == 0) {
            return false
        }
        if (!("fonts" in ::EX) || !("body" in ::EX.fonts)) {
            return false
        }
        if (::ui.cardManager == null || ::battle.current == null) {
            return false
        }
        return ::scripting.textTable != null && ::options.failHdFeature != null
    }

    function render() {
        if (this.state.down) {
            return
        }

        local fault = ""
        if (!this.state.verified) {
            this.state.verified = true
            try {
                if (!this.verify()) {
                    fault = "verify() rejected the widget tree"
                }
            }
            catch (e) {
                fault = "verify() threw - " + e
            }
        }

        if (fault == "") {
            try {
                this.readSelection()

                local minimal = !::options.isNormalHud()
                if (minimal != this.minimalUi) {
                    this.open()
                }

                local shown = this.visible(::Enum.UiContext.battleLive | ::Enum.UiContext.battleEnded)

                // The speed slider is a widget, not canvas content, so it is placed before the canvas bail.
                if (this.style.showSpeed) {
                    this.buildSpeedSlider()
                    ::UI.widgetVisible(this.speedSlider, shown)
                    if (shown) {
                        this.trackSpeed()
                        ::UI.widgetRect(this.speedSlider, this.speedRect.x, this.speedRect.y,
                                        this.speedRect.w, this.speedRect.h)
                    }
                }

                if (shown) {
                    this.refreshFactionSymbol()

                    // The panels are chrome: they claim the pointer so a click cannot fall through, and never react to it.
                    ::UI.pushStyle({ [::UI.Metric.imageFilter] = this.style.imageFilter,
                                     [::UI.Metric.hoverLighten] = 0,
                                     [::UI.Metric.pressDarken] = 0,
                                     [::UI.Metric.pressOffset] = 0 })
                    ::UI.pushHitMode(::UI.Hit.alpha)

                    foreach (i, p in this.pieces) {
                        if (p.image != null && p.image.img != 0) {
                            ::UI.imageButton("##piece" + i, p.image, p.w, p.h, p.x, p.y)
                        }
                    }
                    ::UI.popStyle()

                    if (this.style.showButtons) {
                        ::UI.pushStyle({ [::UI.Metric.imageFilter] = this.style.imageFilter,
                                         [::UI.Metric.hoverLighten] = this.style.hoverLighten,
                                         [::UI.Metric.pressDarken] = this.style.pressDarken,
                                         [::UI.Metric.pressOffset] = this.style.pressOffset })

                        local selected = ::ui.cardManager().selectedUnitCount > 0 ? ::ui.cardManager().selectedUnit(0) : null
                        foreach (ri, r in this.buttonRects) {
                            if (r.placeholder && !this.style.showPlaceholders) {
                                continue
                            }

                            // A gauge is a readout, not a control: it draws its own fill and never takes the click.
                            if (r.gauge == "time") {
                                local left = ::battle.current().timeRemaining
                                if (this.timeFull < left) this.timeFull = left
                                if (left >= 0 && this.timeFull > 0 && r.image != null && r.image.img != 0) {
                                    local sand = (r.h * left / this.timeFull).tointeger()
                                    ::UI.pushClip(r.x, r.y + r.h - sand, r.w, sand)
                                    ::UI.image(r.image.img, r.w, r.h, r.x, r.y)
                                    ::UI.popClip()
                                }
                                if (this.style.showTooltips) {
                                    ::UI.tooltipAt(r.x, r.y, r.w, r.h)
                                    ::UI.tooltip(0, this.timeText(left))
                                }
                                continue
                            }
                            if (r.gauge == "power") {
                                local side = ::battle.current().localSide
                                if (side != null && r.image != null && r.image.img != 0) {
                                    ::UI.pushClip(r.x, r.y, (r.w * side.relativeStrength).tointeger(), r.h)
                                    ::UI.image(r.image.img, r.w, r.h, r.x, r.y)
                                    ::UI.popClip()
                                }
                                if (this.style.showTooltips && side != null) {
                                    ::UI.tooltipAt(r.x, r.y, r.w, r.h)
                                    ::UI.tooltip(0, this.strengthText(side))
                                }
                                continue
                            }

                            // The special-ability button wears the selection's own ability, and draws nothing when it has none.
                            local art = r.image
                            if (r.id == "specialAbility") {
                                local lit = this.commandLit(r.id)

                                // A hero ability is named by descr_hero_abilities, so its art is keyed by that name.
                                local hero = selected != null && selected.general != null ? selected.general.heroAbility : ""
                                if (hero != "" && hero in this.abilityArt) {
                                    art = this.abilityArt[hero][lit ? 1 : 0]
                                } else {
                                    local ability = selected != null ? selected.specialAbility : ::Enum.SpecialAbility.none
                                    if (ability == ::Enum.SpecialAbility.flamingAmmo && selected.type != null
                                        && selected.type.category == ::Enum.UnitCategory.siege) {
                                        ability = this.style.flamingSiegeAs
                                    }
                                    if (!(ability in this.abilityArt)) {
                                        continue
                                    }
                                    art = this.abilityArt[ability][lit ? 1 : 0]
                                }
                            }
                            if (art == null || art.img == 0) {
                                continue
                            }

                            local live = this.commandLive(r.id, r.cmd)
                            local lit = r.id != null && this.commandLit(r.id)
                            if (lit && r.id in this.selectedArt && this.selectedArt[r.id].img != 0) {
                                art = this.selectedArt[r.id]
                            }
                            // A dead button wears its own art and stops reacting.
                            local dead = !live && r.id != null && r.id in this.disabledArt ? this.disabledArt[r.id] : null
                            if (dead != null && dead.img != 0) {
                                art = dead
                            }
                            local tint = live || (dead != null && dead.img != 0) ? 255 : this.style.disabledTint

                            local hit = live ? ::UI.imageButton("##cmd" + ri, art, r.w, r.h, r.x, r.y, tint, tint, tint, 255)
                                             : ::UI.image(art.img, r.w, r.h, r.x, r.y, tint, tint, tint, 255)
                            if (this.style.showTooltips && r.id != null) {
                                local text = this.tooltipText(r.id, lit)
                                if (text != "") {
                                    ::UI.tooltipAt(r.x, r.y, r.w, r.h)
                                    ::UI.tooltip(0, text)
                                }
                            }
                            if (live && hit.clicked && !this.dragging() && r.id != null && !r.placeholder) {
                                this.runCommand(r.id)
                            }
                            // Right-click FORCES a state off rather than toggling it, as the native button does.
                            if (live && hit.clickedRight && !this.dragging() && lit && r.id != null) {
                                this.forceOff(r.id)
                            }
                        }

                        if (this.style.showFormations || this.formationsInline) {
                            this.renderFormations()
                        }

                        // The rate, above the pause button.
                        if (this.style.showSpeed) {
                            local ink = this.style.speedInk
                            ::UI.pushFont(::EX.fonts.body, false, this.px.speedFontSize)
                            ::UI.layoutAt(this.speedTextAt.x, this.speedTextAt.y)
                            ::UI.textColoured(this.speedText(), ink[0], ink[1], ink[2], 255)
                            ::UI.popFont()
                        }

                        ::UI.popStyle()
                    }
                    ::UI.popHitMode()
                }
                this.state.strikes = 0
            }
            catch (e) {
                this.state.strikes += 1
                if (this.state.strikes >= this.style.maxStrikes) {
                    fault = "" + e
                }
            }
        }

        if (fault != "") {
            this.state.down = true
            ::options.failHdFeature(::Enum.HdFeature.battleHud)
            println("squi: battle hud STOOD DOWN - " + fault)
        }
    }
}

local battleHud = BattleHud()
battleHud.open()

local battleHudCanvas = ::UI.canvas("##battle_hudcanvas", 0, 0, 4, 4)
::UI.setWidgetStyle(battleHudCanvas, ::UI.Cap.autoScaleCanvas, 0)
// This pane's numbers are already physical px, so a widget hosted in it must not be scaled again.
::UI.setWidgetStyle(battleHudCanvas, ::UI.Cap.autoScale, 0)
::UI.onDraw(battleHudCanvas, function() { battleHud.render() })
::UI.widgetUnderlay(battleHudCanvas, true)

::UI.onResize(function(w, h) { battleHud.open() })

::EX.battleHud <- battleHud
