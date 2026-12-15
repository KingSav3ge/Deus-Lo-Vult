// The strip every HUD module draws into, and the gate that decides whether it draws at all.
::EX.HudPane <- class {
    metrics = null
    style   = null
    feature = null

    pane = null
    px   = null

    // Fills this.pane and this.px and hands back the scale; authored draws the strip at its own size rather than stretching it.
    function openPane(authored, notPixels, forceScale = null) {
        local screen = ::UI.screenSize()
        local scale = ::UI.dpiScale()
        if (forceScale != null) {
            scale = forceScale
        }
        else if (!authored) {
            local band = screen[0] < screen[1] * 16.0 / 9.0 ? screen[0].tofloat()
                                                            : screen[1] * 16.0 / 9.0
            scale = band / this.metrics.paneWidth.tofloat()
        }
        local width = this.metrics.paneWidth * scale
        local height = this.metrics.paneHeight * scale

        this.pane = { x = (screen[0] - width) / 2, y = screen[1] - height, w = width, h = height }

        this.px = { scale = scale }
        foreach (key, value in this.metrics) {
            if (typeof(value) == "integer" && !(key in notPixels)) {
                this.px[key] <- (value * scale + 0.5).tointeger()
            }
        }
        return scale
    }

    // The full screen width at the bottom, every metric taken as the screen pixels it says.
    function openPaneFull() {
        local screen = ::UI.screenSize()
        local height = this.metrics.paneHeight

        this.pane = { x = 0, y = screen[1] - height, w = screen[0], h = height }

        this.px = { scale = 1.0 }
        foreach (key, value in this.metrics) {
            if (typeof(value) == "integer") {
                this.px[key] <- value
            }
        }
    }

    // Live only in the right context, with the feature on, and not while the player has hidden the UI.
    function visible(context) {
        if (!(::UI.context() & context)) {
            return false
        }
        if (!::options.hdFeature(this.feature)) {
            return false
        }
        if (this.feature != ::Enum.HdFeature.battleHud) {
            return true
        }
        return !("battleShortcuts" in ::EX && ::EX.battleShortcuts.hidden)
    }
}

// A strip of unit cards and the drag that reorders them, over a rack's own `rack` and cardRect.
::EX.CardRack <- class (::EX.HudPane) {
    rack      = null
    dragUnit  = null
    dragFrom  = -1
    dragBlock = null
    dropAt    = -1
    dropAfter = false

    // Whether slot `index` can be drawn on and dropped at - a scrolled-away row cannot.
    function slotUsable(index) {
        return true
    }

    // Whether this card is one the drag carries.
    function cardPicked(entry) {
        return false
    }

    // What a click means: ctrl flips this card, shift adds it, anything else replaces the selection.
    function clickMode() {
        local mods = ::UI.keyboard.mods()
        if (mods & ::UI.Mod.ctrl) {
            return ::Enum.SelectMode.toggle
        }
        return (mods & ::UI.Mod.shift) ? ::Enum.SelectMode.add : ::Enum.SelectMode.replace
    }

    // Where a drop lands: the nearest card scored row first, inside a generous zone around it.
    function dropSlot(x, y) {
        local best = -1
        local bestRow = 0
        local bestCol = 0
        for (local i = 0; i < this.rack.len(); i++) {
            if (!this.slotUsable(i) || (this.dragBlock != null && this.cardPicked(this.rack[i]))) {
                continue
            }
            local r = this.cardRect(i)
            local row = y < r.y ? r.y - y : (y >= r.y + r.h ? y - (r.y + r.h) : 0)
            local col = x < r.x ? r.x - x : (x >= r.x + r.w ? x - (r.x + r.w) : 0)
            if (best < 0 || row < bestRow || (row == bestRow && col < bestCol)) {
                best = i
                bestRow = row
                bestCol = col
            }
        }
        if (best < 0) {
            return null
        }

        local r = this.cardRect(best)
        if (y < r.y - this.px.dropZoneAbove || y >= r.y + r.h + this.px.dropZoneBelow
            || x < r.x - this.px.dropZoneSide || x >= r.x + r.w + this.px.dropZoneSide) {
            return null
        }
        return { index = best, before = x < r.x + r.w / 2 }
    }

    // The press edge: what the drag would carry, from a clean state.
    function dragPress(entry, index) {
        this.dragUnit = entry
        this.dragFrom = index
        this.dragBlock = null
        this.dropAt = -1
    }

    // The first dragging frame latches the block; every frame after it tracks where the drop would go.
    function dragTrack(x, y) {
        if (this.dragBlock == null) {
            this.dragBlock = [this.dragUnit]
            for (local i = 0; i < this.rack.len(); i++) {
                if (i != this.dragFrom && this.cardPicked(this.rack[i])) {
                    this.dragBlock.append(this.rack[i])
                }
            }
        }
        local slot = this.dropSlot(x, y)
        this.dropAt = slot != null ? slot.index : -1
        this.dropAfter = slot != null && !slot.before
    }

    // Drops what the drag carried without acting on it - for a rack that changed under the cursor.
    function dragCancel() {
        this.dragUnit = null
        this.dragFrom = -1
        this.dragBlock = null
        this.dropAt = -1
    }

    // The release: hands back what was carried and where it landed, and clears the drag.
    function dragRelease(x, y) {
        local out = { unit = this.dragUnit, from = this.dragFrom, block = this.dragBlock,
                      slot = this.dragUnit != null ? this.dropSlot(x, y) : null,
                      moved = ::UI.mouse.dragDelta(::UI.mouse.left) }
        this.dragCancel()
        return out
    }

    // True while the cards are actually riding the cursor.
    function dragLive() {
        return this.dragBlock != null && ::UI.mouse.down(::UI.mouse.left)
    }

    // The half-card gap the rack opens at the insertion point.
    function dragSlide(rect, index) {
        if (this.dragLive() && this.dropAt >= 0 && index >= this.dropAt + (this.dropAfter ? 1 : 0)) {
            rect.x += this.px.cardW / 2
        }
        return rect
    }
}
