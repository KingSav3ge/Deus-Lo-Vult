// The battle HUD. Positions come from ui/art.nut, which differs per game; this file doesn't.

let { px, bandLeft, image, text, button, Picture, flex, Behaviors, Watched, hud, tr } = require("ui.lib")
let { PI, sin, cos, clamp, min, max, ceil } = require("math")
let { battleRackView, dropBattleRack, battleDragging, syncRack } = require("ui.rack")
let { battle } = require("ui.art")
let battleApi = require("game.battle")
let { events } = require("game.ui")
let { sw, sh } = require("daRg")

let current = @() battleApi.current()

// The rings of the wheel clockwise from the top. These are the real native buttons, placed over the
// art: icon, toggle state, greying out, hotkey and tooltip are all theirs.
const WHEEL = ["halt", "run", "guard", "fireAtWill", "skirmish", "formation", "ability", "withdraw"]
// The right-hand column, top to bottom, as native has it. A spectator gets the army switcher there instead.
const GROUPS = ["formations", "group", "aiLink"]
const SPECTATOR = ["prevArmy", null, "nextArmy"]

function placeNative(a, rightOrigin) {
  let w = a.wheel
  WHEEL.each(function(name, i) {
    let angle = i * PI / 4.0
    let cx = w.x + w.radius * sin(angle)
    let cy = w.y - w.radius * cos(angle)
    let size = w.ringSize * (w?.iconScale ?? a.iconScale)
    hud.placeButton(name, (rightOrigin[0] + px(cx - size / 2)).tointeger(), (rightOrigin[1] + px(cy - size / 2)).tointeger(),
      px(size).tointeger(), px(size).tointeger())
  })
  let size = a.groups.size * (a.groups?.iconScale ?? a.iconScale)
  foreach (column in [GROUPS, SPECTATOR])
    column.each(function(name, i) {
      if (name != null)
        hud.placeButton(name, (rightOrigin[0] + px(a.groups.x - size / 2)).tointeger(),
          (rightOrigin[1] + px(a.groups.ys[i] - size / 2)).tointeger(), px(size).tointeger(), px(size).tointeger())
    })
}

// The selection's hero abilities and Merge / Split, on the shelf above the right panel (ports with an abilityRow in
// their art only). Read off the bridge every few frames; the row rebuilds only when something it shows changes.
let abilityState = Watched(null)
local abilityKey = ""
local abilityWait = 0

function spriteKey(s) {
  return s == null ? "-" : s.picture
}

function syncAbilities() {
  if (battle?.abilityRow == null)
    return
  if (abilityWait > 0) {
    abilityWait--
    return
  }
  abilityWait = 5
  let state = { abilities = hud.abilities(), canMerge = hud.canMerge(), canSplit = hud.canSplit(), art = hud.mergeSplitArt() }
  local key = $"{state.canMerge}{state.canSplit}|{spriteKey(state.art.merge.icon)}|{state.art.merge.tooltip}|{spriteKey(state.art.split.icon)}|{state.art.split.tooltip}"
  foreach (ab in state.abilities)
    key = $"{key}|{ab.name}:{ab.usable}{ab.active}{ab.cooldown}:{ab.seconds}:{ab.count}:{ab.usesText}:{spriteKey(ab.icon)}{spriteKey(ab.iconActive)}{spriteKey(ab.iconDisabled)}:{ab.tooltip}"
  if (key != abilityKey) {
    abilityKey = key
    abilityState.set(state)
  }
}

// a native icon, centred on its button
let centredIcon = @(sprite, size) sprite == null ? null : {
  rendObj = ROBJ_IMAGE
  image = Picture(sprite.picture)
  size = [px(size), px(size)]
  keepAspect = KEEP_ASPECT_FIT
}

