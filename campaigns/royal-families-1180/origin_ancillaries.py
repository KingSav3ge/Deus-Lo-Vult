#!/usr/bin/env python3
"""Origin ancillaries: mark rulers (and heirs) whose father belonged to another realm.

Ian, 3 Dec 2026: "Rulers of factions not the same as their father can get their
own family tree and then a trait or ancillary marking their origin."

Each such character starts his own tree in his faction (his father's line stays
with the father's realm, or is left out), and carries a marker ancillary naming
his house. The ancillaries are effect-free markers (the engine accepts that:
ZH_medal has none). Only on-map characters can hold one; records cannot.

Usage:
  origin_ancillaries.py --strat IN OUT --eda IN OUT --text IN OUT [--only FAC ...]
"""
import argparse
import re
import sys

IMAGE = "court_noble.tga"

# key -> (in-game name, description)
ANCILLARIES = {
    "dlva_origin_montferrat": ("Blood of Montferrat",
        "Son of Marquis William V of Montferrat. His house is the Aleramici of Piedmont, kin to emperors and kings across Christendom."),
    "dlva_origin_hainaut": ("Blood of Hainaut",
        "Son of Count Baldwin IV of Hainaut. He is heir to Flanders by right of his wife Margaret, not by his father's line."),
    "dlva_origin_plantagenet": ("Son of King Henry",
        "A son of Henry II of England, of the Angevin house. He rules Brittany through his betrothed duchess, not by his father's line."),
    "dlva_origin_lusignan": ("Blood of Lusignan",
        "A younger son of Hugh VIII of Lusignan, a baron of Poitou. He came east to seek his fortune and won the king's sister."),
    "dlva_origin_rostislavichi": ("Rostislavich of Smolensk",
        "A son of Rostislav Mstislavich of Smolensk and Kiev. Novgorod called him in as its prince; his brothers rule Smolensk."),
    "dlva_origin_olgovichi": ("Olgovich of Chernigov",
        "Of the Olgovichi, the house of Chernigov. His father is Sviatoslav of Kiev, and Novgorod is a prize of his house, not its home."),
    "dlva_origin_zengids_mosul": ("Zengid of Mosul",
        "A son of Qutb al-Din Mawdud of Mosul. His brothers rule Mosul; he holds Sinjar as his own."),
    "dlva_origin_khwarazmian": ("Son of Il-Arslan",
        "A son of the Khwarazm-Shah Il-Arslan. His brother Tekish holds the throne of Khwarazm; he claims it for himself."),
    "dlva_origin_qarakhanid": ("Qarakhanid Khan",
        "Of the Qarakhanid house, khans of Transoxiana, who rule Samarkand as vassals of the Gurkhan."),
}

# (faction, character name in descr_strat, ancillary). Batch-1 entries apply
# only once their faction section exists (use --only to pick).
ORIGINS = [
    ("byzantine_empire", "Renier Monferratos", "dlva_origin_montferrat"),
    # ("flanders", "Baudouin of_Hainaut", "dlva_origin_hainaut") retired 3 Dec 2026: Baldwin now leads Hainaut, his father's county.
    ("brittany", "Geoffroy Plantagenet", "dlva_origin_plantagenet"),
    ("jerusalem", "Guy of_Lusignan", "dlva_origin_lusignan"),
    # with the batch-1 stage (Smolensk slot):
    ("novgorod", "Mstislav Rostislavich", "dlva_origin_rostislavichi"),
    ("novgorod", "Vladimir Svyatoslavich", "dlva_origin_olgovichi"),
    ("qara_khitai", "Ibrahim ibn_Husayn", "dlva_origin_qarakhanid"),
    # batch 2
    ("sinjar", "Zangi Imad_ad-Din", "dlva_origin_zengids_mosul"),
    ("sultan_shah", "Sultanshah Khwarazmshah", "dlva_origin_khwarazmian"),
]


