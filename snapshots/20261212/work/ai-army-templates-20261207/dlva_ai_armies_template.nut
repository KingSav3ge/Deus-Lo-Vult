// ============================================================================
// DLVA AI army templates v3 (12-09: settlement-type templates weighted by castle/city mix, start templates,
//   castle-only units only in castles; v2: role stand-ins, small-treasury reserve, spend cap, skip log)
//
// Each AI faction has a few signature ("core") army templates and some quick
// ones (levy, relief, raid). Once per AI faction turn this module:
//   1. picks the faction's active template, weighted by its personality (the
//      reigns behaviour type, world era, temperament when dlva_ai_reigns exports
//      it, and the faction's playstyle tag) and kept for STICK_TURNS turns;
//   2. steers the engine's own recruiting toward that template's mix of unit
//      categories (setProductionControllers hook -> setRecruitBias);
//   2b. a quick template (relief, defence, levy, raid) replaces it for one settlement when that settlement is
//      besieged, the faction is short of land units, or a raid roll scaled by personality comes up; fleets are
//      topped up separately, only for factions with sea access;
//   3. tops the faction up toward the template: it queues at most a few units
//      the settlement can recruit right now (Settlement.recruitmentOption /
//      queueRecruitmentOption, which pay from the treasury), never below a
//      money reserve, never from an empty pool. If the engine did not charge,
//      the module charges the cost itself and logs it: no free units.
// Nothing is created out of thin air and no army is reshaped by script.
//
// Console: sq ::dlva_armies_list()   active template per faction
//          sq ::dlva_armies_show("england")
//          sq ::dlva_armies_dry(true|false)   dry run: log what would be queued, queue nothing
// Log lines start with "[ARMIES]".
// ============================================================================

local PREFIX = "[ARMIES] "
local function am_log(m) { println(PREFIX + m) }

local DATA = @@DATA@@

local S = DATA.settings
// DATA is compact: unit names are indices into DATA.units, roles into DATA.roles, kinds and purposes likewise.
// Each template row: [id, kind, from, to, purpose, weight, [[unit, count, role, [fallback units]], ...]]
local function expand_templates() {
    local name_role = {}
    foreach (nm, fd in DATA.factions) {
        local out = []
        foreach (row in fd.t) {
            local slots = []
            foreach (sl in row[6]) {
                local fb = []
                foreach (x in sl[3]) fb.append(DATA.units[x])
                local role = DATA.roles[sl[2]]
                slots.append({ type = DATA.units[sl[0]], count = sl[1], role = role, fb = fb })
                name_role[DATA.units[sl[0]]] <- role
            }
            // v3: row[7] = [settlement type 0 either / 1 castle / 2 city, castle cover, city cover, start template 0/1]
            local st = row.len() > 7 ? row[7] : [0, 1.0, 1.0, 0]
            out.append({ id = row[0], kind = DATA.kinds[row[1]], from = row[2], to = row[3], purpose = DATA.purposes[row[4]],
                         weight = row[5], slots = slots, stype = st[0], cc = st[1], cy = st[2], start = st[3] == 1 })
        }
        fd.templates <- out
    }
    return name_role
}
local NAME_ROLE = expand_templates()
local CASTLE_ONLY = {}                     // v3: units the EDB offers only at castle levels
foreach (x in ("castle_only" in DATA ? DATA.castle_only : [])) CASTLE_ONLY[DATA.units[x]] <- true
local am = { ready = false, warned = {}, active = {}, since = {}, role_of = {}, era_at = {}, skip_at = {}, dry = S.dry_run, bias_ok = null, cls = null }

