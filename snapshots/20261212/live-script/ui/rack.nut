// The unit-card rack, both screens. The native card manager stays the model: it owns the cards, the
// order and the selection, and this draws them. RtPropUpdate reads the latest faces by unit id;
// the list itself only rebuilds when the diff in `syncRack` finds a change.

let { px, text, Picture, flex, Behaviors, Watched, hud } = require("ui.lib")
let { min, max, floor, abs } = require("math")
let { cardManager } = require("game.ui")
let battleApi = require("game.battle")

let emptyRack = { entries = [], groups = [], width = 0, cardWidth = 0, cardHeight = 0, maxRow = 0, visibleRows = 0 }
let rack = Watched(emptyRack)
local liveRack = null
local liveEntries = {}
local liveGroups = {}
let stateTip = { id = null, text = "" }
local activeBattleDrag = null
// True while a battle card is dragged: the HUD's release receiver exists only then, so it never covers the HUD's hovers.
let battleDragging = Watched(false)

let staticOverlays = ["general", "armour", "weapon", "xp", "crusade", "numberUnknown", "typeUnknown", "onFootBadge", "mergedBadge"]

function sameStaticFace(a, b) {
  if (a.width != b.width || a.height != b.height || a.battle != b.battle ||
      a.numberOutlined != b.numberOutlined || a.xpCount != b.xpCount || a.tint != b.tint)
    return false
  foreach (name in staticOverlays) {
    let x = a[name]
    let y = b[name]
    if (x?.picture != y?.picture || x?.width != y?.width || x?.height != y?.height)
      return false
  }
  return true
}

function sameCoordinates(a, b) {
  if (a.len() != b.len())
    return false
  foreach (i, value in a)
    if (value != b[i])
      return false
  return true
}

function sameLayout(a, b) {
  if (a.entries.len() != b.entries.len() || a.groups.len() != b.groups.len() ||
      a.width != b.width || a.cardWidth != b.cardWidth || a.cardHeight != b.cardHeight ||
      a.visibleRows != b.visibleRows || a.maxRow != b.maxRow)
    return false
  foreach (i, entry in a.entries) {
    let other = b.entries[i]
    if (entry.id != other.id || entry.portrait != other.portrait || !sameStaticFace(entry.face, other.face) ||
        entry.group != other.group || entry.visible != other.visible || !sameCoordinates(entry.rect, other.rect))
      return false
  }
  foreach (i, group in a.groups) {
    let other = b.groups[i]
    if (group.id != other.id || group.anchorId != other.anchorId || group.visible != other.visible ||
        group.tabPicture != other.tabPicture || group.horizontalEdge != other.horizontalEdge ||
        group.verticalEdge != other.verticalEdge || !sameCoordinates(group.tab, other.tab) ||
        !sameCoordinates(group.bounds, other.bounds))
      return false
  }
  return true
}

// The HD battle rack's grid: its art has twenty card slots a row, two rows.
const BATTLE_COLUMNS = 20

function clearStateTip() {
  if (stateTip.text != "")
    hud.tooltipRefresh("", stateTip.text)
  stateTip.id = null
  stateTip.text = ""
}

function refreshStateTip() {
  if (stateTip.id == null)
    return
  let entry = liveEntries?[stateTip.id]
  let tip = entry?.visible && entry.face.state != null ? entry.face.stateText : ""
  if (tip != stateTip.text && hud.tooltipRefresh(tip, stateTip.text))
    stateTip.text = tip
}

// The rack's stamps (cardManager.rackStamp) at the last read. A frame where neither moved reads nothing: a full
// snapshot builds every card's face and the layout, so it is taken only when the layout stamp moves.
local lastStamp = null

// Only the face fields that change from frame to frame in a battle, written into the faces the cards' RtPropUpdate
// closures read through liveEntries.
function syncLive(cards) {
  foreach (id, fields in cards.rackLive()) {
    let face = liveEntries?[id]?.face
    if (face != null)
      face.__update(fields)
  }
}

