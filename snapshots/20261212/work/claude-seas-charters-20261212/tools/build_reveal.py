"""Build the DLVA 'known world' reveal block for campaign_script.txt.

At the local player's first turn, reveal (explored terrain + remembered settlements, M2EX
reveal_region without 'live') the regions a 1180 realm would plausibly know:
  1. its own regions
  2. every region bordering them by land, or within SEA_REACH tiles across open sea
  3. the capital region of every realm that owns anything in (2)          (its neighbours)
  4. the capital region of every realm whose capital lies within KNOWN_RADIUS of its own
     (MAJOR_RADIUS for realms with MAJOR_REGIONS+ regions)                 (wider known world)
  5. pilgrimage/holy centres of its faith, where a region exists          (faith geography)
Rebel (slave) land counts only in (2).

Reads the LIVE install. Writes out/reveal_block.txt and out/reveal_report.json.
"""
import json, re, sys, collections, math
from pathlib import Path
import numpy as np
from scipy import ndimage
from PIL import Image

MOD = Path("C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data")
OUT = Path(__file__).resolve().parent.parent / "out"
SEA = 0x298CE9
SEA_KNOWN = 30        # tiles of sea off every revealed coast also revealed (v3, Ian 12-05: known waters were black)
SEA_R = 20            # reveal_radius circle size used to cover those waters
# v4 (12-12, globe map): whole seas. A realm knows a sea when its own coast lies on it, or when the 30-tile
# rule already shows it BASIN_SHARE of it. Boxes are lon0, lat0, lon1, lat1 (real coordinates; tools/lonlat.py).
BASIN_SHARE = 0.25
BASINS = {
    "North Sea and Channel": [(-5.5, 48.5, 2.5, 51.2), (-3, 51, 9, 59.5), (6, 55, 12.8, 59.5)],
    "Irish and Celtic Sea": [(-11, 49, -2.5, 56.5)],
    "Bay of Biscay": [(-10.5, 43, -1, 49)],
    "Iberian coast": [(-11.5, 35, -5.5, 44)],
    "Norwegian Sea": [(-9, 57.5, 12, 66)],
    "Baltic": [(9.5, 53.5, 30.5, 66)],
    "Western Mediterranean": [(-6, 35, 9.5, 44.6), (8, 37, 16, 44.6)],
    "Adriatic": [(12, 40, 20, 46)],
    "Central Mediterranean": [(9.5, 30, 22.5, 40)],
    "Aegean": [(22, 34.8, 28.5, 41.2)],
    "Eastern Mediterranean": [(22, 30.5, 36.5, 37)],
    "Black Sea": [(27, 40.8, 42, 47.5)],
    "Caspian": [(46.5, 36, 55, 47.5)],
    "Red Sea": [(32, 12.3, 43.5, 30)],
    "Persian Gulf": [(47, 23.5, 57, 31)],
    "Arabian Sea": [(43, 8, 76, 25.8)],
}
# the pilgrim and crusade road to Jerusalem and Constantinople
FAITH_SEAS = {"catholic": ["Central Mediterranean", "Aegean", "Eastern Mediterranean"], "orthodox": ["Aegean", "Eastern Mediterranean"]}
SEA_REACH = 15        # tiles (~180 km): Dover, Otranto, Sicily-Tunis, Bosporus, Oresund
KNOWN_RADIUS = 110    # tiles (~1300 km) capital to capital
MAJOR_RADIUS = 220    # tiles for large realms (embassies, trade, crusade)
MAJOR_REGIONS = 15
ISOLATED_RADIUS = 300
# 2026-12-05 rule v2 (Ian: starting knowledge too thin):
#  - neighbours (realms owning land in the border ring): ALL their regions, not just the capital
#  - faith sphere: every region held by a realm of the same Old-World faith family within SPHERE_RADIUS
#    (Latin Christendom, Orthodox world, Dar al-Islam), i.e. pilgrims, clergy, merchants, envoys
SPHERE = {"catholic": "latin", "orthodox": "orthodox", "islam": "islam", "shia": "islam", "ibadi": "islam"}
SPHERE_RADIUS = 450
REL_FIX = {"kyiv": "orthodox", "vladimir": "orthodox", "hejaz": "islam", "cilicia": "oriental"}  # tiles, for realms whose border and nearby world touch no realm (Iceland)
# ties the distance rules miss (sea lanes on a stretched northern map)
EXTRA = {"iceland": ["norway"], "norway": ["iceland", "scotland", "ireland"]}
HOLY = {
    "catholic": ["Rome", "Jerusalem", "Constantinople", "Santiago de Compostela", "Santiago"],
    "orthodox": ["Constantinople", "Jerusalem", "Rome"],
    "islam": ["Mecca", "Makkah", "Medina", "Jerusalem", "Baghdad", "Cairo", "Damascus"],
    "shia": ["Mecca", "Makkah", "Medina", "Karbala", "Kufa", "Baghdad"],
}