// ---------------------------------------------------------------- helpers (same patterns as dlva_ai_reigns)
local function get(o, k) {
    if (o == null) return null
    try { local v = o[k]; if (typeof v == "function") v = v.call(o); return v } catch (e) {}
    return null
}
local function num(v, d) { if (v == null) return d; try { return v.tofloat() } catch (e) {} return d }
local function truthy(v) { return v == true || v == 1 }
local function warn_once(key, m) { if (key in am.warned) return; am.warned[key] <- true; am_log(m) }
local function fname(f) {
    if (f == null) return null
    try { local v = f.name; if (typeof v == "string" && v.len() > 0) return v } catch (e) {}
    return null
}
local function is_player(f) { return truthy(get(f, "isPlayerControlled")) }
local function camp() {
    try { local c = ::Campaign.current(); if (c != null && truthy(get(c, "isOpen"))) return c } catch (e) {}
    return null
}
local function enumv(tbl, name, fallback) { try { return ::Enum[tbl][name] } catch (e) {} return fallback }
local function bridge(n) {
    try { local t = getroottable()["game"]; if (n in t) return [t, t[n]] } catch (e) {}
    return null
}
local function counter_get(name) {
    foreach (n in ["getEventCounter", "eventCounter"]) {
        local b = bridge(n)
        if (b == null) continue
        try { local v = b[1].call(b[0], name); return v == null ? 0 : v.tointeger() } catch (e) {}
    }
    return 0
}
local function turn_now() {
    local c = camp()
    foreach (k in ["turnNumber", "currentTurn", "turn"]) { local v = get(c, k); if (v != null) return num(v, 0.0).tointeger() }
    return 0
}
local function year_now() { local c = camp(); return num(get(c, "year"), 1180.0).tointeger() }
local function era_name(y) {
    foreach (e in DATA.eras) if (y >= e.from && y < e.to) return e.name
    return DATA.eras[DATA.eras.len() - 1].name
}

// ---------------------------------------------------------------- unit roles (same nine roles as the roster audit)
local function has_attr(t, a) { try { return t.hasAttribute(a) == true } catch (e) {} return false }
local function role_of_type(t) {
    if (t == null) return null
    local idx = get(t, "index")
    if (idx != null && idx in am.role_of) return am.role_of[idx]
    local cat = get(t, "category"), cls = get(t, "unitClass"), r = null, tn = get(t, "name")
    if (tn != null && tn in NAME_ROLE) r = NAME_ROLE[tn]                       // the template data's own role
    else if (has_attr(t, "general_unit")) r = "general"
    else if (cat == enumv("UnitCategory", "siege", 2)) r = "siege"
    else if (cat == enumv("UnitCategory", "ship", 4)) r = "naval"
    else if (cat == enumv("UnitCategory", "nonCombatant", 3)) r = null
    else if (has_attr(t, "gunpowder_unit")) r = "gunpowder"
    else if (cat == enumv("UnitCategory", "cavalry", 1)) {
        if (cls == enumv("UnitClass", "missile", 4) || cls == enumv("UnitClass", "skirmish", 2)) r = "missile_cav"
        else if (cls == enumv("UnitClass", "light", 1)) r = "light_cav"
        else r = "shock_cav"
    } else if (cat == enumv("UnitCategory", "infantry", 0)) {
        if (cls == enumv("UnitClass", "missile", 4) || cls == enumv("UnitClass", "skirmish", 2)) r = "missile_inf"
        else if (cls == enumv("UnitClass", "spearmen", 3)) r = "spear"
        else r = "melee_inf"
    }
    if (idx != null) am.role_of[idx] <- r
    return r
}
local function slot_role(slot) {
    if ("role" in slot && slot.role != null) return slot.role
    local t = null
    try { t = ::units.get(slot.type) } catch (e) {}
    return role_of_type(t)
}

// ---------------------------------------------------------------- personality
// dlva_ai_reigns keeps its state local; it exports nothing but console helpers today. If the small accessor in
// DESIGN.md (patch plan) is added there, temperament and ambition come from it; otherwise from the counters reigns
// already writes (world era) and the behaviour type built into DATA.
local function personality(nm) {
    local p = { type = nm in DATA.factions ? DATA.factions[nm].type : null, temp = null, era = null, play = null, play2 = null }
    if (nm in DATA.factions) { p.play = DATA.factions[nm].play; p.play2 = DATA.factions[nm].play2 }
    try {
        if (getroottable().rawin("dlva_reigns_state")) {
            local s = getroottable().dlva_reigns_state(nm)
            if (s != null) { if ("type" in s) p.type = s.type; if ("temp" in s) p.temp = s.temp; if ("era" in s) p.era = s.era }
        }
    } catch (e) { warn_once("rs", "dlva_reigns_state failed: " + e) }
    if (p.era == null) {
        local e = counter_get("dlva6_era") - 1
        if (e >= 0 && e < DATA.world_eras.len()) p.era = DATA.world_eras[e]
    }
    return p
}
local function group_of(type) {
    if (type == null) return null
    foreach (g, ts in DATA.type_groups) foreach (t in ts) if (t == type) return g
    return null
}
local function wget(tbl, k1, k2) {
    if (k1 == null || !(k1 in tbl)) return 1.0
    local row = tbl[k1]
    return (k2 in row) ? row[k2] : 1.0
}