function abilityDisc(a, ab, x, y) {
  let r = a.abilityRow
  let icon = ab.active ? ab.iconActive : !ab.usable ? ab.iconDisabled : ab.icon
  return button({
    x = x, y = y, w = r.ring, h = r.ring
    art = a.abilitySlotArt, color = 0xFFFFFFFF, hoverColor = 0xFFFFFFFF
    disabled = Watched(!ab.usable)
    tip = ab.tooltip
    onClick = @() hud.useAbility(ab.name)
    children = {
      size = flex()
      halign = ALIGN_CENTER
      valign = ALIGN_CENTER
      children = [
        { rendObj = ROBJ_IMAGE, image = Picture(a.radialArt), size = [px(r.disc), px(r.disc)], color = ab.usable ? a.radialHover : a.radialTint }
        centredIcon(icon ?? ab.icon, r.disc * r.iconScale)
        ab.seconds <= 0 ? null : text($"{ab.seconds}", { fontSize = px(14), color = ab.cooldown ? 0xFFE05A4A : 0xFFF0D070 })
        ab.count <= 1 ? null : text($"×{ab.count}", { fontSize = px(10), hplace = ALIGN_RIGHT, vplace = ALIGN_TOP })
        ab.usesText == "" ? null : text(ab.usesText, { fontSize = px(10), vplace = ALIGN_BOTTOM, pos = [0, px(10)] })
      ]
    }
  })
}

function selectionSquare(a, command, x, y, action) {
  let r = a.abilityRow
  return button({
    x = x, y = y, w = r.square, h = r.square
    art = a.groupArt, color = a.radialTint, hoverColor = a.radialHover
    tip = command.tooltip
    onClick = action
    children = centredIcon(command.icon, r.square * r.iconScale)
  })
}

function abilityRowItems(a, state) {
  let r = a.abilityRow
  let rest = r.shelfY + 4 // the buttons stand on the shelf's top face
  let items = []
  local x = r.x
  foreach (entry in [[state.canMerge, state.art.merge, @() hud.mergeSelected()], [state.canSplit, state.art.split, @() hud.splitSelected()]]) {
    if (!entry[0])
      continue
    items.append(selectionSquare(a, entry[1], x, rest - r.square, entry[2]))
    x += r.square + r.gap
  }
  if (items.len() > 0)
    x += r.groupGap - r.gap
  foreach (i, ab in state.abilities) {
    if (i >= r.max)
      break
    items.append(abilityDisc(a, ab, x, rest - r.ring))
    x += r.ring + r.gap
  }
  if (items.len() == 0)
    return null
  return [image(a.abilityLedgeArt, 0, r.shelfY, 320, r.shelfH)].extend(items)
}

// stands on the right panel; with nothing to show it is not there at all, so it takes no clicks
let abilityRowView = @(a) a?.abilityRow == null ? null : function() {
  let items = abilityState.get() == null ? null : abilityRowItems(a, abilityState.get())
  return {
    watch = abilityState
    size = [px(320), px(a.abilityRow.h)]
    hplace = ALIGN_RIGHT
    vplace = ALIGN_BOTTOM
    pos = [0, -px(a.right.h)]
    stopMouse = items != null
    children = items
  }
}

// The discs the native icons sit on, and the middle: the faction crest's job, flashing your unit markers.
// Whether the battle has a time limit, and the local faction's crest picture. Both are set while the battle
// is set up, which can still be running when the HUD mounts (REX), so sync() re-reads them on each phase change.
let timed = Watched(false)
let crestPic = Watched(null)
local lastPhase = null
// The native timer sprites resolve only once the battle UI has opened its sprite pages: retry every ~30 frames,
// then every ~600 (a mod without the sprite would otherwise log a line twice a second all battle).
let timerArt = Watched(null)
local artRetries = 0
local artWait = 0

function timerArtComplete(art) {
  return art != null && (timed.get() ? art.sand != null : art.untimed != null)
}

function refreshTimerArt() {
  if (timerArtComplete(timerArt.get()))
    return
  if (artWait > 0) {
    artWait--
    return
  }
  artWait = artRetries < 20 ? 30 : 600
  artRetries++
  let art = hud.battleTimeControlArt()
  if (timerArt.get() == null || timerArtComplete(art))
    timerArt.set(art)
}

function refreshBattleFacts(b) {
  timed.set((b?.timeRemaining ?? -1) >= 0)
  crestPic.set(b?.hudCrestPicture)
  artRetries = 0
  artWait = 0
  refreshTimerArt()
}

