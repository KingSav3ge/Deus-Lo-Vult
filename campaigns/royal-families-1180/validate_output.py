#!/usr/bin/env python3
"""Offline checks on an apply_royal_families.py output directory.

Checks, per playable faction in the output descr_strat.txt:
  * at least one named character and exactly one leader;
  * every name in a relative line is a character or character_record of
    that faction, and each relative line ends with 'end';
  * every forename/surname key used by a named character or record is in that
    faction's descr_names section (characters/women/surnames) and in every
    names.txt given;
  * with --map-regions, every named character added by the tool at a shared
    settlement tile sits on a settlement pixel (black in map_regions.tga).
Reports factions whose only adult family member is the leader.
This is an offline structural check, not proof the campaign loads.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

FAC = re.compile(r"^faction\s+(\w+)\s*,")
NAMED = re.compile(r"^character\s+(?!sub_faction)([^,]+),\s*named character,(.*)$")
REC = re.compile(r"^character_record\s+([^,]+),\s*(male|female),\s*age\s+(\d+),\s*(alive|dead \d+),")
REL = re.compile(r"^relative\s+(.*)$")
XY = re.compile(r"x\s+(\d+)\s*,\s*y\s+(\d+)")


def load_names(path):
    t = path.read_text(encoding="latin-1").replace("\r\n", "\n")
    out, cur, sec = {}, None, None
    for l in t.split("\n"):
        m = re.match(r"^faction:\s*(\S+)", l)
        if m:
            cur = m.group(1).lower(); sec = None
            out.setdefault(cur, {"characters": set(), "surnames": set(), "women": set()})
            continue
        m = re.match(r"^\s*(characters|surnames|women|settlements)\s*$", l)
        if m:
            sec = m.group(1); continue
        if cur and sec in ("characters", "surnames", "women") and l.strip() and not l.strip().startswith(";"):
            out[cur][sec].add(l.strip())
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path)
    ap.add_argument("--families", required=True, type=Path)
    ap.add_argument("--map-regions", type=Path)
    ap.add_argument("--skip", nargs="*", default=[], help="factions left out of the apply run")
    ap.add_argument("--descr-regions", type=Path, help="with --map-regions: also check each placed member's settlement is owned by his faction")
    a = ap.parse_args(argv)
    fams = json.loads(a.families.read_text(encoding="utf-8"))["factions"]
    strat = (a.out / "descr_strat.txt").read_text(encoding="latin-1").replace("\r\n", "\n").split("\n")
    names = load_names(a.out / "descr_names.txt")
    txt_keys = []
    for p in sorted(a.out.glob("names-*.txt")):
        txt_keys.append((p.name, set(re.findall(r"\{([^}]*)\}", p.read_bytes().decode("utf-16")))))
    pix = None
    if a.map_regions:
        d = a.map_regions.read_bytes()
        w, h = d[12] | d[13] << 8, d[14] | d[15] << 8
        top = bool(d[17] & 0x20)
        body = d[18 + d[0]:]

        def pix(x, y):
            row = (h - 1 - y) if top else y
            o = (row * w + x) * 3
            return body[o + 2], body[o + 1], body[o]
    region_at = None
    if pix and a.descr_regions:
        rt = a.descr_regions.read_text(encoding="latin-1").replace("\r\n", "\n").split("\n")
        col = {}
        for i, l in enumerate(rt):
            if re.match(r"^[A-Za-z0-9_]+\s*$", l):
                for k in range(i + 1, min(i + 6, len(rt))):
                    mm = re.match(r"^\s+(\d+)\s+(\d+)\s+(\d+)\s*$", rt[k])
                    if mm:
                        col[tuple(map(int, mm.groups()))] = l.strip(); break

        def region_at(x, y):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r = col.get(pix(x + dx, y + dy))
                if r:
                    return r
            return None
    owner = {}
    cur = None
    for l in strat:
        m = FAC.match(l)
        if m:
            cur = m.group(1)
        if "start of regions section" in l:
            cur = None  # the per-region section (watchtowers, forts) is not ownership
        mm = re.match(r"^\s+region\s+(\w+)", l)  # settlement blocks indent their region line
        if mm and cur:
            owner[mm.group(1)] = cur
    problems, single = [], []
    _reg = next((i for i, l in enumerate(strat) if "start of regions section" in l), None)
    if _reg is not None:
        for _j in range(_reg, len(strat)):
            if strat[_j].startswith(("character", "relative")):
                problems.append(f"line {_j+1}: character/relative line after the regions section: {strat[_j][:60]!r}")
    # engine rule: in every faction block, all character lines come before
    # character_record/relative lines, or the engine stops reading descr_strat
    cur, seen = None, False
    for i, l in enumerate(strat):
        m = FAC.match(l)
        if m:
            cur, seen = m.group(1), False
        elif l.strip() == "script":
            cur = None
        if cur is None:
            continue
        if l.startswith(("character_record", "relative")):
            seen = True
        elif l.startswith("character") and seen:
            problems.append(f"{cur}: character after family lines at line {i + 1}: {l[:60]}")
    per = {}
    cur = None
    for l in strat:
        m = FAC.match(l)
        if m:
            cur = m.group(1); per[cur] = {"named": [], "rec": [], "rel": []}; continue
        if cur is None:
            continue
        if (m := NAMED.match(l)):
            per[cur]["named"].append((m.group(1).strip(), m.group(2)))
        elif (m := REC.match(l)):
            per[cur]["rec"].append((m.group(1).strip(), m.group(2), int(m.group(3)), m.group(4)))
        elif (m := REL.match(l)):
            per[cur]["rel"].append(l)
    for fac in fams:
        if not fams[fac].get("apply", True) or fac in a.skip:
            continue
        d = per.get(fac)
        if not d:
            problems.append(f"{fac}: missing from output"); continue
        leaders = [n for n, rest in d["named"] if re.search(r"(^|,)\s*leader\s*,", rest)]
        if len(leaders) != 1:
            problems.append(f"{fac}: {len(leaders)} leaders")
        everyone = {n for n, _ in d["named"]} | {r[0] for r in d["rec"]}
        for rl in d["rel"]:
            parts = [p.strip() for p in rl.split("\t", 1)[1].split(",")]
            if parts[-1] != "end":
                problems.append(f"{fac}: relative line does not end with 'end': {rl}")
            # names are resolved by the engine-tree pass below (a reference may use the
            # name the engine gives a child after attaching it)
        sec = names.get(fac.lower())
        member_names = {m["name"]: m for m in fams[fac]["members"]}
        for full, m in member_names.items():
            fore, *sur = full.split(" ")
            want = [("women" if m.get("gender") == "female" else "characters", fore)] + [("surnames", s) for s in sur]
            for s_name, key in want:
                if not sec or key not in sec[s_name]:
                    problems.append(f"{fac}: {key!r} missing from descr_names {s_name}")
                for fname, keys in txt_keys:
                    if key not in keys:
                        problems.append(f"{fac}: {key!r} missing from {fname}")
            if full not in everyone:
                problems.append(f"{fac}: member {full!r} not written to descr_strat")
        if pix:
            for n, rest in d["named"]:
                m = member_names.get(n)
                if m and (m.get("place") == "city" or (m["role"] == "leader" and (fams[fac].get("leader_xy") or fams[fac].get("new_leader")))):
                    x, y = map(int, XY.search(rest).groups())
                    if pix(x, y) != (0, 0, 0):
                        problems.append(f"{fac}: {n} placed at {x},{y} which is not a settlement tile")
                    elif region_at:
                        r = region_at(x, y)
                        if owner.get(r) != fac:
                            problems.append(f"{fac}: {n} placed in {r}, which belongs to {owner.get(r)}")
        adults = [n for n, _ in d["named"]]
        if len(adults) < 2:
            single.append(fac)
    # engine family-tree pass (renames on attach, child order, parent age, orphan records)
    import family_order as fo
    tree_warnings = []
    starts = [i for i, l in enumerate(strat) if FAC.match(l)] + [len(strat)]
    for s, e in zip(starts, starts[1:]):
        fac = FAC.match(strat[s]).group(1)
        chars, recs, rels = fo.parse_block(strat, s, e)
        if not rels:
            continue
        for p in fo.simulate(fac, chars, recs, [r for _, r in rels], 14):
            (tree_warnings if "ambiguous" in p else problems).append(p)
    print(json.dumps({"problems": problems, "tree_warnings": tree_warnings, "single_adult_factions": single,
                      "factions_checked": len([f for f in fams if fams[f].get('apply', True)])}, indent=1))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