function syncRack() {
  let cards = cardManager()
  let stamp = cards?.rackStamp(BATTLE_COLUMNS)
  if (stamp != null && lastStamp != null && stamp.layout == lastStamp.layout) {
    if (stamp.live != lastStamp.live) {
      syncLive(cards)
      refreshStateTip()
    }
    lastStamp = stamp
    return
  }
  // No rack now and none at the last read: nothing to clear.
  if (stamp == null && lastStamp == null && liveRack == null)
    return
  lastStamp = stamp
  let snapshot = stamp != null ? cards.rackSnapshot(BATTLE_COLUMNS) : null
  let entries = {}
  let groups = {}
  foreach (entry in snapshot?.entries ?? [])
    entries[entry.id] <- entry
  foreach (group in snapshot?.groups ?? [])
    groups[group.id] <- group
  liveRack = snapshot
  liveEntries = entries
  liveGroups = groups
  refreshStateTip()
  let next = snapshot ?? emptyRack
  if (!sameLayout(rack.get(), next))
    rack.set(next)
}

let SelectMode = @() ::Enum.SelectMode
let lastClicked = { battle = null, campaign = null }

// A drop on a campaign card, as the native card does it (UI_UNIT_CARD::on_dragndrop): every dragged unit, that is
// the selection, folds into the target where the engine allows it (Unit.canMergeWith: same type, no named general,
// target below full strength). Only the player's own cards take a drop, and none when the target is dragged itself.
// True when every dragged unit merged; otherwise the caller reorders what is left, as the native stop_dragging does.
function mergeSelectionInto(target) {
  if (target.isSelected || (target.army?.faction?.isPlayerControlled ?? 0) == 0)
    return false
  let cards = cardManager()
  let donors = []
  for (local i = 0; i < cards.selectedUnitCount; ++i) {
    let u = cards.selectedUnit(i)
    if (u != null)
      donors.append(u)
  }
  local all = donors.len() > 0
  foreach (donor in donors) {
    // A merged donor may be gone afterwards: read nothing off it after mergeWith.
    if (!target.canMergeWith(donor) || !target.mergeWith(donor))
      all = false
  }
  return all
}

// The card under the cursor at a drop, as native picks its target (UI_ELEMENT::is_drop_over). daRg hands the drop
// to a card the moving one covers, which can be a neighbour, so step from that card (`index`, its rect in evt) to the
// one the cursor is on: the rack is a grid of equal cards, perRow wide, with no gaps. Returns { unit, l, r } (the
// card's left and right edge on screen) or null when the cursor is on no card.
function cardUnderCursor(index, perRow, evt) {
  let rect = evt?.targetRect
  if (rect == null || rect.r <= rect.l || rect.b <= rect.t)
    return null
  let w = rect.r - rect.l
  let dx = floor((evt.screenX - rect.l) / w).tointeger()
  let dy = floor((evt.screenY - rect.t) / (rect.b - rect.t)).tointeger()
  let col = index % perRow + dx
  let row = index / perRow + dy
  let at = row * perRow + col
  let cards = rack.get().entries
  if (col < 0 || col >= perRow || row < 0 || at >= cards.len())
    return null
  return { unit = cards[at].unit, l = rect.l + dx * w, r = rect.r + dx * w }
}

function clickCard(entry, campaign, evt) {
  let modes = SelectMode()
  let screen = campaign ? "campaign" : "battle"
  let entries = rack.get().entries
  if (evt?.shiftKey && lastClicked[screen] != null) {
    let anchor = entries.findindex(@(card) card.id == lastClicked[screen])
    let at = entries.findindex(@(card) card.id == entry.id)
    if (anchor != null && at != null) {
      for (local i = min(anchor, at); i <= max(anchor, at); ++i)
        entries[i].unit.select(modes.add)
      return
    }
  }
  entry.unit.select(evt?.ctrlKey ? modes.toggle : modes.replace)
  lastClicked[screen] = entry.id
}

function beginBattleDrag(data) {
  let snapshot = liveRack
  if (snapshot == null || liveEntries?[data.id] == null)
    return
  if (!data.unit.isSelected && !data.unit.select(SelectMode().replace))
    return
  let dragged = []
  foreach (entry in snapshot.entries)
    if (entry.unit.isSelected)
      dragged.append(entry.unit)
  activeBattleDrag = { id = data.id, unit = data.unit, dragged }
  battleDragging.set(true)
}

// Use the same scale for the card positions, group art and the release coordinates.
function battleScale(layout, cardW, cardH) {
  return [
    min(cardW.tofloat() / max(1, layout.cardWidth), 1280.0 / max(1, layout.width))
    cardH.tofloat() / max(1, layout.cardHeight)
  ]
}

