#!/usr/bin/env python3
"""Move character/army/record/relative lines that ended up after descr_strat's per-region
section (watchtowers/forts) back into the last faction's section, just before that section.

Cause (3 Dec 2026): tools found a faction's span by the next 'faction' line, so the last
faction's span ran through the regions section to 'script'.
usage: fix_regions_tail.py IN OUT [FACTION]
With FACTION, the block goes to the end of that faction's section instead of the last one's
(needed once more factions were appended after it).
"""
import re
import sys

KEEP = ("character", "army", "unit", "ancillaries", "traits", "relative")


def main():
    src, dst = sys.argv[1:3]
    fac = sys.argv[3] if len(sys.argv) > 3 else None
    raw = open(src, "rb").read().decode("latin-1")
    nl = "\r\n" if "\r\n" in raw else "\n"
    L = raw.split(nl)
    r = next(i for i, l in enumerate(L) if "start of regions section" in l)
    start = r
    while start > 0 and L[start - 1].startswith(";"):
        start -= 1  # the ;;;; banner above the marker
    end = next((i for i in range(r, len(L)) if L[i].strip() == "script"), len(L))
    moved, rest = [], []
    # the misplaced block is contiguous at the tail of the regions section
    i = end
    while i - 1 > r and (L[i - 1].strip() == "" or L[i - 1].lstrip().startswith(KEEP)):
        i -= 1
    while i < end and L[i].strip() == "":
        i += 1
    moved = L[i:end]
    while moved and moved[-1].strip() == "":
        moved.pop()
    if not moved:
        print("nothing to move")
        open(dst, "wb").write(raw.encode("latin-1"))
        return
    bad = [l for l in moved if l.strip() and not l.lstrip().startswith(KEEP)]
    if bad:
        sys.exit(f"unexpected lines in the tail block: {bad[:3]}")
    tail = L[:i]
    while tail and tail[-1].strip() == "":
        tail.pop()
    at = start
    if fac:
        fs = next(k for k, l in enumerate(tail) if re.match(rf"^faction\s+{re.escape(fac)}\s*,", l))
        at = next((k for k in range(fs + 1, start) if re.match(r"^faction\s+\w+\s*,", tail[k])), start)
        while at > fs and tail[at - 1].startswith(";"):
            at -= 1
    out = tail[:at] + [""] + moved + [""] + tail[at:] + ["", ""] + L[end:]
    start = at
    open(dst, "wb").write(nl.join(out).encode("latin-1"))
    print(f"moved {len(moved)} lines from after the regions section to line {start + 2}")


if __name__ == "__main__":
    main()
