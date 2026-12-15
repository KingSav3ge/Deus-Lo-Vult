local StratTooltips = class {
    metrics = {
        cursorPad   = 6,
        padX        = 4,
        padY        = 2,
        corner      = 0,
        borderWidth = 2,
        offsetX     = 24,
        offsetY     = 34,
    }

    style = {
        clickHints = true,
        delayMs    = 0,
        background = [0, 0, 0, 160],
        border     = [255, 245, 139, 255],
        ink        = [255, 245, 139, 255],
        maxStrikes = 8,
    }

    state = { text = "", verified = false, down = false, strikes = 0 }

    px         = null
    scope      = null
    frame      = null
    tile       = null
    rect       = null
    restricted = false

    // Metrics are 1080p units, scaled by screen height alone.
    function open() {
        local scale = ::UI.dpiScale()

        this.px = {}
        foreach (key, value in this.metrics) {
            this.px[key] <- (value * scale).tointeger()
        }

        local bg = this.style.background
        local edge = this.style.border
        local ink = this.style.ink
        this.scope = {
            [::UI.Surface.tooltip]      = [bg[0], bg[1], bg[2], bg[3]],
            [::UI.Colour.tooltipBorder] = [edge[0], edge[1], edge[2], edge[3]],
            [::UI.Colour.tooltipText]   = [ink[0], ink[1], ink[2], ink[3]],
            [::UI.Metric.tooltipDelay]  = this.style.delayMs,
            [::UI.Metric.tooltipPadX]   = this.px.padX,
            [::UI.Metric.tooltipPadY]   = this.px.padY,
            [::UI.Metric.roundTooltip]  = this.px.corner,
            [::UI.Metric.borderTooltip] = this.px.borderWidth,
            [::UI.Metric.tooltipOffX]   = this.px.offsetX,
            [::UI.Metric.tooltipOffY]   = this.px.offsetY,
        }
    }

    // The screen box a tile's column covers, from the ground up to `height` world units.
    function columnRect(tileX, tileY, height) {
        local minX = null
        local minY = null
        local maxX = null
        local maxY = null

        for (local c = 0; c < 8; c += 1) {
            local at = ::game.camera.worldToScreen(tileX + (c & 1), tileY + ((c >> 1) & 1),
                                                   (c & 4) != 0 ? height : 0.0)
            if (at == null) continue

            if (minX == null || at.x < minX) minX = at.x
            if (maxX == null || at.x > maxX) maxX = at.x
            if (minY == null || at.y < minY) minY = at.y
            if (maxY == null || at.y > maxY) maxY = at.y
        }

        if (minX == null) return null

        local w = (maxX - minX).tointeger()
        local h = (maxY - minY).tointeger()
        return (w > 0 && h > 0) ? [minX.tointeger(), minY.tointeger(), w, h] : null
    }

    // A retained window covers the map, and so does the hud strip - an underlay overlayAt cannot see.
    function coveredAt(x, y) {
        if (::UI.overlayAt(x, y)) {
            return true
        }
        if (!("campaignHud" in ::EX)) {
            return false
        }
        local pane = ::EX.campaignHud.pane
        return pane != null && x >= pane.x && x < pane.x + pane.w
                            && y >= pane.y && y < pane.y + pane.h
    }

    function update() {
        local tile = ::stratMap.hoveredTile()
        local viewer = ::game.localFaction()
        local mouse = ::UI.mouse.pos()

        local seen = 0
        if (tile != null && viewer != null) {
            local level = viewer.tileVisibility(tile.x, tile.y)
            if (level != null) seen = level
        }

        this.frame = {
            tileX = tile != null ? tile.x : -1000,
            tileY = tile != null ? tile.y : -1000,
            seen = seen,
            mouseX = mouse[0], mouseY = mouse[1],
            cursorBlocked = this.coveredAt(mouse[0], mouse[1]) || ::UI.cursorOverGameUi(),
            hoveredFort = ::ui.cardManager().hoveredFort,
            hoveredSettlement = ::ui.cardManager().hoveredSettlement,
            hoveredCharacter = ::ui.cardManager().hoveredCharacter,
            localFaction = viewer,
            selected = ::ui.cardManager().selectedCharacter,
            hotseat = ::game.options.hotseatMode() != 0,
        }
    }

    // EMT_ keys are built from the faction's internal descr_sm_factions name, uppercased.
    function factionKey(faction) {
        return faction != null ? faction.name.toupper() : ""
    }

    // The diplomatic stance in brackets, for everyone but your own faction.
    function stanceSuffix(faction) {
        if (faction == null) return ""

        local viewer = this.frame.localFaction
        if (viewer == null || faction.id == viewer.id) return ""

        local diplomacy = ::game.campaign().diplomacyWith(viewer.id, faction.id)
        if (diplomacy == null) return ""

        local stance = diplomacy.state
        local key = stance <= ::Enum.DiplomaticStance.allied     ? "SMT_ALLIES"
                  : stance <= ::Enum.DiplomaticStance.suspicious ? "SMT_SUSPICIOUS"
                  : stance <= ::Enum.DiplomaticStance.neutral    ? "SMT_NEUTRAL"
                  : stance <= ::Enum.DiplomaticStance.hostile    ? "SMT_HOSTILE"
                  : "SMT_AT_WAR"

        local word = ::game.stratText(key)
        if (word == "") return ""

        if (!this.frame.hotseat) return " (" + word + ")"

        local who = ::game.stratText(::game.campaign().isPlayerFaction(faction.id) ? "SMT_HUMAN" : "SMT_AI")
        return who != "" ? " (" + who + ", " + word + ")" : " (" + word + ")"
    }

    // Whoever the player last saw here, which is who the engine names on a remembered tile.
    function apparentOwner(tile, realOwner) {
        local remembered = tile.rememberedOwner
        return remembered != null ? remembered : realOwner
    }

    function settlementKey(settlement, owner) {
        local stem = "EMT_" + this.factionKey(owner) + "_"
        if (settlement.isCapital) return stem + "CAPITAL"

        local castle = settlement.isCastle
        local level = settlement.level
        if (level <= ::Enum.SettlementLevel.village)    return stem + (castle ? "WOODEN_CASTLE" : "VILLAGE")
        if (level == ::Enum.SettlementLevel.town)       return stem + (castle ? "STONE_KEEP" : "TOWN")
        if (level == ::Enum.SettlementLevel.largeTown) return stem + (castle ? "CASTLE" : "LARGE_TOWN")
        if (level == ::Enum.SettlementLevel.city)       return stem + (castle ? "LARGE_CASTLE" : "CITY")
        if (level == ::Enum.SettlementLevel.largeCity) return stem + (castle ? "FORTRESS" : "LARGE_CITY")
        return stem + (castle ? "STAR_FORT" : "HUGE_CITY")
    }

    // The agent's own word for what it is, branched on by name so both ports read the same.
    function characterKey(character) {
        local record = character.record
        local stem = "EMT_" + this.factionKey(character.faction) + "_"

        if (record != null && record.isLeader()) return stem + "FACTION_LEADER"
        if (record != null && record.isHeir()) return stem + "FACTION_HEIR"

        local kind = character.typeName
        if (kind == "heretic")    return "EMT_HERETIC"
        if (kind == "witch")      return "EMT_WITCH"
        if (kind == "inquisitor") return "EMT_INQUISITOR"

        if (kind == "named character" || kind == "named_character" || kind == "family") {
            return stem + (record != null && record.isFamilyMember ? "NAMED_CHARACTER" : "NAMED_GENERAL")
        }

        local key = stem + kind.toupper()
        local level = record != null ? record.level : 0
        return level > 0 ? key + "_" + level : key
    }

    // The localised name of a rebel entry, read off the rebels table.
    function rebelSuffix(entry) {
        if (entry == null) return ""
        local name = ::rebels.displayName(entry)
        return name != "" ? " (" + name + ")" : ""
    }

    function tooltipFromSettlement(tile, settlement) {
        local owner = this.apparentOwner(tile, settlement.owner)

        local text = ::game.text(this.settlementKey(settlement, owner))
        if (text == "") return ""

        text += this.rebelSuffix(settlement.rebelEntry) + this.stanceSuffix(owner)

        if (settlement.siegeCount > 0) {
            local immune = settlement.capability(::Enum.BuildingCapability.siegeImmune)
            if (immune != null && immune.value > 0) {
                text += "\n" + ::game.stratText("SMT_SIEGE_INDEFINITE")
            } else {
                text += "\n" + ::game.stratText("SMT_TURNS_UNTIL_SURRENDER") + " " + settlement.siegeTurnsRemaining
            }
        }

        return text
    }

    function tooltipFromFort(tile, fort) {
        local owner = this.apparentOwner(tile, fort.owner)

        local text = ::game.text("EMT_" + this.factionKey(owner) + "_FORT")
        if (text == "") return ""

        text += this.rebelSuffix(fort.rebelEntry) + this.stanceSuffix(owner)

        if (fort.siegeCount > 0) {
            text += "\n" + ::game.stratText("SMT_TURNS_UNTIL_SURRENDER") + " " + fort.siegeTurnsRemaining
        }

        return text
    }

    function tooltipFromCharacter(character) {
        local text = ::game.text(this.characterKey(character))
        if (text == "") return ""

        local army = character.army
        return text + this.rebelSuffix(army != null ? army.rebelEntry : null)
                    + this.stanceSuffix(character.faction)
    }

    function tooltipFromWatchtower(tile, watchtower) {
        local owner = this.apparentOwner(tile, watchtower.owner)

        local text = ::game.text("EMT_" + this.factionKey(owner) + "_WATCHTOWER")
        return text != "" ? text + this.stanceSuffix(owner) : ""
    }

    function tooltipFromPort(tile, port) {
        local owner = this.apparentOwner(tile, port.owner)
        local stem = "EMT_" + this.factionKey(owner) + "_"

        local text = ::game.text(stem + (port.level == ::Enum.PortLevel.fishingVillage ? "FISHING_VILLAGE" : "PORT"))
        if (text == "") return ""

        if (port.isBlockaded) text += " " + ::game.stratText("SMT_BLOCKADED")
        return text + this.stanceSuffix(owner)
    }

    function tooltipFromBattleSite(site) {
        local lines = ::game.stratText("SMT_FAMOUS_BATTLE_SITE")
        lines += "\n" + ::game.stratText("SMT_BATTLE_YEAR") + ": " + site.year
        lines += "\n" + ::game.stratText("SMT_VICTOR") + ": " + site.victor + " (" + site.victorFaction + ")"
        lines += "\n" + ::game.stratText("SMT_LOSER") + ": " + site.loser + " (" + site.loserFaction + ")"
        return lines
    }

    function tooltipFromResource(resource) {
        return resource.tooltip
    }

    function tooltipFromRallyPoint(tile) {
        local viewer = this.frame.localFaction
        if (viewer == null) return ""

        local count = tile.rallyPointCount(viewer)
        if (count <= 0) return ""

        return ::game.stratText(count > 1 ? "SMT_RALLY_POINTS" : "SMT_RALLY_POINT")
    }

    function tooltipFromRoad(tile) {
        local level = tile.roadLevel
        if (level < 1 || level > 3) return ""

        local key = level == 1 ? "TMT_ROADS_TOOLTIP"
                  : level == 2 ? "TMT_PAVED_ROADS_TOOLTIP"
                  : "TMT_HIGHWAYS_TOOLTIP"

        return ::scripting.textTable(key, ::Enum.StringTable.tooltips)
    }

    function tooltipFromLandmark(tile) {
        local name = tile.landmarkName
        if (name == "") return ""

        local text = name + "\n" + tile.landmarkText

        local owner = tile.landmarkOwner
        local viewer = this.frame.localFaction
        if (owner == null || viewer == null || owner.id == viewer.id) return text

        return text + "\n" + ::game.stratText("SMT_OWNED_BY") + " " + owner.displayName
                    + "\n(" + this.stanceSuffix(owner) + ")"
    }

    // What clicking here would do, appended under whatever the object line said.
    function cursorHint(tile) {
        if (!this.style.clickHints) return ""

        local action = tile.cursorAction(this.frame.selected)
        if (action == null) return ""

        local lines = action.tooltip
        if (action.clickHint != "") {
            lines = lines != "" ? lines + "\n" + action.clickHint : action.clickHint
        }
        return lines
    }

    // The text for whatever furniture the tile carries, in the engine's own precedence order.
    function tooltipFromTile(tile) {
        local fort = this.frame.hoveredFort
        if (fort != null) return this.tooltipFromFort(tile, fort)

        local settlement = this.frame.hoveredSettlement
        if (settlement != null) return this.tooltipFromSettlement(tile, settlement)

        local character = this.frame.hoveredCharacter
        if (character != null) return this.tooltipFromCharacter(character)

        local text = this.tooltipFromLandmark(tile)

        local watchtower = tile.watchtower
        local port = tile.port
        if (watchtower != null) text = this.tooltipFromWatchtower(tile, watchtower)
        else if (port != null) text = this.tooltipFromPort(tile, port)

        if (this.frame.seen < 3) return text

        local site = tile.battleSite
        if (site != null) text = this.tooltipFromBattleSite(site)

        local resource = tile.resource
        if (resource != null) {
            local line = this.tooltipFromResource(resource)
            if (line != "") text = text != "" ? text + "\n" + line : line
        } else {
            local rally = this.tooltipFromRallyPoint(tile)
            if (rally != "") text = rally
        }

        if (port == null) {
            local road = this.tooltipFromRoad(tile)
            if (road != "") text = text != "" ? text + "\n" + road : road
        }

        return text
    }

    // The label plate under the cursor, if one of our own label modules published one.
    function labelHover() {
        foreach (name in ["characterLabels", "labels", "fortLabels"]) {
            if (!(name in ::EX)) continue

            local labels = ::EX[name]
            if (labels == null || !("hovered" in labels)) continue

            local hover = labels.hovered()
            if (hover == null) continue
            if (!("w" in hover) || !("h" in hover)) continue
            if (hover.w == null || hover.h == null || hover.w <= 0 || hover.h <= 0) continue

            if (this.frame.mouseX < hover.x || this.frame.mouseX >= hover.x + hover.w) continue
            if (this.frame.mouseY < hover.y || this.frame.mouseY >= hover.y + hover.h) continue

            return hover
        }
        return null
    }

    // Picks what the cursor is on - one of our own label plates, or the tile - and builds its text.
    function initialise() {
        this.state.text = ""
        this.tile = null
        this.restricted = false

        local hover = this.labelHover()
        if (hover != null) {
            this.tile = ::stratMap.tile(hover.tileX, hover.tileY)
            if (this.tile == null) return false

            if ("character" in hover && hover.character != null) {
                this.state.text = this.tooltipFromCharacter(hover.character)
            } else if ("sett" in hover && hover.sett != null) {
                this.state.text = this.tooltipFromSettlement(this.tile, hover.sett)
            } else if ("fort" in hover && hover.fort != null) {
                this.state.text = this.tooltipFromFort(this.tile, hover.fort)
            }
            this.rect = [hover.x, hover.y, hover.w, hover.h]
            return this.appendCursorHint()
        }

        if (this.frame.tileX <= -1000) return false

        this.tile = ::stratMap.tile(this.frame.tileX, this.frame.tileY)
        if (this.tile == null) return false

        this.restricted = this.tile.isCursorRestricted
        if (this.restricted) {
            this.state.text = ::scripting.textTable("TMT_RESTRICTED_AREA", ::Enum.StringTable.tooltips)
        } else {
            this.state.text = this.tooltipFromTile(this.tile)
        }
        this.rect = null
        return this.appendCursorHint()
    }

    // Appends what clicking here would do, under whatever the object line said.
    function appendCursorHint() {
        if (!this.restricted) {
            local hint = this.cursorHint(this.tile)
            if (hint != "") {
                this.state.text = this.state.text != "" ? this.state.text + "\n" + hint : hint
            }
        }
        return this.state.text != ""
    }

    // The screen box the tooltip points at: the tile's column, or a small box on the cursor.
    function positionChildren() {
        if (this.rect != null) return true

        local onObject = this.frame.hoveredCharacter != null
                      || this.frame.hoveredSettlement != null
                      || this.frame.hoveredFort != null
        if (onObject) {
            local pad = this.px.cursorPad
            this.rect = [this.frame.mouseX - pad, this.frame.mouseY - pad, pad * 2, pad * 2]
            return true
        }

        this.rect = this.columnRect(this.frame.tileX, this.frame.tileY, 0.0)
        return this.rect != null
    }

    // Draws what the two above prepared.
    function renderTooltip() {
        ::UI.pushStyle(this.scope)
        ::UI.tooltipAt(this.rect[0], this.rect[1], this.rect[2], this.rect[3])
        ::UI.tooltip(0, this.state.text)
        ::UI.popStyle()
    }

    function verify() {
        if (this.px == null || this.scope == null) {
            return false
        }
        if (this.px.len() != this.metrics.len() || !("cursorPad" in this.px)) {
            return false
        }
        if (!(::UI.Surface.tooltip in this.scope) || !(::UI.Colour.tooltipText in this.scope)
            || !(::UI.Metric.tooltipDelay in this.scope) || !(::UI.Metric.tooltipOffX in this.scope)) {
            return false
        }
        if (::stratMap.hoveredTile == null || ::UI.tooltipAt == null || ::UI.tooltip == null
            || ::UI.overlayAt == null || ::UI.cursorOverGameUi == null) {
            return false
        }
        if (::stratMap.tile == null || ::rebels.displayName == null || ::scripting.textTable == null) {
            return false
        }
        if (::game.localFaction == null || ::game.text == null || ::game.stratText == null
            || ::game.campaign == null || ::game.camera.worldToScreen == null
            || ::game.options.hotseatMode == null) {
            return false
        }
        return ::ui.cardManager != null && ::options.failHdFeature != null
    }

    function render() {
        if (this.state.down) {
            return
        }

        this.state.text = ""
        if (!(::UI.context() & ::Enum.UiContext.campaignLive)) return
        if (!::options.hdFeature(::Enum.HdFeature.tooltips)) return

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

                local ready = !this.frame.cursorBlocked && this.initialise() && this.positionChildren()
                if (ready) {
                    this.renderTooltip()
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
            ::options.failHdFeature(::Enum.HdFeature.tooltips)
            println("squi: strat tooltips STOOD DOWN - " + fault)
        }
    }
}

local stratTooltips = StratTooltips()
stratTooltips.open()

local tooltipCanvas = ::UI.canvas("##strat_tooltipscanvas", 0, 0, 4, 4)
::UI.setWidgetStyle(tooltipCanvas, ::UI.Cap.autoScaleCanvas, 0)
::UI.onDraw(tooltipCanvas, function() { stratTooltips.render() })
::UI.widgetUnderlay(tooltipCanvas, true)

::UI.onResize(function(w, h) { stratTooltips.open() })

::EX.stratTooltips <- stratTooltips
