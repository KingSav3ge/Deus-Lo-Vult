"""Replay the eight western-faction region source joins from pinned Git objects."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
from types import ModuleType


COMMIT = "cf4fbe9a2f868e6be5e35f8459e6e2b236dbec42"
TREE = "ff62bca30ba345e3e9c4094cdab2a311d72229af"
IDS = (64, 69, 71, 72, 73, 77, 82, 83)
ROOT = "authoring/current-source36/"
SCENE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
DEFINITIONS = "data/world/maps/base/descr_regions.txt"
MIRRORS = tuple(
    f"data/text/{language}imperial_campaign_regions_and_settlement_names.txt"
    for language in ("", "english/")
)
PARSER = "tools/validate_settlement_cores.py"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
FIRST_SWEEP = "reports/dlva-cycle11/factions-regional-sweep-v1/SWEEP.json"
OPENING = "reports/dlva-cycle10/campaigns-opening-gate-v1/FIXTURE.json"
SOURCE_BASELINE = "CURRENT-SOURCE-BASELINE.json"
ROUTES = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
INPUTS = (CROSSWALK, FIRST_SWEEP, OPENING, SOURCE_BASELINE, ROUTES, PARSER,
          *(ROOT + file for file in (SCENE, DEFINITIONS, *MIRRORS)))


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def load(repo):
    require(git(repo, "rev-parse", f"{COMMIT}^{{tree}}").decode().strip() == TREE,
            "Unexpected baseline tree")
    return {name: git(repo, "cat-file", "blob", f"{COMMIT}:{name}") for name in INPUTS}


def one_matches(collection, predicate, context):
    selected = [item for item in collection if predicate(item)]
    require(len(selected) == 1, f"Expected one match for {context}, found {len(selected)}")
    return selected[0]


def caption(text, key):
    matches = re.findall(rf"(?m)^\{{{re.escape(key)}\}}([^\r\n]*)", text)
    require(len(matches) == 1 and matches[0].strip(), f"Missing or duplicate caption: {key}")
    return matches[0].strip()


def derive(bodies):
    opening = json.loads(bodies[OPENING])
    require(opening["design"]["date"] == "1180-04-14" and opening["design"]["calendar"] == "Julian"
            and opening["design"]["status"] == "OFFLINE_PREVIEW_ONLY", "Opening design drift")
    scene = bodies[ROOT + SCENE]
    require(re.findall(rb"(?m)^start_date[ \t]+([^\r\n]+)", scene) == [b"1180 summer"],
            "Selected source season drift")
    preceding = json.loads(bodies[FIRST_SWEEP])["partition"]
    previous = preceding["active_stable_ids"]
    require(len(previous) == len(set(previous)) == 41
            and set(IDS).isdisjoint(previous + preceding["reviewed_findings_ids"]),
            "First-sweep or reviewed-subset overlap")
    crosswalk = json.loads(bodies[CROSSWALK])
    baseline = json.loads(bodies[SOURCE_BASELINE])
    provider_rows = json.loads(bodies[ROUTES])["targets"]
    require(baseline["active_native_authoring_root"] + "/" == ROOT, "Unexpected authoring root")
    for target in (SCENE, DEFINITIONS, *MIRRORS):
        require(baseline["active_authoring_data"][target] == pin(bodies[ROOT + target]),
                f"Selected authoring mismatch: {target}")
    for target in (SCENE, *MIRRORS):
        route = one_matches(provider_rows, lambda r: r["runtime_target_path"] == target, target)
        require(route["canonical_authoring_path"] == ROOT + target and route["operation"] == "replace"
                and route["after"] == pin(bodies[ROOT + target]), f"Provider mismatch: {target}")

    fields = []
    for path in MIRRORS:
        body = bodies[ROOT + path]
        require(body.startswith(b"\xff\xfe"), f"Expected UTF-16LE: {path}")
        fields.append(body[2:].decode("utf-16-le"))
    parser = ModuleType("validate_settlement_cores")
    exec(compile(bodies[PARSER], PARSER, "exec"), parser.__dict__)
    settlements = parser.parse_settlements(scene)
    definitions = bodies[ROOT + DEFINITIONS].decode("latin-1")
    output = []
    for index in IDS:
        row = one_matches(crosswalk, lambda r: r["index"] == index, index)
        region, seat = row["region"], row["settlement"]
        require(row["active"] is True and row["wasteland"] is False, f"Inactive/wasteland: {index}")
        require(len([r for r in crosswalk if r["region"] == region]) == 1,
                f"Duplicate region: {region}")
        native = re.findall(
            rf"(?m)^{re.escape(region)}\r?\n[ \t]+legion:[^\r\n]+\r?\n"
            rf"[ \t]+{re.escape(seat)}\r?\n[ \t]+([^\s]+)\r?$", definitions,
        )
        require(len(native) == 1, f"Native token/seat mismatch: {index}")
        holding = one_matches(settlements, lambda r: r["region"] == region, region)
        require(holding["owner"] == row["owner"], f"Scene/crosswalk owner mismatch: {index}")
        captions = [(caption(text, region), caption(text, seat)) for text in fields]
        require(captions[0] == captions[1], f"Caption mirrors disagree: {index}")
        output.append({
            "stable_id": index, "region": region, "seat": seat,
            "current_caption": captions[0][0], "current_seat_caption": captions[0][1],
            "scene_and_crosswalk_owner": row["owner"],
            "base_definition_creator": native[0],
            "native_definition_ordinal": row["native_definition_ordinal"],
            "settlement_source_span": pin(holding["raw"]),
        })
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    packet = json.loads(Path(__file__).with_name("SOURCE.json").read_bytes())
    try:
        bodies = load(args.repo)
        require(packet["baseline"] == {"commit": COMMIT, "tree": TREE}
                and packet["inputs"] == {name: pin(body) for name, body in bodies.items()},
                "Readset pin mismatch")
        results = derive(bodies)
        require(packet["selected_rows"] == results and packet["proposed_native_mutations"] == [],
                "Row snapshot or evidence-only scope mismatch")
    except (KeyError, OSError, subprocess.SubprocessError, TypeError, ValueError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print("PASS_SOURCE_JOIN_8_ONLY — 41 prior IDs excluded, 16 distinct caption keys checked per mirror")


if __name__ == "__main__":
    main()