// ---------------------------------------------------------------- template choice
// a template is usable once its era has begun (year >= from); in its own era (year < to) it gets a bonus, and an
// older era's template stays as a fallback at reduced weight, so a faction is never left without one
local function fits_era(tp, y) { return y >= tp.from }
local function template_weight(tp, p, y) {
    local w = (tp.kind == "quick" ? S.quick_weight : 1.0) * (0.25 + 0.75 * tp.weight)   // data weight 0-1: 1 = signature
    w *= y < tp.to ? S.current_era_bonus : S.old_era_factor
    w *= wget(DATA.w_group, group_of(p.type), tp.purpose)
    w *= wget(DATA.w_temp, p.temp, tp.purpose)
    w *= wget(DATA.w_era, p.era, tp.purpose)
    w *= wget(DATA.w_play, p.play, tp.purpose)
    w *= 1.0 + 0.5 * (wget(DATA.w_play, p.play2, tp.purpose) - 1.0)                    // secondary tag at half strength
    // v3: how much of the template the faction's settlements can recruit, by its castle/city mix (p.castle, 0-1)
    if ("castle" in p && p.castle != null) {
        local m = p.castle * tp.cc + (1.0 - p.castle) * tp.cy
        w *= m < S.min_mix ? S.min_mix : m
    }
    if (tp.start && y < S.start_until) w *= S.start_bonus                                 // v3: start templates lead early
    return w
}
local function hash(s) {   // as dlva_ai_reigns: deterministic, so a reload picks the same template
    local h = 2166136261
    for (local i = 0; i < s.len(); i++) h = ((h ^ s[i]) * 16777619) & 0x7fffffff
    return h
}
// a weighted draw among the faction's core templates, seeded by faction and stick period: the personality
// shifts the odds (a conqueror fields its siege army more often), and the faction rotates its signature armies
local function pick_core(nm, p, period) {
    local era = year_now(), pool = [], sum = 0.0
    foreach (tp in DATA.factions[nm].templates) {
        if (tp.kind != "core" || !fits_era(tp, era)) continue
        local w = template_weight(tp, p, era)
        w = w * w                                   // sharpen: the favourite wins most periods, not all
        pool.append([w, tp]); sum += w
    }
    if (pool.len() == 0) return null
    local x = (hash(nm + "|" + period) % 10000) / 10000.0 * sum
    foreach (row in pool) { x -= row[0]; if (x <= 0) return row[1] }
    return pool[pool.len() - 1][1]
}
local function pick_quick(nm, p, purposes) {
    local era = year_now(), best = null, bestw = -1.0
    foreach (tp in DATA.factions[nm].templates) {
        if (tp.kind != "quick" || !fits_era(tp, era)) continue
        local ok = false
        foreach (x in purposes) if (x == tp.purpose) ok = true
        if (!ok) continue
        local w = template_weight(tp, p, era)
        if (w > bestw) { bestw = w; best = tp }
    }
    return best
}
local function active_template(f, nm, p, turn) {
    local cur = nm in am.active ? am.active[nm] : null, en = era_name(year_now())
    local era_changed = !(nm in am.era_at) || am.era_at[nm] != en
    am.era_at[nm] <- en
    if (cur != null && !era_changed && turn - am.since[nm] < S.stick_turns) return cur
    local tp = pick_core(nm, p, turn / S.stick_turns)
    if (tp != null && (cur == null || tp.id != cur.id)) am_log(nm + ": core template " + tp.id + " (" + tp.purpose + ")")
    am.active[nm] <- tp
    am.since[nm] <- turn
    return tp
}

