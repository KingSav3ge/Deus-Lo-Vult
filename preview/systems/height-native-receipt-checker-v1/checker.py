"""Adjudicate a sealed Stuttgart A/C/A receipt using passive offline evidence."""

import argparse
from fractions import Fraction
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import types


ROOT = Path(__file__).resolve().parents[3]
PINS = {
    'integration/cycle7-height-runtime-evidence-v1/receipt.py':
        '6a0b8c8d71fd289789a084708b078818b3b231168c47f7572b28ce637272bb0b',
    'integration/cycle7-height-runtime-evidence-v1/CONTRACT.json':
        '60e11b8b542b6fcd1d7d5a89f3053cfb88f7965e6c88173f372865aa3d8b472b',
    'validation/alpha17-cycle8-stuttgart-panel-v2/PANEL.json':
        '3314ccc3bb2a7d22aa8a61523afad1b0a75eae21143b43d24f349f2cd1cb1dd0',
    'preview/systems/height-measurement-discriminator-v1/discriminator.py':
        '26f5b41089faa9f78787db69ccfef871000a436e06397543d0cc7630c7ba167f',
    'preview/systems/height-console-calibration-v1/README.md':
        '2eac97cd11a0ec31e859bd56b05c53965907310e44083239d29be0addd6eb8f4',
}
SCHEMA = 'dlva-stuttgart-receipt-adjudication/1'
ROLES = {
    'probe': 'PROBE',
    'flat_low': 'FIXED_CONTROL',
    'flat_high': 'FIXED_CONTROL',
    'held_low': 'HELD_OUT',
    'held_high': 'HELD_OUT',
    'adjacent_negative': 'FIXED_CONTROL',
}
FORMAT64 = 'IEEE754_BINARY64_LE'


class Hold(ValueError):
    pass


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def pinned_bytes(path, expected):
    require(path is not None and expected is not None, 'FILE_AND_DIGEST_REQUIRED')
    with Path(path).open('rb') as stream:
        raw = stream.read(128 * 1024 + 1)
    require(len(raw) <= 128 * 1024 and sha256(raw).hexdigest() == expected,
            'DOCUMENT_BYTES_MISMATCH')
    return raw


def reject_constant(value):
    raise Hold('NONFINITE_JSON_CONSTANT')


def document(raw, legacy):
    return json.loads(raw.decode('utf-8'), object_pairs_hook=legacy.no_duplicates,
                      parse_constant=reject_constant)


def load_references():
    bodies = {path: pinned_bytes(ROOT / path, digest) for path, digest in PINS.items()}

    def module(path):
        code = types.ModuleType(Path(path).stem)
        code.__file__ = str(ROOT / path)
        exec(compile(bodies[path], code.__file__, 'exec'), code.__dict__)
        return code

    legacy = module('integration/cycle7-height-runtime-evidence-v1/receipt.py')
    models = module('preview/systems/height-measurement-discriminator-v1/discriminator.py')
    contract = document(bodies['integration/cycle7-height-runtime-evidence-v1/CONTRACT.json'], legacy)
    panel = document(bodies['validation/alpha17-cycle8-stuttgart-panel-v2/PANEL.json'], legacy)
    return legacy, models, contract, panel


def panel_sites(panel):
    points = {'probe': panel['probe'], **panel['reported_points']}
    return {site: {'id': site, 'role': role, 'bottom_xy': points[site]['hgt_bottom_xy']}
            for site, role in ROLES.items()}


def review_measurement(review, capture, capture_pin, plan_sites, legacy, synthetic):
    require(legacy.fields(review, 'schema capture_sha256 review_status method calibration mapping repeats')
            and review['schema'] == SCHEMA and review['capture_sha256'] == capture_pin,
            'REVIEW_CAPTURE_BINDING_MISMATCH')
    status = 'SYNTHETIC_FIXTURE' if synthetic else 'INDEPENDENTLY_REVIEWED'
    require(review['review_status'] == status, 'REVIEW_STATUS_MISMATCH')
    method, calibration, mapping = (review[k] for k in ('method', 'calibration', 'mapping'))
    measured = capture['measurement']
    require(legacy.fields(method, 'route source mode output format units qualification_evidence_sha256')
            and method['route'] in ('HUMAN_READ_ONLY_CAPTURE', 'ACTIVE_CAMPAIGN_CONSOLE')
            and method['source'] == 'ACTIVE_CAMPAIGN_TERRAIN'
            and method['mode'] == 'READ_ONLY'
            and method['output'] == 'ORIGINAL_IEEE754_BITS'
            and method['format'] == measured['format']
            and method['units'] == measured['units']
            and legacy.is_sha(method['qualification_evidence_sha256']),
            'EXCLUDED_OR_UNQUALIFIED_MEASUREMENT_SOURCE')
    require(legacy.fields(calibration, 'absolute_error_f64_le repeat_tolerance_f64_le '
                                      'minimum_drop_f64_le uncertainty_evidence_sha256')
            and legacy.is_sha(calibration['uncertainty_evidence_sha256'])
            and all(calibration[k] == measured[k]
                    for k in ('repeat_tolerance_f64_le', 'minimum_drop_f64_le')),
            'UNCERTAINTY_OR_CALIBRATION_UNVERIFIED')
    expected_mapping = {site: point['bottom_xy'] for site, point in plan_sites.items()}
    require(legacy.fields(mapping, 'sites registration_evidence_sha256')
            and mapping['sites'] == expected_mapping
            and all(legacy.coordinate(xy, (6801, 3081)) for xy in mapping['sites'].values())
            and legacy.is_sha(mapping['registration_evidence_sha256']), 'MAPPING_UNVERIFIED')
    require(all(legacy.canonical_pin(review[name]) == measured[name + '_sha256']
                for name in ('method', 'calibration', 'mapping')), 'MEASUREMENT_REVIEW_PIN_MISMATCH')
    error = legacy.float_bits(calibration['absolute_error_f64_le'], FORMAT64, allow_zero=True)
    require(error >= 0, 'NEGATIVE_UNCERTAINTY')
    return error


