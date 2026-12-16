let { px,button, Behaviors, Watched } = require("ui.lib")
let { min, max, floor, ceil, clamp, sqrt,abs } = require("math")
let { Fonts, Color, Picture, flex, sw, sh, pw, ph, calc_str_box, fontH } = require("daRg")


//let log = require("modules/LabelsRedone/debug_overlay")
local nr =0
local nr2 =0
local dataBuiltThisFrame = false
local widthCalculatedThisFrame = false
local settLabelWidthCache = {}
local charLabelWidthCache = {}
local factionColorCache = {}
local settData = {}
local charData = {}
local needFullDataRebuild = true

local generalOnly = false

// ---- DLVA build settings (Deus Lo Vult: Ascendance, 1180) ----
// The DLVA map carries well over a thousand settlements and most of the known world starts revealed, so far
// zooms get crowded. cam.zoom runs from 0 (fully out) to 1 (fully in); see camZoomAndTilt().
local dlva = {
  // Below this zoom, character labels show only for the player's own faction and the hovered tile.
  charLabelMinZoom = 0.30
  // Below this zoom, settlement labels show only the player's own, faction capitals and the hovered one.
  settLabelMinZoom = 0.12
  // Many DLVA factions have white, cream, yellow or bright green primary colours, which washed out the
  // light label text. The label fill keeps its hue but its brightness (0.299R+0.587G+0.114B) is capped
  // here. null keeps the original colours.
  fillMaxBrightness = 150
}
local function isCapitalSafe(s) {
  try { return s.isCapital == true } catch (e) { return false }
}
local showOnTileHover = true
local topRowPad = {
	sett = [px(15), px(20)],
	char = [px(0), px(10)]
}
local bottomRowPad = {
	sett = [px(0), px(20)],
	char = [px(0), px(10)]
}

local ownFactionNameColor = Color(250, 245, 187)
local diplomaticColor = {
	[0] = Color(205, 250, 205), //allay
	[100] = Color(245, 245, 255), //suspicious
	[200] = Color(245, 248, 232), //neutral
	[400] = Color(255, 230, 230), //hostile
	[600] = Color(255, 220, 220), //at war
}
local animDuration = 0.1
local animHideFrames = 5 

local function labelAnim(l) {
  if (l.justAppeared || !l.visible.get()){
    local e = l.justAppeared? OutCubic: InCubic
    local from = l.justAppeared? { t = [0,px(10)], o = 0, s = 0.8 }: { t = [0,0], o = 1, s = 1 }
    local to = l.justAppeared? { t = [0,0], o = 1, s = 1 }: {t = [0,px(-10)], o = 0, s = 0.8 }
  
    local out = [
      { prop = AnimProp.translate, duration = animDuration, play = true,  easing = e, from = from.t, to = to.t },
      { prop = AnimProp.opacity, duration = animDuration, play = true, easing = e, from = from.o, to = to.o },
      { prop = AnimProp.scale, duration = animDuration, play = true, easing = e, from = from.s, to = to.s }
    ]
  
    return out
  }
    return null
}

local indicator = {
		color = ownFactionNameColor,
		font = Fonts["DongleBoldNoMargin"],
		size = {
      normal = px(20),
      big = px(26),
    }
		shadow = {
      color = {
        neutral = Color(0, 0, 0),
        time = Color(0, 0, 200),
        total = Color(100, 0, 180),
        good = Color(0, 70, 0),
        bad = Color(150, 0, 0),
      }
			spread = px(10),
			offset = [px(1.4), px(1.4)],
		},
	}
local style = {
  sett = {
    ind = indicator,
    zOrder = {main = 200000, text = 8, icon = 7, border = 6, bgBottom = 5, bgTop = 4,},
    color = Color(245, 248, 232),
    font = Fonts["ringbearer"],
    size = px(20),
    shadow = { color = Color(0, 0, 0, 180), spread = px(30), offset = { x = px(0), y = px(2) } },
  },
  char = {
    ind = indicator,
    zOrder = {main = 100000, text = 3, icon = 3, border = 2, bgBottom = 1, bgTop = 0,},
		color = Color(255, 245, 139),
		font = Fonts["aniron"],
		size = px(12),
		shadow = {
			color = Color(0, 0, 0, 180),
			spread = px(10),
			offset = [px(1.4), px(1.4)],
		},
	},
}
local ico = {
  size = {
    mini = {w = px(15), h = px(15) },
    [0] = { w = px(25), h = px(25) },
    [1] = { w = px(28), h = px(28) },
    [2] = { w = px(31), h = px(31) },
    [3] = { w = px(34), h = px(34) },
    [4] = { w = px(37), h = px(37) },
    [5] = { w = px(40), h = px(40) },
    [6] = { w = px(43), h = px(43) },
    [7] = { w = px(46), h = px(46) },
    [8] = { w = px(49), h = px(49) },
    [9] = { w = px(52), h = px(52) },
  },
  gap = {
    mini = px(1)
  },
  margin = {
    mini = [px(2), px(0)]
  },
}
local topGap = px(1)
local bottomGap = px(2)
local hGap = px(0)
local align = {
  under     	      = { h = ALIGN_CENTER,v = ALIGN_BOTTOM, off = [px(0), px(11)] },
  bottom     	      = { h = ALIGN_CENTER,v = ALIGN_BOTTOM, off = [px(0), bottomGap] },
  bottomLeft        = { h = ALIGN_LEFT,  v = ALIGN_BOTTOM, off = [hGap,bottomGap] },
  afterBottomRight  = { h = ALIGN_RIGHT, v = ALIGN_BOTTOM, off = [px(18), px(-2)] },
  aboveBottomRight  = { h = ALIGN_RIGHT, v = ALIGN_BOTTOM, off = [-hGap, px(-2)] },
  bottomRight       = { h = ALIGN_RIGHT, v = ALIGN_BOTTOM, off = [-hGap, bottomGap] },
  left     		      = { h = ALIGN_LEFT,  v = ALIGN_CENTER, off = [hGap,px(0)] },
  center     	      = { h = ALIGN_CENTER,v = ALIGN_CENTER, off = [px(0),px(0)] },
  right     	      = { h = ALIGN_RIGHT, v = ALIGN_CENTER, off = [-hGap, px(0)] },
  aboveTop     		  = { h = ALIGN_CENTER,v = ALIGN_TOP,    off = [px(0), px(-7)] },
  top     		      = { h = ALIGN_CENTER,v = ALIGN_TOP,    off = [px(0), topGap] },
  beforeTopLeft     = { h = ALIGN_LEFT,  v = ALIGN_TOP,    off = [px(-14),topGap] },
  topLeft           = { h = ALIGN_LEFT,  v = ALIGN_TOP,    off = [hGap,topGap] },
  topRight          = { h = ALIGN_RIGHT, v = ALIGN_TOP,    off = [-hGap, topGap] },
}
local alignOrder = [align.topLeft, align.bottomRight, align.bottomLeft, align.topRight, align.center, align.bottom, align.top, align.left, align.right ]

local factionColor = {
	fillAlpha = 230,
	fillSaturation = 160,
	fillBrightness = 120,
	borderAlpha = 230,
	borderSaturation = 60,
	borderBrightness = 110,
	unknownFill = [90, 90, 100]
	unknownBorder = [40, 40, 48]
}
local player = { factionId = null, money = 0 }

local maxStrikes = 8
local state = { down = false, strikes = 0 }
local labelFaultsSeen = {}

local hovered = { sett = null, char = null, tile = null }
local lastSortSignature = ""
local settLabel_T = {}
local charLabel_T = {}
local labelRefreshToggle = Watched(true)
local showSettLabels = Watched(true)
local showCharLabels = Watched(true)

local icon_T = []
local img_T = []
local parentSized = [pw(100), ph(100)]

