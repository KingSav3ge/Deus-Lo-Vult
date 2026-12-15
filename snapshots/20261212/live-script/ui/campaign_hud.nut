// The campaign HUD. Positions come from ui/art.nut. Buttons with a native counterpart are the native
// buttons placed over the art, so their icons, states, hotkeys and tooltips are the game's own.

let { px, bandLeft, image, text, button, Behaviors, Watched, hud, tr } = require("ui.lib")
let { rackView, syncRack } = require("ui.rack")
let { campaign } = require("ui.art")
let ui = require("game.ui")
let { min, max } = require("math")
let { sh } = require("daRg")

const INK = 0xFF2A2018
const INK_FADED = 0xFF6A5E52 // a disabled tab: dimmer than INK, but still darker than the marble
// The treasury in the red, and next turn's change either way: Rome's HUD colours, made for light marble.
const INK_NEGATIVE = 0xFF9E3B3B
const INK_GAIN = 0xFF0B4A1E

let tab = Watched(0)
let tabLabels = Watched(["", "", "", ""])
let tabsActive = Watched([false, false, false, false])
let moveShare = Watched(-1)
// hud.campaignStatus(): the treasury, next turn's change and the date, with the native icons.
let status = Watched(null)

let statusKey = @(s) s == null ? "" : $"{s.money}|{s.change}|{s.date}|{s.season?.picture}"

function sameList(a, b) {
  foreach (i, v in a)
    if (v != b[i])
      return false
  return true
}

function sync() {
  syncRack()
  tab.set(hud.campaignTab())

  let labels = [0, 1, 2, 3].map(@(i) hud.campaignTabLabel(i))
  if (!sameList(labels, tabLabels.get()))
    tabLabels.set(labels)
  let active = [0, 1, 2, 3].map(@(i) hud.campaignTabActive(i))
  if (!sameList(active, tabsActive.get()))
    tabsActive.set(active)

  let c = ui.cardManager().selectedCharacter
  let perTurn = c?.movementPointsPerTurn ?? 0
  moveShare.set(perTurn > 0 ? (100.0 * (c?.movementPoints ?? 0) / perTurn).tointeger() : -1)

  let s = hud.campaignStatus()
  if (statusKey(s) != statusKey(status.get())) {
    if (s?.season?.picture != status.get()?.season?.picture || s?.coin?.picture != status.get()?.coin?.picture)
      println($"campaign_hud: season {s?.season?.picture} {s?.season?.width}x{s?.season?.height}, coin {s?.coin?.picture} {s?.coin?.width}x{s?.coin?.height}")
    status.set(s)
  }
}

// The labels are the native tabs' own, which change with what is selected.
// Right-click opens the same overview as the native tab, even when the rack tab is disabled.
let tabLists = [ui.StratList.armies, ui.StratList.settlements, ui.StratList.characters, null]
let tabButtons = @(a) tabLists.map(function(list, i) {
  let x = a.tabs.x + i * a.tabs.step
  return @() {
    watch = [tab, tabLabels, tabsActive]
    children = tabLabels.get()[i] == "" ? null : [
      tab.get() == i ? image(a.tabArt, x, a.tabs.y, a.tabs.w, a.tabs.h) : null
      button({
        x, y = a.tabs.y, w = a.tabs.w, h = a.tabs.h, label = tabLabels.get()[i], labelSize = 14
        labelColor = tabsActive.get()[i] ? INK : INK_FADED
        onClick = @() tabsActive.get()[i] ? hud.setCampaignTab(i) : null
        onRightClick = @() list != null ? ui.toggleList(list) : null
      })
    ]
  }
})

function selectedName() {
  let cards = ui.cardManager()
  let c = cards.selectedCharacter
  let s = cards.selectedSettlement
  return c != null ? (c?.fullName ?? c?.name ?? "") : s != null ? (s?.name ?? "") : ""
}

