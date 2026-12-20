"""DLVA launcher: options presets (which script systems are on), read against the launcher's own list of
systems and what each needs, so a preset never leaves a system on without what it needs.
python3 -I options_presets.py SYSTEMS.cs MODULES_DIR OUTDIR"""
import json
import os
import re
import sys

PRESETS = {
    "full": {"name": "Full Ascendance", "desc": "Every system on, the AI and war logs included.", "off": []},
    "historical": {"name": "Living history",
                   "desc": "Every history, faith and realm system on; no switching to another crown; no AI logs.",
                   "off": ["dlva_switch", "dlva_ai_watch", "dlva_ai_warwatch"]},
    "sandbox": {"name": "Open world",
                "desc": "The realm, faith and army systems without dated history: no scripted events, disasters, "
                        "orders' founding dates or Reformation. Write your own history.",
                "off": ["dlva_history", "dlva_stories", "dlva_shocks", "dlva_missions", "dlva_orders", "dlva_baptism",
                        "dlva_prologue", "dlva_ai_watch", "dlva_ai_warwatch"]},
    "lean": {"name": "Fast turns",
             "desc": "The flavour systems that run every turn are off (names, peoples, great people, wonders, "
                     "waymarks, climes, news, logs). War, realm, faith and AI systems stay on.",
             "off": ["dlva_local_names", "dlva_family_names", "dlva_culture_depth", "dlva_people", "dlva_wonders",
                     "dlva_waymarks", "dlva_climes", "dlva_tidings", "dlva_faith_ways", "dlva_ai_watch",
                     "dlva_ai_warwatch"]},
    "classic": {"name": "Medieval II classic",
                "desc": "Close to the original game: the AI, army, succession and small-realm systems and the "
                        "interface helpers only.",
                "on": ["dlva_succession", "dlva_purse", "dlva_access", "dlva_ai_reigns", "dlva_ai_armies",
                       "dlva_ai_rebelpush", "dlva_solvency", "dlva_host", "dlva_upgrades", "dlva_realm",
                       "dlva_building_reserve_pilot", "dlva_ledger", "dlva_minimap", "recruit_order",
                       "raze_settlement", "avoid_growth"]},
}


def read_systems(cs):
    t = open(cs, encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'S\("(\w+)",\s*"([^"]*)",\s*"([^"]*)",\s*"((?:[^"\\]|\\.)*)"((?:,\s*"\w+")*)\)', t):
        needs = re.findall(r'"(\w+)"', m.group(5))
        out[m.group(1)] = {"group": m.group(2), "name": m.group(3), "needs": needs, "core": False}
    for m in re.finditer(r'new SystemInfo \{ File = "(\w+)", Group = "([^"]*)", Name = "([^"]*)"[^}]*\}', t):
        out[m.group(1)] = {"group": m.group(2), "name": m.group(3), "needs": [], "core": 'Core = true' in m.group(0)}
    return out


def closure_off(systems, off):
    off = set(off)
    changed = True
    while changed:
        changed = False
        for f, s in systems.items():
            if f not in off and any(n in off for n in s["needs"]):
                off.add(f)
                changed = True
    return off


if __name__ == '__main__':
    cs, modules, outdir = sys.argv[1:4]
    systems = read_systems(cs)
    present = {os.path.splitext(f)[0] for f in os.listdir(modules) if f.endswith('.nut')}
    missing = sorted(f for f in systems if f not in present)
    unlisted = sorted(f for f in present if f not in systems)
    os.makedirs(outdir, exist_ok=True)
    about = {}
    for pid, p in PRESETS.items():
        switchable = [f for f, s in systems.items() if not s["core"]]
        if "on" in p:
            off = [f for f in switchable if f not in p["on"]]
        else:
            off = p["off"]
        bad = [f for f in off if f not in systems or systems[f]["core"]]
        assert not bad, (pid, bad)
        off2 = closure_off(systems, off)
        on = sorted(f for f in switchable if f not in off2)
        # everything on must have what it needs
        for f in on:
            assert all(n in on or systems[n]["core"] for n in systems[f]["needs"]), (pid, f)
        rec = {"id": pid, "name": p["name"], "desc": p["desc"], "on": on, "off": sorted(off2),
               "also_off_because_they_need_an_off_system": sorted(off2 - set(off))}
        json.dump(rec, open(os.path.join(outdir, pid + '.json'), 'w'), indent=1)
        about[pid] = {"name": p["name"], "desc": p["desc"], "off": len(off2), "on": len(on)}
        print(pid, 'on', len(on), 'off', len(off2), rec["also_off_because_they_need_an_off_system"])
    json.dump({"systems_read": len(systems), "modules_missing": missing, "modules_not_in_launcher": unlisted,
               "presets": about}, open(os.path.join(outdir, 'build.json'), 'w'), indent=1)
    print('systems', len(systems), 'missing modules', missing, 'unlisted', unlisted)