local assetFolder = "data/ui_hd/LabelsRedone/"
local image = [
  "admiral", "canMove","canMoveSome","canNotMove",{
  label = [
   "topFill", "bottomFill", "character",{
    border=[
      "cityEnd", "line", "cityCenter", 
      "castleEnd", "castleLine", "castleCenter", 
      "generalRight", "generalLine", "generalLeft", 
      "agentRight", "agentLeft",
      "admiralRight", "admiralLeft",
    ]}
  ],
  status = [
    "automanaged", "games", "plague", "races", "siege", "unrest", "upgrade",{
    prosperity = ["fallingVeryLow","fallingLow","fallingMedium","staleVeryLow", "staleLow", "staleMedium","veryLow", "low", "medium", "falling", "stale"],
		tax = ["low", "normal", "high", "veryHigh"],
    construction = ["available", "construction"],
    recruitment = ["recruitment", "available",{
			recruit = ["agent", "general", "unit"]}
    ]},
  ],
  unit = ["merc","ship", "animalHandler", "monster", "siege",{
    cav = ["heavy", "light", "missile"],
    inf = ["heavy", "light", "missile", "spearmen"],
  }],
  governor = ["governor", "agent", "retinue", "retinueAgent",{
    embark = ["embark", "agent", "retinue", "retinueAgent"],
    garrison = ["garrison", "agent", "retinue", "retinueAgent"],
  }],
  general = ["general", "agent", "retinue", "retinueAgent",{
    embark = ["embark", "agent", "retinue", "retinueAgent"],
    garrison = ["garrison", "agent", "retinue", "retinueAgent"],
  }],
  captain = ["captain", "agent",{
    embark = ["embark", "agent"],
    garrison = ["garrison", "agent"],
  }],
  agent = ["agent", "embark", "garrison", "assassin", "diplomat", "heretic", "inquisitor", "merchant", "pope", "priest", "princess", "witch", "spy"],
  }]
local charType = ::Enum.CharacterType
local pic = {}

local settLabelCircle = {
	zSide = 1.4,          // wysokość kopuły od boku (w kafelkach)
	zZoomOutMult = 2.25,  // lekki zapas wysokości przy oddaleniu
	zZoomInMult = 0.95,

	radiusTop = -1.55,    // promień kopuły z lotu ptaka (w kafelkach)
	rZoomOutMult = 1.1,
	rZoomInMult = 0.9,

	pxPadOut = px(-14),   // stały margines nad miastem przy oddaleniu (chroni przed nachodzeniem ikony UI)
	pxPadIn = px(-4)      // stały margines przy maksymalnym przybliżeniu
}
local charLabelCircle = {
	zSide = -0.85,
	zZoomOutMult = 2.25,
	zZoomInMult = 0.2,

	radiusTop = 0.65,
	rZoomOutMult = 1.25,
	rZoomInMult = 0.9,

	pxPadOut = px(10),
	pxPadIn = px(2)
}
local function camZoomAndTilt() {
	local tilt = 0.5
	local zoom = 0.5

	local c = ::stratMap.viewCorners()
	if (c != null && c.len() >= 4) {
		local d01 = sqrt((c[0].x - c[1].x) * (c[0].x - c[1].x) + (c[0].y - c[1].y) * (c[0].y - c[1].y))
		local d23 = sqrt((c[2].x - c[3].x) * (c[2].x - c[3].x) + (c[2].y - c[3].y) * (c[2].y - c[3].y))

		local maxEdge = max(d01, d23)
		local minEdge = min(d01, d23)

		if (maxEdge > 0.001) {
			local ratio = minEdge / maxEdge
			tilt = clamp((ratio - 0.15) / 0.80, 0.0, 1.0)
		}

		local nearTiles = 5.15
		local farTiles = 110.22
		zoom = clamp(1.0 - (minEdge - nearTiles) / (farTiles - nearTiles), 0.0, 1.0)
	}
	return {
		tilt = tilt,
		zoom = zoom
	}
}
local screenEdgePad = px(20)

local function worldToScreenDome(wx, wy, cam, cfg) {
	local zZoomScale = cfg.zZoomOutMult + (cfg.zZoomInMult - cfg.zZoomOutMult) * cam.zoom
	local effectiveZ = cfg.zSide * (1.0 - cam.tilt) * zZoomScale

	local rZoomScale = cfg.rZoomOutMult + (cfg.rZoomInMult - cfg.rZoomOutMult) * cam.zoom
	local effectiveRadius = cfg.radiusTop * cam.tilt * rZoomScale

	local p = ::game.camera.worldToScreen(wx, wy, effectiveZ)
	if (p == null) return null

	local pixelPad = cfg.pxPadOut + (cfg.pxPadIn - cfg.pxPadOut) * cam.zoom
	local sx = p.x
	local sy = p.y + (effectiveRadius * p.scale) + pixelPad

	if (sx < screenEdgePad || sx > sw(100) - screenEdgePad
		|| sy < screenEdgePad || sy > sh(80) - screenEdgePad)
	{
		return null
	}

	return {
		x = sx,
		y = sy
	}
}

function appDesc(arr, item, key = null) {
  local val = key != null ? item[key] : item
  for (local i = 0; i < arr.len(); i++) {
    local curr = key != null ? arr[i][key] : arr[i]
    if (val > curr) {
      arr.insert(i, item)
      return
    }
  }
  arr.append(item)
}
local function round1Str(x, ommitZero = true) {
	local sign = x < 0 ? "-" : ""
	local abs10 = floor((x < 0 ? -x : x) * 10.0 + 0.5).tointeger()
	local out = (ommitZero && abs10/10 == 0)? sign: sign+(abs10 / 10)

	if(abs10 % 10 > 0)
		out +="." + (abs10 % 10)
	return out
}
local function subtract(a, b) {
	return a.map(function(v, i) {
			return v - b[i]
	})
}
local function add(a, b) {
	return a.map(function(v, i) {
			return v + b[i]
	})
}
local function appendCamel(prefix, segment) {
	if (segment == "") {
		return prefix
	}
	if (prefix == "") {
		return segment.slice(0, 1).tolower() + segment.slice(1)
	}
	return prefix + segment.slice(0, 1).toupper() + segment.slice(1)
}

local function loadPicTree(node, folderPath, keyPrefix, lastFolder) {
	local nodeType = typeof node

	if (nodeType == "string") {
		local fullPath = assetFolder + folderPath + node + ".png"
		local finalKey = (node == lastFolder) ? keyPrefix : appendCamel(keyPrefix, node)
		pic[finalKey] <- Picture(fullPath)
	} else if (nodeType == "array") {
		foreach (item in node) {
			loadPicTree(item, folderPath, keyPrefix, lastFolder)
		}
	} else if (nodeType == "table") {
		foreach (folderName, children in node) {
			local nextPath = folderPath + folderName + "/"
			local nextKey = appendCamel(keyPrefix, folderName)
			loadPicTree(children, nextPath, nextKey, folderName)
		}
	}
}

local function initPics() {
	if (pic.len() == 0) {
		loadPicTree(image, "", "", "")
	}
}

local function cleanup() {
	settData.clear()
	charData.clear()
	icon_T.clear()
	img_T.clear()
	settLabel_T.clear()
	charLabel_T.clear()
	pic.clear()
}
local function labelRefresh() {
	labelRefreshToggle.set(!labelRefreshToggle.get())
}
local globalEvents = ["FactionTurnStart", "FactionTurnEnd", "GameReloaded", "ButtonPressed"]
foreach (ev in globalEvents) {
	::events.on(ev, function (payload) {
		needFullDataRebuild = true
		labelRefresh()
	})
}

