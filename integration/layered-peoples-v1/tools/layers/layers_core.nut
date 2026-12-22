// ---------------------------------------------------------------- layers: people, culture, faith (2026-12-17)
// Each region keeps three layers.
//  People:  the founding regional culture in REGION_RC. It never changes, so the Peoples page can say who
//           first lived there.
//  Culture: shares of regional cultures, 0 to 100, kept in ::persistent.dlvaLayers. Once a town has been
//           held LCFG.settleYears, each year a point or more drifts from the largest other culture to the
//           ruler's home culture (the culture of the capital's region). Kin cultures (same family) and
//           large towns blend faster; a town where the ruler's faith is under half its people resists.
//           When the ruler's culture passes half, the region adopts it: its rcg/rcs tags switch, so the
//           character, customs and regiment of its buildings follow, and the clash rule sees the new culture.
//  Faith:   the engine's own religion shares, read live. They move by temples, priests and rulers as before.
// The engine does not save hidden resources, so adopted cultures are re-applied on every campaign load.
local LCFG = { settleYears = 10, perYear = 1, kin = 1, big = 1, faithGap = 1, max = 3, adoptAt = 50 }
local function lstore() {
    try {
        if (!("dlvaLayers" in ::persistent)) ::persistent.dlvaLayers <- { cult = {}, adopted = {}, lastYear = -1, news = [] }
        return ::persistent.dlvaLayers
    } catch (e) { return null }
}
local function adoptedOf(n) { local s = lstore(); return (s != null && n != null && n in s.adopted) ? s.adopted[n] : null }