// ---------------------------------------------------------------- reading the faction
local function land_roles(f) {
    local have = {}, total = 0, ships = 0
    local n = num(get(f, "armyCount"), 0.0).tointeger()
    for (local i = 0; i < n; i++) {
        local a = null
        try { a = f.army(i) } catch (e) { continue }
        if (a == null) continue
        local u = num(get(a, "unitCount"), 0.0).tointeger()
        for (local j = 0; j < u; j++) {
            local unit = null
            try { unit = a.unit(j) } catch (e) { continue }
            local r = role_of_type(get(unit, "type"))
            if (r == null || r == "general") continue
            if (r == "naval") { ships++; continue }
            have[r] <- (r in have ? have[r] : 0) + 1
            total++
        }
    }
    return { have = have, total = total, ships = ships }
}
local function template_shares(tp) {
    local want = {}, total = 0
    foreach (slot in tp.slots) {
        local r = slot_role(slot)
        if (r == null || r == "general" || (tp.kind != "naval" && r == "naval")) continue
        want[r] <- (r in want ? want[r] : 0) + slot.count
        total += slot.count
    }
    return { want = want, total = total }
}
// roles ordered by how far the faction falls short of the template's share, biggest gap first
local function deficits(tp, cur) {
    local ts = template_shares(tp), out = []
    if (ts.total == 0) return out
    foreach (r, c in ts.want) {
        local share = c.tofloat() / ts.total
        local now = cur.total > 0 ? (r in cur.have ? cur.have[r] : 0).tofloat() / cur.total : 0.0
        if (share - now > S.min_gap) out.append([share - now, r])
    }
    // v3: a faction whose mix already matches but which is smaller than one full template army still grows, in the
    // template's own proportions (closest-to-short role first)
    if (out.len() == 0 && cur.total < ts.total)
        foreach (r, c in ts.want) out.append([c.tofloat() / ts.total - (cur.total > 0 ? (r in cur.have ? cur.have[r] : 0).tofloat() / cur.total : 0.0), r])
    out.sort(@(a, b) b[0] <=> a[0])
    return out
}
local function is_castle(s) { return truthy(get(s, "isCastle")) }
local function castle_share(f) {
    local n = num(get(f, "settlementCount"), 0.0).tointeger(), c = 0
    if (n == 0) return null
    for (local i = 0; i < n; i++) { local s = null; try { s = f.settlement(i) } catch (e) { continue } if (s != null && is_castle(s)) c++ }
    return c.tofloat() / n
}
local function besieged(s) { try { return s.siege(0) != null } catch (e) {} return false }

