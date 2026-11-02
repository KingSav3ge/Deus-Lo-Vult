#!/usr/bin/env python3
"""Review the selected four-turn design without writing native calendars."""
import argparse
from decimal import Decimal
import importlib.util
import json
from pathlib import Path
import re
import tempfile
import inspect


def load_planner(path):
    spec = importlib.util.spec_from_file_location("dated_campaign_planner", Path(path))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def add_months(label, count, planner):
    year, month, day = map(int, planner.date_label(label).split("-"))
    total = year * 12 + month - 1 + count
    year, zero_month = divmod(total, 12)
    # No silent day-clamping policy. The proposed Jan7 date has valid quarterly boundaries.
    return planner.date_label(f"{year:04d}-{zero_month + 1:02d}-{day:02d}")


def event_slot(earliest, latest, quarters):
    if latest < quarters[0]["start_inclusive"]:
        return {"classification": "pre_start_context", "quarter_indices": [], "execute": False}
    slots = [q["index"] for q in quarters if earliest < q["end_exclusive"] and latest >= q["start_inclusive"]]
    state = "within_quarter_context" if len(slots) == 1 else "spans_boundary_review" if slots else "outside_first_year"
    if earliest == latest == quarters[0]["start_inclusive"]:
        state = "at_start_review"
    return {"classification": state, "quarter_indices": slots, "execute": False}


def review(planner_path, source_root, plan_path, corrected_overlay):
    b = load_planner(planner_path)
    root, plan_path, overlay_path = Path(source_root).resolve(), Path(plan_path).resolve(), Path(corrected_overlay).resolve()
    plan = b.read(plan_path)
    design = plan.get("calendar_design")
    if not isinstance(design, dict) or type(design.get("turns_per_year")) is not int or type(design.get("months_per_turn")) is not int:
        raise ValueError("missing typed user calendar design")
    if (design["turns_per_year"], design["months_per_turn"]) != (4, 3):
        raise ValueError("expected selected4tpy/3monthdesign")
    start = b.date_label(plan["bookmark_date_proposal"]["date"])
    if start != plan["proposed_review_date"]:
        raise ValueError("historical proposal and planning date disagree")
    quarters = [{"index": n, "start_inclusive": add_months(start, n * 3, b),
                 "end_exclusive": add_months(start, (n + 1) * 3, b)} for n in range(4)]
    fixtures = {}
    for label, path in [("source_editor", root / b.NATIVE), ("source_overlay", root / b.OVERLAY), ("corrected_map85_overlay", overlay_path)]:
        inventory = b.native_inventory(path)
        raw = inventory["calendar"]["timescale"]
        fraction = Decimal(raw)
        fixtures[label] = {"sha256": b.sha(path), "calendar": inventory["calendar"],
                           "numeric_years_per_turn": raw,
                           "arithmetic_turns_per_year": str(Decimal(1) / fraction),
                           "matches_selected_four_turn_design": fraction == Decimal("0.25"),
                           "native_behavior_observed": False}
    builder = b.load_builder(root)
    # Exercise only its fixture-calendar audit on a temporary copy of its three inputs.
    # A failed audit is an actual compatibility finding, not a gameplay diagnosis.
    with tempfile.TemporaryDirectory() as tmp:
        probe = Path(tmp)
        for relative in [b.NATIVE, b.OVERLAY, "runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_events.txt"]:
            raw = (root / relative).read_text(encoding="utf-8")
            if relative in [b.NATIVE, b.OVERLAY]:
                raw, count = re.subn(r"(?m)^timescale\s+[0-9]+(?:\.[0-9]+)?\s*$", "timescale 0.25", raw)
                if count != 1:
                    raise ValueError("unexpected fixture timescale syntax")
            dest = probe / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(raw, encoding="utf-8")
        try:
            if 'fixture_mode' in inspect.signature(builder.audit).parameters:
                builder.audit(probe,fixture_mode='quarterly_4tpy')
            else:
                builder.audit(probe)
        except ValueError as error:
            audit_compatibility = {"status": "conflict_observed", "message": str(error),
                                   "probe": "temporary two-fixture0.25copy; no sharedcalendarwrites"}
        else:
            audit_compatibility = {"status": "accepted_by_source_calendar_audit", "native_behavior_observed": False}
    scenario = b.read(root / "campaigns/scenarios/campaign_1066.json")
    catalogue = b.unique(b.read(root / "campaigns/events/catalogue.json"), "id")
    events = [{"id": key, "historical_earliest": catalogue[key]["date"]["earliest"],
               "historical_latest": catalogue[key]["date"]["latest"],
               **event_slot(catalogue[key]["date"]["earliest"], catalogue[key]["date"]["latest"], quarters)}
              for key in scenario["event_ids"]]
    conflicts=[{'kind':'fixture_scale_mismatch','fixture':label,
                'observed':row['numeric_years_per_turn'],'selected':'0.25'}
               for label,row in fixtures.items() if not row['matches_selected_four_turn_design']]
    if audit_compatibility['status']=='conflict_observed':
        conflicts.append({'kind':'source_builder_calendar_audit','message':audit_compatibility['message']})
    return {"schema_version": 1, "status": "four_turn_design_review",
            "compatibility": "conflicts_observed" if conflicts else "no_conflicts_observed",
            "conflicts":conflicts,
            "source_baseline": plan["source_baseline"], "bookmark_id": "campaign_1066",
            "proposed_historical_start": start, "calendar": "historical_Julian_label_no_conversion",
            "selected_design": {"turns_per_year": 4, "months_per_turn": 3, "arithmetic_year_increment": "0.25"},
            "planning_alignment": "start_relative_three_calendar_month_windows; not an engine season mapping",
            "first_year_quarters": quarters, "historical_event_context_slots": events,
            "fixtures": fixtures, "source_builder_calendar_compatibility": audit_compatibility,
            "native_start_season": None, "native_epoch_mapping": None, "runtime_event_adapter": None,
            "input_sha256": {"plan": b.sha(plan_path), "planner": b.sha(planner_path),
                             "source_builder": b.sha(root / "tools/build_campaign_candidates.py"),
                             "catalogue": b.sha(root / "campaigns/events/catalogue.json")},
            "implementation_requirements": [
                "upgrade the old builder's hardcoded0.50fixture contract through the integrator",
                "qualify0.25or equivalent M2EX calendar implementation on the selected build",
                "verify the engine's summer/winter labels, dates and four ticks per year; do not invent four native seasons",
                "implement event chronology and persistent once-only state with save/reload tests",
                "keep historical battles and outcomes conditional rather than scheduled forced transfers"],
            "native_files_generated": 0, "shared_calendar_writes": 0, "runtime_tested": False,
            "movement_calibration": "owned by shared research desk; not duplicated here"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--planner", type=Path, required=True)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--corrected-overlay", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    target = args.output.resolve()
    if target.exists() or target == args.source_root.resolve() or args.source_root.resolve() in target.parents:
        raise ValueError("output must be new and outside source")
    result = review(args.planner, args.source_root, args.plan, args.corrected_overlay)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"selected_turns_per_year": 4, "fixture_numeric_step": result["fixtures"]["corrected_map85_overlay"]["numeric_years_per_turn"],
                      "builder_compatibility": result["source_builder_calendar_compatibility"]["status"]}))


if __name__ == "__main__":
    main()
