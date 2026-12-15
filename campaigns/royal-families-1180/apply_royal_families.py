#!/usr/bin/env python3
"""Apply the 1180 royal families and notables to a DLVA imperial campaign.

Reads FAMILIES.json and an existing descr_strat.txt, descr_names.txt and one or
more names.txt files, and writes patched copies into a new output directory.
It never edits its inputs in place and refuses an existing output directory.

Scope of descr_strat changes, per faction listed in FAMILIES.json:
  * the faction leader's character line (name, age; position and army kept);
  * placeholder "general" lines named in the data are promoted to family
    members or notables (position and army kept, a bodyguard unit copied from
    the leader's army is put first);
  * new family members placed in the leader's settlement get a new character
    block with a bodyguard-only army, right after the leader's block;
  * character_record and relative lines are appended at the end of the
    faction block.
Settlements, ownership, other units and the faction header are not touched,
so the tool can be re-run on top of other threads' descr_strat changes.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

NAME_OK = re.compile(r"^[A-Za-z][A-Za-z0-9_'\-]*$")
ROLES_ON_MAP = {"leader", "heir", "family", "notable"}
ROLES_RECORD = {"child", "record", "dead"}


class Refusal(Exception):
    pass


def need(cond, msg):
    if not cond:
        raise Refusal(msg)


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def split_name(full: str):
    parts = full.split(" ")
    need(1 <= len(parts) <= 2, f"name {full!r}: expected 'Forename' or 'Forename Surname' keys")
    for p in parts:
        need(NAME_OK.match(p), f"name key {p!r} in {full!r} is not a plain ASCII key")
    return parts[0], (parts[1] if len(parts) == 2 else None)


def display_of(key: str, overrides: dict) -> str:
    return overrides.get(key, key.replace("_", " "))


# ----------------------------------------------------------------- strat model
FACTION_RE = re.compile(r"^faction\s+([A-Za-z0-9_]+)\s*,")
CHAR_RE = re.compile(r"^character\s+(?!sub_faction)([^,]+),\s*(named character|general)\s*,(.*)$")
XY_RE = re.compile(r"x\s+(\d+)\s*,\s*y\s+(\d+)")


def sections_end(L):
    """Index where faction sections stop: the ;;;; banner of the per-region section (watchtowers), else 'script'."""
    for i, l in enumerate(L):
        if "start of regions section" in l:
            while i > 0 and L[i - 1].startswith(";"):
                i -= 1
            return i
    for i, l in enumerate(L):
        if l.strip() == "script":
            return i
    return len(L)


def faction_spans(lines):
    """Return {faction: (start, end)} line index spans (end exclusive)."""
    starts = [(i, FACTION_RE.match(l).group(1)) for i, l in enumerate(lines) if FACTION_RE.match(l)]
    spans = {}
    for k, (i, f) in enumerate(starts):
        end = starts[k + 1][0] if k + 1 < len(starts) else sections_end(lines)
        need(f not in spans, f"duplicate faction block {f}")
        spans[f] = (i, end)
    return spans


def char_blocks(lines, start, end):
    """List of dicts for each character in the span: line index, name, kind, block end."""
    out = []
    idx = [i for i in range(start, end) if lines[i].startswith("character") and not lines[i].startswith("character_record")]
    for n, i in enumerate(idx):
        m = CHAR_RE.match(lines[i].rstrip("\n"))
        if not m:
            continue
        # block runs through traits/ancillaries/army/unit lines
        j = i + 1
        last = i
        while j < end:
            s = lines[j].strip()
            if s.startswith(("traits", "ancillaries", "army", "unit")):
                last = j
                j += 1
            elif s == "" or s.startswith(";"):
                j += 1
            else:
                break
        out.append(dict(line=i, name=m.group(1).strip(), kind=m.group(2), rest=m.group(3), last=last))
    return out


def first_unit_after(lines, blk):
    for j in range(blk["line"] + 1, blk["last"] + 1):
        if lines[j].strip().startswith("unit"):
            return j
    return None


def record_age(m):
    """The data keeps a dead member's age at death; the engine wants years since birth
    (it compares a dead record's age directly with living ages)."""
    return min(m["age"] + (m.get("dead_years") or 0), 90) if m.get("role") == "dead" else m["age"]


def engine_family_order(text: str, factions):
    """Order relative lines and children the way the engine reads them (see family_order.py)."""
    import family_order
    L = text.split("\n")
    _before, problems, warns, renamed, _changed = family_order.fix_lines(L, only=set(factions))
    need(not problems, "engine family-tree check failed: " + "; ".join(problems))
    return "\n".join(L), warns, renamed


def apply_strat(text: str, families: dict, overrides: dict):
    lines = text.split("\n")
    spans = faction_spans(lines)
    report = {}
    inserts = []  # (index, [lines]) applied bottom-up
    replaces = {}
    for fac, spec in families.items():
        need(fac in spans, f"{fac}: no faction block in descr_strat")
        s, e = spans[fac]
        for j in range(s, e):
            need(not lines[j].startswith(("character_record", "relative")),
                 f"{fac}: already has character_record/relative lines (line {j+1}); refusing to apply twice")
        blocks = char_blocks(lines, s, e)
        leaders = [b for b in blocks if b["kind"] == "named character" and re.search(r",\s*leader\s*(,|$)", "," + b["rest"])]
        new_leader = spec.get("new_leader")
        if new_leader:
            # faction with no characters yet (for example a dormant slot the
            # regions pass is activating): the leader is created in new_leader.city
            need(not leaders, f"{fac}: new_leader given but the faction already has a leader")
            lead = dict(line=-1, name=None, last=None)
            # a dormant slot is flagged dead_until_resurrected; a faction that
            # starts with a leader and a settlement must not carry the flag
            for j in range(s, e):
                if lines[j].strip() == "dead_until_resurrected":
                    replaces[j] = None
                    report.setdefault("_removed_flags", []).append(f"{fac}: dead_until_resurrected")
            lx, ly = new_leader["city"]
            bodyguard = f"unit\t\t{new_leader['bodyguard']}\t\t\t\texp 1 armour 0 weapon_lvl 0"
        else:
            need(len(leaders) == 1, f"{fac}: expected one leader line, found {len(leaders)}")
            lead = leaders[0]
            lx, ly = map(int, XY_RE.search(lead["rest"]).groups())
            bg_idx = first_unit_after(lines, lead)
            need(bg_idx is not None, f"{fac}: leader has no army unit to copy a bodyguard from")
            bodyguard = lines[bg_idx]
            if spec.get("leader_xy"):
                # move the leader (and his army) to another settlement of his faction
                lx, ly = spec["leader_xy"]
        city = spec.get("city")
        cx, cy = (city if city else (lx, ly))
        generals = {b["name"]: b for b in blocks if b["kind"] == "general"}
        members = spec["members"]
        used = set()
        explicit = {m["place"].split(":", 1)[1] for m in members if m.get("place", "").startswith("general:")}
        pool = [b["name"] for b in blocks if b["kind"] == "general" and b["name"] not in explicit]
        city_new = []
        records = []
        summary = []
        for m in members:
            role = m["role"]
            fore, sur = split_name(m["name"])
            if role in ROLES_ON_MAP:
                need(m.get("gender", "male") == "male", f"{fac}: {m['name']} on-map members must be male")
                need(m["age"] >= 16, f"{fac}: {m['name']} is under 16 and cannot be placed on the map")
                flag = {"leader": "leader, ", "heir": "heir, "}.get(role, "")
                place = m.get("place", "general" if role != "leader" else "leader")
                if role == "leader" and new_leader:
                    city_new = ["", f"character\t{m['name']}, named character, male, leader, age {m['age']}, x {lx}, y {ly}", "army", bodyguard] + city_new
                    summary.append(f"leader {m['name']} (new, at {lx},{ly})")
                elif role == "leader":
                    need(place == "leader", f"{fac}: the leader must use place 'leader'")
                    after = lead["rest"][XY_RE.search(lead["rest"]).end():]
                    replaces[lead["line"]] = f"character\t{m['name']}, named character, male, leader, age {m['age']}, x {lx}, y {ly}{after}"
                    summary.append(f"leader {m['name']} (was {lead['name']})" + (f", moved to {lx},{ly}" if spec.get("leader_xy") else ""))
                elif place == "general" and not pool:
                    # no placeholder general left in this descr_strat: share the settlement
                    city_new += ["", f"character\t{m['name']}, named character, male, {flag}age {m['age']}, x {cx}, y {cy}", "army", bodyguard]
                    summary.append(f"{role} {m['name']} (new, at {cx},{cy}; no placeholder general left)")
                elif place.startswith("general"):
                    if place == "general":
                        gname = pool.pop(0)
                    else:
                        gname = place.split(":", 1)[1]
                        need(gname in generals, f"{fac}: placeholder general {gname!r} not found")
                    need(gname not in used, f"{fac}: placeholder general {gname!r} used twice")
                    used.add(gname)
                    g = generals[gname]
                    gx, gy = map(int, XY_RE.search(g["rest"]).groups())
                    after = g["rest"][XY_RE.search(g["rest"]).end():]
                    replaces[g["line"]] = f"character\t{m['name']}, named character, male, {flag}age {m['age']}, x {gx}, y {gy}{after}"
                    # bodyguard first in its army
                    army = None
                    for j in range(g["line"] + 1, g["last"] + 1):
                        if lines[j].strip() == "army":
                            army = j
                            break
                    need(army is not None, f"{fac}: general {gname} has no army line")
                    inserts.append((army + 1, 0, [bodyguard]))
                    summary.append(f"{role} {m['name']} (promoted general {gname})")
                elif place == "city":
                    city_new += ["", f"character\t{m['name']}, named character, male, {flag}age {m['age']}, x {cx}, y {cy}", "army", bodyguard]
                    summary.append(f"{role} {m['name']} (new, at {cx},{cy})")
                else:
                    raise Refusal(f"{fac}: unknown place {place!r} for {m['name']}")
            elif role in ROLES_RECORD:
                g = m.get("gender", "male")
                need(g in ("male", "female"), f"{fac}: bad gender for {m['name']}")
                state = f"dead {m['dead_years']}" if role == "dead" else "alive"
                if role == "dead":
                    need(isinstance(m.get("dead_years"), int) and m["dead_years"] >= 1, f"{fac}: {m['name']} needs dead_years >= 1")
                records.append(f"character_record\t{m['name']}, {g}, age {record_age(m)}, {state}, never_a_leader")
                summary.append(f"{role} {m['name']}")
            else:
                raise Refusal(f"{fac}: unknown role {role!r} for {m['name']}")
        need(sum(1 for m in members if m["role"] == "leader") == 1, f"{fac}: data needs exactly one leader")
        need(sum(1 for m in members if m["role"] == "heir") <= 1, f"{fac}: data has more than one heir")
        # names in faction after apply must be unique where referenced
        after_names = []
        for b in blocks:
            if b["line"] == lead["line"] or b["name"] in used:
                continue
            after_names.append(b["name"])
        after_names += [m["name"] for m in members]
        # pre-existing duplicate placeholder generals are left alone; only names
        # this tool writes must be unique within the faction
        mine = {m["name"] for m in members}
        dup = {n for n in after_names if n in mine and after_names.count(n) > 1}
        need(not dup, f"{fac}: duplicate character names after apply: {sorted(dup)}")
        known = {m["name"]: m for m in members}
        rel_lines = []
        for rel in spec.get("relatives", []):
            need(len(rel) >= 2, f"{fac}: relative line needs at least a father and a spouse: {rel}")
            for n in rel:
                need(n in known, f"{fac}: relative name {n!r} is not a member in the data")
            need(known[rel[0]].get("gender", "male") == "male", f"{fac}: relative father {rel[0]} must be male")
            need(known[rel[1]].get("gender") == "female", f"{fac}: relative spouse {rel[1]} must be female")
            rel_lines.append("relative\t" + ", ".join(rel) + ", end")
        tail = [""] + records + rel_lines if (records or rel_lines) else []
        # append at end of faction span, after trailing blanks are skipped
        k = e
        while k - 1 > s and lines[k - 1].strip() == "":
            k -= 1
        if city_new:
            inserts.append((k if new_leader else lead["last"] + 1, 0, city_new))
        if tail:
            inserts.append((k, 1, tail + [""]))  # applied before same-index characters, so it ends up after them
        report[fac] = summary
    for i, new in replaces.items():
        lines[i] = new
    for idx, _prio, new in sorted(inserts, key=lambda t: (t[0], t[1]), reverse=True):
        lines[idx:idx] = new
    lines = [l for l in lines if l is not None]
    text, warns, renamed = engine_family_order("\n".join(lines), [f for f in report if not f.startswith("_")])
    if warns or renamed:
        report["_engine_tree"] = {"warnings": warns, "renamed_references": renamed}
    return text, report


def apply_strat_refresh(text: str, families: dict):
    """Re-apply corrected data to factions that already carry family lines.

    Removes the faction's character_record and relative lines and writes them
    again from the data. On-map members must already exist as named
    characters (matched by name, or by the member's 'was' name); only their
    name and age change. Position, army, flags and placement are kept, so no
    character is created, moved or removed on the map.
    """
    lines = text.split("\n")
    spans = faction_spans(lines)
    report = {}
    drop = set()
    replaces = {}
    inserts = []
    for fac, spec in families.items():
        need(fac in spans, f"{fac}: no faction block in descr_strat")
        s, e = spans[fac]
        old = [j for j in range(s, e) if lines[j].startswith(("character_record", "relative"))]
        has_rec = any(m["role"] in ROLES_RECORD for m in spec["members"]) or spec.get("relatives")
        # a faction with no family lines yet gets them after its last character block (heir fix, 3 Dec 2026)
        drop.update(old)
        blocks = [b for b in char_blocks(lines, s, e) if b["kind"] == "named character"]
        by_name = {}
        for b in blocks:
            by_name.setdefault(b["name"], []).append(b)
        summary, records = [], []
        gen_names = set()
        members = spec["members"]
        for m in members:
            split_name(m["name"])
            role = m["role"]
            if role in ROLES_ON_MAP:
                need(m["age"] >= 16, f"{fac}: {m['name']} is under 16 and cannot stay on the map")
                cand = by_name.get(m["name"], []) or by_name.get(m.get("was", ""), [])
                place = m.get("place", "")
                if not cand and place.startswith("xy:"):
                    # new notable: promote the placeholder general standing on that tile
                    gx, gy = map(int, place[3:].split(","))
                    gens = [g for g in char_blocks(lines, s, e) if g["kind"] == "general"
                            and tuple(map(int, XY_RE.search(g["rest"]).groups())) == (gx, gy)]
                    need(len(gens) == 1, f"{fac}: {m['name']}: expected one placeholder general at {gx},{gy}, found {len(gens)}")
                    g = gens[0]
                    lead = [b for b in blocks if re.search(r",\s*leader\s*(,|$)", "," + b["rest"])]
                    need(len(lead) == 1, f"{fac}: expected one leader to copy a bodyguard from")
                    bg = first_unit_after(lines, lead[0])
                    need(bg is not None, f"{fac}: leader has no unit to copy")
                    flag = {"heir": "heir, "}.get(role, "")
                    after = g["rest"][XY_RE.search(g["rest"]).end():]
                    replaces[g["line"]] = f"character\t{m['name']}, named character, male, {flag}age {m['age']}, x {gx}, y {gy}{after}"
                    army = next((j for j in range(g["line"] + 1, g["last"] + 1) if lines[j].strip() == "army"), None)
                    need(army is not None, f"{fac}: general at {gx},{gy} has no army line")
                    inserts.append((army + 1, [lines[bg]]))
                    summary.append(f"{role} {m['name']} (promoted general {g['name']} at {gx},{gy})")
                    continue
                need(len(cand) == 1, f"{fac}: on-map member {m['name']} matched {len(cand)} named characters; --refresh adds a map character only by promoting a general (place 'xy:X,Y')")
                b = cand[0]
                line = lines[b["line"]]
                new = re.sub(r"^character\s+[^,]+,", f"character\t{m['name']},", line, count=1)
                new = re.sub(r"\bage\s+\d+", f"age {m['age']}", new, count=1)
                if role == "heir" and not re.search(r",\s*heir\s*,", new):
                    new = re.sub(r"(named character,\s*(?:male|female)),\s*", r"\1, heir, ", new, count=1)
                if new != line:
                    replaces[b["line"]] = new
                    summary.append(f"{role} {m['name']}: {line.split(',')[0].split(None, 1)[1]} -> name/age updated")
            elif role in ROLES_RECORD:
                g = m.get("gender", "male")
                need(g in ("male", "female"), f"{fac}: bad gender for {m['name']}")
                if m.get("general_name"):
                    # installed on-map member who is now an off-map child
                    gn = m["general_name"]
                    split_name(gn)
                    need(gn not in by_name and m["name"] != gn, f"{fac}: general name {gn!r} clashes")
                    cand = by_name.get(m.get("was") or m["name"], [])
                    need(len(cand) == 1, f"{fac}: {m['name']} to demote matched {len(cand)} named characters")
                    b = cand[0]
                    line = lines[b["line"]]
                    xy = XY_RE.search(line)
                    oldage = re.search(r"\bage\s+(\d+)", line).group(1)
                    replaces[b["line"]] = f"character\t{gn}, general, male, age {oldage}, {xy.group(0)}{line[xy.end():]}"
                    summary.append(f"{m['name']} leaves the map; his character becomes general {gn} (army kept)")
                    gen_names.add(gn)
                if role == "dead":
                    need(isinstance(m.get("dead_years"), int) and m["dead_years"] >= 1, f"{fac}: {m['name']} needs dead_years >= 1")
                state = f"dead {m['dead_years']}" if role == "dead" else "alive"
                records.append(f"character_record\t{m['name']}, {g}, age {record_age(m)}, {state}, never_a_leader")
            else:
                raise Refusal(f"{fac}: unknown role {role!r} for {m['name']}")
        names = [m["name"] for m in members]
        dup = {n for n in names if names.count(n) > 1}
        need(not dup, f"{fac}: duplicate member names {sorted(dup)}")
        known = {m["name"]: m for m in members}
        rel_lines = []
        for rel in spec.get("relatives", []):
            need(len(rel) >= 2, f"{fac}: relative line needs at least a father and a spouse: {rel}")
            for n in rel:
                need(n in known, f"{fac}: relative name {n!r} is not a member in the data")
            need(known[rel[0]].get("gender", "male") == "male", f"{fac}: relative father {rel[0]} must be male")
            need(known[rel[1]].get("gender") == "female", f"{fac}: relative spouse {rel[1]} must be female")
            rel_lines.append("relative\t" + ", ".join(rel) + ", end")
        if old:
            inserts.append((old[0], records + rel_lines))
        elif records or rel_lines:
            allb = char_blocks(lines, s, e)
            need(allb, f"{fac}: no character block to put family lines after")
            inserts.append((max(b["last"] for b in allb) + 1, records + rel_lines))
        summary.append(f"records/relatives rewritten: {len(old)} lines -> {len(records) + len(rel_lines)}")
        if gen_names:
            report.setdefault("_general_names", {})[fac] = sorted(gen_names)
        report[fac] = summary
    for i, new in replaces.items():
        lines[i] = new
    for idx, new in sorted(inserts, key=lambda t: t[0], reverse=True):
        lines[idx:idx] = [("\0", l) for l in new]
    # drop old family lines (indices shifted by inserts: rebuild by identity)
    out = []
    k = 0
    for l in lines:
        if isinstance(l, tuple):
            out.append(l[1])
            continue
        if k in drop:
            k += 1
            continue
        out.append(l)
        k += 1
    text, warns, renamed = engine_family_order("\n".join(out), [f for f in report if not f.startswith("_")])
    if warns or renamed:
        report["_engine_tree"] = {"warnings": warns, "renamed_references": renamed}
    return text, report


# ----------------------------------------------------------------- names files
NAMES_FAC = re.compile(r"^faction:\s*(\S+)\s*$")
SECTION = re.compile(r"^\s*(characters|surnames|women|settlements)\s*$")


def apply_descr_names(text: str, wanted: dict):
    """wanted: {faction: {'characters': set, 'surnames': set, 'women': set}}"""
    lines = text.split("\n")
    added = {}
    blocks = {}
    for i, l in enumerate(lines):
        m = NAMES_FAC.match(l)
        if m:
            blocks.setdefault(m.group(1).lower(), []).append(i)
    starts = sorted(i for v in blocks.values() for i in v)
    inserts = []
    for fac, secs in wanted.items():
        need(fac.lower() in blocks, f"descr_names: no faction block for {fac}")
        for bstart in blocks[fac.lower()]:
            nxt = [s for s in starts if s > bstart]
            bend = nxt[0] if nxt else len(lines)
            # map sections
            sec_at = {}
            cur = None
            for j in range(bstart + 1, bend):
                m = SECTION.match(lines[j])
                if m:
                    cur = m.group(1)
                    sec_at[cur] = [j, j]
                elif cur and re.match(r"^\s+\S", lines[j]) and not lines[j].strip().startswith(";"):
                    sec_at[cur][1] = j
            for sec, names in secs.items():
                if not names:
                    continue
                present = set()
                if sec in sec_at:
                    for j in range(sec_at[sec][0] + 1, sec_at[sec][1] + 1):
                        present.add(lines[j].strip())
                    missing = sorted(n for n in names if n not in present)
                    if missing:
                        inserts.append((sec_at[sec][1] + 1, ["\t\t" + n for n in missing]))
                else:
                    missing = sorted(names)
                    inserts.append((bend, ["", "\t" + sec] + ["\t\t" + n for n in missing]))
                for n in missing:
                    added.setdefault(fac, []).append(f"{sec}:{n}")
    for idx, new in sorted(inserts, key=lambda t: t[0], reverse=True):
        lines[idx:idx] = new
    return "\n".join(lines), added


def apply_names_txt(raw: bytes, keys: dict):
    need(raw[:2] == b"\xff\xfe", "names.txt: expected UTF-16LE with BOM")
    text = raw.decode("utf-16")
    crlf = "\r\n" in text
    present = set(re.findall(r"\{([^}]*)\}", text))
    missing = {k: v for k, v in sorted(keys.items()) if k not in present}
    if missing:
        nl = "\r\n" if crlf else "\n"
        add = nl.join("{%s}%s" % (k, v) for k, v in missing.items())
        text = text.rstrip("\r\n") + nl + add + nl
    return text.encode("utf-16"), sorted(missing)


# ----------------------------------------------------------------- driver
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--families", required=True, type=Path)
    ap.add_argument("--strat", required=True, type=Path)
    ap.add_argument("--descr-names", required=True, type=Path)
    ap.add_argument("--names-txt", action="append", default=[], type=Path,
                    help="names.txt to extend; repeat for each provider (text/ and text/english/)")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--only", nargs="*", help="limit to these factions")
    ap.add_argument("--skip", nargs="*", default=[], help="leave these factions out (for example dormant slots whose settlements are not yet handed over)")
    ap.add_argument("--refresh", action="store_true", help="rewrite family lines of factions that already have them (corrections); never adds, moves or removes map characters")
    a = ap.parse_args(argv)
    try:
        need(not a.out.exists(), f"output directory {a.out} exists; choose a new one")
        data = json.loads(a.families.read_text(encoding="utf-8"))
        need(data.get("schema") == "dlva-royal-families/1", "FAMILIES.json schema must be dlva-royal-families/1")
        fams = {f: v for f, v in data["factions"].items() if v.get("apply", True)}
        if a.only:
            fams = {f: v for f, v in fams.items() if f in a.only}
        fams = {f: v for f, v in fams.items() if f not in a.skip}
        overrides = data.get("display", {})
        strat_raw = a.strat.read_bytes()
        need(b"\r\n" not in strat_raw or strat_raw.count(b"\r\n") == strat_raw.count(b"\n"), "descr_strat mixes line endings")
        crlf = b"\r\n" in strat_raw
        text = strat_raw.decode("latin-1").replace("\r\n", "\n")
        new_text, report = (apply_strat_refresh(text, fams) if a.refresh else apply_strat(text, fams, overrides))
        if crlf:
            new_text = new_text.replace("\n", "\r\n")
        wanted = {}
        keys = {}
        for f, v in fams.items():
            w = wanted.setdefault(f, {"characters": set(), "surnames": set(), "women": set()})
            for m in v["members"]:
                fore, sur = split_name(m["name"])
                w["women" if m.get("gender") == "female" else "characters"].add(fore)
                keys[fore] = display_of(fore, overrides)
                if sur:
                    w["surnames"].add(sur)
                    keys[sur] = display_of(sur, overrides)
                if m.get("general_name"):
                    w["characters"].add(m["general_name"])
                    keys[m["general_name"]] = display_of(m["general_name"], overrides)
        names_raw = a.descr_names.read_bytes()
        ncrlf = b"\r\n" in names_raw
        ntext, added = apply_descr_names(names_raw.decode("latin-1").replace("\r\n", "\n"), wanted)
        if ncrlf:
            ntext = ntext.replace("\n", "\r\n")
        a.out.mkdir(parents=True)
        outs = {}
        (a.out / "descr_strat.txt").write_bytes(new_text.encode("latin-1"))
        (a.out / "descr_names.txt").write_bytes(ntext.encode("latin-1"))
        outs["descr_strat.txt"] = (a.strat, strat_raw)
        outs["descr_names.txt"] = (a.descr_names, names_raw)
        names_added = {}
        for n, p in enumerate(a.names_txt):
            raw = p.read_bytes()
            new, miss = apply_names_txt(raw, keys)
            name = f"names-{n}.txt"
            (a.out / name).write_bytes(new)
            outs[name] = (p, raw)
            names_added[str(p)] = miss
        receipt = {
            "tool": "campaigns/royal-families-1180/apply_royal_families.py",
            "families_sha256": sha(a.families.read_bytes()),
            "factions_applied": sorted(fams),
            "mode": "refresh" if a.refresh else "apply",
            "files": {k: {"input": str(p), "input_sha256": sha(raw), "output_sha256": sha((a.out / k).read_bytes())}
                      for k, (p, raw) in outs.items()},
            "strat_changes": report,
            "descr_names_added": added,
            "names_txt_added": names_added,
        }
        (a.out / "RECEIPT.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8")
        print(f"applied {len(fams)} factions -> {a.out}")
        return 0
    except Refusal as r:
        print(f"REFUSED: {r}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
