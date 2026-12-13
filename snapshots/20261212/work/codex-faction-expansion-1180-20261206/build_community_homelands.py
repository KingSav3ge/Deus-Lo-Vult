import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path


WORK = Path(__file__).resolve().parent
GAME = Path("C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War")
MOD = Path("mods/Deus_Lo_Vult_Ascendance_Beta_1180")
DATA = MOD / "data"
STRAT = DATA / "world/maps/campaign/imperial_campaign/descr_strat.txt"
AI = DATA / "descr_campaign_ai_db_ex.xml"
EDB = DATA / "export_descr_buildings.txt"
PICKER = DATA / "text/english/campaign_descriptions.txt"
EXPANDED = DATA / "text/english/expanded.txt"
MODULE = Path("script/modules/dlva_community_homelands.nut")
STAGED = WORK / "community-homelands-stage"
PROFILES = json.loads((WORK / "community_homelands.json").read_text(encoding="utf-8"))
COAST = ("mowachaht_yuquot", "haida_communities", "musqueam_communities")
AMERICAS = (*COAST, "aztalan_communities", "guayabo_communities", "upper_xingu_communities")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replace_once(source, pattern, replacement):
    result, count = re.subn(pattern, replacement, source, flags=re.MULTILINE)
    require(count == 1, f"Expected one occurrence of {pattern!r}, found {count}")
    return result


def campaign_and_ai(scene, ai):
    clones = []
    base_tree = ET.fromstring(ai)
    for faction, profile in PROFILES.items():
        template, peace, invasion = profile["ai"]
        label = f"asc_dlva_{faction}"
        previous = re.search(rf"^faction {faction},[^\r\n]*\r?\n(ai_label[^\r\n]*)", scene, re.M)
        require(previous is not None, f"Missing scenario faction {faction}")
        scene = replace_once(
            scene, rf"(^faction {faction},[^\r\n]*\r?\nai_label[ \t]+)\w+",
            lambda match: match[1] + label,
        )
        region = profile["home"][2]
        start = scene[previous.start():]
        first_settlement = re.search(r"\bsettlement\s*\{\s*level village\s*region (\S+)", start)
        require(first_settlement is not None and first_settlement[1] == region, f"{faction} home")
        require(len(base_tree.findall(f"./faction_ai_label[@name='{template}']")) == 1, template)
        block = re.search(
            rf'^\t<faction_ai_label name="{template}">\r?\n[\s\S]*?^\t</faction_ai_label>\r?\n',
            ai, re.MULTILINE,
        ).group()
        block = block.replace(f'name="{template}"', f'name="{label}"', 1)
        block, count = re.subn(
            r'(<max_entry stance="AtWar" military_balance=")[0-9.]+"',
            lambda match: f'{match[1]}{peace:.2f}"', block, count=1,
        )
        require(count == 1, f"{template} defensive threshold")
        block, count = re.subn(
            r'(<faction_attitude invade="invade_buildup" invade_priority=")[0-9]+"',
            lambda match: f'{match[1]}{invasion}"', block, count=1,
        )
        require(count == 1, f"{template} mobilisation priority")
        clones.append(block)
    ai = replace_once(ai, r"^</root>", lambda match: "".join(clones) + match[0])
    labels = [node.attrib["name"] for node in ET.fromstring(ai).findall("faction_ai_label")]
    for expected in PROFILES:
        require(labels.count(f"asc_dlva_{expected}") == 1, expected)
    return scene, ai


def update_level(edb, chain, level, *, unlock=(), bonuses=()):
    pattern = rf"^building {chain}[ \t]*\r?\n[\s\S]*?(?=^building |\Z)"
    current = re.search(pattern, edb, re.M).group()
    section = re.compile(
        rf"(^[ \t]+{re.escape(level)}[ \t]+[^\r\n]*\r?\n"
        r"        \{[ \t]*\r?\n)([\s\S]*?)(?=^        \})", re.MULTILINE,
    )
    newline = "\r\n" if "\r\n" in current else "\n"

    def update(match):
        header, body = match.groups()
        if unlock:
            header = replace_once(
                header, r"(requires factions \{[^}]*,)[ \t]*\}",
                lambda existing: existing[1] + " " + ", ".join(unlock) + ", }",
            )
        if bonuses:
            lines = [f"                {text}{newline}" for text in bonuses]
            body = replace_once(
                body, r"(^            capability[ \t]*\r?\n            \{[ \t]*\r?\n)",
                lambda opening: opening[1] + "".join(lines),
            )
        return header + body

    result, count = section.subn(update, current)
    require(count == 1, f"{chain} {level}")
    return edb.replace(current, result, 1)