function dropBattleRack(data, evt, origin, pixelScale, cardW, cardH) {
  let drag = activeBattleDrag
  if (drag == null || data?.id != drag.id) {
    println($"script: rack drop ignored, no drag start recorded for card {data?.id}")
    return
  }
  activeBattleDrag = null
  battleDragging.set(false)
  if (evt.button != 0)
    return
  let scale = battleScale(rack.get(), cardW, cardH)
  // Placed on the rack as the engine lays it out at the release (the cells stay where they were).
  cardManager().dropRackSelection(drag.unit, drag.dragged,
    (evt.screenX - origin[0]) / (pixelScale * scale[0]),
    (evt.screenY - origin[1]) / (pixelScale * scale[1]))
}

// The native card's overlay positions (ui/card_offset_defines.h), in its own pixels. On the campaign map
// the upgrades and chevrons sit `nudge` higher, and the number is at the top; in battle it is lower.
const NUMBER_X = 2
// Battle (initialise_overlays_battle): the number sits under the 15px state strip.
const BATTLE_NUMBER_X = 4
const BATTLE_NUMBER_Y = 16
const GENERAL_X = 1
const GENERAL_Y = 11
const ARMOUR_X = 2
const ARMOUR_Y = 53
const WEAPON_X = 1
const WEAPON_Y = 42
const XP_X = 2
const XP_Y = 24
const XP_STEP = 5
const CRUSADE_X = 32
const CRUSADE_Y = 0
// Medieval II battle: the men off their horses / a merged unit - the old Dismount / Merge icons in the top right
// corner, as the native card draws its badge; both: the merged one left of the other
const BADGE = 22
const BADGE_MARGIN = 2

// Battle: one column down the left so nothing overlaps - the number under the state strip, then the general's star, then the
// chevrons; the weapon and armour upgrades sit at the bottom left. In the card's own units.
const BATTLE_NUMBER_H = 12
const BATTLE_MARGIN = 2
const STAR_SLOT_H = 12 // kept free without a star, so chevrons line up across cards

function battleColumn(face, sprite) {
  local y = BATTLE_NUMBER_Y + BATTLE_NUMBER_H
  let out = []
  if (face.general != null)
    out.append(sprite(face.general, GENERAL_X, y))
  y += STAR_SLOT_H
  for (local i = 0; i < face.xpCount; ++i)
    out.append(sprite(face.xp, XP_X, y + i * XP_STEP))
  local bottom = face.height - BATTLE_MARGIN
  if (face.armour != null) {
    bottom -= face.armour.height
    out.append(sprite(face.armour, ARMOUR_X, bottom))
  }
  if (face.weapon != null) {
    bottom -= face.weapon.height
    out.append(sprite(face.weapon, WEAPON_X, bottom))
  }
  out.append(sprite(face?.crusade, CRUSADE_X, CRUSADE_Y))
  local badgeX = face.width - BADGE - BADGE_MARGIN
  foreach (badge in [face?.onFootBadge, face?.mergedBadge]) {
    if (badge == null)
      continue
    out.append(sprite({ picture = badge.picture, width = BADGE, height = BADGE }, badgeX, BADGE_MARGIN))
    badgeX -= BADGE + BADGE_MARGIN
  }
  return out
}

// The face's overlays, scaled from the native card onto this one (cardW x cardH, 1080p pixels).
function overlays(face, cardW, cardH, campaign) {
  if (face == null || face.width <= 0 || face.height <= 0)
    return []
  let sx = cardW.tofloat() / face.width
  let sy = cardH.tofloat() / face.height
  let nudge = campaign ? 8 : 0
  let sprite = @(s, x, y) s == null ? null : {
    rendObj = ROBJ_IMAGE
    image = Picture(s.picture)
    pos = [px(x * sx), px(y * sy)]
    size = [px(s.width * sx), px(s.height * sy)]
  }
  if (face.typeUnknown != null) {
    let s = face.typeUnknown
    return [sprite({ picture = s.picture, width = face.width / 2, height = face.height / 2 }, face.width / 4, face.height / 4)]
  }
  if (face.numberUnknown != null)
    return [sprite(face.numberUnknown, 0, 0)]
  if (!campaign)
    return battleColumn(face, sprite)
  let out = [
    sprite(face.general, GENERAL_X, GENERAL_Y)
    sprite(face.armour, ARMOUR_X, ARMOUR_Y - nudge)
    sprite(face.weapon, WEAPON_X, WEAPON_Y - nudge)
    sprite(face?.crusade, CRUSADE_X, CRUSADE_Y - nudge)
  ]
  for (local i = 0; i < face.xpCount; ++i)
    out.append(sprite(face.xp, XP_X, XP_Y - nudge + i * XP_STEP))
  return out
}

