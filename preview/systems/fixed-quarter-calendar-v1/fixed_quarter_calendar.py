"""Pure April-14-1180 Julian date adapter; no native clock or effect delivery.

Index zero is the short opening interval. Every later date boundary is a
Jan/Apr/Jul/Oct first. Caller-supplied native turn indices/origins are inputs
for arithmetic only, never authenticated observations or an engine binding.
"""

import re


CALENDAR = "historical_Julian_label_no_conversion"
OPENING = "1180-04-14"
SCHEMA = "dlva-fixed-quarter-preview/1"
MAX_BOUNDARY_INDEX = (9999 - 1180) * 4 + 2  # Last labelled boundary: 9999-10-01.


def _integer(value, name, maximum=None):
    if type(value) is not int or value < 0 or (maximum is not None and value > maximum):
        raise ValueError(name + " must be an in-range nonnegative integer")
    return value


def _parts(label):
    if type(label) is not str or re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", label) is None:
        raise ValueError("Explicit four-digit Julian date label required")
    year, month, day = map(int, label.split("-"))
    if not 1 <= year <= 9999 or not 1 <= month <= 12:
        raise ValueError("Julian year/month outside supported label range")
    days = (31, 29 if year % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not 1 <= day <= days[month - 1]:
        raise ValueError("Invalid Julian day")
    return year, month, day


def _ordinal(label):
    """Integer day count under Julian leap rules; not an astronomical Julian Day."""
    year, month, day = _parts(label)
    before_month = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)[month - 1]
    leap_day = 1 if year % 4 == 0 and month > 2 else 0
    return 365 * (year - 1) + (year - 1) // 4 + before_month + leap_day + day - 1


def date_for_index(adapted_turn_index):
    """Return a preview date boundary without advancing any game state."""
    index = _integer(adapted_turn_index, "Adapted turn index", MAX_BOUNDARY_INDEX)
    if index == 0:
        return OPENING
    absolute_quarter = (1180 - 1) * 4 + 1 + index
    year0, quarter0 = divmod(absolute_quarter, 4)
    return f"{year0 + 1:04d}-{quarter0 * 3 + 1:02d}-01"


def index_containing_date(julian_date):
    """Find the half-open preview interval containing a date, not a native turn.

    The last supported quarter has a labelled start but no representable next
    boundary. This lookup can label that quarter; window_for_index refuses it.
    """
    year, month, _ = _parts(julian_date)
    if julian_date < OPENING:
        raise ValueError("Date precedes this preview's opening")
    return (year - 1180) * 4 + (month - 1) // 3 - 1


def index_at_boundary(julian_date):
    """Inverse of date_for_index; reject interior dates such as July 14."""
    index = index_containing_date(julian_date)
    if date_for_index(index) != julian_date:
        raise ValueError("Date is inside an interval, not a fixed-quarter boundary")
    return index


def window_for_index(adapted_turn_index):
    """Return [start, end) plus civil day count, never a timer/rate conversion.

    A complete window requires its next boundary within year 9999. At the
    final labelled boundary, refuse instead of truncating or inventing a date.
    """
    index = _integer(adapted_turn_index, "Adapted turn index", MAX_BOUNDARY_INDEX - 1)
    start, end = date_for_index(index), date_for_index(index + 1)
    quarter = (_parts(start)[1] - 1) // 3 + 1
    return {
        "adapted_turn_index": index,
        "start_inclusive": start,
        "end_exclusive": end,
        "julian_calendar_days": _ordinal(end) - _ordinal(start),
        "civil_quarter": quarter,
        "legacy_phase_reference": "summer" if quarter in (2, 3) else "winter",
    }


def project_native_turn(native_turn_index, *, native_turn_origin):
    """Project an explicitly supplied origin/index pair, with no origin default.

    A subtraction is not proof of round completion, callback cadence or save
    persistence. Repeated inputs return equal review data and execute nothing.
    """
    observed = _integer(native_turn_index, "Caller-supplied native turn index")
    origin = _integer(native_turn_origin, "Caller-supplied native turn origin")
    if observed < origin:
        raise ValueError("Native turn index precedes the explicitly supplied origin")
    window = window_for_index(observed - origin)
    return {
        "schema": SCHEMA,
        "calendar": CALENDAR,
        "opening": OPENING,
        "native_turn_index": observed,
        "native_turn_origin": origin,
        "observation_provenance": "caller_supplied_not_authenticated",
        "window": window,
        "native_season_mapping_verified": False,
        "native_clock_written": False,
        "timer_or_age_conversion_applied": False,
        "native_save_persistence_verified": False,
        "execute": False,
    }