def observations(capture, capture_pin, repeats, legacy, tolerance, error):
    runs = capture['runs']
    require(isinstance(repeats, list) and len(repeats) == len(runs), 'ONE_REPEAT_PER_PHASE_REQUIRED')
    used = {run[key] for run in runs for key in ('process_sha256', 'active_vm_sha256',
                                                'trace_sha256', 'closed_receipt_sha256')}
    used.add(capture_pin)
    used.update(run['cache']['route_receipt_sha256'] for run in runs)
    observed = {site: {} for site in ROLES}
    fmt = capture['measurement']['format']
    for run, repeat in zip(runs, repeats):
        require(legacy.fields(repeat, 'phase closed_receipt_sha256 repeat_capture_sha256 samples')
                and repeat['phase'] == run['phase']
                and repeat['closed_receipt_sha256'] == run['closed_receipt_sha256'],
                'REPEAT_PHASE_OR_CLOSED_RECEIPT_MISMATCH')
        evidence = repeat['repeat_capture_sha256']
        require(legacy.is_sha(evidence) and evidence not in used, 'REPEAT_CAPTURE_MISSING_OR_REUSED')
        used.add(evidence)
        require(legacy.fields(repeat['samples'], ' '.join(ROLES)), 'INCOMPLETE_REPEAT')
        for site in ROLES:
            first, second = (legacy.float_bits(row['samples'][site], fmt) for row in (run, repeat))
            low, high = sorted((first, second))
            require(high - low <= tolerance, f'REPEAT_DRIFT:{run["phase"]}:{site}')
            # Keep the hull for conservative drop bounds and the overlap for fitting a common value.
            hull = (low - error, high + error)
            fit = (high - error, low + error)
            require(fit[0] <= fit[1], f'REPEAT_UNCERTAINTY_DISJOINT:{run["phase"]}:{site}')
            observed[site][run['phase']] = (low, high, hull, fit)
    return observed


def stable(rows, tolerance, site, models):
    require(max(row[1] for row in rows) - min(row[0] for row in rows) <= tolerance,
            f'RESTORE_OR_NEGATIVE_CONTROL_DRIFT:{site}')
    return models.overlap([row[3] for row in rows], site)


def exact_point(value):
    return value, value


def reported_interval(label):
    # Panel v2 verifies round(exact, last displayed place), including ties.
    places = len(label.partition('.')[2])
    midpoint = Fraction(label)
    half_place = Fraction(1, 2 * 10**places)
    return midpoint - half_place, midpoint + half_place


def raw_controls(panel, model, models):
    by_model = dict(zip(models.NAMES, ('centre', 'mean9', 'corners')))
    sites = panel['reported_points']
    controls = {site: reported_interval(row['reported_A_stats_decimal'][by_model[model]])
                for site, row in sites.items()}
    controls['flat_low'] = exact_point(Fraction(sites['flat_low']['reported_A_stats_exact']))
    return controls


def gain_range(rows, all_raw=False):
    """Project affine inequalities onto positive gain, bounding source rounding."""
    # For g >= 0, existence of x in [x_lo,x_hi] gives bias >= y_lo - g*x_hi
    # and bias <= y_hi - g*x_lo. Swap endpoints to require one fit for all x.
    if all_raw:
        rows = [((x_hi, x_lo), y) for (x_lo, x_hi), y in rows]
    low, high = Fraction(0), None
    for (_, lower_x), (lower_y, _) in rows:
        for (upper_x, _), (_, upper_y) in rows:
            dx, dy = upper_x - lower_x, upper_y - lower_y
            if dx > 0:
                upper = dy / dx
                high = upper if high is None else min(high, upper)
            elif dx < 0:
                low = max(low, dy / dx)
            elif dy < 0:
                return None
    return (low, high) if high is not None and 0 < low <= high else None


def overlaps(a, b):
    return max(a[0], b[0]) <= min(a[1], b[1])


