"""Build DLVA's AI preset files with TWEX 0.7's presets (src path as argv[1]) from DLVA's own files (argv[2] = mod data).
CAI: every label in descr_campaign_ai_db_ex.xml rebuilt from one preset, names kept, so descr_strat still finds them.
BAI: config_ai_battle.xml with a preset's values set."""
import sys, os, re, json
sys.path.insert(0, sys.argv[1])
from twex.ai import cai, bai, presets
data = sys.argv[2]; out = sys.argv[3]
src = open(os.path.join(data, "descr_campaign_ai_db_ex.xml"), "rb").read()
text = src.decode("utf-8", errors="strict") if src[:3] != b"\xef\xbb\xbf" else src[3:].decode("utf-8")
db = cai.read_text(text)
names = []
for n in re.findall(r'<faction_ai_label\s+name="([^"]+)"', text):
    if n not in names: names.append(n)
info = {"cai": {}, "bai": {}}
for p in ["balanced", "expansionist", "defensive", "opportunist", "loyal_ally", "merchant", "horde", "minor_power"]:
    t = text
    for n in names:
        d = cai.read_text(t)
        t = cai.put_label(d, presets.build_label(n, p, None, "m2ex"))
    cai.read_text(t)  # parses again
    open(os.path.join(out, "cai", p + ".xml"), "wb").write(cai.encode(t))
    info["cai"][p] = presets.PRESETS[p]["about"]
    print("cai", p, len(t))
bsrc = open(os.path.join(data, "config_ai_battle.xml"), "rb").read().decode("latin-1")
table = bai.settings_table()
for p in ["balanced", "aggressive", "cautious", "siege_defender", "engine_defaults"]:
    f = bai.read_text(bsrc)
    vals = presets.bai_values(p, table)
    if p == "engine_defaults":
        vals = {k: None for k in vals if f.element(k) is not None}
    t, said = bai.set_values(f, vals, table)
    bai.read_text(t)
    open(os.path.join(out, "bai", p + ".xml"), "wb").write(t.encode("latin-1", errors="replace"))
    info["bai"][p] = presets.BAI_PRESETS[p]["about"]
    print("bai", p, len(said), "settings")
json.dump(info, open(os.path.join(out, "about.json"), "w"), indent=1)
print(len(names), "labels")