local function normalizeTexts(t) {
  if (t == null || t == "") {
    return []
  }
  local out = []
  local list = typeof t == "array" ? t : [t]

	foreach (idx, i in list) {
    if (i == null || i == "") {
      continue
    }
    if (typeof i == "table") {
      out.append({
        text = i.text.tostring(),
        a = ("align" in i) ? i.align : alignOrder[idx%alignOrder.len()]
        c = ("color" in i) ? i.color : indicator.shadow.color.neutral
        s = ("size" in i) ? i.size : indicator.size.normal
      })
    } else {
      out.append({
        text = i.tostring(),
        a = alignOrder[idx%alignOrder.len()]
        c = indicator.shadow.color.neutral
        s = indicator.size.normal
      })
    }
  }
  return out
}
local function addImg(key, scale = 1, align = align.topLeft) {
	if (key in pic) {
		img_T.append({ png = pic[key], scale = scale, hPlace = align.h, vPlace = align.v })
	}
}
local function addImgIf(data, key) {
	if (data[key]) {
		addImg(key)
	}
}
local function addIcon(t = "", size = 3, type = "main") {
  icon_T.append({ img = img_T, txts = normalizeTexts(t), size = size, type = type })
  img_T = []
}
local function newIcon(key, t= "", size = 3, type = "main") {
	addImg(key)
	addIcon(t, size, type)
}
local function newIconIf(data, key, t= "") {
	if (data[key]) {
		newIcon(key, t)
	}
}
local function combineIcon(t= "") {
	addIcon(t)
}

function vivid(Color, saturation, brightness) {
	local satScale = saturation / 100.0
	local brightScale = brightness / 100.0
	local grey = (Color[0] + Color[1] + Color[2]) / 3.0

	local out = []
	foreach (channel in Color) {
		local level = (grey + (channel - grey) * satScale) * brightScale
		out.append(level < 0 ? 0 : level > 255 ? 255 : level.tointeger())
	}
	return out
}
function factionColorCacheCheck(f) {
	if (!(f.id in factionColorCache)) {
		local r = f.record
		local fillRgb = vivid(
			r != null ? [r.primaryRed, r.primaryGreen, r.primaryBlue] : factionColor.unknownFill,
			factionColor.fillSaturation,
			factionColor.fillBrightness
		)
		local borderRgb = vivid(
			r != null
				? [r.secondaryRed, r.secondaryGreen, r.secondaryBlue]
				: factionColor.unknownBorder,
			factionColor.borderSaturation,
			factionColor.borderBrightness
		)

		if (dlva.fillMaxBrightness != null) {
			local y = 0.299 * fillRgb[0] + 0.587 * fillRgb[1] + 0.114 * fillRgb[2]
			if (y > dlva.fillMaxBrightness) {
				local k = dlva.fillMaxBrightness / y
				fillRgb = fillRgb.map(@(v) (v * k).tointeger())
			}
		}

		factionColorCache[f.id] <- {
			fill = Color(fillRgb[0], fillRgb[1], fillRgb[2], factionColor.fillAlpha)
			border = Color(borderRgb[0], borderRgb[1], borderRgb[2], factionColor.borderAlpha)
		}
	}
}
function charLabelWidthCacheCheck(c) {
	local name = c.record.displayFirstName
	if (name in charLabelWidthCache) {
		return true
	}
	if (widthCalculatedThisFrame) {
		return false
	}
	charLabelWidthCache[name] <- calc_str_box({
		text = name
		font = style.char.font
		fontSize = style.char.size
	})[0]
		+ topRowPad.char[1] * 2
	widthCalculatedThisFrame = true
	return true
}
function settLabelWidthCacheCheck(s) {
	if (s.displayName in settLabelWidthCache) {
		return true
	}
	if (widthCalculatedThisFrame) {
		return false
	}
	settLabelWidthCache[s.displayName] <- calc_str_box({
		text = s.displayName
		font = style.sett.font
		fontSize = style.sett.size
	})[0]
		+ topRowPad.sett[1] * 2
	widthCalculatedThisFrame = true
	return true
}

/* function religionIcon(religionId) {
	local path = ::game.religionIcon(religionId)
	local pip = ::UI.loadTexture(path)
	if (pip == null || pip.img == 0) {
		pip = ::UI.loadTexture(::game.religionIcon(religionId))
	}
	return pip.img
} */
function indTxt(t,a = null, c = "neutral", s = "normal") {
  local out = {
    text = t
    color = indicator.shadow.color[c]
    size = indicator.size[s]
  }
  if(a != null)
    out.align <- align[a]
  return out
}

function addUnitCatMiniIcons(comp){
  local unit = []
  local miniIcons = []
  foreach( name, val in comp.cat)
    if((name!="Ship" && val>0) || val>1)
      appDesc(unit, { name = "unit"+name, count = val }, "count")
  

  for(local i=0; i<unit.len();i++){
    local t = unit[i].count>1? indTxt(unit[i].count,"bottomRight"):""
    addImg(unit[i].name)
    miniIcons.append({ img = img_T, txts = normalizeTexts(t) })
    img_T = []
  }
  if (miniIcons.len() > 0)
    icon_T.append({ size = "mini", type = "unit", group = miniIcons })
}

function getSettIcons(d) {
	icon_T = []
	img_T = []
  local icoInfo = []
	local keys = [
		"statusSiege",
		"statusUnrest",
		"statusPlague",
		"statusAutomanaged",
		"statusGames",
		"statusRaces"
	]


	foreach (key in keys) {
		newIconIf(d, key, typeof d[key] == "bool" ? "" : d[key])
	}

	if (d.statusProsperity) {
		newIcon(d.statusProsperity,d.statusProsperityText)
	}
	// newIconIf(d,"heterodoxy")	
  
  newIcon(d.statusTax, d.statusTaxText)
	if (d.statusRecruitment) {
		newIcon("statusRecruitment", indTxt(d.statusRecruitment,"bottom","time"))
	} else if (d.statusRecruitmentAvailable) {
		addImg("statusRecruitmentAvailable")
		addImgIf(d, "statusRecruitmentRecruitUnit")
		addImgIf(d, "statusRecruitmentRecruitAgent")
		addImgIf(d, "statusRecruitmentRecruitGeneral")
		combineIcon(d.statusRecruitmentAvailableText)
	}
	if (d.statusConstruction) {
		newIcon("statusConstruction",  indTxt(d.statusConstruction,"bottom","time"))
	} else if (d.statusConstructionAvailable) {
		addImg("statusConstructionAvailable")
		combineIcon(d.statusConstructionAvailableText)
	}
  local units = d.garrison.units
  local agents = d.garrison.agents
  local retinues = d.garrison.retinues

   if (d.governor != null) {
    local command = d.governor.record.command
    local piety = d.governor.record.piety
    if(command>0){
      icoInfo.append(indTxt(command,"topLeft"))
    }
    if(piety>0){
      icoInfo.append(indTxt(piety,"left"))
    }
    if(retinues>1)
      icoInfo.append(indTxt(retinues,"topRight","good"))
    if (units > 1)
      icoInfo.append(indTxt(units,"bottomRight","total"))

		if (units > 0) {
			if (agents > 0) {
				if (retinues > 0) {
          addImg("generalGarrisonRetinueAgent")
				} else {
          addImg("generalGarrisonAgent")
				}
			} else if (retinues > 0) {
        addImg("generalGarrisonRetinue")
			} else {
        addImg("generalGarrison")
			}
		} else if (agents > 0) {
			if (retinues > 0) {
        addImg("governorGarrisonRetinueAgent")
			} else {
        addImg("governorGarrisonAgent")
			}
		} else if (retinues > 0) {
			addImg("governorGarrisonRetinue")
		} else {
			addImg("governorGarrison")
		}
	} else if (units > 0) {
    if (agents > 0) {
      addImg("captainGarrisonAgent")
		} else {
      addImg("captainGarrison")
		}
    if (units > 1)
      icoInfo.append(indTxt(units,"bottomRight","total"))
  } else if (agents > 0) {
    addImg("agentGarrison")
  }
  if (img_T.len() > 0)
    combineIcon(icoInfo)
  addUnitCatMiniIcons(d.garrison)

	return icon_T
}
function getCharIcons(d) {
	icon_T = []
	img_T = []

  if(d.movement =="all" || d.movement =="some" || d.movement =="blocked")
    newIcon(d.movement=="blocked"? pic.canNotMove: d.movement=="all"? "canMove": "canMoveSome", "", "mini", "action")
  if(d.army.mercsAvailable)
    newIcon("unitMerc", "", "mini", "action")
	newIcon(d.typeName, d.icoInfo, d.icoSize)

  addUnitCatMiniIcons(d.army)

	return icon_T
}

