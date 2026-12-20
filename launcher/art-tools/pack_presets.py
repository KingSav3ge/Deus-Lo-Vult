"""Packs the launcher's presets.dat (a zip built into the exe as "presets.zip") from the DLVA TWEX pass's
launcher-presets folder (integration/twex-pass-20261220/, built with TWEX 0.8.1).

    python pack_presets.py <launcher-presets folder> <out presets.dat>

cai/<id>.xml and bai/<id>.xml go in as they are, except own.xml: "DLVA's own" is always the mod's own file.
options/<id>.json becomes options/<id>.txt (name=, desc=, on=, off= lines), which the launcher reads without
a JSON library. about.json goes in as it is.
"""
import json, os, sys, zipfile

src, out = sys.argv[1], sys.argv[2]
about = json.load(open(os.path.join(src, "about.json"), encoding="utf-8"))
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for kind in ("cai", "bai"):
        for pid in about[kind + "_order"]:
            if pid == "own":
                continue
            z.write(os.path.join(src, kind, pid + ".xml"), kind + "/" + pid + ".xml")
    for i, pid in enumerate(about["options_order"]):
        d = json.load(open(os.path.join(src, "options", pid + ".json"), encoding="utf-8"))
        off = d["off"] + d.get("also_off_because_they_need_an_off_system", [])
        lines = ["order=%d" % i, "name=" + d["name"], "desc=" + d["desc"], "on=" + ",".join(d["on"]), "off=" + ",".join(off)]
        z.writestr("options/" + pid + ".txt", "\n".join(lines) + "\n")
    z.write(os.path.join(src, "about.json"), "about.json")
print("wrote", out)