// Battle only, and they change every frame: the unit's state (they take turns; a reload greys the icon and
// fills it back from the bottom), walking or running, and the ammo bar. Read off the card live, never rebuilt.
const MOVEMENT_X = 18
const MOVEMENT_Y = 1
const AMMO_W = 31
const AMMO_H = 4

let pictures = {}
function pictureOf(name) {
  if (!(name in pictures))
    pictures[name] <- Picture(name)
  return pictures[name]
}

function liveOverlays(id, live, face, cardW, cardH, portraitBottom, hoverCard) {
  let sx = cardW.tofloat() / face.width
  let sy = cardH.tofloat() / face.height
  let hidden = { opacity = 0.0 }
  let origin = [0, 0]
  let hiddenState = { isHidden = true, opacity = 0.0, size = origin }
  let movementPos = [px(MOVEMENT_X * sx), px(MOVEMENT_Y * sy)]
  // RtPropUpdate compares arrays by identity, so reuse the geometry while it stays the same.
  let spriteSizes = {}
  let sprite = function(s, pos, extra = {}) {
    if (s == null)
      return hidden
    let key = $"{s.width}x{s.height}"
    if (!(key in spriteSizes))
      spriteSizes[key] <- [px(s.width * sx), px(s.height * sy)]
    return {
      opacity = 1.0
      image = pictureOf(s.picture)
      pos
      size = spriteSizes[key]
    }.__update(extra)
  }
  let reloading = @(f) f?.state != null && f.stateFill >= 0
  local clipPos = origin
  local clipSize = origin
  let ammoFillH = px(AMMO_H - 2)
  local ammoWidth = -1
  local ammoSize = [0, ammoFillH]
  return [
    // The hover target is the same element that draws the complete state sprite, even during reload.
    {
      rendObj = ROBJ_IMAGE
      opacity = 0.0
      size = origin
      isHidden = true
      behavior = [Behaviors.TrackMouse, Behaviors.RtPropUpdate]
      onHover = function(on) {
        // daRg sends onHover to the topmost target, so the icon also forwards the card hover.
        hoverCard(on)
        if (on) {
          stateTip.id = id
          stateTip.text = live()?.stateText ?? ""
          hud.tooltip(stateTip.text)
        }
        else if (stateTip.id == id)
          clearStateTip()
      }
      rtRecalcLayout = true
      update = function() {
        let f = live()
        return f?.state == null ? hiddenState
          : sprite(f.state, origin, { isHidden = false, color = reloading(f) ? 0xFF5A5A5A : 0xFFFFFFFF })
      }
    }
    // ...and the reload's progress, the icon in colour rising from the bottom
    {
      clipChildren = true
      behavior = Behaviors.RtPropUpdate
      rtRecalcLayout = true
      update = function() {
        let f = live()
        if (!reloading(f))
          return { size = origin }
        let s = f.state
        let h = s.height * min(1.0, f.stateFill)
        // One rounded bottom for the box and the icon in it: rounding the top and the height apart moves the
        // bottom by a pixel as the fill rises, and the bottom-aligned icon shakes with it.
        let bottom = px(s.height * sy)
        let y = px((s.height - h) * sy)
        let w = px(s.width * sx)
        let height = bottom - y
        if (clipPos[1] != y)
          clipPos = [0, y]
        if (clipSize[0] != w || clipSize[1] != height)
          clipSize = [w, height]
        return { pos = clipPos, size = clipSize }
      }
      children = {
        rendObj = ROBJ_IMAGE
        opacity = 0.0
        vplace = ALIGN_BOTTOM
        behavior = Behaviors.RtPropUpdate
        rtRecalcLayout = true
        update = function() {
          let f = live()
          return reloading(f) ? sprite(f.state, origin) : hidden
        }
      }
    }
    {
      rendObj = ROBJ_IMAGE
      opacity = 0.0
      behavior = Behaviors.RtPropUpdate
      rtRecalcLayout = true
      update = @() sprite(live()?.movement, movementPos)
    }
    {
      rendObj = ROBJ_SOLID
      color = 0xFFAEA69B
      // The trough is centred near the bottom of the HD portrait, below the state strip.
      pos = [px((cardW - AMMO_W) / 2.0), px(portraitBottom - BATTLE_MARGIN - AMMO_H)]
      size = [px(AMMO_W), px(AMMO_H)]
      clipChildren = true
      opacity = 0.0
      behavior = Behaviors.RtPropUpdate
      update = @() { opacity = (live()?.ammo ?? -1) >= 0 ? 1.0 : 0.0 }
      children = {
        rendObj = ROBJ_SOLID
        pos = [px(1), px(1)]
        size = ammoSize
        behavior = Behaviors.RtPropUpdate
        rtRecalcLayout = true
        update = function() {
          // Native rounds to fill pixels before scaling the card to the screen.
          let f = live()
          let width = px(max(0, floor(0.29 * (f?.ammo ?? 0) + 0.5)))
          if (width != ammoWidth) {
            ammoWidth = width
            ammoSize = [width, ammoFillH]
          }
          return { size = ammoSize, color = f?.ammoSecondary ? 0xFF32C800 : 0xFF0032C8 }
        }
      }
    }
  ]
}