function getBuildMinCost(s, constructAvailable) {
	local constructAffordable = 0
	local buildMinCost = null
	for (local i = 0; i < constructAvailable; i++) {
		local cost = s.constructionOption(i).cost

		if (player.money >= cost) {
			constructAffordable++
		}
		if (buildMinCost == null || cost < buildMinCost) {
			buildMinCost = cost
		}
	}
	return buildMinCost
}
function getRecruitmentMinTurn(s) {
	local recruitmentMinTurn = null
	for (local i = 0; i < s.recruitmentQueueCount; i++) {
		local t = s.queuedRecruitment(i).recruitTime
		//- s.queuedRecruitment(i).turnsTrained
		if (recruitmentMinTurn == null || recruitmentMinTurn > t) {
			recruitmentMinTurn = t
		}
	}
	return recruitmentMinTurn
}
function canStepToNeighbour(mp, x, y) {
    if (mp <= 0) return false;

    for (local dx = -1; dx <= 1; dx++) {
        for (local dy = -1; dy <= 1; dy++) {
            if (dx == 0 && dy == 0) continue;

            local nx = x + dx;
            local ny = y + dy;
            local tile = ::stratMap.tile(nx, ny);

            if (tile != null && !tile.isImpassable) {
                local stepCost = ::game.tileMoveCost(x, y, nx, ny);
                if (stepCost != null && mp >= stepCost) {
                    return true;
                }
            }
        }
    }
    return false;
}
function getMovement(c, isLocal, reach){
	return isLocal?
				c.inEnemyZoc? "blocked"
				:c.canMove()? "all"
				:canStepToNeighbour(reach,c.x,c.y)? "some"
				:"none"
			:"unknown"
}

function getUnitCatKey(t) {
  if (t == null) return null
  
  local cat = ::Enum.UnitCategory
  local cls = ::Enum.UnitClass

	if (t.category == cat.handler) return "AnimalHandler"
	if (t.category == cat.ship) return "Ship"
	if (t.category == cat.siege) return "Siege"
	if (t.category == cat.monster) return "Monster"

  if (t.category == cat.cavalry) {
    if (t.unitClass == cls.heavy) return "CavHeavy"     
    if (t.unitClass == cls.missile) return "CavMissile"
    return "CavLight"
  }

	if (t.category == cat.infantry) {
    if (t.unitClass == cls.heavy) return "InfHeavy"
		if (t.unitClass == cls.spearmen) return "InfSpearmen"
    if (t.unitClass == cls.missile || t.unitClass == cls.skirmish) return "InfMissile"
    return "InfLight"
	}
	return null
}

function armyComposition(item, isLocal = false, comp = null, isTransported = false) {
  if (comp == null) {
    comp = {
      leader = null,
      retinues = 0,
      units = 0,
      agents = 0,
      reach  = 0,
      cat = {},
			mercsAvailable = false,
    }
  }

  if (item == null) {
    return comp
  }
  local isChar = (item?.typeId != null)
  local isSett = (item?.bannerX != null)


  local army = (isChar || isSett) ? item.army : item

  if (army?.transportedArmy != null) {
    comp = armyComposition(army.transportedArmy, isLocal, comp, true)
  }

  local charContainer = isSett ? item : army
    if (isTransported && army != null && comp.leader == null) {
    local transpLeader = army?.leader
    if (transpLeader == null) {
      for (local i = 0; i < army.unitCount; i++) {
        local gen = army.unit(i).general
        if (gen != null) {
          transpLeader = gen
          break
        }
      }
    }
    if (transpLeader != null) {
      comp.leader = transpLeader
    }
  }

  if (charContainer != null) {
    for (local i = 0; i < charContainer.characterCount; i++) {
      local ch = charContainer.character(i)
      comp.reach = max(comp.reach, ch.ownMovementPoints)
        if (ch == comp.leader)
          continue
      local id = ch.typeId
      if (id == charType.namedCharacter || id == charType.general) {
        if ((isSett || isTransported) && comp.leader == null) {
          comp.leader = ch
        } else {
          comp.retinues++
        }
      } else {
        comp.agents++
      }
    }
  }

  if (army != null) {
    if (isLocal && army.canRecruitMercenaries && army.mercenariesAvailable)
      comp.mercsAvailable = true
    for (local i = 0; i < army.unitCount; i++) {
      local u = army.unit(i)
      local catKey = getUnitCatKey(u.type)
      if (catKey != null) {
        if (!(catKey in comp.cat)) 
          comp.cat[catKey] <- 0
        comp.cat[catKey]++
      }

      comp.reach = max(comp.reach, u.movePoints)
      if (!army?.isNavy && u.general == null) {
          comp.units++
        }
      }

  }

  return comp
}