// The selection's name, shrunk to fit the recess (Verdana runs about 0.6 em a character).
let nameText = @(r) text("", {
  pos = [px(r.x), px(r.y)]
  size = [px(r.w), px(r.h)]
  halign = ALIGN_CENTER
  valign = ALIGN_CENTER
  color = INK
  fontFx = FFT_NONE
  behavior = Behaviors.RtPropUpdate
  update = function() {
    let name = selectedName()
    return { text = name, fontSize = px(min(15.0, r.w / (0.55 * max(1, name.len())))) }
  }
})

// A native icon `h` tall, at its own aspect. Square when the page reports no size (the strategy page's
// season and coin icons do: native only ever drew them at sizes it forced).
function icon(sprite, x, y, h, extra = {}) {
  if (sprite == null)
    return null
  let w = sprite.width > 0 && sprite.height > 0 ? h * sprite.width / sprite.height : h
  return image(sprite.picture, x, y, w, h, extra)
}

// On the left frieze, on a dark card so it reads over the stone: the season icon and the date, as the
// native HUD words it.
let dateView = @(r) @() {
  watch = status
  children = status.get() == null ? null : [
    {
      rendObj = ROBJ_BOX
      pos = [px(r.x), px(r.y)]
      size = [px(r.w), px(r.h)]
      fillColor = 0xD0201810
      borderColor = 0xFFB89A5A
      borderWidth = px(1)
      borderRadius = px(4)
    }
    icon(status.get().season, r.x + 4, r.y + 5, r.h - 10, {
      behavior = Behaviors.Button
      onHover = @(on) hud.tooltip(on ? status.get()?.seasonTip ?? "" : "")
    })
    // sized to its text, centred between the icon and the card's right edge: a fixed box clipped it
    {
      pos = [px(r.x + r.h - 6), px(r.y)]
      size = [px(r.w - r.h + 3), px(r.h)]
      children = text(status.get().date, {
        hplace = ALIGN_CENTER
        vplace = ALIGN_CENTER
        fontSize = px(11)
        color = 0xFFF2E6C4
        fontFx = FFT_NONE
      })
    }
  ]
}

// In the recess: the coin and the treasury (red when in debt) centred on one row, next turn's change
// centred under it.
let treasuryView = @(r) @() {
  watch = status
  pos = [px(r.x), px(r.y)]
  size = [px(r.w), px(2 * r.rowH)]
  flow = FLOW_VERTICAL
  children = status.get() == null ? null : [
    {
      hplace = ALIGN_CENTER
      flow = FLOW_HORIZONTAL
      valign = ALIGN_CENTER
      gap = px(3)
      children = [
        icon(status.get().coin, 0, 0, r.rowH - 2)
        text($"{status.get().money}", {
          fontSize = px(14)
          color = status.get().money < 0 ? INK_NEGATIVE : INK
          fontFx = FFT_NONE
        })
      ]
    }
    text(status.get().change >= 0 ? $"(+{status.get().change})" : $"({status.get().change})", {
      hplace = ALIGN_CENTER
      fontSize = px(12)
      color = status.get().change >= 0 ? INK_GAIN : INK_NEGATIVE
      fontFx = FFT_NONE
    })
  ]
}

// How much movement the selected character has left: the fill rises from the bottom of the slot.
let moveBar = @(a) @() {
  watch = moveShare
  children = moveShare.get() < 0 ? null : [
    image(a.barBackArt, a.bar.x, a.bar.y, a.bar.w, a.bar.h)
    image(a.barFillArt, a.bar.x, a.bar.y + a.bar.h * (100 - moveShare.get()) / 100, a.bar.w, a.bar.h * moveShare.get() / 100)
  ]
}

function placeNative(a) {
  let place = function(b, ox, oy) {
    let icon = b.size * (b?.icon ?? a.iconScale)
    let inset = (b.size - icon) / 2
    hud.placeButton(b.name, (ox + px(b.x + inset)).tointeger(), (oy + px(b.y + inset)).tointeger(), px(icon).tointeger(), px(icon).tointeger())
  }
  a.discs.each(@(b) place(b, bandLeft + px(1600), sh(100) - px(a.right.h)))
  a.leftButtons.each(@(b) place(b, bandLeft, sh(100) - px(a.left.h)))
}

