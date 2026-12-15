#!/usr/bin/env python3
"""Heir links (launch test of 3 Dec 2026): put each faction's adult kinsman into the leader's family tree.

The engine logged "set as faction heir but is not in the family tree" for factions whose second
adult was a named character with no relative line. Here every documented or declared kinsman gets
linked: brothers through a dead father and mother, sons through the leader and a wife record, and
the kinsman is flagged heir. Children keep their surname only if it is the father's (the engine
renames them otherwise), so the dead fathers carry the sons' surname and a few stand-ins are
renamed to share one. Non-kin heirs (allied khans, mamluk successors, notables standing in for
child heirs, distant cousins in other houses) are left as they are: the engine's warning is the
designed fallback there.

Each entry: rename {old: new}, ages {name: age}, add [members], rels [(father, mother, children eldest first)],
heir (member name). apply(d) mutates a faction dict built with build_families.F.
"""
from build_families import M

G = "generic"
WIFE = "GENERIC placeholder mother (not attested), needed only to link the family in the tree."
FATHER = "GENERIC placeholder father (not attested); carries the sons' surname so the engine keeps their names."


def bro(father, mother, kids, fage=70, fdead=10, mage=65, mdead=8, fnote=FATHER, mnote=WIFE, fconf=G):
    return dict(add=[M(father, "dead", fage, dead=fdead, conf=fconf, note=fnote),
                     M(mother, "dead", mage, g="female", dead=mdead, conf=G, note=mnote)],
                rels=[(father, mother) + tuple(kids)])


def son(father, wife, kids, wage=40, wnote=WIFE):
    return dict(add=[M(wife, "record", wage, g="female", conf=G, note=wnote)],
                rels=[(father, wife) + tuple(kids)])