function crestDisc(a, crest) {
  let w = a.wheel
  let x = w.x - w.centreSize / 2
  let y = w.y - w.centreSize / 2
  let inset = (w.centreSize - w.crestSize) / 2.0
  return button({
    x = x, y = y, w = w.centreSize, h = w.centreSize
    art = a.centreArt, color = a.radialTint, hoverColor = a.radialHover
    children = crest == null ? null : image(crest, inset, inset, w.crestSize, w.crestSize, {
      hplace = ALIGN_LEFT, vplace = ALIGN_TOP, keepAspect = KEEP_ASPECT_FIT
    })
    tip = tr("BMT_FLASH_UNITS"), onClick = @() current()?.flashUnitMarkers()
  })
}

function wheel(a) {
  let w = a.wheel
  let items = WHEEL.map(function(_name, i) {
    let angle = i * PI / 4.0
    let d = w.ringSize
    return image(a.radialArt, w.x + w.radius * sin(angle) - d / 2, w.y - w.radius * cos(angle) - d / 2, d, d, { color = a.radialTint })
  })
  items.append(@() { watch = crestPic, size = flex(), children = crestDisc(a, crestPic.get()) })
  if (a?.hoopArt != null) {
    let d = w.hoopSize
    items.append(image(a.hoopArt, w.x - d / 2, w.y - d / 2, d, d))
  }
  return items
}
// Power bar: our share of the men still on the field, in whole percent so it rarely rebuilds.
let powerShare = Watched(50)

// The bar's native tooltip, with both sides' casualties, kept live while the cursor is on it.
let powerTip = { hovered = false, text = "" }

function syncPower() {
  let b = current()
  if (b == null)
    return
  let s = battleApi.sideStrength(b.localSide?.index ?? 0)
  let total = s.remaining + s.enemyRemaining
  powerShare.set(total > 0 ? 100 * s.remaining / total : 50)
  if (powerTip.hovered) {
    let tip = hud.powerTooltip()
    if (tip != powerTip.text && hud.tooltipRefresh(tip, powerTip.text))
      powerTip.text = tip
  }
}

function clearPowerTip() {
  if (powerTip.hovered && powerTip.text != "")
    hud.tooltipRefresh("", powerTip.text)
  powerTip.hovered = false
  powerTip.text = ""
}

// Where the bar art is flat (art.powerRelief), lit from above so it reads as a rounded bar: a highlight over its
// top, a shade over its bottom and a darker lower edge, across the whole slot so both sides keep the same relief.
let powerBar = @(a) {
  pos = [px(a.power.x), px(a.power.y)]
  size = [px(a.power.w), px(a.power.h)]
  behavior = Behaviors.Button
  onHover = function(on) {
    if (on) {
      powerTip.hovered = true
      powerTip.text = hud.powerTooltip()
      hud.tooltip(powerTip.text)
    }
    else
      clearPowerTip()
  }
  onDetach = clearPowerTip
  children = [
    @() {
      watch = powerShare
      size = [px(a.power.w * powerShare.get() / 100), flex()]
      rendObj = ROBJ_IMAGE
      image = Picture(a.powerArt)
    }
  ].extend(!(a?.powerRelief ?? false) ? [] : [
    { rendObj = ROBJ_SOLID, color = 0x50FFFFFF, size = [flex(), px(a.power.h * 0.18)], pos = [0, px(a.power.h * 0.12)] }
    { rendObj = ROBJ_SOLID, color = 0x28FFFFFF, size = [flex(), px(a.power.h * 0.22)], pos = [0, px(a.power.h * 0.30)] }
    { rendObj = ROBJ_SOLID, color = 0x30000000, size = [flex(), px(a.power.h * 0.30)], vplace = ALIGN_BOTTOM }
    { rendObj = ROBJ_SOLID, color = 0x60000000, size = [flex(), px(max(1, a.power.h * 0.1))], vplace = ALIGN_BOTTOM }
    { rendObj = ROBJ_FRAME, color = 0x80000000, borderWidth = px(1), size = flex() }
  ])
}