// The native building and agent cards, laid out on the middle panel's marble (which is 1280 wide, centred).
function placeCards(a) {
  let left = bandLeft + px(320)
  let top = sh(100) - px(a.middle.h)
  let b = a.buildingCards
  let c = a.agentCards
  let okBuildings = hud.registerBuildingCardLayout((left + px(b.x)).tointeger(), (top + px(b.y)).tointeger(),
    px(b.w).tointeger(), px(b.h).tointeger(), px(b.gap).tointeger(), 0, b.columns)
  let okAgents = hud.registerAgentCardLayout((left + px(c.x)).tointeger(), (top + px(c.y)).tointeger(),
    px(c.w).tointeger(), px(c.h).tointeger(), px(c.gap).tointeger(), 0, c.columns)
  if (!okBuildings || !okAgents)
    println("campaign_hud: card layout refused")
}

function view() {
  let a = campaign
  return {
    size = [px(1920), sh(100)]
    pos = [bandLeft, 0]
    onAttach = function() {
      hud.setRadarRect(bandLeft + px(a.radar.x).tointeger(), (sh(100) - px(a.left.h) + px(a.radar.y)).tointeger(),
        px(a.radar.w).tointeger(), px(a.radar.h).tointeger())
      placeNative(a)
      placeCards(a)
    }
    children = [
      // middle: the rack, and its tabs on the art's own tab shapes. Native draws building and character cards here.
      {
        size = [px(1280), px(a.middle.h)]
        hplace = ALIGN_CENTER
        vplace = ALIGN_BOTTOM
        children = [
          image(a.middleArt, 0, 0, 1280, a.middle.h)
          { pos = [0, px(a.tabs.y + a.tabs.h)], size = [px(1280), px(a.middle.h - a.tabs.h)], stopMouse = true }
          @() {
            watch = tab
            children = tab.get() == 1 || tab.get() == 2 ? null : rackView(a.rack.x, a.rack.y, a.rack.w, a.rack.h, a.cardArt, 20, true)
          }
        ].extend(tabButtons(a))
      }
      // left: the radar's opening, and its zoom on the frieze
      {
        size = [px(320), px(a.left.h)]
        vplace = ALIGN_BOTTOM
        stopMouse = true
        children = [
          image(a.leftArt, 0, 0, 320, a.left.h)
          image(a.zoomArt, a.zoom.x, a.zoom.y, a.zoom.w, a.zoom.h)
          button({ x = a.zoom.x, y = a.zoom.y, w = a.zoom.w / 2, h = a.zoom.h, tip = tr("BMT_RADAR_ZOOM_IN"), onClick = @() hud.zoomRadar(true) })
          button({ x = a.zoom.x + a.zoom.w / 2, y = a.zoom.y, w = a.zoom.w / 2, h = a.zoom.h, tip = tr("BMT_RADAR_ZOOM_OUT"), onClick = @() hud.zoomRadar(false) })
          dateView(a.date)
        ]
      }
      // right: the discs carry native buttons, the recess shows the selection
      {
        size = [px(320), px(a.right.h)]
        hplace = ALIGN_RIGHT
        vplace = ALIGN_BOTTOM
        stopMouse = true
        children = [image(a.rightArt, 0, 0, 320, a.right.h)]
          .extend(a.discs.map(@(b) image(b.big ? a.discBigArt : a.discSmallArt, b.x, b.y, b.size, b.size)))
          .extend([
            nameText(a.name)
            button({ x = a.prev.x, y = a.prev.y, w = a.prev.w, h = a.prev.h, art = a.prevArt, onClick = @() hud.cycleSelection(false) })
            button({ x = a.next.x, y = a.next.y, w = a.next.w, h = a.next.h, art = a.nextArt, onClick = @() hud.cycleSelection(true) })
            treasuryView(a.treasury)
            moveBar(a)
          ])
      }
      image(a.overflowArt[0], -a.overflow.w, 0, a.overflow.w, a.overflow.h, { vplace = ALIGN_BOTTOM })
      image(a.overflowArt[1], 0, 0, a.overflow.w, a.overflow.h, { vplace = ALIGN_BOTTOM, hplace = ALIGN_RIGHT, pos = [px(a.overflow.w), 0] })
    ]
  }
}

return { view, sync }