// cardW/cardH in 1080p pixels; `backing` is the empty-slot art. `campaign` picks the native card's
// campaign layout over its battle one. `belowStrip` puts the portrait where the native battle card has it:
// full width, under the 15px strip its state icons use.
const STRIP_H = 15
const PORTRAIT_ASPECT = 0.75 // unit card portraits are 3:4

function card(entry, index, perRow, cardW, cardH, backing, campaign, belowStrip, geometry = {}) {
  let unit = entry.unit
  let face = entry.face
  let liveEntry = @() liveEntries?[entry.id]
  let liveFace = @() liveEntry()?.face
  let hoverBattleCard = @(on) cardManager()?.rackHoverFor(unit, on)
  let sy = face != null && face.height > 0 ? cardH.tofloat() / face.height : 1.0
  let portraitTop = STRIP_H * sy
  let portraitH = min(cardW / PORTRAIT_ASPECT, cardH - portraitTop)
  let portraitBottom = belowStrip ? portraitTop + portraitH : cardH
  // Read by the frame below every frame, so a hover must not rebuild the card.
  local hoverState = 0
  return {
    size = [px(cardW), px(cardH)]
    behavior = Behaviors.DragAndDrop
    transform = {}
    dropData = { unit, id = entry.id, battle = !campaign }
    onDragMode = function(on, data) {
      if (campaign) {
        if (on && !unit.isSelected)
          unit.select(SelectMode().replace)
      }
      else if (on)
        beginBattleDrag(data)
      else {
        battleDragging.set(false)
        if (activeBattleDrag?.id == data.id)
          activeBattleDrag = null
      }
    }
    // Campaign retains its grid hit test, merge first, then reorders any remaining donors.
    onDrop = campaign ? function(data, evt) {
      if (data?.unit == null)
        return
      let hit = cardUnderCursor(index, perRow, evt)
      let target = hit?.unit ?? unit
      if (target.id == data.unit.id)
        return
      if (hit != null && mergeSelectionInto(target))
        return
      let r = hit ?? evt?.targetRect
      cardManager().moveSelectionToUnit(target, r == null || evt.screenX < (r.l + r.r) / 2)
    } : null
    key = entry.id
    onElemState = function(sf) { hoverState = sf }
    // A right click opens the unit details, as on the native card.
    onClick = @(evt) (evt?.button ?? 0) == 1 ? cardManager().rackInfoFor(unit) : clickCard(entry, campaign, evt)
    onDoubleClick = function(evt) {
      if (campaign) {
        unit.selectSameType()
        return
      }
      if ((evt?.button ?? 0) != 0)
        return
      let phase = battleApi.current()?.phase ?? 0
      // Native allows same-type selection from deployment through the finish countdown.
      if (evt?.ctrlKey && phase >= 3 && phase <= 8)
        unit.selectSameType()
      else
        unit.zoomTo()
    }
    onHover = campaign ? @(on) hud.tooltip(on ? (cardManager().rackTooltipFor(unit) ?? "") : "") : hoverBattleCard
    children = [
      backing == null ? null : {
        rendObj = ROBJ_IMAGE
        image = Picture(backing)
        size = flex()
        color = (face?.tint ?? 0) != 0 ? face.tint : 0xFFFFFFFF
      }
      face?.typeUnknown != null ? null : belowStrip ? {
        rendObj = ROBJ_IMAGE
        image = Picture(entry.portrait)
        pos = [0, px(portraitTop)]
        size = [px(cardW), px(portraitH)]
        keepAspect = KEEP_ASPECT_FIT
      } : {
        rendObj = ROBJ_IMAGE
        image = Picture(entry.portrait)
        size = flex()
        margin = px(3)
        keepAspect = KEEP_ASPECT_FIT
      }
      // Selection and hover: there are no sprites for these, by design.
      {
        rendObj = ROBJ_FRAME
        size = flex()
        borderWidth = px(2)
        color = 0
        behavior = Behaviors.RtPropUpdate
        update = function() {
          let current = liveEntry()
          let selected = campaign ? unit.isSelected : current?.selected &&
            !(current.group != null && liveGroups?[current.group]?.selected)
          return { color = selected ? 0xFFE8C860 : (hoverState & S_HOVER) ? 0xA0FFFFFF : 0 }
        }
      }
    ].extend(overlays(face, cardW, cardH, campaign))
     .extend(!campaign && (face?.battle ?? false) && face.width > 0 && face.height > 0
       ? liveOverlays(entry.id, liveFace, face, cardW, cardH, portraitBottom, hoverBattleCard) : [])
     .append(
      // The native card's own number, read live: its men (a merged battalion's total), red while taking losses in
      // battle and blinking while taking them fast. Always present, so a card whose face changes keeps its number.
      text("", {
        pos = campaign ? [px(NUMBER_X * cardW.tofloat() / max(1, face?.width ?? 1)), 0]
          : [px(BATTLE_NUMBER_X * cardW.tofloat() / max(1, face?.width ?? 1)), px(BATTLE_NUMBER_Y * sy)]
        // A fixed box: a rebuild measures it with the "" above and an update does not lay it out again.
        size = [px(cardW), px(14 * sy)]
        fontSize = px(12 * sy)
        color = 0xFF000000
        fontFx = (face?.numberOutlined ?? false) ? FFT_GLOW : FFT_NONE
        fontFxColor = 0xFFCBC0BD
        behavior = Behaviors.RtPropUpdate
        update = function() {
          let f = liveFace()
          if (!(f?.numberShown ?? false))
            return { text = "" }
          let n = f?.number
          return { text = n == null ? "" : $"{n}", color = f?.numberColour ?? 0xFF000000, opacity = (f?.numberBlinkOn ?? true) ? 1.0 : 0.0 }
        }
      })
    )
  }.__update(geometry)
}