function hourglassSand(sand, x, y, scale) {
  let width = px(sand.width * scale)
  let top = px(y)
  let bottom = px(y + sand.height * scale)
  let fullSize = [width, bottom - top]
  local clipSize = fullSize
  return {
    pos = [px(x), top]
    size = fullSize
    children = {
      vplace = ALIGN_BOTTOM
      size = fullSize
      clipChildren = true
      behavior = Behaviors.RtPropUpdate
      rtRecalcLayout = true
      update = function() {
        // Elapsed over the whole limit, both in battle seconds (10 ticks each), as the native egg timer drains.
        let b = current()
        let elapsed = (b?.tickCount ?? 0) / 10.0
        let total = elapsed + max(b?.timeRemaining ?? 0, 0)
        let cut = (sand.height * (total > 0 ? clamp(elapsed / total, 0.0, 1.0) : 0.0) + 0.5).tointeger()
        let height = bottom - px(y + cut * scale)
        if (clipSize[1] != height)
          clipSize = [width, height]
        return { size = clipSize }
      }
      children = {
        vplace = ALIGN_BOTTOM
        size = fullSize
        rendObj = ROBJ_IMAGE
        image = Picture(sand.picture)
      }
    }
  }
}

function hourglassLayers(a, isTimed, art) {
  if (art == null)
    return null
  let r = a.timerFace
  if (!isTimed)
    return art.untimed == null ? null : image(art.untimed.picture, r.x, r.y, r.w, r.h, { keepAspect = KEEP_ASPECT_FIT })

  let { sand, overlay } = art
  if (sand == null && overlay == null)
    return null

  // Scale the two timed layers together, keeping the classic two-row sand inset.
  let w = max(sand?.width ?? 0, overlay?.width ?? 0)
  let h = max(sand == null ? 0 : sand.height + 2, overlay?.height ?? 0)
  let scale = min(r.w.tofloat() / w, r.h.tofloat() / h)
  let x = r.x + (r.w - w * scale) / 2.0
  let y = r.y + (r.h - h * scale) / 2.0
  return {
    size = flex()
    children = [
      sand == null ? null : hourglassSand(sand, x, y + 2 * scale, scale)
      overlay == null ? null : image(overlay.picture, x, y, overlay.width * scale, overlay.height * scale)
    ]
  }
}

let hourglass = @(a) @() { watch = [timed, timerArt], size = flex(), children = hourglassLayers(a, timed.get(), timerArt.get()) }

let clock = @(r) text("", {
  pos = [px(r.x), px(r.y)]
  size = [px(r.w), px(r.h)]
  halign = ALIGN_CENTER
  valign = ALIGN_CENTER
  fontSize = px(13)
  behavior = Behaviors.RtPropUpdate
  update = function() {
    let t = current()?.timeRemaining ?? -1
    return { text = t < 0 ? "" : $"{t / 60}:{(t % 60) < 10 ? "0" : ""}{t % 60}" }
  }
})

let speedText = function(rate) {
  let tenths = (rate * 10 + 0.5).tointeger()
  return $"{tenths / 10}.{tenths % 10}"
}

// What the battle runs at, 0.0 while paused. In a network battle pause and speed are a vote (every player
// must ask to pause; the rate rises only as far as the slowest request), so the game rate can differ from
// the local request.
function gameSpeed(b) {
  if (!battleApi.isNetworkBattle())
    return b?.localSpeed ?? 1.0
  return (b?.isHudPaused ?? false) ? 0.0 : (b?.speed ?? 1.0)
}

// Appended to the time buttons' tooltips while the local vote is still waiting for the other players.
function voteNote() {
  let b = current()
  if (b == null || !battleApi.isNetworkBattle())
    return ""
  let wanted = b.localSpeed
  let d = wanted - gameSpeed(b)
  return d < 0.05 && d > -0.05 ? "" : " " + tr("BMT_HUD_VOTE_WAITING", speedText(wanted))
}

