"""Pure campaign calendar math and review contracts; no engine writes or callbacks."""
from decimal import Decimal
import re

POLICY_PATH = "config/campaign-calendar.json"
MODULE_PATH = "tools/campaign_calendar.py"
MODES = {
    "annual_1tpy": {"turns_per_year": 1, "months_per_turn": 12, "timescale": "1.00"},
    "legacy_2tpy": {"turns_per_year": 2, "months_per_turn": 6, "timescale": "0.50"},
    "quarterly_4tpy": {"turns_per_year": 4, "months_per_turn": 3, "timescale": "0.25"},
}
CALENDAR = "historical_Julian_label_no_conversion"


def validate_policy(value):
    keys = {"schema_version", "id", "selected_mode", "fixture_mode", "calendar",
            "month_end_policy", "phase_policy", "runtime_verified"}
    if type(value) is not dict or set(value) != keys:
        raise ValueError("calendar policy fields differ from version1 contract")
    if type(value["schema_version"]) is not int or value["schema_version"] != 1:
        raise ValueError("unsupported calendar policy version")
    if type(value["id"]) is not str or not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]*", value["id"]):
        raise ValueError("invalid calendar policy identity")
    for key in ["selected_mode", "fixture_mode"]:
        if type(value[key]) is not str or value[key] not in MODES:
            raise ValueError("unsupported calendar mode")
    if (value["calendar"] != CALENDAR or value["month_end_policy"] != "anchor_clamp_month_end"
            or value["phase_policy"] != "civil_quarter_warm_cold_v1"
            or value["runtime_verified"] is not False):
        raise ValueError("unqualified calendar policy or runtime claim")
    return dict(value)


def date_label(value):
    if type(value) is not str or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value):
        raise ValueError("invalid historical date label")
    year, month, day = map(int, value.split("-"))
    if not 1 <= year <= 9999 or not 1 <= month <= 12 or not 1 <= day <= month_days(year, month):
        raise ValueError("invalid Julian day")
    return value


def month_days(year, month):
    return [31, 29 if year % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][month - 1]


def mode_spec(mode):
    if type(mode) is not str or mode not in MODES:
        raise ValueError("unsupported calendar mode")
    return dict(MODES[mode])


def turn_date(start, index, mode="quarterly_4tpy"):
    """Add months from the original anchor, clamping only that target month's day."""
    if type(index) is not int or index < 0:
        raise ValueError("turn index must be a nonnegative integer")
    year, month, day = map(int, date_label(start).split("-"))
    months = mode_spec(mode)["months_per_turn"]
    total = (year - 1) * 12 + month - 1 + index * months
    year0, month0 = divmod(total, 12)
    year, month = year0 + 1, month0 + 1
    if year > 9999:
        raise ValueError("calendar exceeds supported historical label range")
    return f"{year:04d}-{month:02d}-{min(day, month_days(year, month)):02d}"


def turn_index(start, when, mode="quarterly_4tpy"):
    start, when = date_label(start), date_label(when)
    if when < start:
        return None
    sy, sm, _ = map(int, start.split("-"))
    wy, wm, _ = map(int, when.split("-"))
    guess = ((wy - sy) * 12 + wm - sm) // mode_spec(mode)["months_per_turn"]
    if turn_date(start, guess, mode) > when:
        guess -= 1
    return guess