// perRow slots wide, wrapping onto a second row.
function rackView(x, y, cardW, cardH, backing, perRow, campaign = false, belowStrip = false) {
  return @() {
    watch = rack
    pos = [px(x), px(y)]
    flow = FLOW_VERTICAL
    children = [0, 1].map(function(row) {
      let first = row * perRow
      let cards = rack.get().entries
      return {
        flow = FLOW_HORIZONTAL
        children = cards.slice(min(first, cards.len()), min(first + perRow, cards.len()))
          .map(@(entry, i) card(entry, first + i, perRow, cardW, cardH, backing, campaign, belowStrip))
      }
    })
  }
}

function scaledRect(rect, scale) {
  let x = px(rect[0] * scale[0])
  let y = px(rect[1] * scale[1])
  return {
    pos = [x, y]
    size = [px((rect[0] + rect[2]) * scale[0]) - x, px((rect[1] + rect[3]) * scale[1]) - y]
  }
}

function romanNumeral(n) {
  local out = ""
  foreach (pair in [[10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]]) {
    while (n >= pair[0]) {
      out = $"{out}{pair[1]}"
      n -= pair[0]
    }
  }
  return out
}

// One frame round the cells the group's cards take (so an odd group keeps its notch), each edge drawn inside its
// cell: two groups side by side never draw over each other.
// style (art.nut rack.groupFrame): width = the frame line in 1080p pixels; line / tab = [unselected, selected]
// colours of the frame (drawn solid) and the tab's tint; roman = the tab numbers in Roman numerals. An AI-automated
// group keeps its native colours.
function rackGroup(group, members, scale, style) {
  let cells = {}
  foreach (m in members)
    cells[m.row * 1000 + m.col] <- true
  let has = @(row, col) cells?[row * 1000 + col] ?? false
  let thickness = max(1, px(style?.width ?? 2))
  let live = @() liveGroups?[group.id]
  let picked = function(pair, native) {
    let g = live()
    return pair != null && !(g?.automated ?? false) ? pair[(g?.selected ?? false) ? 1 : 0] : native
  }
  let solid = style?.line != null
  let edge = @(x, y, w, h, art) {
    rendObj = !solid && art != "" ? ROBJ_IMAGE : ROBJ_SOLID
    image = !solid && art != "" ? pictureOf(art) : null
    pos = [x, y]
    size = [w, h]
    behavior = Behaviors.RtPropUpdate
    update = @() { color = picked(style?.line, live()?.colour ?? 0) }
  }
  let frame = []
  foreach (m in members) {
    let r = scaledRect(m.rect, scale)
    let x = r.pos[0]
    let y = r.pos[1]
    let w = r.size[0]
    let h = r.size[1]
    if (!has(m.row - 1, m.col))
      frame.append(edge(x, y, w, thickness, group.horizontalEdge))
    if (!has(m.row + 1, m.col))
      frame.append(edge(x, y + h - thickness, w, thickness, group.horizontalEdge))
    if (!has(m.row, m.col - 1))
      frame.append(edge(x, y, thickness, h, group.verticalEdge))
    if (!has(m.row, m.col + 1))
      frame.append(edge(x + w - thickness, y, thickness, h, group.verticalEdge))
  }
  // The tab stands on the group's leftmost top-row card (native: top right). Two groups never share a top-row cell,
  // so the tabs can't cover each other where an odd group butts the next one.
  let tab = scaledRect(group.tab, scale)
  local topRow = null
  local tabX = null
  foreach (m in members) {
    if (topRow == null || m.row < topRow || (m.row == topRow && m.col < tabX.col)) {
      topRow = m.row
      tabX = m
    }
  }
  if (tabX != null)
    tab.pos = [scaledRect(tabX.rect, scale).pos[0], tab.pos[1]]
  let label = (style?.roman ?? false) ? romanNumeral(group.id + 1) : $"{group.id + 1}"
  let art = group.tabPicture
  return {
    key = group.id
    size = flex()
    children = [
      { size = flex(), children = frame }
      {
        rendObj = art != "" ? ROBJ_IMAGE : ROBJ_SOLID
        image = art != "" ? pictureOf(art) : null
        pos = tab.pos
        size = tab.size
        behavior = [Behaviors.Button, Behaviors.RtPropUpdate]
        update = @() { color = picked(style?.tab, live()?.tabColour ?? 0) }
        onClick = function(evt) {
          if ((evt?.button ?? 0) != 0 || live()?.anchorId != group.anchorId)
            return
          let cards = cardManager()
          if (cards.rackFaceFor(group.anchor)?.group == group.id)
            cards.selectRackGroup(group.anchor, evt?.ctrlKey ?? false, evt?.shiftKey ?? false)
        }
        children = text(label, {
          size = flex()
          halign = ALIGN_CENTER
          valign = ALIGN_CENTER
          // (a long Roman numeral, e.g. XVIII, shrinks to stay inside the tab)
          fontSize = max(1, min(px(14), tab.size[1]) * min(1.0, 3.5 / max(1, label.len())))
        })
      }
    ]
  }
}

