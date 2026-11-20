"""Read-only Git blob and opening policy checks for the Alpha 1.9 deployment readset."""

import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import subprocess
from types import ModuleType


TARGET = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
AUTHORING_ROOT = "authoring/current-source36"
OPENING = "1180-04-14"
HEARING = "1180-03-30"
BOUNDARIES = ["1180-04-14", "1180-07-01", "1180-10-01", "1181-01-01", "1181-04-01"]
NATIVE_OFF = dict.fromkeys(
    ("clock_write", "economy_application", "event_delivery", "execute",
     "save_persistence", "season_write", "timer_or_age_conversion"), False
)
RIGHTS_ONLY = dict.fromkeys(
    ("sovereignty_binding", "native_province_owner", "boundary_geometry",
     "resource_or_tribute_effect", "actor_or_faction_binding", "review_boundary",
     "post_opening_event"),
)
RIGHTS_ONLY.update(sovereignty_transfer_from_judgment=False, runtime_execute=False, writes=[])
JUNE_NATIVE_BINDING = dict.fromkeys(("clock_mechanism", "engine_day_setting", "global_turn_origin"))
JUNE_NATIVE_BINDING.update(dict.fromkeys(
    ("aging_verified", "day_resolution_verified", "recruitment_build_timing_verified",
     "save_persistence_verified", "seasons_verified"), False
))