def eda_block(key, nl):
    return nl.join([
        ";------------------------------------------",
        f"Ancillary {key}",
        "    Type Court",
        "    Transferable  0 ",
        f"    Image {IMAGE}",
        "    Unique",
        f"    Description {key}_desc",
        f"    EffectsDescription {key}_effects_desc",
        "",
    ]) + nl


def patch_eda(text, keys):
    nl = "\r\n" if "\r\n" in text else "\n"
    missing = [k for k in keys if not re.search(rf"^Ancillary {re.escape(k)}\s*$", text, re.M)]
    if not missing:
        return text, []
    m = re.search(r"^;-+\s*\r?\nTrigger ", text, re.M)
    if not m:
        sys.exit("EDA: no trigger section found")
    ins = "".join(eda_block(k, nl) for k in missing)
    return text[:m.start()] + ins + text[m.start():], missing


def patch_text(raw, keys):
    t = raw.decode("utf-16")
    nl = "\r\n" if "\r\n" in t else "\n"
    added = []
    for k in keys:
        if "{" + k + "}" in t:
            continue
        name, desc = ANCILLARIES[k]
        if not t.endswith(nl):
            t += nl
        t += f"{{{k}}}\t{name}{nl}{{{k}_desc}}\t{desc}{nl}{{{k}_effects_desc}}\tMarks his house of origin. No effects.{nl}"
        added.append(k)
    return ("﻿" + t.lstrip("﻿")).encode("utf-16-le"), added


def patch_strat(text, origins):
    lines = text.split("\n")
    done, missing = [], []
    for fac, name, anc in origins:
        fs = next((i for i, l in enumerate(lines) if re.match(rf"^faction\s+{re.escape(fac)}\s*,", l)), None)
        if fs is None:
            missing.append((fac, name, "no faction"))
            continue
        stop = next((i for i, l in enumerate(lines) if "start of regions section" in l), len(lines))
        fe = next((i for i in range(fs + 1, stop) if re.match(r"^faction\s+\S+\s*,", lines[i])), stop)
        ci = next((i for i in range(fs, fe) if re.match(rf"^character\s+{re.escape(name)},", lines[i])), None)
        if ci is None:
            missing.append((fac, name, "no character"))
            continue
        j = ci + 1
        while j < fe and re.match(r"^\s*traits\b", lines[j]):
            j += 1
        if j < fe and re.match(r"^\s*ancillaries\b", lines[j]):
            if anc not in lines[j]:
                lines[j] = lines[j].rstrip() + f", {anc}"
        else:
            lines.insert(j, f"ancillaries {anc}")
            fe += 1
        done.append((fac, name, anc))
    return "\n".join(lines), done, missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--strat", nargs=2, required=True)
    ap.add_argument("--eda", nargs=2, required=True)
    ap.add_argument("--text", nargs=2, required=True)
    ap.add_argument("--only", nargs="*", help="factions to apply (default: all present)")
    a = ap.parse_args()
    origins = [o for o in ORIGINS if not a.only or o[0] in a.only]
    raw = open(a.strat[0], "rb").read().decode("latin-1")
    crlf = "\r\n" in raw
    s, done, missing = patch_strat(raw.replace("\r\n", "\n"), origins)
    if crlf:
        s = s.replace("\n", "\r\n")
    keys = sorted({o[2] for o in done})
    eda, eadded = patch_eda(open(a.eda[0], "rb").read().decode("latin-1"), keys)
    txt, tadded = patch_text(open(a.text[0], "rb").read(), keys)
    open(a.strat[1], "wb").write(s.encode("latin-1"))
    open(a.eda[1], "wb").write(eda.encode("latin-1"))
    open(a.text[1], "wb").write(txt)
    for d in done:
        print("strat:", *d)
    for m in missing:
        print("SKIP:", *m)
    print("eda added:", eadded)
    print("text added:", tadded)


if __name__ == "__main__":
    main()
