"""Exact bounded source-to-native-path diagnostics, independent of route cost."""
from fractions import Fraction
import math

import numpy as np

from route_model import squared_distance


def clip_segment(a, b, bounds):
    """Liang–Barsky clipping with exact rational endpoints and closed bounds."""
    ax, ay = map(int, a); bx, by = map(int, b)
    dx, dy = bx-ax, by-ay
    left, top, right, bottom = bounds
    lo, hi = Fraction(0), Fraction(1)
    for p, q in ((-dx, ax-left), (dx, right-ax), (-dy, ay-top), (dy, bottom-ay)):
        if p == 0:
            if q < 0:
                return None
        elif p < 0:
            lo = max(lo, Fraction(q, p))
        else:
            hi = min(hi, Fraction(q, p))
        if lo > hi:
            return None
    return (ax+lo*dx, ay+lo*dy), (ax+hi*dx, ay+hi*dy)


def bounded_reference_samples(reference, box, units, step):
    """Sample each clipped segment separately; never join disjoint source lines.

    The maximum coordinate-axis displacement between samples is step. Every
    intervening curve point is within sqrt(2)*step/2 + sqrt(2)/2 fixed units of
    a rounded sample. At units=1e6 and step=50000, 40000 units is conservative.
    """
    if units != 1000000 or step != 50000:
        raise ValueError('Use the fixed 0.05-tile coverage sampling policy')
    x1, y1, x2, y2 = box
    bounds = tuple(Fraction(2*v-1, 2)*units for v in (x1, y1, x2, y2))
    segments = zip(reference[:-1], reference[1:]) if reference.ndim == 2 else reference
    points = set()
    for a, b in segments:
        clipped = clip_segment(a, b, bounds)
        if clipped is None:
            continue
        (ax, ay), (bx, by) = clipped
        span = max(abs(bx-ax), abs(by-ay))
        count = max(1, -(-span.numerator//(span.denominator*step)))
        for index in range(count+1):
            t = Fraction(index, count)
            points.add((round(ax+t*(bx-ax)), round(ay+t*(by-ay))))
    if not points:
        raise ValueError('No primary source segment intersects the review box')
    return sorted(points)


def path_distances(points, path, units):
    native = np.asarray(path, dtype='int64')*units
    values = [squared_distance(point, native) for point in points]
    if any(value.denominator != 1 for value in values):
        raise ValueError('Expected cardinal integer-grid native edges')
    return [int(value) for value in values]


def describe(values, units, resolution):
    return {'samples': len(values), 'sum_squared_fixed_units': str(sum(values)),
            'maximum_squared_fixed_units': str(max(values)),
            'RMS_sampled_source_to_path_projected_metres': math.sqrt(sum(values)/len(values))/units*resolution,
            'maximum_sampled_source_to_path_projected_metres': math.sqrt(max(values))/units*resolution,
            'conservative_curve_to_path_maximum_projected_metres': (math.sqrt(max(values))+40000)/units*resolution}


def compare(points, before, after, units, resolution):
    old = path_distances(points, before, units)
    new = path_distances(points, after, units)
    regressions = sorted(({'sample_microtiles': list(point), 'before_squared_fixed_units': str(a),
                           'after_squared_fixed_units': str(b), 'increase_squared_fixed_units': str(b-a)}
                          for point, a, b in zip(points, old, new) if b > a),
                         key=lambda row: int(row['increase_squared_fixed_units']), reverse=True)
    return {'before': describe(old, units, resolution), 'after': describe(new, units, resolution),
            'exact_maximum_nonworsening': max(new) <= max(old),
            'exact_sum_squared_nonworsening': sum(new) <= sum(old),
            'exact_pointwise_nonworsening': not regressions, 'regressed_samples': len(regressions),
            'largest_regressions': regressions[:10], 'sampling_cover_bound_fixed_units': 40000,
            'interpretation': 'Source curve positional fidelity on the unchanged regional grid, not surveyed medieval channels or native flow.'}
