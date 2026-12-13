import os, re, json, hashlib, glob
G = r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War"
MD = os.path.join(G, r"mods\Deus_Lo_Vult_Ascendance_Beta_1180\data")
DLV = r"C:\Users\ian_c\Documents\DLVA\Sources\DLV 6.0\DLV 6.0\data"
def ex(rel): return os.path.isfile(os.path.join(MD, rel))
def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest() if os.path.isfile(p) else None
def rd(p):
    b = open(p, "rb").read()
    if b[:2] == b"\xff\xfe": return b[2:].decode("utf-16-le", "replace")
    return b.decode("utf-8", "replace") if b[:3] != b"\xef\xbb\xbf" else b[3:].decode("utf-8", "replace")
out = {}
for f in ["descr_event_images.txt", "descr_diplomacy.xml", "descr_missions.txt", "descr_walls.txt", "descr_walls_oil.txt",
          "descr_walls_brit.txt", "descr_engines_oil.txt", "descr_projectile_oil.txt", "descr_lbc_db.txt", "descr_formations.txt",
          "battle_config.xml", "config_ai_battle.xml", "descr_formations_ai.txt", "descr_faction_standing.txt",
          "descr_ui_colour_db.txt", "descr_standards.txt", "descr_area_effects.xml", "descr_battle_map_movement_modifiers.txt",
          "descr_ik_controller_db.txt", "descr_building_battle_enums.txt", "descr_particle.txt", "descr_hero_abilities.xml",
          "export_descr_sounds_units_voice.txt", "export_descr_sounds_stratmap_voice.txt", "weather_db.xml",
          "descr_aerial_map_ground_types.txt", "descr_vegetation.txt", "descr_sm_landmarks.txt",
          r"world\maps\base\descr_sounds_music_types.txt", r"world\maps\base\descr_disasters.txt"]:
    out[f] = ex(f)
# stale DLV copies still identical?
for f in ["descr_arrow_trail_effects.txt", "descr_burning_men_effect.txt", "descr_climates.txt", "descr_engine_torch_effects.txt",
          "descr_flaming_projectiles.txt", "descr_torch_fire.txt", r"menu\_m2_border.tga"]:
    out["stale:" + f] = (sha(os.path.join(MD, f)) == sha(os.path.join(DLV, f))) if ex(f) else "absent"
# text duplicates
out["text_root_files"] = sorted(os.path.basename(p) for p in glob.glob(os.path.join(MD, "text", "*.txt")))
# custom battles / blockset
for d in [r"world\maps\battle\custom", r"world\maps\campaign\custom", r"world\maps\custom", "blockset", r"terrain\aerial_map"]:
    p = os.path.join(MD, d); out["dir:" + d] = sum(len(f) for _, _, f in os.walk(p)) if os.path.isdir(p) else 0
# event counters
cs = rd(os.path.join(MD, r"world\maps\campaign\imperial_campaign\campaign_script.txt"))
ev = rd(os.path.join(MD, r"world\maps\campaign\imperial_campaign\descr_events.txt"))
edb = rd(os.path.join(MD, "export_descr_buildings.txt"))
tested = set(re.findall(r"event_counter\s+(\w+)\s+\d", edb))
setc = set(re.findall(r"set_event_counter\s+(\w+)", cs)) | set(re.findall(r"inc_event_counter\s+(\w+)", cs)) | set(re.findall(r"^\s*event\s+\w+\s+(\w+)", ev, re.M))
out["edb_counters_tested"] = len(tested); out["edb_counters_never_set"] = sorted(tested - setc)
for c in ["knight", "gunpowder_discovered", "mil_level_1", "gov_level_1", "wonder", "first_printing_press", "kivals_summer", "merc1"]:
    out["counter:" + c] = c in setc
out["descr_events_lines"] = len([l for l in ev.splitlines() if l.strip() and not l.strip().startswith(";")])
log = open(os.path.join(G, "system.log.txt"), encoding="utf-8", errors="replace").read()
out["log_campaign_db_tag_not_found"] = log.count("tag not found when parsing descr_campaign_db.xml")
out["log_could_not_find_ancillary"] = len(re.findall(r"could not find ancillary", log, re.I))
for fac in ["woodlands", "southlands", "plains", "mississippian"]:
    out["logo:" + fac] = ex(rf"menu\symbols\fe_buttons_48\symbol48_{fac}.tga")
for f in ["battle.txt", "shared.txt", "strat.txt", "tooltips.txt"]:
    a = set(re.findall(r"^\{([^}]+)\}", rd(os.path.join(MD, "text", "english", f)) if ex(rf"text\english\{f}") else "", re.M))
    b = set(re.findall(r"^\{([^}]+)\}", rd(os.path.join(G, "data", "text", f)) if os.path.isfile(os.path.join(G, "data", "text", f)) else "", re.M))
    out["m2ex_keys_missing:" + f] = len(b - a) if b else "no M2EX copy"
print(json.dumps(out, indent=1))
json.dump(out, open(os.path.join(os.path.dirname(__file__), "..", "gaps_live.json"), "w"), indent=1)