def phase_snapshot(start, index, mode="quarterly_4tpy"):
    when = turn_date(start, index, mode)
    quarter = (int(when[5:7]) - 1) // 3 + 1
    warm = quarter in {2, 3}
    previous = None if index == 0 else turn_date(start, index - 1, mode)
    previous_warm = None if previous is None else ((int(previous[5:7]) - 1) // 3 + 1 in {2, 3})
    return {
        "turn_index": index, "historical_start": when, "civil_quarter": quarter,
        "logical_quarter_label": ["winter", "spring", "summer", "autumn"][quarter - 1],
        "legacy_phase": "summer" if warm else "winter",
        "desired_dlv_values": {"season_counter": 1 if warm else 0,
                               "kivals_summer": 1 if warm else 0, "kivals_winter": 0 if warm else 1},
        "native_season_reference_code": 0 if warm else 1,
        "native_season_written": False,
        "transition_from_previous": previous_warm is not None and previous_warm != warm,
        "initial_phase_is_context": index == 0,
    }


def event_review(event, start, mode="quarterly_4tpy"):
    span = event["date"]
    lo, hi = date_label(span["earliest"]), date_label(span["latest"])
    if lo > hi or span["calendar"] != CALENDAR:
        raise ValueError("event calendar interval invalid")
    result = {"event_id": event["id"], "source_earliest": lo, "source_latest": hi,
              "source_precision": span["precision"], "possible_first_turn": None,
              "possible_last_turn": None, "execute": False}
    if start is None:
        result["status"] = "start_unresolved"
        return result
    start = date_label(start)
    if hi < start:
        result["status"] = "pre_start_context_only"
        return result
    first = 0 if lo < start else turn_index(start, lo, mode)
    last = turn_index(start, hi, mode)
    if lo == hi == start:
        status = "at_start_review_only"
    elif lo < start:
        status = "overlaps_start_uncertain"
    elif first == last:
        status = "within_turn_context_only"
    else:
        status = "spans_turn_windows_review"
    result.update(status=status, possible_first_turn=first, possible_last_turn=last,
                  earliest_at_turn_boundary=lo >= start and turn_date(start, first, mode) == lo,
                  latest_at_turn_boundary=turn_date(start, last, mode) == hi)
    return result


def snapshot_from_global_turn(start, observed_turn, origin_turn, mode="quarterly_4tpy"):
    if any(type(value) is not int or value < 0 for value in [observed_turn, origin_turn]):
        raise ValueError("global turn and measured origin must be nonnegative integers")
    if observed_turn < origin_turn:
        raise ValueError("global turn precedes bound campaign origin")
    return phase_snapshot(start, observed_turn - origin_turn, mode)


def plan(bookmark_id, start, events, policy, date_origin="official_unresolved"):
    policy = validate_policy(policy)
    spec = mode_spec(policy["selected_mode"])
    result = {"contract_id": policy["id"], "bookmark_id": bookmark_id,
              "calendar": CALENDAR, "selected_mode": policy["selected_mode"],
              "turns_per_year": spec["turns_per_year"], "months_per_turn": spec["months_per_turn"],
              "native_timescale_candidate": spec["timescale"], "historical_start": start,
              "date_origin": date_origin, "month_end_policy": policy["month_end_policy"],
              "window_convention": "start_inclusive_end_exclusive",
              "global_turn_origin": None, "native_epoch_mapping": None,
              "native_season_mapping": "unverified_binary_labels_not_four_native_seasons",
              "native_adapter": None, "native_runtime": "not_run", "first_year_windows": [],
              "seasonal_phase_snapshots": [], "event_windows": []}
    if start is not None:
        date_label(start)
        result["date_status"] = "review_date_not_native_epoch"
        for index in range(spec["turns_per_year"]):
            result["first_year_windows"].append({"turn_index": index,
                "start_inclusive": turn_date(start, index, policy["selected_mode"]),
                "end_exclusive": turn_date(start, index + 1, policy["selected_mode"])})
            result["seasonal_phase_snapshots"].append(phase_snapshot(start, index, policy["selected_mode"]))
    else:
        result["date_status"] = "start_unresolved"
    result["event_windows"] = [event_review(event, start, policy["selected_mode"]) for event in events]
    return result


def fixture_matches_selected(policy):
    policy = validate_policy(policy)
    return Decimal(mode_spec(policy["selected_mode"])["timescale"]) == Decimal(mode_spec(policy["fixture_mode"])["timescale"])