// The battle's speed, as native's readout has it: 0.0 while paused.
let speedReadout = @(a) text("", {
  pos = [px(a.speedText.x), px(a.speedText.y)]
  size = [px(a.speedText.w), px(a.speedText.h)]
  halign = ALIGN_CENTER
  valign = ALIGN_CENTER
  fontSize = px(a.speedText?.fontSize ?? 13)
  behavior = Behaviors.RtPropUpdate
  update = function() {
    return { text = speedText(gameSpeed(current())) }
  }
})

let paused = Watched(false)
let speedEnabled = Watched(false)
let pauseEnabled = Watched(false)

function timeButton(r, getArt, tip, action, enabled, extraWatch = null) {
  let state = Watched(0)
  return @() {
    watch = extraWatch == null ? [state, enabled] : [state, enabled, extraWatch]
    pos = [px(r.x), px(r.y)]
    size = [px(r.w), px(r.h)]
    behavior = Behaviors.Button
    onElemState = @(sf) state.set(sf)
    onClick = @(_evt) action()
    onHover = @(on) hud.tooltip(on ? tip() : "")
    rendObj = ROBJ_IMAGE
    image = Picture(getArt())
    color = !enabled.get() ? 0xFF707070 : (state.get() & S_HOVER) ? 0xFFFFFFFF : 0xFFD8D8D8
  }
}

// The native stack base is set before the HUD attaches. Save it in screen-height units so
// detaching during a resolution reload can restore it using the new screen height.
local nativeStackBase = null
local appliedStackBase = null
local stackScreenHeight = 0

function syncEventStack() {
  let height = sh(100)
  let currentBase = events.stackBase()
  if (currentBase == appliedStackBase && height == stackScreenHeight)
    return

  nativeStackBase = currentBase
  stackScreenHeight = height
  events.stackBaseSet((height - px(battle.left.h)).tointeger())
  appliedStackBase = events.stackBase()
}

function restoreEventStack() {
  if (appliedStackBase == null)
    return

  let height = sh(100)
  let scale = height.tofloat() / stackScreenHeight
  let applied = (appliedStackBase * scale).tointeger()
  let currentBase = events.stackBase()
  // The getter truncates to screen pixels, so allow for that error at the new scale.
  let tolerance = height == stackScreenHeight ? 0 : ceil(scale)
  if (!hud.campaignMap() && currentBase >= applied - tolerance && currentBase <= applied + tolerance) {
    let original = (nativeStackBase * scale + 0.5).tointeger()
    events.stackBaseSet(original)
    // Correct downward rounding across the physical/virtual pixel round trip.
    if (events.stackBase() < original)
      events.stackBaseSet(original + 1)
  }

  appliedStackBase = null
  nativeStackBase = null
}

function sync() {
  if (appliedStackBase != null)
    syncEventStack()
  syncRack()
  syncPower()
  syncAbilities()
  let b = current()
  let phase = b?.phase
  if (phase != lastPhase) {
    lastPhase = phase
    refreshBattleFacts(b)
  }
  else
    refreshTimerArt()
  paused.set(b?.isHudPaused ?? false)
  speedEnabled.set(b?.canSetHudSpeed ?? false)
  pauseEnabled.set(b?.canToggleHudPause ?? false)
}