def parse_regions(path):
    lines = [l.split(";")[0].rstrip() for l in path.read_text(encoding="latin-1").splitlines()]
    regs, i = [], 0
    while i < len(lines):
        l = lines[i]
        if l and not l[0].isspace():
            blk = [l.strip()]
            j = i + 1
            while j < len(lines) and (lines[j].strip() == "" or lines[j][0].isspace()) and len(blk) < 7:
                s = lines[j].strip()
                if s and not s.startswith("legion:"): blk.append(s)
                j += 1
            if len(blk) >= 5 and re.fullmatch(r"\d+ \d+ \d+", blk[4]):
                r, g, b = map(int, blk[4].split())
                regs.append(dict(name=blk[0], city=blk[1], rgb=(r << 16) | (g << 8) | b))
            i = j
        else:
            i += 1
    return regs

def parse_strat(path):
    own, caps, leaders, fac, lvl, cur = collections.OrderedDict(), {}, {}, None, {}, None
    for l in path.read_text(encoding="latin-1").splitlines():
        s = l.split(";")[0].strip()
        m = re.match(r"faction\s+([A-Za-z0-9_]+)\s*,", s)
        if m: fac = m.group(1); own.setdefault(fac, []); continue
        if l[:1] and not l[0].isspace() and re.match(r"(faction_relationships|region)\b", s): fac = None; continue  # diplomacy / region-data sections after the factions
        m = re.match(r"level\s+(\S+)", s)
        if m: cur = m.group(1); continue
        m = re.match(r"region\s+(\S+)", s)
        if m and fac: own[fac].append(m.group(1)); lvl[m.group(1)] = cur; continue
        m = re.match(r"character\s.*\bleader\b.*x\s+(\d+),\s*y\s+(\d+)", s)
        if m and fac and fac not in leaders: leaders[fac] = (int(m.group(1)), int(m.group(2)))
    return own, leaders, lvl

def parse_religion(path):
    rel, fac = {}, None
    for l in path.read_text(encoding="latin-1").splitlines():
        s = l.split(";")[0].split()
        if len(s) >= 2 and s[0] == "faction": fac = s[1]
        elif len(s) >= 2 and s[0] == "religion" and fac: rel[fac] = s[1]
    return rel

