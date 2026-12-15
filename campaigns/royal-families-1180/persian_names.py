#!/usr/bin/env python3
"""Replace the Mongol placeholder name pool of the 'persians' slot.

The slot now carries the Eldiguzid-run Seljuk sultanate of Persian Iraq, but
its descr_names pool held Mongol names (Achigh, Belgutei, ...). This tool:
  * replaces the persians 'characters' and 'women' sections in descr_names
    with Persian and Turkic names of the 12th century, and adds 'surnames'
    (place nisbas);
  * renames the persians placeholder generals in descr_strat to names from the
    new pool (position and army kept), so no character keeps a removed key;
  * adds the new keys to every names.txt given.
Writes new files into --out (must not exist).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from apply_royal_families import apply_names_txt  # noqa: E402

CHARACTERS = [
    "Ahmad", "Ali", "Altun", "Arslan", "Ayaz", "Aydoghdu", "Bahram", "Bozaba", "Buri", "Chavli",
    "Dawud", "Farrukh", "Ghazi", "Hasan", "Husayn", "Inanj", "Ismail", "Jamal", "Kamal", "Khusraw",
    "Mahmud", "Malik", "Masud", "Mubariz", "Muhammad", "Nasir", "Nusrat", "Qaraja", "Qutlugh", "Rustam",
    "Sanjar", "Shams", "Sulayman", "Sunqur", "Tahir", "Toghrul", "Tughan", "Umar", "Uzbek", "Yusuf",
    "Zangi", "Ayba", "Abu_Bakr", "Uthman", "Ildeniz", "Aqsunqur", "Kumush", "Tughrultegin",
]
SURNAMES = ["al-Hamadani", "al-Isfahani", "al-Razi", "al-Qazwini", "al-Kashani", "al-Zanjani", "al-Qumi", "al-Ardabili"]
WOMEN = [
    "Aisha", "Banu", "Fatima", "Gawhar", "Gulnar", "Inanj_Khatun", "Khadija", "Mah_Malik", "Maryam", "Mihr",
    "Mumina_Khatun", "Nur", "Shirin", "Terken", "Turan", "Zubayda", "Zumurrud", "Sitt",
]
DISPLAY = {k: k.replace("_", " ") for k in CHARACTERS + SURNAMES + WOMEN}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def replace_pool(text: str, keep_women=()):
    lines = text.split("\n")
    start = [i for i, l in enumerate(lines) if re.match(r"^faction:\s*persians\s*$", l)]
    if len(start) != 1:
        raise SystemExit(f"descr_names: expected one persians block, found {len(start)}")
    s = start[0]
    e = next((i for i in range(s + 1, len(lines)) if re.match(r"^faction:\s*\S+", lines[i])), len(lines))
    # keep any blank line/comments that separate blocks at the end
    tail = e
    while tail - 1 > s and lines[tail - 1].strip() == "":
        tail -= 1
    women = list(dict.fromkeys(WOMEN + list(keep_women)))
    block = [lines[s], "", "\tcharacters"] + ["\t\t" + n for n in CHARACTERS] + ["", "\tsurnames"] + \
            ["\t\t" + n for n in SURNAMES] + ["", "\twomen"] + ["\t\t" + n for n in women]
    old = lines[s:tail]
    lines[s:tail] = block
    return "\n".join(lines), old


def rename_generals(text: str):
    lines = text.split("\n")
    cur, names, done = None, iter(CHARACTERS), []
    for i, l in enumerate(lines):
        m = re.match(r"^faction\s+(\w+)\s*,", l)
        if m:
            cur = m.group(1)
            continue
        if cur == "persians":
            m = re.match(r"^character\t([^,]+), general,(.*)$", l)
            if m:
                new = next(names)
                lines[i] = f"character\t{new}, general,{m.group(2)}"
                done.append((m.group(1), new))
            elif re.match(r"^character\t", l):
                fore = l.split("\t", 1)[1].split(",")[0].split(" ")[0]
                if fore not in CHARACTERS:
                    raise SystemExit(f"persians named character {fore!r} is not in the new pool")
    return "\n".join(lines), done


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--descr-names", required=True, type=Path)
    ap.add_argument("--strat", required=True, type=Path)
    ap.add_argument("--names-txt", action="append", default=[], type=Path)
    ap.add_argument("--out", required=True, type=Path)
    a = ap.parse_args(argv)
    if a.out.exists():
        print(f"REFUSED: {a.out} exists", file=sys.stderr)
        return 2
    nraw = a.descr_names.read_bytes()
    ncrlf = b"\r\n" in nraw
    ntext, old = replace_pool(nraw.decode("latin-1").replace("\r\n", "\n"))
    sraw = a.strat.read_bytes()
    scrlf = b"\r\n" in sraw
    stext, renamed = rename_generals(sraw.decode("latin-1").replace("\r\n", "\n"))
    a.out.mkdir(parents=True)
    (a.out / "descr_names.txt").write_bytes((ntext.replace("\n", "\r\n") if ncrlf else ntext).encode("latin-1"))
    (a.out / "descr_strat.txt").write_bytes((stext.replace("\n", "\r\n") if scrlf else stext).encode("latin-1"))
    added = {}
    for n, p in enumerate(a.names_txt):
        new, miss = apply_names_txt(p.read_bytes(), DISPLAY)
        (a.out / f"names-{n}.txt").write_bytes(new)
        added[str(p)] = miss
    receipt = {"tool": "campaigns/royal-families-1180/persian_names.py",
               "inputs": {"descr_names": sha(nraw), "descr_strat": sha(sraw)},
               "outputs": {f.name: sha(f.read_bytes()) for f in sorted(a.out.iterdir())},
               "generals_renamed": renamed, "old_pool_lines": len(old), "names_txt_added": added}
    (a.out / "RECEIPT.json").write_text(json.dumps(receipt, indent=1), encoding="utf-8")
    print(f"persians pool replaced; {len(renamed)} generals renamed -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