def buildings(edb):
    def bonus(faction, effect):
        return f"{effect} requires factions {{ {faction}, }}"

    for level in ("farms", "farms+1", "farms+2", "farms+3"):
        edb = update_level(edb, "hinterland_farms", level, bonuses=[
            bonus("upemba_communities", "population_growth_bonus bonus 1"),
            bonus("ntusi_communities", "population_health_bonus bonus 1"),
        ])
    for level in ("corn_exchange", "market", "fairground", "great_market", "merchants_quarter"):
        edb = update_level(edb, "market", level,
                           unlock=AMERICAS if level in ("corn_exchange", "market") else (),
                           bonuses=[bonus("igbo_ukwu_communities", "trade_base_income_bonus bonus 2")])
    for level in ("marketplace", "plaza", "great_plaza"):
        edb = update_level(edb, "meso_market", level,
                           bonuses=[bonus("mowachaht_yuquot", "happiness_bonus bonus 1")])
    edb = update_level(edb, "port", "port", unlock=COAST[:2],
                       bonuses=[bonus("haida_communities", "trade_base_income_bonus bonus 2")])
    for level in ("forest_gardens", "wild_harvesting", "raised_fields", "managed_fallows"):
        edb = update_level(edb, "mayan_farms", level,
                           unlock=("musqueam_communities", "upper_xingu_communities"), bonuses=[
                               bonus("musqueam_communities", "population_health_bonus bonus 1"),
                               bonus("upper_xingu_communities", "population_growth_bonus bonus 1"),
                           ])
    for level in ("wooden_pallisade", "wooden_wall", "stone_wall"):
        edb = update_level(edb, "core_building", level,
                           bonuses=[bonus("aztalan_communities", "law_bonus bonus 2")])
    for level, road in (("roads", 0), ("paved_roads", 1)):
        road_damage = "event_counter tokus_negative_event_roads 1"
        edb = update_level(edb, "hinterland_roads", level, unlock=("guayabo_communities",), bonuses=[
            bonus("guayabo_communities", f"road_level {road}") + " and not " + road_damage,
            bonus("guayabo_communities", f"trade_level_bonus bonus {road + 2}") + " and not " + road_damage,
            bonus("guayabo_communities", "road_level 0") + " and " + road_damage,
        ])
    for level in ("well", "sewers", "public_baths", "aqueduct", "city_plumbing"):
        edb = update_level(edb, "health", level, unlock=("guayabo_communities",),
                           bonuses=[bonus("guayabo_communities", "population_health_bonus bonus 1")])
    return edb


def localize(picker, expanded):
    for faction, profile in PROFILES.items():
        key = faction.upper()
        picker = replace_once(
            picker, rf"^\{{IMPERIAL_CAMPAIGN_{key}_DESCR\}}[^\r\n]*",
            lambda match: f"{{IMPERIAL_CAMPAIGN_{key}_DESCR}}{profile['description']}",
        )
        for field in ("strength", "weakness"):
            expanded = replace_once(
                expanded, rf"^(\{{{key}_{field.upper()}\}}[ \t]*)[^\r\n]*",
                lambda match: match[1] + profile[field],
            )
    return picker, expanded


def to_nut(value, indent=0):
    if isinstance(value, dict):
        parts = [f"{' ' * (indent + 4)}{key} = {to_nut(item, indent + 4)}"
                 for key, item in value.items()]
        return "{\n" + ",\n".join(parts) + "\n" + " " * indent + "}"
    if isinstance(value, list):
        return "[" + ", ".join(to_nut(item, indent) for item in value) + "]"
    return json.dumps(value, ensure_ascii=True)


