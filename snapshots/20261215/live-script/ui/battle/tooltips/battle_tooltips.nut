local BattleTooltips = class {
    // Pixels at 1080p, scaled once by open().
    metrics = {
        hitPad      = 2,
        padX        = 6,
        padY        = 4,
        corner      = 0,
        borderWidth = 2,
        offsetX     = 24,
        offsetY     = 34,
        wrapWidth   = 280,
    }

    style = {
        delayMs    = 0,                      // the rect follows the cursor, so any dwell restarts it forever
        background = [0, 0, 0, 100],
        ink        = [255, 255, 255, 255],
        borderNone = [255, 255, 255, 255],   // white where the hovered unit has no faction to colour it

        showCategory = true,
        showFaction = true,
        showAction  = true,
        showMorale  = true,
        showFatigue = true,
        showBuilding = true,
        showHint     = true,
        showKills    = true,
        showSupportArmy = true,

        // battle.txt keys in Enum.SupportOrder order: 0 aggressive, 1 shootout, 2 defensive.
        stanceKeys = ["BMT_AISA_AGGRESSIVE", "BMT_AISA_SHOOTOUT", "BMT_AISA_DEFENSIVE"],

        killsKey = "Kills:",

        damageKey = "BMT_DAMAGE",

        maxStrikes = 8,
    }

    px    = null
    scope = null
    frame = null
    text  = ""
    edge  = null
    rect  = null
    state = { verified = false, down = false, strikes = 0 }

    // Builds the tooltip style scope. Every length in it is authored: the engine scales style metrics
    // by UI.dpiScale() when it resolves them, so hitPad - this canvas's own cursor box, and the one
    // number that never reaches a style token - is the only one scaled here.
    function open() {
        this.px = { hitPad = (this.metrics.hitPad * ::UI.dpiScale()).tointeger() }

        local bg = this.style.background
        local ink = this.style.ink
        this.scope = {
            [::UI.Surface.tooltip]         = [bg[0], bg[1], bg[2], bg[3]],
            [::UI.Colour.tooltipText]      = [ink[0], ink[1], ink[2], ink[3]],
            [::UI.Metric.tooltipDelay]     = this.style.delayMs,
            [::UI.Metric.tooltipPadX]      = this.metrics.padX,
            [::UI.Metric.tooltipPadY]      = this.metrics.padY,
            [::UI.Metric.roundTooltip]     = this.metrics.corner,
            [::UI.Metric.borderTooltip]    = this.metrics.borderWidth,
            [::UI.Metric.tooltipOffX]      = this.metrics.offsetX,
            [::UI.Metric.tooltipOffY]      = this.metrics.offsetY,
            [::UI.Metric.tooltipWrapWidth] = this.metrics.wrapWidth,
        }
    }

    // How far down a wall, gate or tower is. Its NAME is not reachable from script yet.
    function buildingText(building) {
        if (building.maxHealth <= 0 || building.health >= building.maxHealth) {
            return ""
        }
        local damage = 100 - (building.health * 100 / building.maxHealth)
        return ::scripting.textTable(this.style.damageKey, ::Enum.StringTable.battle)
             + " " + damage.tostring() + "%"
    }

    // An allied AI army: whose it is, who leads it, its men, and its stance, morale and fatigue.
    function supportArmyText(army) {
        local text = ""
        local faction = army.faction
        if (faction != null) { text = faction.displayName }

        local leader = army.leader
        if (leader != null && leader.record != null) {
            text += (text == "" ? "" : "\n") + leader.record.displayName
        }

        local men = 0
        local start = 0
        local counted = 0
        for (local i = 0; i < army.unitCount; i++) {
            local unit = army.unit(i)
            if (unit == null) {
                continue
            }
            men += unit.displayedSoldiers
            start += unit.battleStats().soldiersStart
            counted++
        }
        if (counted > 0) {
            text += (text == "" ? "" : "\n") + men.tostring() + "/" + start.tostring()

            local stance = army.supportOrder
            if (stance >= 0 && stance < this.style.stanceKeys.len()) {
                local held = ::scripting.textTable(this.style.stanceKeys[stance], ::Enum.StringTable.battle)
                if (held != "") { text += "\n" + held }
            }

            local info = army.infoText()
            foreach (state in [info.morale, info.fatigue]) {
                if (state != "") { text += "\n" + state }
            }
        }
        return text
    }

    // Reads the engine's battle cursor pick and prepares what the box shows.
    function update() {
        this.frame = ::battle.cursorTarget()

        // cursorTarget is the WORLD pick; a hovered unit CARD is asked for separately, same box.
        local unit = this.frame != null ? this.frame.unit : null
        if (unit == null && ("battleCards" in ::EX)) {
            unit = ::EX.battleCards.hovered
        }
        local building = this.frame != null ? this.frame.building : null
        local support = this.frame != null ? this.frame.supportArmy : null
        this.text = ""
        if (unit != null) {
            this.text = this.unitText(unit)
        } else if (this.style.showSupportArmy && support != null) {
            this.text = this.supportArmyText(support)
        } else if (this.style.showBuilding && building != null) {
            this.text = this.buildingText(building)
        }

        // The cursor line the game itself writes: why an order there would be refused.
        if (this.style.showHint && this.frame != null && this.frame.hint != "") {
            this.text += (this.text == "" ? "" : "\n") + this.frame.hint
        }

        local owner = unit != null && unit.army != null ? unit.army.faction
                    : (support != null ? support.faction : null)
        local record = owner != null ? owner.record : null
        this.edge = record != null
                  ? [record.primaryRed, record.primaryGreen, record.primaryBlue, 255]
                  : this.style.borderNone

        local m = ::UI.mouse.pos()
        this.rect = [m[0] - this.px.hitPad, m[1] - this.px.hitPad,
                     this.px.hitPad * 2 + 1, this.px.hitPad * 2 + 1]
    }

    // What the native box says about a unit: whose it is, what it is, what it is doing, how it holds up.
    function unitText(unit) {
        local text = ""

        if (this.style.showFaction) {
            local faction = unit.army != null ? unit.army.faction : null
            if (faction != null) { text = faction.displayName }
        }

        local tally = unit.battleStats()

        local kind = unit.type
        if (kind != null) {
            local men = unit.displayedSoldiers.tostring()
            if (tally.soldiersStart > 0) { men += "/" + tally.soldiersStart.tostring() }
            text += (text == "" ? "" : "\n") + kind.displayName + " (" + men + ")"
        }

        // Category, what it is doing, morale and fatigue, all mapped and translated engine-side.
        local info = unit.infoText()
        foreach (shown in [this.style.showCategory ? info.category : "",
                           this.style.showAction ? info.action : "",
                           this.style.showMorale ? info.morale : "",
                           this.style.showFatigue ? info.fatigue : ""]) {
            if (shown != "") { text += (text == "" ? "" : "\n") + shown }
        }

        // Dead, with the prisoners in brackets after them, as the native line reads.
        if (this.style.showKills && tally.killed > 0) {
            text += (text == "" ? "" : "\n") + this.style.killsKey + " " + tally.killed.tostring()
            if (tally.prisoners > 0) { text += " (" + tally.prisoners.tostring() + ")" }
        }

        return text
    }

    function verify() {
        if (this.px == null || !("hitPad" in this.px)) {
            return false
        }
        if (this.scope == null || !(::UI.Surface.tooltip in this.scope)
            || !(::UI.Metric.tooltipWrapWidth in this.scope)) {
            return false
        }
        foreach (colour in [this.style.background, this.style.ink, this.style.borderNone]) {
            if (colour == null || colour.len() < 4) {
                return false
            }
        }
        if (this.style.stanceKeys == null) {
            return false
        }
        if (::UI.tooltipAt == null || ::UI.tooltip == null || ::UI.mouse == null) {
            return false
        }
        if (::scripting.textTable == null) {
            return false
        }
        return ::battle.cursorTarget != null
    }

    // Draws the hovered unit's tooltip in a hot rect at the cursor.
    function render() {
        if (this.state.down) {
            return
        }
        if (!(::UI.context() & (::Enum.UiContext.battleLive | ::Enum.UiContext.battleEnded))) {
            return
        }
        if (!::options.hdFeature(::Enum.HdFeature.battleTooltips)) {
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
                this.update()
                if (this.text != "") {
                    ::UI.pushStyle(this.scope)
                    ::UI.pushStyle({ [::UI.Colour.tooltipBorder] = this.edge })
                    ::UI.tooltipAt(this.rect[0], this.rect[1], this.rect[2], this.rect[3])
                    ::UI.tooltip(0, this.text)
                    ::UI.popStyle()
                    ::UI.popStyle()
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
            ::options.failHdFeature(::Enum.HdFeature.battleTooltips)
            println("squi: battle tooltips STOOD DOWN - " + fault)
        }
    }
}

local battleTooltips = BattleTooltips()
battleTooltips.open()

local battleTooltipsCanvas = ::UI.canvas("##battle_tooltipscanvas", 0, 0, 4, 4)
::UI.setWidgetStyle(battleTooltipsCanvas, ::UI.Cap.autoScaleCanvas, 0)
::UI.onDraw(battleTooltipsCanvas, function() { battleTooltips.render() })
::UI.widgetUnderlay(battleTooltipsCanvas, true)

::UI.onResize(function(w, h) { battleTooltips.open() })

::EX.battleTooltips <- battleTooltips
