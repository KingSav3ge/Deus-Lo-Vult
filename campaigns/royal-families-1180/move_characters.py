#!/usr/bin/env python3
"""Move named characters to another settlement of their own faction.

Used when the regions pass needs a settlement emptied of named characters
before transferring it. Only the x/y on the character line changes; the
character's army moves with him. With --map-regions and --descr-regions,
each destination must be a settlement tile whose region belongs to the
character's faction in the same descr_strat.

moves JSON: [{"faction": "france", "name": "Pierre of_Courtenay", "to": [2378, 1082], "why": "..."}]
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

FAC = re.compile(r"^faction\s+(\w+)\s*,")
XY = re.compile(r"x\s+(\d+)\s*,\s*y\s+(\d+)")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--strat", required=True, type=Path)
    ap.add_argument("--moves", required=True, type=Path)
    ap.add_argument("--out", required=True, type=Path, help="new descr_strat.txt path (must not exist)")
    ap.add_argument("--map-regions", type=Path)
    ap.add_argument("--descr-regions", type=Path)
    a = ap.parse_args(argv)
    if a.out.exists():
        print(f"REFUSED: {a.out} exists", file=sys.stderr); return 2
    raw = a.strat.read_bytes()
    crlf = b"\r\n" in raw
    lines = raw.decode("latin-1").replace("\r\n", "\n").split("\n")
    moves = json.loads(a.moves.read_text(encoding="utf-8"))
    owner, cur = {}, None
    for l in lines:
        m = FAC.match(l)
        if m:
            cur = m.group(1)
        m = re.match(r"^\s*region\s+(\w+)", l)
        if m and cur:
            owner[m.group(1)] = cur
    region_at = None
    if a.map_regions and a.descr_regions:
        d = a.map_regions.read_bytes()
        w, h = d[12] | d[13] << 8, d[14] | d[15] << 8
        top = bool(d[17] & 0x20)
        body = d[18 + d[0]:]

        def pix(x, y):
            row = (h - 1 - y) if top else y
            o = (row * w + x) * 3
            return body[o + 2], body[o + 1], body[o]
        rt = a.descr_regions.read_text(encoding="latin-1").replace("\r\n", "\n").split("\n")
        col = {}
        for i, l in enumerate(rt):
            if re.match(r"^[A-Za-z0-9_]+\s*$", l):
                for k in range(i + 1, min(i + 6, len(rt))):
                    mm = re.match(r"^\s+(\d+)\s+(\d+)\s+(\d+)\s*$", rt[k])
                    if mm:
                        col[tuple(map(int, mm.groups()))] = l.strip(); break

        def region_at(x, y):
            if pix(x, y) != (0, 0, 0):
                return None
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r = col.get(pix(x + dx, y + dy))
                if r:
                    return r
            return None
    done = []
    for mv in moves:
        fac, name, (x, y) = mv["faction"], mv["name"], mv["to"]
        cur, hits = None, []
        for i, l in enumerate(lines):
            m = FAC.match(l)
            if m:
                cur = m.group(1)
            if cur == fac and re.match(rf"^character\s+{re.escape(name)},\s*named character,", l):
                hits.append(i)
        if len(hits) != 1:
            print(f"REFUSED: {fac} {name}: found {len(hits)} named character lines", file=sys.stderr); return 2
        if region_at:
            r = region_at(x, y)
            if r is None or owner.get(r) != fac:
                print(f"REFUSED: {fac} {name}: destination {x},{y} is {r} owned by {owner.get(r)}", file=sys.stderr); return 2
        i = hits[0]
        old = XY.search(lines[i]).group(0)
        lines[i] = XY.sub(f"x {x}, y {y}", lines[i], count=1)
        done.append({"faction": fac, "name": name, "from": old, "to": f"x {x}, y {y}"})
    text = "\n".join(lines)
    if crlf:
        text = text.replace("\n", "\r\n")
    a.out.write_bytes(text.encode("latin-1"))
    print(json.dumps({"input_sha256": hashlib.sha256(raw).hexdigest(),
                      "output_sha256": hashlib.sha256(a.out.read_bytes()).hexdigest(), "moves": done}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
