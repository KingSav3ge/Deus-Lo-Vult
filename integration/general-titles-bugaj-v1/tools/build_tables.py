"""Fill the three DLVA data tables of bugaj's General Titles script.

Reads the installed-mod copies of export_descr_ancillaries.txt, text/english/export_ancillaries.txt
and descr_sm_factions.txt and rewrites, under STAGE/script/generalTitles/data:
  titles/descr_ancillary_types.nut       which ancillary types count as titles
  titles/descr_ancillaries_levels.nut    which title a general with several shows (by rank word)
  factionLeaders/descr_faction_leaders_ignore.nut   factions left out of leader numbering

Usage: python -B build_tables.py --data <mod>/data --stage <stage dir>
"""
import argparse, pathlib, re, unicodedata

TITLE_TYPES = ["dearmad_her", "idearmad_her"]
# First word of the title's English name -> level name in descr_ancillaries_levels.nut.
RANKS = {
    "HIGHEST_LEVEL": ["King", "Caliph", "Sultan", "Czar", "Khagan"],
    "VERY_HIGH_LEVEL": ["Prince", "Grand", "Archduke", "Despot", "Doge", "Viceroy", "Regent"],
    "HIGH_LEVEL": ["Duke", "Duc", "Doke", "Margrave", "Voivode", "Catapan"],
    "UPPER_LEVEL": ["Count", "Comte", "Earl", "Greve", "Emir", "Marshal"],
}
RANK_OF = {w: lvl for lvl, words in RANKS.items() for w in words}


def ancillaries(path):
    out, cur = {}, None
    for line in path.read_text(encoding="latin-1").splitlines():
        s = line.split(";", 1)[0].strip()
        m = re.match(r"^Ancillary\s+(\S+)$", s)
        if m:
            cur = m.group(1); out[cur] = None; continue
        if re.match(r"^Trigger\s", s):
            cur = None; continue
        m = re.match(r"^Type\s+(\S+)$", s)
        if m and cur:
            out[cur] = m.group(1)
    return out


def text_names(path):
    t = path.read_text(encoding="utf-16")
    out = {}
    for m in re.finditer(r"\{([^}]+)\}([^\r\n]*)", t):
        out.setdefault(m.group(1), m.group(2).strip())
    return out


def factions(path):
    return [m.group(1) for m in re.finditer(r"^\s*faction\s+([^\s,]+)", path.read_text(encoding="latin-1"), re.M)]


def replace_block(text, body):
    """Replace the contents of the first `data = { ... }` table, keeping the file's comments."""
    m = re.search(r"(\b(?:local|let)\s+data\s*=\s*\{)(.*?)(\n\})", text, re.S)
    if not m:
        raise SystemExit("no data table found")
    return text[:m.start(2)] + m.group(2).rstrip() + "\n\n" + body + text[m.end(2):]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, type=pathlib.Path)
    ap.add_argument("--stage", required=True, type=pathlib.Path)
    a = ap.parse_args()
    anc = ancillaries(a.data / "export_descr_ancillaries.txt")
    names = text_names(a.data / "text/english/export_ancillaries.txt")
    facs = factions(a.data / "descr_sm_factions.txt")
    gt = a.stage / "script/generalTitles/data"

    p = gt / "titles/descr_ancillary_types.nut"
    body = "\t// DLVA (Deus Lo Vult: Ascendance): the regional heraldry titles from Tokus*Maximus's map,\n" \
           "\t// given by export_descr_ancillaries triggers to a general who ends a turn in the town.\n" + \
           "".join(f'\t["{t}"] = true,\n' for t in TITLE_TYPES)
    p.write_text(replace_block(p.read_text(), body), newline="\n")

    keys = sorted(k for k, t in anc.items() if t in TITLE_TYPES)
    lines, counts = [], {}
    for k in keys:
        lvl = RANK_OF.get(names.get(k, "").split(" ")[0])
        if lvl:
            note = unicodedata.normalize("NFKD", names[k]).encode("ascii", "ignore").decode()
            lines.append(f'\t["{k}"] = {lvl}, // {note}\n')
            counts[lvl] = counts.get(lvl, 0) + 1
    p = gt / "titles/descr_ancillaries_levels.nut"
    body = "\t// DLVA: ranked by the first word of the title's English name (King and Caliph first,\n" \
           "\t// then Prince, Duke, Count and Emir); Lord, Governor and the rest keep the default.\n" + "".join(lines)
    p.write_text(replace_block(p.read_text(), body), newline="\n")

    p = gt / "factionLeaders/descr_faction_leaders_ignore.nut"
    body = "\t// DLVA: faction leader numbering is off for every faction for now, because with no starting\n" \
           "\t// counts it would call Henry II of England \"Henry I\" and Louis VII \"Louis I\". Remove a\n" \
           "\t// faction here, and give it counts in descr_faction_leaders_count.nut, to number it.\n" + \
           "".join(f'\t["{f}"] = true,\n' for f in facs if f != "slave")
    p.write_text(replace_block(p.read_text(), body), newline="\n")

    print(f"title types {TITLE_TYPES}: {len(keys)} ancillaries; levels set for {len(lines)} {counts}; "
          f"{len(facs)} factions in descr_sm_factions, leader numbering off for all")


if __name__ == "__main__":
    main()
