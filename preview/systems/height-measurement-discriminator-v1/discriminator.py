"""Compare three height samplers using synthetic interval evidence only."""

import argparse
from fractions import Fraction
from itertools import product
import json
from pathlib import Path
import re


SCHEMA = "dlva-height-measurement-discriminator/1"
PHASES = ("A1", "C", "A2")
FLAT = ("flat_1", "flat_2")
ROUGH = ("rough_1", "rough_2")
TARGET = "stuttgart"
SITES = (*FLAT, *ROUGH, TARGET)
NAMES = ("direct_node", "equal_nine_mean", "four_corners_mean")
A_NODE = Fraction("522.1875")
C_NODE = Fraction("484.88836669921875")
A_STENCIL = (C_NODE,) * 4 + (A_NODE,) + (C_NODE,) * 4
C_STENCIL = (C_NODE,) * 9
MAX_INPUT_BYTES = 16384
RATIONAL = re.compile(r"-?[0-9]+(?:\.[0-9]+|/[1-9][0-9]*)?")


class Insufficient(ValueError):
    pass


def require(value, reason):
    if not value:
        raise Insufficient(reason)


def fields(value, *keys):
    return isinstance(value, dict) and value.keys() == set(keys)


def exact(value):
    require(isinstance(value, str) and len(value) <= 96 and RATIONAL.fullmatch(value),
            "EXPECTED_EXACT_RATIONAL")
    return Fraction(value)


def interval(value):
    require(isinstance(value, list) and len(value) == 2, "OBSERVATION_INTERVAL_REQUIRED")
    lower, upper = map(exact, value)
    require(lower <= upper, "REVERSED_OBSERVATION_INTERVAL")
    return lower, upper


def stencil(value):
    require(isinstance(value, list) and len(value) == 3
            and all(isinstance(row, list) and len(row) == 3 for row in value),
            "ROUGH_CONTROL_NEEDS_3_BY_3_STENCIL")
    points = tuple(exact(node) for row in value for node in row)
    require(len(set(points)) > 1, "HELD_OUT_CONTROL_IS_FLAT")
    return points


def samples(points):
    return dict(zip(NAMES, (points[4], sum(points) / 9,
                            sum(points[index] for index in (0, 2, 6, 8)) / 4)))


def overlap(observations, site):
    lower = max(window[0] for window in observations)
    upper = min(window[1] for window in observations)
    require(lower <= upper, f"UNCHANGED_SAMPLE_INTERVALS_DISJOINT:{site}")
    return lower, upper


def gain_interval(rows):
    # Every lower bias bound must be <= every upper bias bound.
    low, high = Fraction(0), None
    for (x_i, lo_i, _), (x_j, _, hi_j) in product(rows, repeat=2):
        dx, allowance = x_j - x_i, hi_j - lo_i
        if dx > 0:
            upper = allowance / dx
            high = upper if high is None else min(upper, high)
        elif dx < 0:
            low = max(low, allowance / dx)
        elif allowance < 0:
            return None
    if high is not None and low <= high:
        return low, high
    return None


def describe_fit(rows, gains):
    low, high = gains
    gain = (low + high) / 2
    bias_low = max(lo - gain * x for x, lo, _ in rows)
    bias_high = min(hi - gain * x for x, _, hi in rows)
    return {
        "gain_interval": [str(low), str(high)],
        "example_fit": {"gain": str(gain), "bias": str((bias_low + bias_high) / 2)},
    }


def compare(fixture):
    require(fields(fixture, "schema", "evidence", "flat_anchors", "rough_controls", "phases")
            and fixture["schema"] == SCHEMA, "UNEXPECTED_FIXTURE_FIELDS")
    require(fixture["evidence"] == "SYNTHETIC", "SYNTHETIC_INPUT_REQUIRED")
    require(fields(fixture["flat_anchors"], *FLAT), "TWO_FLAT_ANCHORS_REQUIRED")
    flat = {site: exact(fixture["flat_anchors"][site]) for site in FLAT}
    require(flat[FLAT[0]] != flat[FLAT[1]], "FLAT_ANCHOR_HEIGHTS_MUST_DIFFER")
    require(fields(fixture["rough_controls"], *ROUGH), "TWO_ROUGH_CONTROLS_REQUIRED")
    rough = {site: stencil(fixture["rough_controls"][site]) for site in ROUGH}
    require(rough[ROUGH[0]] != rough[ROUGH[1]], "ROUGH_CONTROL_STENCILS_MUST_DIFFER")
    rough_predictions = {site: samples(rough[site]) for site in ROUGH}

    phases = fixture["phases"]
    require(isinstance(phases, list) and len(phases) == len(PHASES), "COMPLETE_A_C_A_REQUIRED")
    observed = {}
    for phase, row in zip(PHASES, phases):
        require(fields(row, "phase", "intervals") and row["phase"] == phase, "EXPECTED_A1_C_A2_ORDER")
        require(fields(row["intervals"], *SITES), "INTERVALS_REQUIRED_FOR_EACH_SITE")
        observed[phase] = {site: interval(row["intervals"][site]) for site in SITES}

    stable_controls = {site: overlap([observed[phase][site] for phase in PHASES], site)
                       for site in (*FLAT, *ROUGH)}
    target_a = overlap([observed[phase][TARGET] for phase in ("A1", "A2")], TARGET)
    target_c = observed["C"][TARGET]
    low_site, high_site = sorted(FLAT, key=flat.__getitem__)
    low_bin, high_bin = stable_controls[low_site], stable_controls[high_site]
    require(high_bin[0] > low_bin[1], "ANCHORS_DO_NOT_RESOLVE_POSITIVE_GAIN")

    anchor_rows = [(flat[site], *stable_controls[site]) for site in FLAT]
    a_raw, c_raw = samples(A_STENCIL), samples(C_STENCIL)
    after_rough, compatible = [], {}
    for name in NAMES:
        control_rows = anchor_rows + [
            (rough_predictions[site][name], *stable_controls[site]) for site in ROUGH
        ]
        if gain_interval(control_rows) is None:
            continue
        after_rough.append(name)
        rows = control_rows + [(a_raw[name], *target_a), (c_raw[name], *target_c)]
        gains = gain_interval(rows)
        if gains is not None:
            compatible[name] = describe_fit(rows, gains)
    if not compatible:
        status = "INCONSISTENT"
    elif len(compatible) > 1:
        status = "AMBIGUOUS"
    else:
        status = "DISCRIMINATED"
    return {
        "status": status,
        "raw_deltas": {name: str(c_raw[name] - a_raw[name]) for name in NAMES},
        "rough_compatible": after_rough,
        "compatible": compatible,
    }


def result(fixture):
    try:
        review = compare(fixture)
    except Insufficient as err:
        review = {"status": "INSUFFICIENT", "reason": str(err)}
    return {**review, "native": "NOT_RUN", "execution_authorized": False}


def unique_object(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "DUPLICATE_JSON_KEY")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixture", type=Path)
    args = parser.parse_args()
    try:
        with args.fixture.open("rb") as stream:
            raw = stream.read(MAX_INPUT_BYTES + 1)
        require(len(raw) <= MAX_INPUT_BYTES, "INPUT_TOO_LARGE")
        report = result(json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object))
    except (OSError, ValueError, RecursionError) as err:
        reason = str(err) if isinstance(err, Insufficient) else "UNREADABLE_FIXTURE"
        report = {"status": "INSUFFICIENT", "reason": reason,
                  "native": "NOT_RUN", "execution_authorized": False}
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "DISCRIMINATED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