function battleRackView(x, y, cardW, cardH, backing, belowStrip, groupStyle = null) {
  return function() {
    let layout = rack.get()
    let scale = battleScale(layout, cardW, cardH)
    let cards = layout.entries.filter(@(entry) entry.visible)
    let groups = layout.groups.filter(@(group) group.visible)
    return {
      watch = rack
      pos = [px(x), px(y)]
      size = [px(1280), px(cardH * 2)]
      onDetach = function() {
        cardManager()?.rackHoverFor(null, false)
        clearStateTip()
      }
      behavior = layout.maxRow > 0 ? Behaviors.TrackMouse : null
      onMouseWheel = function(evt) {
        if (activeBattleDrag == null && liveRack != null)
          cardManager().rackScrollTo(liveRack.firstRow - evt.button)
      }
      children = [
        {
          size = flex()
          children = cards.map(@(entry) card(entry, 0, 0, entry.rect[2] * scale[0], entry.rect[3] * scale[1],
            backing, false, belowStrip, scaledRect(entry.rect, scale)))
        }
        {
          size = flex()
          children = groups.map(@(group) rackGroup(group, cards.filter(@(entry) entry.group == group.id), scale, groupStyle))
        }
      ]
    }
  }
}

return { rack, syncRack, rackView, battleRackView, dropBattleRack, battleDragging }