function buildCharData(c, isLocal){
	if (!c.fowVisible
		|| (generalOnly && !c.isGeneral())
		|| (hovered.char != c && !showCharLabels.get()))
	{
		return false
	}

	local r = c.record
	if (r == null) {
		return false
	}

	local full = r.displayFirstName
	local id = c.typeId
	local typeName = "null"
	local skill = null
  local icoSize = 0
  local icoInfo = []
  local function grow(amount = 1){
    local max = ico.size.len()-1
    local x = floor(icoSize+amount+0.5).tointeger()
    icoSize = x <= max? x: max
  }

  local comp = armyComposition(c, isLocal)
  local function leaderIcoInfo(char = c){
    local command = char.record.command
    local piety = char.record.piety
    if(command>0){
      icoInfo.append(indTxt(command,"topLeft"))
    }
    if(piety>0){
      icoInfo.append(indTxt(piety,"left"))
    }
    if(comp.retinues>1)
      icoInfo.append(indTxt(comp.retinues,"topRight","good"))
    if (comp.units > 1)
      icoInfo.append(indTxt(comp.units,"aboveBottomRight","total"))
  }

	if (id == charType.admiral) {
		skill = r.navalCommand

		if (comp.leader != null) {
      grow()
      leaderIcoInfo(comp.leader)
      if (comp.units > 0) {
				if (comp.agents > 0) {
					if (comp.retinues > 0) {
						typeName = "generalEmbarkRetinueAgent"
					} else {
						typeName = "generalEmbarkAgent"
					}
				} else if (comp.retinues > 0) {
					typeName = "generalEmbarkRetinue"
				} else {
					typeName = "generalEmbark"
				}
			} else if (comp.agents > 0) {
				if (comp.retinues > 0) {
					typeName = "governorEmbarkRetinueAgent"
				} else {
					typeName = "governorEmbarkAgent"
				}
			} else if (comp.retinues > 0) {
				typeName = "governorEmbarkRetinue"
			} else {
				typeName = "governorEmbark"
			}
		if(skill>0)
      icoInfo.append(indTxt(skill,"beforeTopLeft","good"))
		} else{
			if(skill>0)
				icoInfo.append(indTxt(skill,"topLeft"))
			if (comp.units > 0) {
				grow()
				if (comp.agents > 0) {
					grow()
					typeName = "captainEmbarkAgent"
				} else {
					typeName = "captainEmbark"
				}
				if (comp.units > 1)
					icoInfo.append(indTxt(comp.units,"aboveBottomRight","total"))
			} else if (comp.agents > 0) {
				grow()
				typeName = "agentEmbark"
			} else {
				typeName = "admiral"
			}
		}
	} else if (id == charType.general) {
		if (c.army.characterCount > 0) {
			typeName = "captainAgent"
		} else {
			typeName = "captain"
		}
		skill = r.command
    if(skill>0) icoInfo.append(indTxt(skill,"topLeft"))
    if (comp.units > 1)
      icoInfo.append(indTxt(comp.units,"aboveBottomRight","total"))
	} else if (id == charType.namedCharacter) {
    leaderIcoInfo()
		if (comp.units > 0) {
			if (comp.agents > 0) {
				if (comp.retinues > 0) {
					typeName = "generalRetinueAgent"
				} else {
					typeName = "generalAgent"
				}
			} else if (comp.retinues > 0) {
				typeName = "generalRetinue"
			} else {
				typeName = "general"
			}
		} else if (comp.agents > 0) {
			if (comp.retinues > 0) {
				typeName = "governorRetinueAgent"
			} else {
				typeName = "governorAgent"
			}
		} else if (comp.retinues > 0) {
			typeName = "governorRetinue"
		} else {
			typeName = "governor"
		}
		skill = r.command
	} else if (id == charType.pope) {
		typeName = "agentPope"
		skill = r.piety
	} else if (id == charType.priest) {
		typeName = "agentPriest"
		skill = r.piety
	} else if (id == charType.inquisitor) {
		typeName = "agentInquisitor"
		skill = r.piety
	} else if (id == charType.heretic) {
		typeName = "agentHeretic"
		skill = r.piety
	} else if (id == charType.witch) {
		typeName = "agentWitch"
		skill = r.magic
	} else if (id == charType.spy) {
		typeName = "agentSpy"
		skill = r.subterfuge
	} else if (id == charType.assassin) {
		typeName = "agentAssassin"
		skill = r.assassination
	} else if (id == charType.diplomat) {
		typeName = "agentDiplomat"
		skill = r.influence
	} else if (id == charType.merchant) {
		typeName = "agentMerchant"
		skill = r.finance
	} else if (id == charType.princess) {
		typeName = "agentPrincess"
		skill = r.charm
	}
	if (full.len() == 0) {
		return false
	}

  if(icoInfo.len()==0 && skill>0)
    icoInfo.append(indTxt(skill,"aboveBottomRight"))

  local formula = (comp.leader!=null && comp.leader?.piety>0?
    0.5+comp.leader.piety*0.15 : 0)+
    0.5+
    skill*0.25+
    ("ship" in comp.cat? comp.cat.ship*0.25: 0)+
    comp.agents*0.2+
    comp.units*0.17+
    comp.retinues

  grow(formula)

	charData[c] <- {
		name = full,
    charBorder = 
      c.isGeneral()? 
        [pic.labelBorderGeneralLeft,pic.labelBorderGeneralLine,pic.labelBorderGeneralRight]:
      comp.cat?.Ship>0? 
        [pic.labelBorderAdmiralLeft,pic.labelBorderLine,pic.labelBorderAdmiralRight]:
      [pic.labelBorderAgentLeft,pic.labelBorderLine,pic.labelBorderAgentRight],
		movement = getMovement(c, isLocal, comp.reach),
		typeName = typeName,
		icoInfo = icoInfo,
    icoSize = icoSize,
    army = comp,
	}

	charData[c].icons <- getCharIcons(charData[c])
	return true
}

function buildSettData(s, isLocal) {
	local stats = s.stats()
	if (stats == null) {
		return false
	}
	local producer = s.aiProductionController
	local order = stats.publicOrder
	local constructAvailable = s.constructionOptions().count
	local buildMinCost = getBuildMinCost(s, constructAvailable)
	local recruitmentMinTurn = getRecruitmentMinTurn(s)
	local recruitAvailable = 0
	local recruitAffordable = 0
	local recruitMinCost = null
	local recruitGeneral = false
	local agentAvailable = 0
	local agentMinCost = null
	player.money = ::game.faction(0).money

	for (local i = 0; i < s.recruitmentOptions().count; i++) {
		local cost = s.recruitmentOption(i).cost
		local unitType = s.recruitmentOption(i).unitType
		local agentType = s.recruitmentOption(i).agentType

		if (agentType >= 0
			&& s.agentLimit(agentType).value - ::game.faction(0).countCharactersOfType(agentType)
				> 0)
		{
			agentAvailable++

			if (agentMinCost == null || cost < agentMinCost) {
				agentMinCost = cost
			}
		}

		for (local l = 0; l < s.recruitPoolCount; l++) {
			local poolType = ::units.at(s.recruitPool(l).unitTypeIndex)

			if (unitType == poolType) {
				local available = s.recruitPool(l).available.tointeger()

				if (available >= 1) {
					recruitAvailable += available

					local sum = player.money
					for (local k = 0; k < available; k++) {
						if (poolType.generalUnit) {
							recruitGeneral = true
						}
						if (sum >= cost) {
							sum -= cost
							recruitAffordable++
						}
					}
					if (recruitMinCost == null || cost < recruitMinCost) {
						recruitMinCost = cost
					}
				}
			}
		}
	}
  local recruitMinCostText = indTxt(recruitMinCost,"bottom", recruitMinCost > player.money ? "bad":"neutral")
  local popDec = stats.populationGrowth <= -0.1
  local popStale = (stats.populationGrowth > -0.1) && (stats.populationGrowth < 0.1)

	settData[s] <- {
		religionId = stats.majorityReligionId,
		settBorder = s.isCastle ?
      [pic.labelBorderCastleEnd,pic.labelBorderCastleLine,pic.labelBorderCastleCenter]:
      [pic.labelBorderCityEnd,pic.labelBorderLine,pic.labelBorderCityCenter],
		publicOrder = order,
		heterodoxy = stats.majorityReligionId != s.owner.religionId,
		governor = s.governor,
		garrison = armyComposition(s, isLocal),
		statusConstruction = s.queuedConstruction(0) != null
			? s.queuedConstruction(0).turnsRemaining
			: 0,
		statusConstructionAvailable = constructAvailable > 0,
		statusConstructionAvailableText = [indTxt(buildMinCost,"bottom", player.money < buildMinCost?"bad":"neutral")],
		statusConstructionUnaffordable = player.money < buildMinCost,
		statusRecruitment = recruitmentMinTurn != null ? recruitmentMinTurn : 0,
		statusRecruitmentAvailable = agentAvailable + recruitAvailable > 0,
		statusRecruitmentAvailableText = recruitMinCost == null? [] : [recruitMinCostText],
		statusRecruitmentUnaffordable = recruitMinCost == null
			? true : recruitMinCost > player.money && agentMinCost == null
				? true : agentMinCost > player.money,
		statusRecruitmentRecruitAgent = agentMinCost != null && agentAvailable > 0,
		statusRecruitmentRecruitUnit = recruitMinCost != null,
		statusRecruitmentRecruitGeneral = recruitGeneral,
    statusProsperity =
      popDec?
        order <= 70? "statusProsperityFallingVeryLow"
        :order <= 80? "statusProsperityFallingLow"
        :order <= 100? "statusProsperityFallingMedium"
        :"statusProsperityFalling"
      :popStale?
        order <= 70? "statusProsperityStaleVeryLow"
        :order <= 80? "statusProsperityStaleLow"
        :order <= 100? "statusProsperityStaleMedium"
        :"statusProsperityStale"
      :order <= 70? "statusProsperityVeryLow"
      :order <= 80? "statusProsperityLow"
      :order <= 100? "statusProsperityMedium"
      :false,
		statusProsperityText =
      popDec? indTxt(round1Str(stats.populationGrowth),"bottomLeft","bad")
      :popStale? indTxt("~","bottomLeft","bad")
      :"",
		statusAutomanaged = producer != null && producer.underControl,
		siegeCount = s.siegeCount,
		statusSiege = s.siegeCount > 0
			? [indTxt(s.siegeDuration+1,"left","bad"),
				indTxt(s.holdoutTurns,"bottomLeft","bad")]
			: false,
		statusUnrest = s.rioting ? indTxt(s.rebelFactionChance+"%","bottom","bad") : null,
		statusTax =
			s.taxLevel == 0? "statusTaxLow"
			:s.taxLevel == 1? "statusTaxNormal"
			:s.taxLevel == 2? "statusTaxHigh"
			:"statusTaxVeryHigh",
		statusTaxText = indTxt(stats.netIncome,"bottomRight","good","big"),
		statusPlague = s.plagued,
		statusRaces = s.races,
		statusGames = s.games,
	}

	if(recruitAffordable > 0)
		settData[s].statusRecruitmentAvailableText.append( indTxt(recruitAffordable,"left"))

	if(recruitAffordable != recruitAvailable)
		settData[s].statusRecruitmentAvailableText.append(indTxt(recruitAvailable,"right"))
	if (settData[s].statusRecruitmentRecruitAgent)
		settData[s].statusRecruitmentAvailableText.append(indTxt(agentMinCost,"under",agentMinCost > player.money?"bad":"neutral"))


	settData[s].icons <- (s.owner.id == player.factionId) ? getSettIcons(settData[s]) : []
	return true
}