// ---------------------------------------------------------------- recruiting toward a template
local function pool_available(s, t) {
    local idx = get(t, "index")
    local n = num(get(s, "recruitPoolCount"), 0.0).tointeger()
    for (local l = 0; l < n; l++) {
        local p = null
        try { p = s.recruitPool(l) } catch (e) { continue }
        if (p != null && get(p, "unitTypeIndex") == idx) return num(get(p, "available"), 0.0)
    }
    return n == 0 ? 1.0 : 0.0     // no pool data: leave the decision to queueRecruitmentOption
}
// v2: when no unit of a role can be recruited here, the nearest roles stand in, in this order. 1180 recruitment is
// regional (hidden resources, religion shares), so a template's signature role is often missing at the start.
local NEAR_ROLE = {
    spear = ["melee_inf", "missile_inf"], melee_inf = ["spear", "missile_inf"], missile_inf = ["spear", "melee_inf"],
    gunpowder = ["missile_inf", "spear"], light_cav = ["missile_cav", "shock_cav", "missile_inf"],
    shock_cav = ["light_cav", "melee_inf", "spear"], missile_cav = ["light_cav", "missile_inf", "shock_cav"],
    siege = []
}
local LAST_RESORT = ["spear", "melee_inf", "missile_inf", "light_cav", "missile_cav", "shock_cav"]
// the option to queue for one role: the template's own type first, then its fallbacks, then any unit of the role.
// st counts why options were passed over (st.pool: the pool was empty).
local function option_for(s, tp, role, st) {
    local names = []
    local nameSet = {}
    foreach (slot in tp.slots) if (slot_role(slot) == role) { names.append(slot.type); foreach (x in slot.fb) names.append(x) }
    foreach (x in names) nameSet[x] <- true
    local opts = get(s, "recruitmentOptions")
    local n = opts == null ? 0 : num(get(opts, "count"), 0.0).tointeger()
    local byName = {}, anyRole = null
    for (local i = 0; i < n; i++) {
        local o = null
        try { o = s.recruitmentOption(i) } catch (e) { continue }
        if (o == null || num(get(o, "agentType"), -1.0) >= 0) continue
        local t = get(o, "unitType")
        if (t == null) continue
        local r = role_of_type(t), tn = get(t, "name")
        if (tn != null && tn in CASTLE_ONLY && !is_castle(s)) continue      // v3: castle-only units only in castles
        if (r != role && !(tn != null && tn in nameSet)) continue
        if (pool_available(s, t) < 1.0) { st.pool++; continue }
        local pick = [i, num(get(o, "cost"), 0.0).tointeger(), role]
        if (tn != null && !(tn in byName)) byName[tn] <- pick
        if (anyRole == null && r == role) anyRole = pick
    }
    foreach (nmx in names) if (nmx in byName) return byName[nmx]
    return anyRole
}
// the money the faction keeps back. v2: the fixed floor never takes more than floor_frac of a small treasury, so a
// one-town realm with 1,500 denari can still buy a militia unit
local function reserve(f, p) {
    local start = num(get(f, "treasuryAtTurnStart"), 0.0)
    local r = start * S.reserve_frac * wget(DATA.w_temp_reserve, p.temp, "x")
    local fl = S.reserve_floor.tofloat()
    if (fl > start * S.floor_frac) fl = start * S.floor_frac
    return r < fl ? fl : r
}
local function queue_one(f, nm, s, pick, why) {
    local before = num(get(f, "money"), 0.0).tointeger()
    if (am.dry) { am_log("DRY " + nm + " @ " + get(s, "name") + ": would queue option " + pick[0] + " for " + pick[1] + " (" + why + ")"); return true }
    local ok = false
    try { ok = s.queueRecruitmentOption(pick[0]) == true } catch (e) { warn_once("q", "queueRecruitmentOption failed: " + e); return false }
    if (!ok) return false
    local after = num(get(f, "money"), 0.0).tointeger()
    if (after >= before && pick[1] > 0) {     // honest cost: the engine did not charge, so charge here
        try { f.money = before - pick[1] } catch (e) { warn_once("m", "money not writable: " + e) }
        warn_once("charge", "queueRecruitmentOption did not charge the treasury; the module charges the cost itself")
    }
    am_log(nm + " @ " + get(s, "name") + ": queued for " + pick[1] + " (" + why + ")")
    return true
}
// quick templates replace the core one for a settlement when: it is besieged (relief or defence); the faction has
// few land units (relief, levy or defence); or, for one settlement per turn, a raid roll scaled by how much the
// personality likes raiding
local function quick_for(nm, p0, s, cur, turn, i) {
    local p = clone p0
    p.castle = is_castle(s) ? 1.0 : 0.0                                     // v3: the quick template fits this settlement
    if (besieged(s)) { local q = pick_quick(nm, p, ["relief", "defence", "levy"]); if (q != null) return [q, "besieged"] }
    if (cur.total < S.levy_below) { local q = pick_quick(nm, p, ["levy", "relief", "defence"]); if (q != null) return [q, "small army"] }
    if (i == 0) {
        local q = pick_quick(nm, p, ["raid"])
        if (q != null) {
            local chance = S.raid_chance * template_weight(q, p, year_now()) / S.quick_weight
            if (chance > S.raid_cap) chance = S.raid_cap
            if ((hash(nm + "|raid|" + turn) % 10000) / 10000.0 < chance) return [q, "raid"]
        }
    }
    return null
}
// v2 skip log: when a faction queues nothing in a turn, one line says why, at most once per faction per log_every turns
local SKIP_ORDER = ["spend_cap", "below_reserve", "pool_empty", "no_option", "queue_full", "no_template"]
local function log_skip(nm, turn, st) {
    if (nm in am.skip_at && turn - am.skip_at[nm] < S.log_every) return
    foreach (k in SKIP_ORDER) if (st[k] > 0) {
        am.skip_at[nm] <- turn
        am_log("SKIP " + nm + ": " + k + (st.detail.len() > 0 ? " (" + st.detail + ")" : ""))
        return
    }
}
local function top_up(f, nm, p, tp, turn) {
    local cur = land_roles(f), queued = 0, spent = 0
    local floor = reserve(f, p)
    // v2 spend cap: at most spend_frac of the turn-start treasury per faction-turn; a faction short of land units
    // (levy_below) may still buy one unit over the cap, never below the reserve
    local cap = num(get(f, "treasuryAtTurnStart"), 0.0) * S.spend_frac
    local st = { spend_cap = 0, below_reserve = 0, pool_empty = 0, no_option = 0, queue_full = 0, no_template = 0, detail = "" }
    local n = num(get(f, "settlementCount"), 0.0).tointeger()
    for (local i = 0; i < n && queued < S.max_queue_faction; i++) {
        local s = null
        try { s = f.settlement(i) } catch (e) { continue }
        if (s == null) continue
        if (num(get(s, "recruitmentQueueCount"), 0.0) >= S.max_queue_depth) { st.queue_full++; continue }
        local use = tp, why = tp == null ? null : tp.id
        local q = quick_for(nm, p, s, cur, turn, i)
        if (q != null) { use = q[0]; why = q[0].id + " (" + q[1] + ")" }
        if (use == null) { st.no_template++; continue }
        local tried = {}, roles = []
        foreach (d in deficits(use, cur)) { roles.append([d[1], d[1]]); tried[d[1]] <- true }
        foreach (d in deficits(use, cur)) foreach (x in (d[1] in NEAR_ROLE ? NEAR_ROLE[d[1]] : []))
            if (!(x in tried)) { roles.append([x, d[1]]); tried[x] <- true }
        if (roles.len() > 0 && cur.total < S.levy_below)      // a small army takes any foot or horse it can get
            foreach (x in LAST_RESORT) if (!(x in tried)) { roles.append([x, roles[0][1]]); tried[x] <- true }
        if (roles.len() == 0) continue                        // the army already matches the template
        local pc = { pool = 0 }, any = false
        foreach (rr in roles) {
            local pick = option_for(s, use, rr[0], pc)
            if (pick == null) continue
            any = true
            local money = num(get(f, "money"), 0.0) - (am.dry ? spent : 0)   // a dry run spends nothing; count it anyway
            if (money - pick[1] < floor) { st.below_reserve++; st.detail = rr[0] + " " + pick[1] + " vs " + money.tointeger() + " - floor " + floor.tointeger(); continue }
            if (spent + pick[1] > cap && !(queued == 0 && cur.total < S.levy_below)) { st.spend_cap++; st.detail = "spent " + spent + " + " + pick[1] + " > cap " + cap.tointeger(); continue }
            local tag = rr[0] == rr[1] ? rr[0] : rr[0] + " for " + rr[1]
            if (queue_one(f, nm, s, pick, why + ": " + tag)) {
                queued++
                spent += pick[1]
                cur.have[rr[0]] <- (rr[0] in cur.have ? cur.have[rr[0]] : 0) + 1
                cur.total++
            }
            break                                             // one unit per settlement per turn
        }
        if (!any) {
            if (pc.pool > 0) st.pool_empty++
            else { st.no_option++; if (st.detail == "") st.detail = "roles " + roles[0][1] + "..; " + get(s, "name") }
        }
    }
    if (queued == 0) log_skip(nm, turn, st)
    return cur
}
// fleets: only for factions with sea access; at most one ship per turn, in a port, toward the current naval
// template's ship count (scaled by how much the personality values a fleet), with a larger money reserve
local function naval_top_up(f, nm, p, cur, turn) {
    if (!truthy(get(f, "hasSeaAccess"))) return
    local y = year_now(), best = null, bestw = -1.0
    foreach (tp in DATA.factions[nm].templates) {
        if (tp.kind != "naval" || !fits_era(tp, y)) continue
        local w = template_weight(tp, p, y)
        if (w > bestw) { bestw = w; best = tp }
    }
    if (best == null) return
    local ts = template_shares(best)
    local mult = bestw < 0.5 ? 0.5 : (bestw > 1.5 ? 1.5 : bestw)
    if (cur.ships >= (ts.total * mult).tointeger()) return
    local floor = reserve(f, p) * S.naval_reserve_mult
    local n = num(get(f, "settlementCount"), 0.0).tointeger()
    for (local i = 0; i < n; i++) {
        local s = null
        try { s = f.settlement(i) } catch (e) { continue }
        if (s == null || !truthy(get(s, "hasPort")) || num(get(s, "recruitmentQueueCount"), 0.0) >= S.max_queue_depth) continue
        local pick = option_for(s, best, "naval", { pool = 0 })
        if (pick == null || num(get(f, "money"), 0.0) - pick[1] < floor) continue
        if (queue_one(f, nm, s, pick, best.id + ": naval")) return
    }
}