function view() {
  let a = battle
  let b = current()
  refreshBattleFacts(b)
  let rackY = a.middle.h - a.rack.h
  let cardW = a.rack?.cardW ?? 64
  let cardH = a.rack.h / 2
  let pixelScale = min(sw(100) / 1920.0, sh(100) / 1080.0)
  let rackOrigin = [bandLeft + (px(1920) - px(1280)) / 2, sh(100) - px(a.middle.h) + px(rackY)]
  // The column's discs; the native buttons sit on them (placeNative).
  let groupButtons = [0, 1, 2].map(@(i) image(a.groupArt, a.groups.x - a.groups.size / 2, a.groups.ys[i] - a.groups.size / 2, a.groups.size, a.groups.size, { color = a.radialTint }))

  return {
    size = [px(1920), sh(100)]
    pos = [bandLeft, 0]
    onAttach = function() {
      hud.setCoveredHeight(px(a.middle.h).tointeger())
      syncEventStack()
      hud.setRadarRect(bandLeft + px(a.radar.x).tointeger(), (sh(100) - px(a.left.h) + px(a.radar.y)).tointeger(),
        px(a.radar.w).tointeger(), px(a.radar.h).tointeger())
      placeNative(a, [bandLeft + px(1600), sh(100) - px(a.right.h)])
    }
    onDetach = function() {
      hud.setCoveredHeight(0)
      restoreEventStack()
    }
    children = [
      // A destination for battle drags anywhere in the viewport, including over the HUD or field; only while a card
      // is dragged (daRg finds the drop target at the release), so it never takes the HUD's hovers and tooltips.
      @() {
        watch = battleDragging
        size = flex()
        zOrder = 1
        children = !battleDragging.get() ? null : {
          pos = [-bandLeft, 0]
          size = [sw(100), sh(100)]
          zOrder = 1
          behavior = Behaviors.DragAndDrop
          eventPassThrough = true
          canDrop = @(data) data?.battle ?? false
          onDrop = @(data, evt) dropBattleRack(data, evt, rackOrigin, pixelScale, cardW, cardH)
        }
      }
      // the middle band, with the rack
      {
        size = [px(1280), px(a.middle.h)]
        hplace = ALIGN_CENTER
        vplace = ALIGN_BOTTOM
        stopMouse = true
        children = [
          image(a.middleArt, 0, 0, 1280, a.middle.h)
          image(a.rackArt, 0, rackY, 1280, a.rack.h)
          battleRackView(0, rackY, cardW, cardH, a?.cardArt, a.rack?.portraitBelowStrip ?? false, a.rack?.groupFrame)
        ]
      }
      // left: radar, clock and time controls
      {
        size = [px(320), px(a.left.h)]
        vplace = ALIGN_BOTTOM
        stopMouse = true
        children = [
          image(a.leftArt, 0, 0, 320, a.left.h)
          powerBar(a)
          timeButton(a.pause, @() paused.get() ? a.playArt : a.pauseArt, @() tr(paused.get() ? "BMT_NEW_PLAY" : "BMT_PAUSE") + voteNote(),
            @() current()?.toggleHudPause(), pauseEnabled, paused)
          image(a.clockArt, a.clock.x, a.clock.y, a.clock.w, a.clock.h)
          hourglass(a)
          clock(a.clockText)
          timeButton(a.slow, @() a.slowArt, @() tr("BMT_SLOWER") + voteNote(), @() current()?.stepHudSpeed(-1), speedEnabled)
          timeButton(a.fast, @() a.fastArt, @() tr("BMT_FASTER") + voteNote(), @() current()?.stepHudSpeed(1), speedEnabled)
          speedReadout(a)
          button({ x = a.zoomOut.x, y = a.zoomOut.y, w = a.zoomOut.w, h = a.zoomOut.w, art = a.zoomOutArt, tip = tr("BMT_RADAR_ZOOM_OUT"), onClick = @() hud.zoomRadar(false) })
          button({ x = a.zoomIn.x, y = a.zoomIn.y, w = a.zoomIn.w, h = a.zoomIn.w, art = a.zoomInArt, tip = tr("BMT_RADAR_ZOOM_IN"), onClick = @() hud.zoomRadar(true) })
        ]
      }
      // right: the order wheel and the group buttons
      {
        size = [px(320), px(a.right.h)]
        hplace = ALIGN_RIGHT
        vplace = ALIGN_BOTTOM
        stopMouse = true
        children = [image(a.rightArt, 0, 0, 320, a.right.h)].extend(wheel(a)).extend(groupButtons)
      }
      // above it: the selection's abilities and Merge / Split
      abilityRowView(a)
      a.overflowArt == null ? null : image(a.overflowArt[0], -a.overflow.w, 0, a.overflow.w, a.overflow.h, { vplace = ALIGN_BOTTOM })
      a.overflowArt == null ? null : image(a.overflowArt[1], 0, 0, a.overflow.w, a.overflow.h, { vplace = ALIGN_BOTTOM, hplace = ALIGN_RIGHT, pos = [px(a.overflow.w), 0] })
    ]
  }
}

return { view, sync }
