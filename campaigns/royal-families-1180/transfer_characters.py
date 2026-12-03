#!/usr/bin/env python3
"""Move named characters (with their armies) from one faction's descr_strat section to another's.

Used when a new faction slot takes over a character who was a notable of an
umbrella faction (Ireland -> Thomond/Desmond, Novgorod -> Smolensk, Kyiv ->
Novgorod). The whole block (character line, traits, ancillaries, army, units)
moves to the end of the destination's character lines. Optional: new x/y, and
the character line's kind can be set:
  "as": "general"  -> plain general (apply_royal_families can then promote it
                     with place "general:<name>")
  "as": "leader"   -> named character, leader
  "as": "named"    -> named character without leader/heir flag
  "as": "heir"     -> named character, heir
Relative/record lines that name the character in the source faction must be
edited separately (see the "edits" key).

spec JSON: {"moves": [{"from": "ireland", "to": "thomond", "name": "...", "as": "leader", "xy": [x, y]}],
            "edits": [{"faction": "kyiv", "replace": [old_line, new_line]}, {"faction": "novgorod", "delete": line}],
            "relocate": [{"faction": "ireland", "name": "...", "xy": [x, y]}]}
usage: transfer_characters.py IN OUT --spec spec.json
"""
import argparse
import json
import re
import sys

FAC = re.compile(r"^faction\s+(\w+)\s*,")
CHAR = re.compile(r"^character\t([^,]+),\s*(named character|general)\s*,\s*(.*)$")
XY = re.compile(r"x\s+\d+\s*,\s*y\s+\d+")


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


def spans(L):
    st = [i for i, l in enumerate(L) if FAC.match(l)]
    st = [i for i in st if i < sections_end(L)] + [sections_end(L)]
    return {FAC.match(L[s]).group(1): (s, e) for s, e in zip(st, st[1:])}


def block(L, s, e, name):
    hits = [i for i in range(s, e) if (m := CHAR.match(L[i])) and m.group(1).strip() == name]
    if len(hits) != 1:
        sys.exit(f"{name}: found {len(hits)} character lines")
    i = hits[0]
    j, last = i + 1, i
    while j < e:
        t = L[j].strip()
        if t.startswith(("traits", "ancillaries", "army", "unit")):
            last = j
        elif t and not t.startswith(";"):
            break
        j += 1
    return i, last


def retype(line, kind, xy):
    m = CHAR.match(line)
    name, rest = m.group(1), m.group(3)
    rest = re.sub(r"(^|,\s*)(leader|heir)\s*(?=,)", r"\1", rest).lstrip(", ").replace(", ,", ",")
    if xy:
        rest = XY.sub(f"x {xy[0]}, y {xy[1]}", rest)
    if kind == "general":
        return f"character\t{name}, general, {rest}"
    flag = {"leader": "leader, ", "heir": "heir, "}.get(kind, "")
    # "male, age N, ..." -> insert flag after the gender
    rest = re.sub(r"^(male|female)\s*,\s*", lambda g: f"{g.group(1)}, {flag}", rest)
    return f"character\t{name}, named character, {rest}"


def last_char_line(L, s, e):
    k = s
    for i in range(s, e):
        if L[i].startswith(("character_record", "relative")):
            break
        if L[i].strip():
            k = i
    return k + 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("dst"); ap.add_argument("--spec", required=True)
    a = ap.parse_args()
    raw = open(a.src, "rb").read().decode("latin-1")
    nl = "\r\n" if "\r\n" in raw else "\n"
    L = raw.split(nl)
    spec = json.load(open(a.spec))
    for mv in spec.get("moves", []):
        sp = spans(L)
        s, e = sp[mv["from"]]
        i, last = block(L, s, e, mv["name"])
        blk = L[i:last + 1]
        blk[0] = retype(blk[0], mv.get("as", "named"), mv.get("xy"))
        if mv.get("drop_ancillaries"):
            blk = [l for l in blk if not l.strip().startswith("ancillaries")]
        if mv.get("drop_bodyguard"):
            # apply_royal_families re-inserts the faction's bodyguard when it promotes the general
            bg = [k for k, l in enumerate(blk) if re.match(r"^unit\s.*Bodyguard", l.strip())]
            if bg:
                del blk[bg[0]]
        del L[i:last + 1]
        sp = spans(L)
        ds, de = sp[mv["to"]]
        k = last_char_line(L, ds, de)
        L[k:k] = [""] + blk
        print(f"moved {mv['name']}: {mv['from']} -> {mv['to']} as {mv.get('as', 'named')}" + (f" at {mv['xy']}" if mv.get("xy") else ""))
    for r in spec.get("relocate", []):
        s, e = spans(L)[r["faction"]]
        i, _ = block(L, s, e, r["name"])
        L[i] = XY.sub(f"x {r['xy'][0]}, y {r['xy'][1]}", L[i])
        print(f"relocated {r['faction']} {r['name']} to {r['xy']}")
    for ed in spec.get("edits", []):
        s, e = spans(L)[ed["faction"]]
        old = ed["replace"][0] if "replace" in ed else ed["delete"]
        hits = [i for i in range(s, e) if L[i] == old]
        if len(hits) != 1:
            sys.exit(f"{ed['faction']}: edit target found {len(hits)} times: {old!r}")
        if "replace" in ed:
            L[hits[0]] = ed["replace"][1]
        else:
            del L[hits[0]]
        print(f"edit {ed['faction']}: {'replace' if 'replace' in ed else 'delete'} {old!r}")
    open(a.dst, "wb").write(nl.join(L).encode("latin-1"))


if __name__ == "__main__":
    main()