class GateError(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise GateError(reason)


def same_json(left, right):
    """Keep distinctions such as false, zero and null in strict state checks."""
    return json.dumps(left, sort_keys=True) == json.dumps(right, sort_keys=True)


def git(repo, *arguments):
    return subprocess.check_output(
        ["git", "-C", str(repo), *arguments], stderr=subprocess.PIPE
    )


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def read_inputs(repo, fixture):
    for label in ("alpha19", "alpha10"):
        revision = fixture[label]
        tree = git(repo, "rev-parse", f"{revision['commit']}^{{tree}}").decode().strip()
        require(tree == revision["tree"], f"{label} tree mismatch")
    bodies = {}
    for name, source in fixture["inputs"].items():
        expected_commit = fixture["alpha10" if name == "tested_scene" else "alpha19"]["commit"]
        require(source["commit"] == expected_commit, f"{name} source revision mismatch")
        body = git(repo, "cat-file", "blob", f"{source['commit']}:{source['path']}")
        require(pin(body) == {key: source[key] for key in ("bytes", "sha256")},
                f"{name} blob pin mismatch")
        bodies[name] = body
    return bodies


def check_opening_policy(contract, haddington, june, calendar):
    require(contract.get("opening") == OPENING
            and contract.get("calendar") == "historical_Julian_label_no_conversion"
            and contract.get("boundaries") == dict(zip(map(str, range(5)), BOUNDARIES))
            and contract.get("active_source_changes") == []
            and contract.get("runtime_integration") == "NOT_IMPLEMENTED_NOT_QUALIFIED"
            and same_json(contract.get("native_effects"), NATIVE_OFF)
            and contract.get("index_semantics", {}).get("native_turn_progression_implemented") is False,
            "April calendar ceased to be the specified offline preview")
    require([calendar.date_for_index(i) for i in range(5)] == BOUNDARIES,
            "April preview module boundary mismatch")
    window = calendar.window_for_index(0)
    require(window["start_inclusive"] == OPENING and window["end_exclusive"] == BOUNDARIES[1]
            and window["julian_calendar_days"] == 78, "April first partial quarter changed")
    require(calendar.index_containing_date("1180-07-14") == 1, "July 14 interval changed")
    for lookup, date, message in (
        (calendar.index_at_boundary, "1180-07-14", "inside an interval"),
        (calendar.index_at_boundary, HEARING, "precedes this preview"),
        (calendar.index_containing_date, HEARING, "precedes this preview"),
    ):
        try:
            lookup(date)
        except ValueError as exc:
            require(message in str(exc), f"Unexpected calendar rejection for {date}")
        else:
            raise GateError(f"Preview unexpectedly schedules {date}")
    require(june.get("historical_opening_reference") == "1180-06-14"
            and june.get("accepted_opening_label") == "Summer 1180"
            and same_json(june.get("native_binding"), JUNE_NATIVE_BINDING),
            "June reference ceased to be a historical control")
    require(haddington.get("case_id") == "scotland.haddington_melrose_forest_pasture_settlement"
            and haddington.get("status") == "OPENING_CONTEXT_ONLY"
            and haddington.get("opening") == {"date": OPENING, "calendar": "Julian",
                                             "design_state": "resolved_before_opening"}
            and haddington.get("judgment", {}).get("historical_day") == HEARING,
            "Haddington must remain resolved before the opening")
    require(set(haddington) == {
        "schema", "status", "base", "git_input_pins", "opening", "case_id",
        "judgment", "rights", "game_projection", "research",
    } and haddington["schema"] == "dlva-campaigns-opening-rights-example/1",
            "Haddington gained an unreviewed top-level field or schema")
    projection = dict(haddington["game_projection"])
    context = projection.pop("opening_context_example", None)
    require(isinstance(context, str) and bool(context.strip()) and same_json(projection, RIGHTS_ONLY),
            "Haddington has a notice, runtime effect or unknown projection field")


def check_scene(current, tested, baseline, provider_map):
    require(baseline["active_native_authoring_root"] == AUTHORING_ROOT
            and len(baseline["active_authoring_data"]) == 414
            and baseline["active_authoring_data"].get(TARGET) == pin(current),
            "Selected authoring map does not bind the supplied campaign scene")
    selected = [row for row in provider_map["targets"] if row["runtime_target_path"] == TARGET]
    require(len(provider_map["targets"]) == 40 and len(selected) == 1
            and selected[0]["canonical_authoring_path"] == f"{AUTHORING_ROOT}/{TARGET}"
            and selected[0]["operation"] == "replace" and selected[0]["after"] == pin(current),
            "Missing, ambiguous or mismatched imperial_campaign provider")
    directives = re.findall(rb"(?m)^[ \t]*(start_date|end_date|timescale)\b[^\S\r\n]*([^;\r\n]*)",
                            current)
    require([(field, tuple(value.split())) for field, value in directives] == [
        (b"start_date", (b"1180", b"summer")),
        (b"end_date", (b"9999", b"winter")),
        (b"timescale", (b"0.50",)),
    ], "Selected campaign has incorrect or duplicate opening directives")
    require(current == tested, "Selected scene differs from the Alpha 1.0 source scene")


def verify(repo):
    fixture = json.loads(Path(__file__).with_name("FIXTURE.json").read_bytes())
    require(fixture["schema"] == "dlva-campaigns-opening-gate/1"
            and fixture["design"] == {"date": OPENING, "calendar": "Julian",
                                     "status": "OFFLINE_PREVIEW_ONLY", "first_boundary": BOUNDARIES[1]}
            and fixture["haddington"] == {"date": HEARING, "status": "OPENING_CONTEXT_ONLY"}
            and fixture["selected_native_source"] == {"campaign": "imperial_campaign",
                                                     "opening": "Summer 1180", "time_scale": "0.50",
                                                     "engine_opening_day": None}
            and fixture["native_qualification_this_gate"] == "NOT_RUN", "Fixture assertion mismatch")
    bodies = read_inputs(repo, fixture)
    calendar = ModuleType("fixed_quarter_calendar")
    exec(compile(bodies["calendar"], fixture["inputs"]["calendar"]["path"], "exec"), calendar.__dict__)
    policy = [json.loads(bodies[key]) for key in ("calendar_contract", "haddington", "june_control")]
    scene = [bodies["current_scene"], bodies["tested_scene"],
             json.loads(bodies["baseline"]), json.loads(bodies["provider_map"])]
    check_opening_policy(*policy, calendar)
    check_scene(*scene)
    return policy, calendar, scene


def self_test(policy, calendar, scene):
    policy_cases = [
        (0, ("native_effects", "event_delivery"), True, "offline preview"),
        (0, ("boundaries", "1"), "1180-07-14", "offline preview"),
        (1, ("status",), "QUEUED_NOTICE", "resolved before"),
        (1, ("judgment", "historical_day"), OPENING, "resolved before"),
        (1, ("game_projection", "post_opening_event"), "haddington", "runtime effect"),
        (1, ("game_projection", "review_boundary"), BOUNDARIES[1], "runtime effect"),
        (1, ("game_projection", "native_province_owner"), "scotland", "runtime effect"),
        (1, ("game_projection", "runtime_execute"), 0, "runtime effect"),
        (1, ("game_projection", "notice"), "undated", "unknown projection"),
        (1, ("event",), {}, "unreviewed top-level"),
        (2, ("native_binding", "engine_day_setting"), "1180-06-14", "historical control"),
    ]

    def refused(reason, checker, *arguments):
        try:
            checker(*arguments)
        except GateError as exc:
            require(reason in str(exc), f"Unexpected refusal: {exc}")
        else:
            raise GateError(f"Accepted invalid state: {reason}")

    for position, path, replacement, reason in policy_cases:
        altered = deepcopy(policy)
        cursor = altered[position]
        for field in path[:-1]:
            cursor = cursor[field]
        cursor[path[-1]] = replacement
        refused(reason, check_opening_policy, *altered, calendar)

    current, tested, baseline, providers = scene
    retimed = current.replace(b"start_date 1180 summer", b"start_date 1180 spring", 1)
    for changed in (retimed, current + b"\nstart_date 1180 summer\n"):
        revised_baseline, revised_providers = deepcopy((baseline, providers))
        revised_baseline["active_authoring_data"][TARGET] = pin(changed)
        selected = next(row for row in revised_providers["targets"] if row["runtime_target_path"] == TARGET)
        selected["after"] = pin(changed)
        refused("opening directives", check_scene, changed, tested, revised_baseline, revised_providers)

    duplicate = deepcopy(providers)
    selected = next(row for row in duplicate["targets"] if row["runtime_target_path"] == TARGET)
    other = next(i for i, row in enumerate(duplicate["targets"]) if row["runtime_target_path"] != TARGET)
    duplicate["targets"][other] = selected
    refused("ambiguous", check_scene, current, tested, baseline, duplicate)
    refused("differs", check_scene, current, tested + b"\n", baseline, providers)
    return len(policy_cases) + 4


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git history with full Alpha 1.9 ancestry")
    parser.add_argument("--self-test", action="store_true", help="Run in-memory refusal controls")
    args = parser.parse_args()
    try:
        policy, calendar, scene = verify(args.repo)
        count = self_test(policy, calendar, scene) if args.self_test else 0
    except (OSError, subprocess.SubprocessError, KeyError, TypeError, ValueError) as exc:
        parser.exit(1, f"HOLD: {exc}\n")
    result = {
        "status": "PASS_SOURCE_ONLY",
        "design_opening_julian": OPENING,
        "first_design_boundary_julian": BOUNDARIES[1],
        "haddington_status": "OPENING_CONTEXT_ONLY",
        "scene": pin(scene[0]),
        "same_scene_as_alpha10": True,
        "selected_source_opening": "Summer 1180",
        "time_scale": "0.50",
        "native_qualification": "NOT_RUN",
        "refusal_controls_passed": count,
    }
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
