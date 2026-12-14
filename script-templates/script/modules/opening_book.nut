// ############################################################################
// TEMPLATE: opening_book.nut   (from Deus Lo Vult: Ascendance, M2EX, Dec 2026)
// Category: world
//
// WHAT IT DOES
//   A book that opens a new campaign: chapters down the left, pages of text, Previous / Next / Begin your
//   reign, and a last page listing your neighbours. Without the panel kit the text goes out as scrolls.
//
// CHANGE THESE FOR YOUR MOD
//   CH (chapters: tab, heading, paragraphs as [lines taken, text]), title, icon. Something must set
//   ::dlvaAgeNote (a list of strings, empty is fine) once in a fresh campaign: ai_personalities does.
//   Chapters were cut to two, marked TEMPLATE-DATA. The text is DLVA's and only shows the shape.
//   Rename the dlva_ prefix, log prefix, console names (::dlva_*) and ::persistent namespace to your own.
//
// LOAD
//   Copy to <Medieval II Total War>\script\modules\  (game root, NOT the mod folder). The stock
//   script\main.nut require()s every .nut there on the first campaignMapLoaded/battleTick, under every mod,
//   so keep (or adapt) the mod gate in this file. Errors show in system.log as "script: MOD FAILED [name]".
//
// HOOKS:  ::dlvaUI.onFrame; campaignTick only when the panel kit is missing
//
// M2EX API USED
//   ::events.on, ::game.showHistoricEvent
//
// DEPENDS ON / SHARES:  ::dlvaUI (00_panel_kit), ::dlvaAgeNote
//
// PITFALLS: see M2EX-NOTES.md (base reserved, no hoisting, no .find, no delete, no ::campaign,
//   runtime edits are not saved, persistent holds no functions/nulls).
// ############################################################################

// ============================================================================
// DLVA Prologue - "The World in This Age", the book that opens a new campaign.
// Replaces the one-line scroll of ai_personalities, which now hands its list of
// neighbours over in ::dlvaAgeNote (only ever set in a fresh campaign).
// Console: sq ::dlva_prologue()   open it again at any time
// Log: "[PROLOGUE]".
// ============================================================================
local function log(m) { try { println("[PROLOGUE] " + m) } catch (e) {} }

// paras = [lines the paragraph takes, text]
local CH = [
    { tab = "The World in 1180", head = "The world in the summer of 1180", paras = [
        [2, "It is summer, in the year 1180. The old powers still stand, and almost all of them are more fragile than they look."],
        [3, "Beyond the western ocean lie peoples none of these kings has heard of, with cities, roads and wars of their own. Only a few thousand Norse in Greenland live on the edge of both worlds."]] },
    { tab = "The 1200s", head = "What the 1200s hold", paras = [
        [1, "This is how it went once. In your game, none of it is certain."],
        [2, "In 1206 the tribes of Mongolia proclaim Temujin their ruler. The world learns him by his title: Genghis Khan."]] }
    // TEMPLATE-DATA: 9 more chapters removed from the DLVA build; add yours in the same shape.
]
local S = { page = 0, notes = [] }
local function K() { return ::dlvaUI.kit }

// The launcher bar lists every registered screen, so this one is only registered while it is open.
local function remove() {
    local k = K()
    foreach (i, t in k.tabs) if (t.id == "prologue") { k.tabs.remove(i); break }
    if (k.open == "prologue") k.open = null
}
local function draw(a) {
    local k = K(), n = CH.len() + (S.notes.len() > 0 ? 1 : 0)
    if (S.page >= n) S.page = 0
    for (local i = 0; i < n; i++)
        if (k.button(i < CH.len() ? CH[i].tab : "Your neighbours", a.x, a.y + i * 40, 224, 34, true, null, i == S.page, "ch" + i)) S.page = i
    local x = a.x + 248, y = a.y + 46
    if (S.page < CH.len()) {
        local c = CH[S.page]
        k.text(c.head, x, a.y, 28, k.C.gold, true)
        foreach (p in c.paras) {
            k.para(p[1], x, y, 800, p[0] * 24 + 12, 18)
            y += p[0] * 24 + 12
        }
    } else {
        k.text("Your neighbours", x, a.y, 28, k.C.gold, true)
        k.feed("prologue_notes", S.notes, x, y, 800 + 20, 524)
    }
    local by = a.y + 593
    if (k.button("Previous", x, by, 130, 36, S.page > 0)) S.page--
    if (k.button("Next", x + 144, by, 130, 36, S.page < n - 1)) S.page++
    if (k.button("Begin your reign", a.x + a.w - 190, by, 190, 36)) k.pending.append(function() { remove() })
}
local function show() {
    S.page = 0
    K().register({ id = "prologue", name = "1180", title = "The World in This Age", subtitle = "Summer 1180, and the century to come",
        order = 0, icon = "tab_victories", tip = "The world in 1180", draw = draw })
    K().open = "prologue"
}
// Without the panel kit the same text goes out as one of the game's own scrolls.
local function plain() {
    for (local i = CH.len() - 1; i >= 0; i--) {
        local body = ""
        foreach (p in CH[i].paras) body += (body == "" ? "" : "\n\n") + p[1]
        try { ::game.showHistoricEvent("historic_event", CH[i].head, body) } catch (e) { log("scroll failed: " + e) }
    }
}
::opening_book <- function() { try { show(); return true } catch (e) { log("panel failed: " + e); return false } }

// Frames only run on the campaign map, so the book opens once the map is up.
try {
    ::dlvaUI.onFrame(function() {
        local r = getroottable()
        if ("dlvaAgeNote" in r) {
            S.notes = r.dlvaAgeNote
            r.$rawdelete("dlvaAgeNote")
            log("new campaign, " + S.notes.len() + " notes")
            if (!::dlva_prologue()) plain()
        } else if (K().open != "prologue") {
            foreach (t in K().tabs) if (t.id == "prologue") { remove(); break }      // closed with Close, or another screen was opened
        }
    })
    log("ready")
} catch (e) {
    log("no panel kit: " + e)
    try { ::events.on("campaignTick", function(...) { local r = getroottable(); if ("dlvaAgeNote" in r) { r.$rawdelete("dlvaAgeNote"); plain() } }) } catch (x) { log("no events: " + x) }
}