// ---------------------------------------------------------------- soft steering: category biases
local function class_of_role(r) {
    if (am.cls == null) am.cls = {
        spear = enumv("UnitCategoryClass", "spearmenInfantry", null), melee_inf = enumv("UnitCategoryClass", "heavyInfantry", null),
        missile_inf = enumv("UnitCategoryClass", "missileInfantry", null), gunpowder = enumv("UnitCategoryClass", "missileInfantry", null),
        light_cav = enumv("UnitCategoryClass", "lightCavalry", null), shock_cav = enumv("UnitCategoryClass", "heavyCavalry", null),
        missile_cav = enumv("UnitCategoryClass", "missileCavalry", null), siege = enumv("UnitCategoryClass", "siegeWeapon", null),
        naval = enumv("UnitCategoryClass", "battleShip", null)
    }
    return r in am.cls ? am.cls[r] : null
}
local function steer_bias(pai) {
    local f = get(get(pai, "aiFaction"), "faction"), nm = fname(f)
    if (nm == null || !(nm in am.active) || am.active[nm] == null || is_player(f)) return
    local ts = template_shares(am.active[nm])
    if (ts.total == 0) return
    local even = 1.0 / 8.0
    foreach (r, c in ts.want) {
        local k = class_of_role(r)
        if (k == null) continue
        local cur = null
        try { cur = pai.recruitBias(k) } catch (e) { warn_once("rb", "recruitBias not readable: " + e); return }
        if (cur == null) { warn_once("rbn", "recruitBias(" + k + ") is null; category index scheme differs (see DESIGN.md T-A2)"); return }
        local mult = 1.0 + S.bias_strength * (c.tofloat() / ts.total - even) / even
        local v = (cur * (mult < 0.5 ? 0.5 : (mult > 2.0 ? 2.0 : mult))).tointeger()
        try { if (pai.setRecruitBias(k, v) != true) warn_once("rbw", "setRecruitBias refused " + k) } catch (e) { warn_once("rbe", "setRecruitBias failed: " + e); return }
    }
}