function getVisibleItems() {
  local out = []

  foreach (c in charLabel_T) {
    if (c.visible.get() || (c?.hideFrames != null && c.hideFrames > 0))
      out.append(c)
  }

  foreach (s in settLabel_T) {
    if (s.visible.get() || (s?.hideFrames != null && s.hideFrames > 0))
      out.append(s)
  }

  return out.sort(@(a, b) a.zOrder <=> b.zOrder)
}


function refreshLabels() {
  hovered.sett = ::ui.cardManager().hoveredSettlement
	hovered.char = null
	hovered.tile = ::stratMap.hoveredTile()
	player.factionId = ::game.localFactionId()

	if (showOnTileHover) {
		if (hovered.sett == null) {
			hovered.sett = hovered.tile?.settlement
			?? null
		}
		if (hovered.char == null) {
			hovered.char = hovered.tile?.character
			?? null
		}
	}

  local prevVis = {}
  foreach (id, l in settLabel_T) {
    prevVis[l] <- l.visible.get()
    l.visible.set(false)
  }
  foreach (id, l in charLabel_T) {
    prevVis[l] <- l.visible.get()
    l.visible.set(false)
  }

  if ((!showSettLabels.get()
    && hovered.sett == null
    && !showCharLabels.get()
    && hovered.char == null)
    || state.down
    || !::options.hdFeature(::Enum.HdFeature.labels))
  {
    local changed = false
    foreach (l, wasVis in prevVis) {
      if (wasVis) {
        l.hideFrames <- animHideFrames
        changed = true
      } else if (l?.hideFrames != null && l.hideFrames > 0) {
        l.hideFrames--
        if (l.hideFrames <= 0) {
          l.hideFrames = null
          changed = true
        }
      }
    }

    if (changed)
      labelRefresh()
    return
  }

	local fault = ""
	local stage = "init"
	try {
		local listChanged = false
    local camStats = camZoomAndTilt()
    local function getZOrder(basePrio, y){
      return basePrio + clamp(floor(y).tointeger(), 0, 99999)
    }
    local function isArmyEqual(a, b) {
      if (a.len() != b.len()) return false
      foreach (key, val in a) {
        if (!(key in b)) return false
        if (key == "cat") {
          local catB = b.cat
          if (val.len() != catB.len()) return false
          foreach (cKey, cVal in val) {
            if (!(cKey in catB) || catB[cKey] != cVal) return false
          }
        } else if (b[key] != val) {
          return false
        }
      }
      return true
    }

		dataBuiltThisFrame = false
		widthCalculatedThisFrame = false
		if (needFullDataRebuild) {
			settData.clear()
			charData.clear()
		}

		for (local i = 0; i < ::game.factionCount(); i++) {
			stage = "faction"
			local f = ::game.faction(i)
			local isLocal = f.id == player.factionId
			local colorName = isLocal? ownFactionNameColor:diplomaticColor[::game.campaign().diplomacyWith(player.factionId, f.id).state]

			factionColorCacheCheck(f)

			for (local j = 0; j < f.settlementCount; j++) {
				stage = "settlement"
				local s = f.settlement(j)

				if (!(s.fowVisible && (showSettLabels.get() || hovered.sett == s))) {
					continue
				}
				if (camStats.zoom < dlva.settLabelMinZoom && !isLocal && hovered.sett != s && !isCapitalSafe(s)) {
					continue
				}
				// DLVA: skip off-screen settlements before any data work.
				local p = worldToScreenDome(s.tileX + 0.5, s.tileY + 0.5, camStats, settLabelCircle)
				if (p == null) {
					continue
				}

        local settDataChanged = !(s in settData) || settData[s].governor != s.governor || settData[s].siegeCount != s.siegeCount
        
        if (!settDataChanged) {
          local currArmy = armyComposition(s, isLocal)
          if (!isArmyEqual(settData[s].garrison, currArmy)) {
            settDataChanged = true
          }
        }

        if (needFullDataRebuild || settDataChanged) {
					if (!needFullDataRebuild && !settDataChanged && dataBuiltThisFrame) {
						continue
					}
					buildSettData(s, isLocal)
					dataBuiltThisFrame = true
          listChanged = true
				}

				if (!settLabelWidthCacheCheck(s)) {
					continue
				}

				if (!(s in settData)) {
					continue
				}

        local pos = [p.x, p.y]
        local sortY = p.y

        if (!(s.index in settLabel_T)) {
          settLabel_T[s.index] <- {
            pos = Watched(pos),
            vel = [0, 0],
            zOrder = getZOrder(style.sett.zOrder.main, sortY),
            justAppeared = true,
            visible = Watched(true),
          }
          listChanged = true
        }
        local l = settLabel_T[s.index]
        local oldPos = l.pos.get()
        if ("lastSortY" in l && abs(sortY - l.lastSortY) < px(15)) {
          sortY = l.lastSortY
        } else {
          l.lastSortY <- sortY
        }
        local newZ = getZOrder(style.sett.zOrder.main, sortY)
        if (l.zOrder != newZ)
          l.zOrder <- newZ

        l.pos.set(pos)
        l.vel <- subtract(pos,oldPos)
        l.visible.set(true)
        l.icons <- settData[s].icons
        l.text <- s.displayName
        l.colorFill <- factionColorCache[f.id].fill
        l.colorBorder <- factionColorCache[f.id].border
        l.colorName <- colorName
        l.isLocal <- isLocal
        l.imageBorder <-settData[s].settBorder
    }

			for (local k = 0; k < f.characterCount; k++) {
				local c = f.character(k)
				if (c == null || c.settlement != null || !(c.fowVisible && (showCharLabels.get() || hovered.char == c))){
					continue
				}
				if (camStats.zoom < dlva.charLabelMinZoom && !isLocal && hovered.char != c) {
					continue
				}
				// DLVA: skip off-screen characters before any data work.
				local p = worldToScreenDome(c.exactX, c.exactY, camStats, charLabelCircle)
				if (p == null) {
					continue
				}

        local charChanged = !(c in charData)

        if (!charChanged) {
          local currArmy = armyComposition(c, isLocal)
          if (charData[c].movement != getMovement(c, isLocal, currArmy.reach)
            || !isArmyEqual(charData[c].army, currArmy))          
              charChanged = true          
        }

        if (needFullDataRebuild || charChanged) {
          if (!needFullDataRebuild && !charChanged && dataBuiltThisFrame) {
            continue
          }
          buildCharData(c, isLocal)
          dataBuiltThisFrame = true
          listChanged = true
        }

				if (!(c in charData) || !charLabelWidthCacheCheck(c)) {
					continue
				}

				stage = "character"
        local pos = [p.x, p.y]
        local sortY = p.y+ico.size[charData[c].icoSize].h

        if (!(c in charLabel_T)) {
          charLabel_T[c] <- {
            pos = Watched(pos),
            vel = [0, 0],
            zOrder = getZOrder(style.char.zOrder.main, sortY),
            visible = Watched(true),
            justAppeared = true,
          }
          listChanged = true
        }

        local l = charLabel_T[c]
        local oldPos = l.pos.get()
        if ("lastSortY" in l && abs(sortY - l.lastSortY) < px(15)) {
          sortY = l.lastSortY
        } else {
          l.lastSortY <- sortY
        }
        local newZ = getZOrder(style.char.zOrder.main, sortY)
        if (l.zOrder != newZ)
          l.zOrder <- newZ

        l.pos.set(pos)
        l.vel <- subtract(pos,oldPos)
        l.visible.set(true)
        l.text <- charData[c].name
        l.movement <- charData[c].movement
        l.army <- charData[c].army
        l.icons <- charData[c].icons
        l.colorName <- colorName
        l.isLocal <- isLocal
        l.imageBorder <-charData[c].charBorder
        l.colorBorder <- factionColorCache[f.id].border
        l.colorFill <- factionColorCache[f.id].fill
    }
  }
  foreach (l, wasVis in prevVis) {
    local isVis = l.visible.get()
    if (isVis) {
      l.justAppeared <- !wasVis
      l.hideFrames <- null
    } else if (wasVis) {
      l.justAppeared <- false
      l.hideFrames <- animHideFrames
      listChanged = true
    } else if (l?.hideFrames != null && l.hideFrames > 0) {
        if ("vel" in l) {
          local cur = l.pos.get()
          l.pos.set(add(cur, l.vel))
        }
        l.hideFrames--
        if (l.hideFrames <= 0) {
          l.hideFrames = null
          listChanged = true
        }
      }
    }

    local visibleItems = getVisibleItems()

		local currentSignature = ""
		foreach (item in visibleItems) {
			currentSignature += item.text + "|"
		}

		if (currentSignature != lastSortSignature) {
			lastSortSignature = currentSignature
			listChanged = true
		}
		if (listChanged) {
			labelRefresh()
		}
		state.strikes = 0
		needFullDataRebuild = false
	} catch (e) {
		state.strikes += 1
		// DLVA: report each distinct fault once, so a launch log shows labels that drop out mid-frame
		local msg = stage + ": " + e
		if (!(msg in labelFaultsSeen) && labelFaultsSeen.len() < 40) {
			labelFaultsSeen[msg] <- true
			println("LabelsRedone fault (frame skipped) at " + msg)
		}
		if (state.strikes >= maxStrikes) {
			fault = "" + e
		}
	}

	if (fault != "") {
		state.down = true
		::options.failHdFeature(::Enum.HdFeature.labels)
		println("LabelsRedone STOOD DOWN at " + stage + ": " + fault)
	}
}