LINKS = {
    "hejaz": dict(heir="Daud ibn_Isa"),
    "volga_bulgaria": dict(heir="Mikail ibn_Ibrahim", **bro("Ibrahim ibn_Ibrahim", "Aisha", ["Abdullah ibn_Ibrahim", "Mikail ibn_Ibrahim"])),
    "zagwe": dict(heir="Lalibela Zagwe", **bro("Jan_Seyum Zagwe", "Kirwerna", ["Harbe Zagwe", "Lalibela Zagwe"], fage=65, fdead=15, mage=57, mdead=5,
                  fnote="Jan Seyum (Zan Seyum), father of Lalibela and, in the tradition, of Harbe; dates unknown.",
                  mnote="Kirwerna, Lalibela's mother in his hagiography; Harbe's mother may have been another wife.", fconf="estimate")),
    "ghana": dict(heir="Musa Sise", **bro("Ibrahim Sise", "Fatima", ["Mahmud Sise", "Musa Sise"])),
    "cenel_neogain": dict(rename={"Muirchertach Mac_Lochlainn": "Niall Mac_Lochlainn"}, heir="Niall Mac_Lochlainn",
                          **bro("Muirchertach Mac_Lochlainn", "Mor", ["Maelsechlainn Mac_Lochlainn", "Niall Mac_Lochlainn"], fage=60, fdead=14,
                                fnote="Muirchertach Mac Lochlainn, High King of Ireland, d. 1166; Mael Sechlainn's father. Age estimated.", fconf="estimate")),
    "derbent": dict(rename={"Muzaffar ibn_Bek-Bars": "Ali ibn_Muzaffar"}, heir="Ali ibn_Muzaffar", ages={"Ali ibn_Muzaffar": 35},
                    **bro("Muzaffar ibn_Muzaffar", "Khatun", ["Bek-Bars ibn_Muzaffar", "Ali ibn_Muzaffar"],
                          fnote="Muzaffar, Bek-Bars's father (his patronymic); dates unknown.", fconf="estimate")),
    "khuzestan": dict(heir="Qutlugh ibn_Shumla", **bro("Shumla ibn_Shumla", "Khatun", ["Amiran ibn_Shumla", "Qutlugh ibn_Shumla"], fage=65, fdead=5,
                      fnote="Shumla (Aydoghdu), Turkmen atabeg of Khuzestan, d. 570 AH / 1174-75. GAME DEVICE: surname repeats his sons' so the engine keeps their names.", fconf="estimate")),
    "kish": dict(heir="Hasan Qaysari", **bro("Yusuf Qaysari", "Zaynab", ["Ahmad Qaysari", "Hasan Qaysari"])),
    "hormuz": dict(heir="Hasan Hurmuzi", **bro("Umar Hurmuzi", "Zaynab", ["Ali Hurmuzi", "Hasan Hurmuzi"])),
    "uyunids": dict(heir="Ali ibn_Mansur", **bro("Mansur ibn_Mansur", "Khatun", ["Muhammad ibn_Mansur", "Ali ibn_Mansur"],
                    fnote="Mansur, the brothers' father (their patronymic); dates unknown.", fconf="estimate")),
    "uyunids_qatif": dict(heir="Fadl al-Uyuni", **bro("Hasan al-Uyuni", "Khatun", ["Abd_Allah al-Uyuni", "Fadl al-Uyuni"])),
    "nabhani": dict(rename={"Muhsin ibn_Fallah": "Umar ibn_Muhsin"}, heir="Umar ibn_Muhsin", ages={"Umar ibn_Muhsin": 38},
                    **bro("Muhsin ibn_Muhsin", "Khatun", ["Fallah ibn_Muhsin", "Umar ibn_Muhsin"],
                          fnote="al-Muhsin, al-Fallah's father (his patronymic); dates unknown.", fconf="estimate")),
    "hadramawt": dict(rename={"Rashid ibn_Shajna": "Rashid al-Qahtani", "Abd_Allah ibn_Rashid": "Abd_Allah al-Qahtani"}, heir="Abd_Allah al-Qahtani",
                      **son("Rashid al-Qahtani", "Fatima", ["Abd_Allah al-Qahtani"], wage=45)),
    "ancona": dict(heir="Rinaldo Anconitano", **bro("Bernardo Anconitano", "Berta", ["Guglielmo Anconitano", "Rinaldo Anconitano"])),
    "fezzan": dict(rename={"Ibrahim ibn_Qaraqush": "Ibrahim al-Taqawi"}, heir="Ibrahim al-Taqawi", ages={"Ibrahim al-Taqawi": 38},
                   **bro("Abd_Allah al-Taqawi", "Maryam", ["Qaraqush al-Taqawi", "Ibrahim al-Taqawi"], fage=60, fdead=30,
                         fnote="GENERIC: Qaraqush was an Armenian mamluk; 'Abd Allah' is the usual patronymic given to converts. Brother invented.")),
    "gao": dict(heir="Ali Zuwa", **bro("Umar Zuwa", "Fatima", ["Muhammad Zuwa", "Ali Zuwa"])),
    "soso": dict(heir="Sumaoro Kante", **son("Kemoko Kante", "Nakan", ["Sumaoro Kante"], wnote="GENERIC placeholder wife; the tradition's account of Sumaoro's parentage varies.")),
    "kano": dict(rename={"Tsaraki dan_Gijimasu": "Tsaraki Bagauda", "Naguji dan_Tsaraki": "Naguji Bagauda"}, heir="Naguji Bagauda",
                 **son("Tsaraki Bagauda", "Auta", ["Naguji Bagauda"], wage=45)),
    "ife": dict(heir="Adewale Olaleye", **bro("Ojo Olaleye", "Abeni", ["Oni Olaleye", "Adewale Olaleye"])),
    "benin": dict(heir="Ogiamien Edo", **son("Evian Edo", "Ewere", ["Ogiamien Edo"], wage=45)),
    "daju": dict(heir="Musa Daju", **bro("Yusuf Daju", "Hawa", ["Saleh Daju", "Musa Daju"])),
    "tututepec": dict(rename={"Iya Nuu": "Nuu Yucudzaa"}, heir="Nuu Yucudzaa", **bro("Ndaa Yucudzaa", "Dzehe", ["Iya Yucudzaa", "Nuu Yucudzaa"])),
    "zapotecs": dict(rename={"Coqui Guie": "Guie Lachi"}, heir="Guie Lachi", **bro("Nisa Lachi", "Xina", ["Coqui Lachi", "Guie Lachi"])),
    "culhuacan": dict(heir="Cuauhtexpetlatl Culhua", **bro("Tochtli Culhua", "Xochitl", ["Nauhyotl Culhua", "Cuauhtexpetlatl Culhua"], fage=70, fdead=5, mage=60)),
    "cholula": dict(heir="Quetzaltehueyac Cholulteca", **bro("Tecpatl Cholulteca", "Citlali", ["Icxicouatl Cholulteca", "Quetzaltehueyac Cholulteca"])),
    "mayapan": dict(rename={"Ah_Mex Cuc": "Ah_Mex Cauich"}, heir="Ah_Mex Cauich", **bro("Ah_Mut Cauich", "Ix_Can", ["Hunac_Ceel Cauich", "Ah_Mex Cauich"])),
    "cihuatan": dict(heir="Tecpan Pipil", **bro("Tototl Pipil", "Xochitl", ["Cuauhtli Pipil", "Tecpan Pipil"])),
    "etowah": dict(heir="Heniha Etowah", **bro("Hadjo Etowah", "Hokte", ["Mico Etowah", "Heniha Etowah"])),
    "moundville": dict(heir="Heniha Moundville", **bro("Hadjo Moundville", "Hokte", ["Mico Moundville", "Heniha Moundville"])),
    "santarem": dict(rename={"Tapajo Elder": "Elder Tapajo", "Tapajo Younger": "Younger Tapajo"}, heir="Younger Tapajo",
                     **bro("Old Tapajo", "Potira", ["Elder Tapajo", "Younger Tapajo"])),
}


def apply(factions):
    for fac, spec in LINKS.items():
        d = factions.get(fac)
        if d is None:
            continue
        ren = spec.get("rename", {})
        for m in d["members"]:
            if m["name"] in ren:
                m["was"] = m["name"]
                m["name"] = ren[m["name"]]
            if m["name"] in spec.get("ages", {}):
                m["age"] = spec["ages"][m["name"]]
            if m["name"] == spec.get("heir") and m["role"] in ("family", "notable"):
                m["role"] = "heir"
        names = {m["name"] for m in d["members"]}
        d["members"] += [m for m in spec.get("add", []) if m["name"] not in names]
        have = [list(r) for r in d["relatives"]]
        d["relatives"] = have + [list(r) for r in spec.get("rels", []) if list(r) not in have]
        d["notes"] = (d.get("notes", "") + " HEIR LINK (3 Dec 2026): kinsman linked into the leader's tree and flagged heir.").strip()
    return factions