def digest(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def read(path):
    return path.read_bytes() if path.is_file() else None


def stage():
    paths = (STRAT, AI, EDB, PICKER, EXPANDED)
    baseline = {path: (GAME / path).read_bytes() for path in paths}
    require(read(GAME / MODULE) is None, "Community script is already installed")
    scene, ai = campaign_and_ai(baseline[STRAT].decode("utf-8"), baseline[AI].decode("utf-8"))
    edb = buildings(baseline[EDB].decode("cp1252"))
    picker, expanded = localize(baseline[PICKER].decode("utf-16"), baseline[EXPANDED].decode("utf-16"))
    runtime = (WORK / "community_homelands_runtime.nut").read_text(encoding="utf-8")
    script_profiles = {faction: {key: profile[key] for key in ("home", "annual", "goal")}
                       for faction, profile in PROFILES.items()}
    module = "// Generated by build_community_homelands.py.\nlocal profiles = " + to_nut(script_profiles)
    candidates = {
        STRAT: scene.encode("utf-8"), AI: ai.encode("utf-8"), EDB: edb.encode("cp1252"),
        PICKER: picker.encode("utf-16"), EXPANDED: expanded.encode("utf-16"),
        MODULE: (module + "\n\n" + runtime).encode("utf-8"),
    }
    manifest = {}
    for path, candidate in candidates.items():
        destination = STAGED / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(candidate)
        manifest[path.as_posix()] = {"before": digest(baseline.get(path)), "after": digest(candidate)}
    (STAGED / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(f"Staged {len(candidates)} files for {len(PROFILES)} factions")


def game_idle():
    process_query = (
        "$p = Get-Process -Name medieval2,kingdoms,m2ex,m2tweop -ErrorAction SilentlyContinue; "
        "if ($p) { $p | ForEach-Object { $_.ProcessName }; exit 1 }; exit 0"
    )
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", process_query],
        capture_output=True, text=True,
    )
    require(result.returncode == 0, f"Game is running or process check failed: {result.stdout.strip()}")


def atomic_write(path, data):
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".community-", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(data)
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def install():
    manifest = json.loads((STAGED / "manifest.json").read_text(encoding="utf-8"))
    require(set(manifest) == {path.as_posix() for path in (STRAT, AI, EDB, PICKER, EXPANDED, MODULE)},
            "Manifest does not match the six installation paths")
    game_idle()
    baseline = {}
    candidates = {}
    for asset, hashes in manifest.items():
        path = Path(asset)
        baseline[path] = read(GAME / path)
        candidates[path] = (STAGED / path).read_bytes()
        require(digest(baseline[path]) == hashes["before"], f"Installed baseline changed: {path}")
        require(digest(candidates[path]) == hashes["after"], f"Staged file changed: {path}")

    def save_hashes():
        return {p.name: digest(p.read_bytes()) for p in (GAME / MOD / "saves").glob("*") if p.is_file()}

    before_saves = save_hashes()
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    rollback = WORK / f"rollback-homelands-{timestamp}"
    for path, content in baseline.items():
        if content is not None:
            backup = rollback / path
            backup.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(GAME / path, backup)
            require(digest(backup.read_bytes()) == digest(content), f"Backup mismatch: {path}")
    written = []
    try:
        game_idle()
        for path, content in candidates.items():
            require(read(GAME / path) == baseline[path], f"Concurrent change: {path}")
            atomic_write(GAME / path, content)
            written.append(path)
        for path, content in candidates.items():
            require(read(GAME / path) == content, f"Installed file mismatch: {path}")
        require(save_hashes() == before_saves, "Existing saves changed during installation")
    except BaseException:
        for path in reversed(written):
            require(read(GAME / path) == candidates[path], f"Concurrent change during rollback: {path}")
            previous = baseline[path]
            if previous is None:
                (GAME / path).unlink()
            else:
                atomic_write(GAME / path, previous)
        raise
    receipt = {"installed_utc": timestamp, "game": str(GAME), "backup": str(rollback),
               "files": manifest, "existing_saves": before_saves}
    (WORK / "COMMUNITY-HOMELANDS-INSTALL-RECEIPT.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8",
    )
    print(f"Installed {len(written)} files and verified {len(before_saves)} existing saves")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("stage", "install"))
    command = parser.parse_args()
    {"stage": stage, "install": install}[command.action]()
