// The only per-port UI script: the port's art and geometry tables.
// All numbers are 1080p pixels, measured from each panel's own top-left corner.

const B = "ui_hd/battle/"
const C = "ui_hd/campaign/"

let battle = {
  leftArt = $"{B}L-bottomUI.png", left = { h = 255 }
  middleArt = $"{B}M-bottomUI.png", middle = { h = 224 }
  rightArt = $"{B}R-bottomUI.png", right = { h = 246 }
  // 20 slots of 64 x 107 are baked into the rack art; the portrait sits under the 15px state strip, as native.
  // groupFrame: the group frame's line (1080p px); line / tab = [unselected, selected]: silver, dark when unselected
  rackArt = $"{B}unitcardsUI.png", rack = { h = 214, cardW = 64, portraitBelowStrip = true, groupFrame = { width = 3, line = [0xFF6E747C, 0xFFE6EAF0], tab = [0xFF7C7C7C, 0xFFFFFFFF] } }
  cardArt = null // the rack art has the slots baked in

  overflowArt = [$"{B}L-overflow.png", $"{B}R-overflow.png"], overflow = { w = 182, h = 340 }

  radar = { x = 26, y = 42, w = 192, h = 212 }

  powerArt = $"{B}M2EX_powerbar.png", power = { x = 126, y = 3, w = 75, h = 15 }
  pauseArt = $"{B}M2EX_pausebutton.png", playArt = $"{B}M2EX_playbutton.png", pause = { x = 237, y = 161, w = 41, h = 41 }
  clockArt = $"{B}M2EX_hourglass.png", clock = { x = 235, y = 86, w = 44, h = 44 }
  timerFace = { x = 241, y = 91, w = 32, h = 34 }
  clockText = { x = 235, y = 132, w = 44, h = 17 }
  slowArt = $"{B}M2EX_timeslow.png", slow = { x = 228, y = 217, w = 20, h = 31 }
  fastArt = $"{B}M2EX_timespeed.png", fast = { x = 268, y = 217, w = 20, h = 31 }
  speedText = { x = 246, y = 217, w = 24, h = 31, fontSize = 10 } // between the two
  zoomInArt = $"{B}M2EX_zoomin.png", zoomIn = { x = 21, y = 15, w = 24 }
  zoomOutArt = $"{B}M2EX_zoomout.png", zoomOut = { x = 60, y = 15, w = 24 }

  radialArt = $"{B}M2EX_radialbutton.png", radialTint = 0xFF8A8474, radialHover = 0xFFB8B2A0
  centreArt = $"{B}M2EX_charbutton.png"
  hoopArt = $"{B}M2EX_hoopoverlay.png"
  iconScale = 0.9 // native icons, relative to the disc under them
  // Fitted to the engraved rings in the art: centre (129,134), the middle ring 81 across. The outer rings are 55
  // but interlock (centres 51 apart), so the discs stay inside them at 50 and do not overlap.
  wheel = { x = 129, y = 134, radius = 66.5, ringSize = 50, centreSize = 81, crestSize = 56, hoopSize = 182, iconScale = 1.0 }

  groupArt = $"{B}M2EX_groupbutton.png", groups = { x = 273, size = 40, ys = [75, 137, 200], iconScale = 1.1 } // icons fill the frames
  // The selection's hero abilities, on a shelf standing on the right panel (hidden with nothing to show): Merge / Split
  // squares at the left, then one ring per ability. y is from the row's top; the shelf's top face is at shelfY.
  abilityLedgeArt = $"{B}M2EX_abilityledge.png", abilitySlotArt = $"{B}M2EX_abilityslot.png"
  abilityRow = { h = 64, shelfY = 32, shelfH = 32, x = 10, square = 32, ring = 36, disc = 30, gap = 2, groupGap = 10, max = 6, iconScale = 0.9 }
}

let campaign = {
  leftArt = $"{C}REX-LBottom-StratUI.png", left = { h = 240 }
  middleArt = $"{C}REX-MBottom-StratUI.png", middle = { h = 213 }
  rightArt = $"{C}REX-RBottom-StratUI.png", right = { h = 240 }
  cardArt = $"{C}REX-StratUnitCard.png"
  tabArt = $"{C}REX-MBottom-StratButton.png"
  zoomArt = $"{C}REX-LBottom-StratBTN.png"
  overflowArt = [$"{C}L-overflow.png", $"{C}R-overflow.png"], overflow = { w = 35, h = 240 }

  // The panel's opening, below the frieze.
  radar = { x = 0, y = 48, w = 295, h = 192 }
  zoom = { x = 20, y = 4, w = 92, h = 40 }
  date = { x = 113, y = 6, w = 82, h = 36 } // the season icon and the date, on the frieze between the zoom and missions

  tabs = { x = 406, y = 0, w = 118, h = 32, step = 118 }
  rack = { x = 10, y = 44, w = 63, h = 84 } // fills the marble below the tab rail: 20 across, two rows
  // The native building and agent cards on the same marble, as tall as a unit card so two rows fit: buildings keep
  // their 4:3 picture, agent portraits stay square.
  buildingCards = { x = 10, y = 44, w = 112, h = 84, gap = 2, columns = 11 }
  agentCards = { x = 10, y = 44, w = 84, h = 84, gap = 2, columns = 14 }

  // Discs on the right panel: art, then the native button on it. icon is the button rect relative to the
  // disc; the small discs go past 1 because the faction and end-turn sprites carry transparent padding.
  discBigArt = $"{C}REX-disc-big.png", discSmallArt = $"{C}REX-disc-small.png"
  iconScale = 0.78 // the frieze buttons
  discs = [
    { name = "build", big = true, x = 28, y = 34, size = 100, icon = 1.15 }
    { name = "train", big = true, x = 28, y = 137, size = 100, icon = 1.15 }
    { name = "faction", big = false, x = 136, y = 160, size = 73, icon = 1.3 }
    { name = "endTurn", big = false, x = 244, y = 160, size = 73, icon = 1.3 }
  ]
  leftButtons = [
    { name = "missions", x = 198, y = 2, size = 42, icon = 1.15 }
    { name = "finance", x = 244, y = 2, size = 42, icon = 1.15 }
  ]

  // The recess right of the swan: selection, its arrows and movement bar, and the treasury.
  name = { x = 172, y = 34, w = 124, h = 28 } // clear of the swan's chain, up to the column
  prevArt = $"{C}REX-arrow-prev.png", prev = { x = 200, y = 64, w = 17, h = 33 }
  nextArt = $"{C}REX-arrow-next.png", next = { x = 262, y = 64, w = 17, h = 33 }
  treasury = { x = 190, y = 100, w = 96, rowH = 20 } // the coin and treasury, next turn's change centred under it
  barBackArt = $"{C}REX-bar-back.png", barFillArt = $"{C}REX-bar-fill.png", bar = { x = 285, y = 85, w = 13, h = 65 }
}

return { battle, campaign }