function textWithShadow(item, l, pos =[0,0], isIndicator = true) {
	local a = ("a" in item)? item.a : align.left
  local sOG = ("movement" in l)? style.char: style.sett 

  local basePos = a.off
  local style = isIndicator? sOG.ind : sOG
  local padding = isIndicator? [0,0] : [px(0),px(10)] 
  local off = style.shadow.offset

  local function makeText(p, c) {
    return {
			rendObj = ROBJ_TEXT
 			text = ("text" in item) ? item.text : item.tostring()
			font = style.font
      fontSize = isIndicator ? (("s" in item) ? item.s : style.size.normal) : style.size
			color = c
      padding = padding
			vplace = a.v
			hplace = a.h
			pos = p
      zOrder = l.zOrder+sOG.zOrder.text
       transform = { pivot = [0.5, 0.5] }
      animations = labelAnim(l) 
  	}
  }

	local out = []
  local shadowColor = isIndicator? item.c : style.shadow.color
	if(isIndicator)
		out.extend([
			makeText( add( add(pos,basePos), [-off[0],-off[1]]), shadowColor),
			makeText( add( add(pos,basePos), [off[0],-off[1]]), shadowColor)
		])

  return out.extend([
		makeText( add( add(pos,basePos), [-off[0],off[1]]), shadowColor),
    makeText( add( add(pos,basePos), off), shadowColor),
    makeText( add(pos,basePos), isIndicator?style.color:item.colorName)
  ])
}

function miniIconRows(group, l, unitsPerRow = null, maxRows = 2) {
  if (group.len() == 0)
    return null

  local s = ("movement" in l)? style.char: style.sett 
  local ln = group.len()
  local row = []
  if (unitsPerRow == null)
    unitsPerRow = ceil(ln.tofloat() / maxRows).tointeger()
  if (unitsPerRow < 1)
    unitsPerRow = 1

  local function renderMiniUnit(item) {
    local itemChildren = item.img.map(function (i) {
      return {
        rendObj = ROBJ_IMAGE
        image = i.png
        size = [ico.size.mini.w, ico.size.mini.h]
        zOrder = l.zOrder + s.zOrder.icon
      }
    })
    foreach (txtItem in item.txts) {
      itemChildren.extend(textWithShadow(txtItem, l))
    }
    return {
      children = itemChildren
    }
  }

  for (local start = 0; start < ln && row.len() < maxRows; start += unitsPerRow) {
    local end = min(start + unitsPerRow, ln)
    local rowChildren = group.slice(start, end).map(renderMiniUnit)
    row.append({
        halign = ALIGN_LEFT
        valign = ALIGN_BOTTOM
        margin = [px(3), px(0)]
        gap = ico.gap.mini
        flow = FLOW_HORIZONTAL
        children = rowChildren
    })
  }
  local offsetY = ("movement" in l)?
    ((maxRows>1)? 10:0)
    :((ln==1)? -5:0)
  return {
    children = [{
        rendObj = ROBJ_IMAGE
        margin = [0, px(-4)]
        image = pic.labelCharacter
        color = l.colorBorder
        size = flex()
        zOrder = l.zOrder+s.zOrder.bgTop
      },{
        margin = ico.margin.mini
        flow = FLOW_VERTICAL
        pos = [0, px(offsetY)]
        children = row.reverse()
    }]
  }
}

function labelIcon(icon, l) {
  local s = ("movement" in l) ? style.char : style.sett
  local pos = [0, ("movement" in l) ? px(6) : px(-25)]

  if ("group" in icon && icon.type == "unit") {
    local rows = miniIconRows(icon.group, l)
    return {
      size = SIZE_TO_CONTENT
      pos = pos
      zOrder = l.zOrder + s.zOrder.icon
      children = rows != null ? [rows] : []
      transform = { pivot = [0.5, 0.5] }
      animations = labelAnim(l) 
    }
  }

  local iconSize = [ico.size[icon.size].w, ico.size[icon.size].h]
  local children = [{
    size = iconSize
    children = icon.img.map(function (i) {
      return {
        rendObj = ROBJ_IMAGE
        image = i.png
        size = iconSize
        hplace = i.hPlace
        vplace = i.vPlace
        zOrder = l.zOrder + s.zOrder.icon
      }
    })
  }]

  foreach (txtItem in icon.txts)
    children.extend(textWithShadow(txtItem, l))

  return {
    size = iconSize
    pos = pos
    zOrder = l.zOrder + s.zOrder.icon
    transform = { pivot = [0.5, 0.5] }
    animations = labelAnim(l) 
    children = children
  }
}