// ---------------------------------------------------------------- turn
local function on_turn(f) {
    local nm = fname(f)
    if (nm == null || is_player(f) || !(nm in DATA.factions)) return
    local turn = turn_now()
    local p = personality(nm)
    p.castle <- castle_share(f)
    local tp = active_template(f, nm, p, turn)
    local cur = top_up(f, nm, p, tp, turn)
    naval_top_up(f, nm, p, cur, turn)
}
local function init() {
    if (camp() == null) return
    am.ready = true
}

local function listen(name, handler) { try { ::events.on(name, handler) } catch (e) { am_log("events.on(" + name + ") failed: " + e) } }
listen("campaignMapLoaded", @(...) init())
listen("unloadCampaign", function(...) { am.ready = false; am.active = {}; am.since = {}; am.role_of = {}; am.era_at = {}; am.skip_at = {}; am.cls = null })
listen("FactionTurnStart", function(e) {
    if (!am.ready) init()
    if (!am.ready || !S.enabled) return
    try { on_turn(get(e, "faction")) } catch (err) { warn_once("turn", "turn: " + err) }
})
listen("setProductionControllers", function(pai, ...) {
    if (am.ready && S.enabled && S.bias_strength > 0) try { steer_bias(pai) } catch (e) { warn_once("spc", "setProductionControllers: " + e) }
})

getroottable().dlva_armies_list <- function() {
    foreach (nm, tp in am.active) am_log(nm + ": " + (tp == null ? "-" : tp.id + " (" + tp.purpose + ")"))
}
getroottable().dlva_armies_show <- function(nm) {
    if (!(nm in DATA.factions)) { am_log(nm + ": no templates"); return }
    local p = personality(nm)
    local y = year_now()
    am_log(nm + ": type " + p.type + ", temperament " + p.temp + ", world era " + p.era + ", playstyle " + p.play + "/" + p.play2 + ", " + y + " (" + era_name(y) + ")")
    foreach (tp in DATA.factions[nm].templates) am_log("  " + tp.id + " " + tp.kind + " " + tp.from + "-" + tp.to + " " + tp.purpose + (fits_era(tp, y) ? " weight " + template_weight(tp, p, y) : " (not yet)"))
}
getroottable().dlva_armies_dry <- function(on) { am.dry = on == true; am_log("dry run " + (am.dry ? "on" : "off")) }

// start now if a campaign is already up (main.nut requires modules inside campaignMapLoaded)
try { init() } catch (err) { am_log("init at load failed: " + err) }
am_log("module loaded (v3): " + DATA.factions.len() + " factions with templates, dry run " + (am.dry ? "on" : "off"))