def main():
    regs = parse_regions(MOD / "world/maps/base/descr_regions.txt")
    byrgb = {r["rgb"]: r for r in regs}
    byname = {r["name"]: r for r in regs}
    bycity = {}
    for r in regs: bycity.setdefault(r["city"].replace("_", " ").lower(), r["name"])
    own, leaders, lvl = parse_strat(MOD / "world/maps/campaign/imperial_campaign/descr_strat.txt")
    rel = parse_religion(MOD / "descr_sm_factions.txt")
    rel.update({k: v for k, v in REL_FIX.items() if not rel.get(k)})

    im = np.array(Image.open(MOD / "world/maps/base/map_regions.tga").convert("RGB")).astype(np.int64)
    H, W = im.shape[:2]
    key = (im[:, :, 0] << 16) | (im[:, :, 1] << 8) | im[:, :, 2]
    # region id grid (-1 sea, -2 city/port/other); cities/ports take the region of a land neighbour
    names = [r["name"] for r in regs]
    idx = {r["rgb"]: i for i, r in enumerate(regs)}
    grid = np.full((H, W), -2, np.int32)
    for rgb, i in idx.items(): grid[key == rgb] = i
    grid[key == SEA] = -1
    # fill specials from neighbours
    ys, xs = np.where(grid == -2)
    for y, x in zip(ys, xs):
        for yy, xx in ((y-1, x), (y+1, x), (y, x-1), (y, x+1)):
            if 0 <= yy < H and 0 <= xx < W and grid[yy, xx] >= 0: grid[y, x] = grid[yy, xx]; break
    # land adjacency
    adj = collections.defaultdict(set)
    for a, b in ((grid[:, :-1], grid[:, 1:]), (grid[:-1, :], grid[1:, :])):
        m = (a >= 0) & (b >= 0) & (a != b)
        for p, q in set(zip(a[m].tolist(), b[m].tolist())): adj[p].add(q); adj[q].add(p)
    # sea reach: multi-source BFS through sea from each region's coast, SEA_REACH steps
    def dil(a):
        o = a.copy()
        o[1:, :] |= a[:-1, :]; o[:-1, :] |= a[1:, :]; o[:, 1:] |= a[:, :-1]; o[:, :-1] |= a[:, 1:]
        return o
    sea = grid == -1
    coast_regions = collections.defaultdict(set)
    land = grid >= 0
    # label: for each sea pixel, set of regions within reach is too big; do per-region dilation on a bbox
    for i in range(len(regs)):
        m = grid == i
        if not m.any(): continue
        yy, xx = np.where(m)
        y0, y1 = max(0, yy.min() - SEA_REACH - 1), min(H, yy.max() + SEA_REACH + 2)
        x0, x1 = max(0, xx.min() - SEA_REACH - 1), min(W, xx.max() + SEA_REACH + 2)
        sub = m[y0:y1, x0:x1]; ssea = sea[y0:y1, x0:x1]
        front = sub.copy(); reach = np.zeros_like(sub)
        for _ in range(SEA_REACH):
            front = dil(front) & ssea & ~reach
            if not front.any(): break
            reach |= front
        if not reach.any(): continue
        touch = dil(reach) & ~sub
        for j in np.unique(grid[y0:y1, x0:x1][touch]).tolist():
            if j >= 0 and j != i: coast_regions[i].add(j)
    near_of = {i: adj[i] | coast_regions[i] for i in range(len(regs))}

    # region centroids (strat coords: y up)
    cent = {}
    for i in range(len(regs)):
        yy, xx = np.where(grid == i)
        if len(yy): cent[i] = (float(xx.mean()), float(H - 1 - yy.mean()))
    owner = {}
    for f, rl in own.items():
        for rn in rl: owner[rn] = f
    RANK = {"huge_city": 6, "large_city": 5, "city": 4, "large_town": 3, "town": 2, "village": 1}
    def capital(f):
        # the realm's greatest city (ties: the leader's seat, then file order)
        best = max(RANK.get(lvl.get(r), 0) for r in own[f])
        top = [r for r in own[f] if RANK.get(lvl.get(r), 0) == best]
        if len(top) == 1: return top[0]
        if f in leaders:
            x, y = leaders[f]
            if 0 <= x < W and 0 <= y < H:
                g = grid[H - 1 - y, x]
                if g >= 0 and names[g] in top: return names[g]
        return top[0]
    caps = {f: capital(f) for f in own if f != "slave" and own[f]}
    capxy = {f: cent[idx[byname[c]["rgb"]]] for f, c in caps.items() if c in byname and idx[byname[c]["rgb"]] in cent}

    import lonlat
    ll = lonlat.fit()[0]
    yy8 = np.minimum((H - 1 - np.arange(H)) // 8, ll.shape[0] - 1); xx8 = np.arange(W) // 8
    lon, lat = ll[yy8][:, xx8, 0], ll[yy8][:, xx8, 1]
    owat = sea & (np.arange(W)[None, :] < 3000 + 250)
    lab, _ = ndimage.label(sea); sz = np.bincount(lab.ravel()); big_sea = sea & (sz[lab] > 400)   # no lakes or rivers
    basins = {}
    for n, bx in BASINS.items():
        m = np.zeros((H, W), bool)
        for a, b, c, d in bx: m |= (lon >= a) & (lon <= c) & (lat >= b) & (lat <= d)
        basins[n] = m & big_sea & owat
    basin_near = {n: set(np.unique(grid[ndimage.binary_dilation(m, iterations=2) & (grid >= 0)]).tolist()) for n, m in basins.items()}
    print({n: int(m.sum()) for n, m in basins.items()})

    report, blocks = {}, []
    for f in sorted(caps):
        mine = {idx[byname[r]["rgb"]] for r in own[f] if r in byname}
        ring = set()
        for i in mine: ring |= near_of[i]
        ring -= mine
        known_f = {owner.get(names[j]) for j in ring} - {None, "slave", f}
        big = len(mine) >= MAJOR_REGIONS
        # large realms, and isolated ones (islands, frontier outposts) whose border touches no realm, look further
        rad = MAJOR_RADIUS if (big or not known_f) else KNOWN_RADIUS
        if f in capxy:
            cx, cy = capxy[f]
            for g, (gx, gy) in capxy.items():
                if g != f and math.hypot(gx - cx, gy - cy) <= rad: known_f.add(g)
        if not known_f and f in capxy:
            for g, (gx, gy) in capxy.items():
                if g != f and math.hypot(gx - cx, gy - cy) <= ISOLATED_RADIUS: known_f.add(g)
        known_f |= {g for g in EXTRA.get(f, []) if g in caps}
        reveal = set(mine) | ring
        neigh = {owner.get(names[j]) for j in ring} - {None, "slave", f}
        for g in neigh:
            reveal |= {idx[byname[r]["rgb"]] for r in own.get(g, []) if r in byname}
        sph = SPHERE.get(rel.get(f))
        sphere_f = []
        if sph and f in capxy:
            cx, cy = capxy[f]
            for g in caps:
                if g != f and SPHERE.get(rel.get(g)) == sph and g in capxy and math.hypot(capxy[g][0] - cx, capxy[g][1] - cy) <= SPHERE_RADIUS:
                    sphere_f.append(g); reveal |= {idx[byname[r]["rgb"]] for r in own.get(g, []) if r in byname}
        for g in known_f:
            c = caps.get(g)
            if c in byname: reveal.add(idx[byname[c]["rgb"]])
        holy = []
        for city in HOLY.get(rel.get(f, ""), []):
            rn = bycity.get(city.lower())
            if rn: reveal.add(idx[byname[rn]["rgb"]]); holy.append(rn)
        rn_list = sorted(names[i] for i in reveal)
        report[f] = dict(capital=caps[f], religion=rel.get(f), own=len(mine), border_ring=len(ring), neighbours=sorted(neigh), sphere=len(sphere_f),
                         known_realms=sorted(known_f), holy=sorted(set(holy)), regions=len(rn_list))
        # v3: the waters off every revealed coast (reveal_region does not touch the sea)
        rl = np.array(sorted(reveal)); circles = []
        dist = ndimage.distance_transform_edt(~np.isin(grid, rl))
        target = sea & (dist <= SEA_KNOWN); knows = []
        for n, m in basins.items():
            if n in FAITH_SEAS.get(rel.get(f), []) or mine & basin_near[n] or (target & m).sum() >= BASIN_SHARE * m.sum(): knows.append(n)
        for n in knows: target |= basins[n]
        report[f]["seas"] = knows
        c = int(SEA_R * 1.4)
        for ty in range(0, H, c):
            for tx in range(0, W, c):
                if target[ty:ty + c, tx:tx + c].any(): circles.append((min(W - 1, tx + c // 2), H - 1 - min(H - 1, ty + c // 2)))
        report[f]["sea_circles"] = len(circles)
        blocks.append((f, rn_list, circles))

    bad = [n for _, l, _c in blocks for n in l if not re.fullmatch(r"[A-Za-z0-9_\-']+", n)]
    assert not bad, f"region names that the script parser may reject: {bad[:10]}"
    out = ["; DLVA REVEAL BEGIN: known world at the start (generated by work/claude-seas-charters-20261212/tools/build_reveal.py)",
           "; Once, on the local faction's first turn: its own and bordering regions, its neighbours' capitals,",
           "; the capitals of realms it would know of, and its faith's holy cities. reveal_region without 'live'",
           "; gives explored terrain and remembered settlements; the engine keeps that in the save.",
           "monitor_event FactionTurnStart FactionIsLocal",
           "and I_EventCounter dlva_reveal_done == 0",
           "\tset_event_counter dlva_reveal_done 1"]
    for f, l, circ in blocks:
        out.append(f"\tif I_LocalFaction {f}")
        out += [f"\t\treveal_region {n}" for n in l]
        out += [f"\t\treveal_radius {x}, {y}, {SEA_R}" for x, y in circ]
        out.append("\tend_if")
    out += ["\tterminate_monitor", "end_monitor", "; DLVA REVEAL END", ""]
    OUT.mkdir(exist_ok=True)
    (OUT / "reveal_block.txt").write_text("\n".join(out), encoding="latin-1", newline="\r\n")
    json.dump(report, open(OUT / "reveal_report.json", "w"), indent=1)
    print(len(blocks), "factions,", sum(len(l) for _, l, _c in blocks), "reveal lines,", sum(len(c) for _, _l, c in blocks), "sea circles")
    for f in ["england", "france", "byzantine_empire", "ayyubids", "iceland", "cahokia", "jerusalem", "novgorod", "georgia"]:
        if f in report: print(f, report[f])

if __name__ == "__main__":
    main()