function labelBorderImage(l, id,flip = false, flexWidth = false) {
  local out = {
    rendObj = ROBJ_IMAGE
    imageAffectsLayout = true
    image = l.imageBorder[id]
    color = l.colorBorder
  }
  if(flexWidth)
    out.size <- [flex(),px(9)]
  if(flip)
    out.flipX <- true
  return out
}

function charIcons(l) {
  local main = {}
  local units = {}
  local action = []
  local group = null
  local maxRows = 1
  local miniSize = ico.size.mini
  local maxiSize = ico.size
  local iconsW = 0
  local textW = charLabelWidthCache[l.text]


  foreach (i in l.icons) {
    if (i.type == "main") {
      main = labelIcon(i, l)
      maxiSize = ico.size[i.size]
    } 
    else if (i.type == "action") 
      action.append(labelIcon(i, l))    
    else if ("group" in i && i.type == "unit" && i.group.len() > 0)
      group = i.group
  }

  if(group!=null) {
      local unitsPerRow = group.len()    
      local function calcIconsW(){
         iconsW = (unitsPerRow+1)*miniSize.w + (unitsPerRow +4)*ico.gap.mini + maxiSize.w
      }
      local function calcLayout(){
        unitsPerRow = ceil(group.len().tofloat() / maxRows).tointeger()        
        calcIconsW()
      }
      calcIconsW()
      
      if (iconsW > textW && unitsPerRow > 3) {
        maxRows = max((((unitsPerRow*miniSize.w + (unitsPerRow+3)*ico.gap.mini + maxiSize.w) <= textW)?1:2), floor(maxiSize.h.tofloat() / (miniSize.h+ico.gap.mini)).tointeger())
        calcLayout()
        if(maxRows>unitsPerRow){
          maxRows--
          calcLayout()
        }
      }
      units = miniIconRows(group, l, unitsPerRow, maxRows)
    }

  return {
    labelW = px(max(iconsW, textW))
    multiRow = maxRows>1
    iconBoxSize = [px(iconsW-(2*ico.gap.mini + maxiSize.w)), px(max(maxiSize.h, maxRows*(miniSize.h+ico.gap.mini)))]
    children = [
      {
        halign = ALIGN_LEFT
        valign = ALIGN_BOTTOM
        gap = ico.gap.mini
        flow = FLOW_VERTICAL
        margin = ico.margin.mini
        size = [miniSize.w, SIZE_TO_CONTENT]
        children = action
      },
      main,
      units
    ]
  }
}

function charLabel(l) {
  local iconsData = charIcons(l)
  local iconsH = iconsData.iconBoxSize[1]
  return [{
    rendObj = ROBJ_IMAGE
    image = pic.labelTopFill
    flipY = true
    color = l.colorFill
    pos = [0, iconsH - px(8)]
    size = [iconsData.labelW, style.char.size * 3.8]
    zOrder = l.zOrder+style.char.zOrder.bgBottom
    transform = { pivot = [0.5, 0.5] }
    animations = labelAnim(l)
    
    children = textWithShadow(l, l, [0, -2], false)  
  },{
    size =  parentSized
    flow = FLOW_HORIZONTAL
    valign = ALIGN_CENTER
    pos = [0, iconsH - px(24)]
    zOrder = l.zOrder+style.sett.zOrder.border
    transform = { pivot = [0.5, 0.5] }
    animations = labelAnim(l) 

    children = [
      labelBorderImage(l,0),
      labelBorderImage(l,1,false,true),
      labelBorderImage(l,2),
    ]
  },{
    size = iconsData.iconBoxSize
    zOrder = l.zOrder+style.char.zOrder.icon
    halign = ALIGN_LEFT
    valign = ALIGN_BOTTOM
    gap = ico.gap.mini
    flow = FLOW_HORIZONTAL
    transform = { pivot = [0.5, 0.5] }
    animations = labelAnim(l) 

    children = iconsData.children
  }]
}

function settLabel(l) {
  local pos = l.icons.len() > 0 ? [0, px(-10)] : [0, 0]
  return [{
      size = [flex(), SIZE_TO_CONTENT]
      minWidth = px(settLabelWidthCache[l.text])
      halign = ALIGN_CENTER
      children = [
        {
          rendObj = ROBJ_IMAGE
          image = pic.labelTopFill
          color = l.colorFill
          size = parentSized
          zOrder = l.zOrder+style.sett.zOrder.bgTop
          transform = { pivot = [0.5, 0.5] }
          animations = labelAnim(l)
        },
        {
          size = parentSized
          flow = FLOW_HORIZONTAL
          valign = ALIGN_CENTER
          pos=[0,px(20)]
          zOrder = l.zOrder+style.sett.zOrder.border
          transform = { pivot = [0.5, 0.5] }
          animations = labelAnim(l)
          children = [
            labelBorderImage(l,0),
            labelBorderImage(l,1,false,true),
            labelBorderImage(l,2),
            labelBorderImage(l,2,true),
            labelBorderImage(l,1,true,true),
            labelBorderImage(l,0,true),
          ]
        },
        {
          rendObj = ROBJ_TEXT
          text = l.text
          padding = topRowPad.sett
          color = l.colorName
          font = style.sett.font
          fontSize = style.sett.size
          pos = pos
          zOrder = l.zOrder+style.sett.zOrder.text
          
          fontFx = FFT_GLOW
          fontFxColor = style.sett.shadow.color
          fontFxFactor = style.sett.shadow.spread
          fontFxOffsX = style.sett.shadow.offset.x
          fontFxOffsY = style.sett.shadow.offset.y
          transform = { pivot = [0.5, 0.5] }
          animations = labelAnim(l)
        }
      ]
    },{
      padding = bottomRowPad.sett
      
      children = [
        {
          rendObj = ROBJ_IMAGE
          image = pic.labelBottomFill
          color = l.colorBorder
          padding = bottomRowPad.sett
          size = parentSized
          zOrder = l.zOrder+style.sett.zOrder.bgBottom
          pos = [0, px(-8)]
          transform = { pivot = [0.5, 0.5] }
          animations = labelAnim(l)
        },{
          flow = FLOW_HORIZONTAL,
          halign = ALIGN_CENTER
          valign = ALIGN_CENTER
          gap = ico.gap.mini,
          size = SIZE_TO_CONTENT 
        children = l.icons.map(@(icon) labelIcon(icon, l))
      }
    ]
  }]
}

function label(l) {
  local isChar = ("movement" in l)
  local inner = {
    size = SIZE_TO_CONTENT
    halign = ALIGN_TOP
    pixelPerfect = false
    flow = isChar ? FLOW_PARENT_RELATIVE : FLOW_VERTICAL
    valign = isChar ? ALIGN_TOP : ALIGN_CENTER
    children = isChar ? charLabel(l) : settLabel(l)
  }
  return function () {
    local p = l.pos.get()
    return {
      key = l
      watch = l.pos
      size = [0, 0]
      pos = [p[0], p[1]]
			flow = FLOW_VERTICAL
			halign = ALIGN_CENTER
			valign = ALIGN_CENTER
      zOrder = l.zOrder
      children = [inner]   
    }
  }
}

function viewLabels() {
	return {
		size = [sw(100), sh(100)]
		onAttach = initPics
		onDetach = cleanup
		zOrder = 1

		children = [
			function () {
				local labelList = getVisibleItems()

				return {
					watch = [labelRefreshToggle, showSettLabels, showCharLabels]
					children = labelList.map(@(item) label(item))
				}
			}
     //  ,log.view()
		]
	}
}

::events.on("ShortcutTriggered", function (payload) {
	local a = payload.resourceDescription

	if (a == "strat_ui::toggle_settlement_labels") {
		showSettLabels.set(!showSettLabels.get())
		refreshLabels()
	} else if (a == "strat_ui::toggle_character_labels") {
		showCharLabels.set(!showCharLabels.get())
		refreshLabels()
	}
})
return { sync = refreshLabels, view = viewLabels }