def select_model(observed, panel, models, tolerance, minimum, error):
    controls = {site: stable(tuple(observed[site].values()), tolerance, site, models)
                for site in ROLES if site != 'probe'}
    a1, c, a2 = (observed['probe'][phase] for phase in models.PHASES)
    a_fit = stable((a1, a2), tolerance, 'probe', models)
    drop = (min(a1[2][0], a2[2][0]) - c[2][1], max(a1[2][1], a2[2][1]) - c[2][0])
    require(drop[0] >= minimum, 'NEUTRAL_REVERSED_OR_SUBTHRESHOLD_PROBE')

    anchor_raw = raw_controls(panel, models.NAMES[0], models)
    require(controls['flat_low'][1] < controls['flat_high'][0], 'ANCHORS_DO_NOT_RESOLVE_POSITIVE_GAIN')
    anchors = [(anchor_raw[site], controls[site]) for site in ('flat_low', 'flat_high')]
    gain = gain_range(anchors)
    require(gain is not None, 'NO_POSITIVE_ANCHOR_FIT')

    a_raw, c_raw = (models.samples(stencil) for stencil in (models.A_STENCIL, models.C_STENCIL))
    deltas = {name: a_raw[name] - c_raw[name] for name in models.NAMES}
    source_drops = {name: (delta * gain[0], delta * gain[1]) for name, delta in deltas.items()}
    predicted = {name: (lo - 2 * error, hi + 2 * error) for name, (lo, hi) in source_drops.items()}
    require(not any(overlaps(a, b) for a, b in combinations(predicted.values(), 2)),
            'MODEL_PREDICTION_BANDS_TOUCH_OR_OVERLAP')
    candidates = [name for name, band in source_drops.items() if overlaps(drop, band)]
    require(len(candidates) == 1, 'OBSERVED_DROP_DOES_NOT_ISOLATE_A_MODEL')
    chosen = candidates[0]
    raw = raw_controls(panel, chosen, models)
    rows = [(raw[site], values) for site, values in controls.items()]
    rows += [(exact_point(a_raw[chosen]), a_fit), (exact_point(c_raw[chosen]), c[3])]
    require(gain_range(rows) is not None, 'NO_UNIQUE_JOINT_SAMPLER_FIT')
    robust = gain_range(rows, all_raw=True)
    require(robust is not None, 'FIT_DEPENDS_ON_ROUNDED_PANEL_VALUES')
    return {
        'model': chosen,
        'observed_drop_interval': list(map(str, drop)),
        'predicted_readout_drop_intervals': {k: list(map(str, v)) for k, v in predicted.items()},
        'compatible_gain_interval': list(map(str, robust)),
    }


def assess(refs, plan, map_pin, capture, capture_pin, review, synthetic=False):
    legacy, models, contract, panel = refs
    require(legacy.is_sha(capture_pin), 'EXACT_CAPTURE_PIN_REQUIRED')
    points, _ = legacy.map_points(plan, contract)
    require(points == panel_sites(panel), 'EXACT_CORRECTED_PANEL_REQUIRED')
    legacy.verify(contract, plan, map_pin, capture)
    kind = 'SYNTHETIC' if synthetic else 'INDEPENDENT_NATIVE_CAPTURE'
    require(capture['kind'] == kind, 'CAPTURE_KIND_MISMATCH')
    error = review_measurement(review, capture, capture_pin, points, legacy, synthetic)
    tolerance, minimum = legacy.measurement(capture['measurement'])
    observed = observations(capture, capture_pin, review['repeats'], legacy, tolerance, error)
    chosen = select_model(observed, panel, models, tolerance, minimum, error)
    return {
        **chosen,
        'status': 'SYNTHETIC_DISCRIMINATED' if synthetic else 'SUPPLIED_CAPTURE_DISCRIMINATED',
        'native': 'NOT_RUN' if synthetic else 'INDEPENDENT_CAPTURE_METADATA_ONLY',
        'scope': 'STUTTGART_ONE_TILE_HEIGHT_ONLY',
        'execution_authorized': False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('map-sites', 'map-sha256', 'capture', 'capture-sha256', 'review', 'review-sha256'):
        parser.add_argument('--' + name)
    parser.add_argument('--synthetic', action='store_true')
    args = parser.parse_args(argv)
    try:
        refs = load_references()
        plan, capture, review = [
            document(pinned_bytes(path, pin), refs[0]) for path, pin in (
                (args.map_sites, args.map_sha256), (args.capture, args.capture_sha256),
                (args.review, args.review_sha256),
            )
        ]
        result = assess(refs, plan, args.map_sha256, capture, args.capture_sha256, review, args.synthetic)
    except (ValueError, OSError, RecursionError) as exc:
        result = {'status': 'HOLD', 'native': 'NOT_RUN', 'execution_authorized': False,
                  'reason': str(exc) if isinstance(exc, ValueError) else type(exc).__name__}
    print(json.dumps(result, sort_keys=True))
    return 2 if result['status'] == 'HOLD' else 0


if __name__ == '__main__':
    raise SystemExit(main())
