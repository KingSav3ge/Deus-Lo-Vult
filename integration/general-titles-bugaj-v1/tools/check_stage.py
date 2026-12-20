"""Offline checks of the staged General Titles install (no game, no Quirrel compiler).

Usage: python -B check_stage.py --stage <stage dir> --upstream <bugaj generalTitles dir>
                               --data <installed mod data dir> --live-main <installed script/main.nut>
"""
import argparse, pathlib, re, sys

EXPECTED_CHANGED = {
    "data/titles/descr_ancillary_types.nut", "data/titles/descr_ancillaries_levels.nut",
    "data/factionLeaders/descr_faction_leaders_ignore.nut", "managers/TitleManager.nut", "script.nut",
}
fails = []


def check(ok, msg):
    print(("PASS " if ok else "FAIL ") + msg)
    if not ok:
        fails.append(msg)


def strip_code(t):
    """Drop comments and string literals so brackets can be counted."""
    out, i, n = [], 0, len(t)
    while i < n:
        c = t[i]
        if t.startswith("//", i):
            j = t.find("\n", i); i = n if j < 0 else j
        elif t.startswith("/*", i):
            j = t.find("*/", i + 2); i = n if j < 0 else j + 2
        elif c in "\"'":
            j = i + 1
            while j < n and t[j] != c:
                j += 2 if t[j] == "\\" else 1
            i = j + 1
        else:
            out.append(c); i += 1
    return "".join(out)


def balanced(t):
    s, pairs = [], {")": "(", "]": "[", "}": "{"}
    for ch in strip_code(t):
        if ch in "([{":
            s.append(ch)
        elif ch in ")]}":
            if not s or s.pop() != pairs[ch]:
                return False
    return not s


def main():
    ap = argparse.ArgumentParser()
    for a in ("--stage", "--upstream", "--data", "--live-main"):
        ap.add_argument(a, required=True, type=pathlib.Path)
    a = ap.parse_args()
    gt = a.stage / "script/generalTitles"
    up = {p.relative_to(a.upstream).as_posix() for p in a.upstream.rglob("*.nut")}
    st = {p.relative_to(gt).as_posix() for p in gt.rglob("*.nut")}
    check(up == st, f"staged generalTitles has the same {len(up)} .nut files as bugaj's")
    changed = {f for f in up & st if (gt / f).read_bytes() != (a.upstream / f).read_bytes()}
    check(changed == EXPECTED_CHANGED, f"only the 3 DLVA tables and 2 fixed files differ from bugaj's: {sorted(changed)}")
    for f in sorted(st) + ["../main.nut"]:
        t = (gt / f).read_text(encoding="utf-8")
        if not balanced(t):
            check(False, f"brackets balance in {f}")
    check(all(balanced((gt / f).read_text()) for f in st) and balanced((a.stage / "script/main.nut").read_text()),
          "brackets balance in every staged .nut and main.nut")
    for f in EXPECTED_CHANGED:
        check((gt / f).read_bytes().isascii(), f"{f} is plain ASCII")

    # ancillaries
    anc, cur = {}, None
    for line in (a.data / "export_descr_ancillaries.txt").read_text(encoding="latin-1").splitlines():
        s = line.split(";", 1)[0].strip()
        m = re.match(r"^Ancillary\s+(\S+)$", s)
        if m: cur = m.group(1); anc[cur] = None; continue
        if s.startswith("Trigger"): cur = None; continue
        m = re.match(r"^Type\s+(\S+)$", s)
        if m and cur: anc[cur] = m.group(1)
    types = re.findall(r'^\s*\["([^"]+)"\]\s*=\s*true', (gt / "data/titles/descr_ancillary_types.nut").read_text(), re.M)
    check(types and all(any(v == t for v in anc.values()) for t in types), f"every listed title type is used in export_descr_ancillaries: {types}")
    lv = re.findall(r'^\s*\["([^"]+)"\]\s*=\s*(\w+)', (gt / "data/titles/descr_ancillaries_levels.nut").read_text(), re.M)
    check(all(anc.get(k) in types for k, _ in lv), f"all {len(lv)} level entries name a title ancillary")
    lvl_names = set(re.findall(r"^let (\w+_LEVEL)\s*=", (gt / "data/titles/descr_ancillaries_levels.nut").read_text(), re.M))
    check(all(v in lvl_names for _, v in lv), "every level used is defined in the levels file")

    # factions
    facs = re.findall(r"^\s*faction\s+([^\s,]+)", (a.data / "descr_sm_factions.txt").read_text(encoding="latin-1"), re.M)
    ign = re.findall(r'^\s*\["([^"]+)"\]\s*=\s*true', (gt / "data/factionLeaders/descr_faction_leaders_ignore.nut").read_text(), re.M)
    check(set(ign) - {"slave"} == set(facs) - {"slave"} and "slave" in ign,
          f"leader numbering is off for all {len(set(facs))} factions and slave")

    # main.nut: only additions against the installed copy
    live = a.live_main.read_text().splitlines()
    new = (a.stage / "script/main.nut").read_text().splitlines()
    it = iter(new)
    check(all(any(l == n for n in it) for l in live), "staged main.nut keeps every line of the installed main.nut, in order")
    check(new.count('        require("generalTitles/script")') == 1, "main.nut requires generalTitles/script once, inside the DLVA gate")
    print("RESULT", "FAIL" if fails else "PASS", f"({len(fails)} failed)")
    sys.exit(1 if fails else 0)


main()
