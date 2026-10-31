"""Audit both directions of primary-curve fidelity against exact C06 features."""
import argparse
import json
from pathlib import Path

import candidate as f
from coverage_review import bounded_reference_samples, compare
from route_model import component_path


def audit(source, control, candidate, specpath):
    spec = json.loads(specpath.read_text())
    if f.c.sha(control/'CANDIDATE.json') != spec['terrain_control_manifest_sha256']:
        raise ValueError('Wrong exact terrain / feature control')
    manifest = json.loads((candidate/'CANDIDATE.json').read_text())
    feature_path = candidate/f.BASE/f.FEATURE
    if f.c.sha(feature_path) != manifest['maps'][f.FEATURE]['after_sha256']:
        raise ValueError('Candidate native features differ from their manifest')
    if f.c.sha(control/f.BASE/f.FEATURE) != '801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88':
        raise ValueError('Control does not contain exact qualified original features')
    fixed, config = f.reference(source, specpath, spec)
    units = spec['reference_fixed_units_per_regional_tile']
    points = bounded_reference_samples(fixed, spec['region_box_half_open'], units, 50000)
    old = component_path(f.c.rgb(control/f.BASE/f.FEATURE), spec['source_component_anchor_image_xy'])
    new = component_path(f.c.rgb(feature_path), spec['source_component_anchor_image_xy'])
    result = compare(points, old, new, units, config['metres_per_projected_pixel'])
    gates = ['exact_maximum_nonworsening', 'exact_sum_squared_nonworsening', 'exact_pointwise_nonworsening']
    return {'status': 'PASS' if all(result[key] for key in gates) else 'QUALITY_HOLD',
            'candidate_id': manifest['id'], 'reference_kind': spec.get('source_kind', 'natural-earth-archive-v1'),
            'candidate_manifest_sha256': f.c.sha(candidate/'CANDIDATE.json'),
            'source_receipt_sha256': f.c.sha(specpath), 'control_manifest_sha256': f.c.sha(control/'CANDIDATE.json'),
            'candidate_feature_sha256': f.c.sha(feature_path), 'coverage': result,
            'native_files_modified': False, 'native_runtime_tested': False}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, default=f.ROOT)
    parser.add_argument('--terrain-control', type=Path, required=True)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--spec', type=Path, default=f.HERE/'inputs/sources.json')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = audit(args.source.resolve(), args.terrain_control.resolve(), args.candidate.resolve(), args.spec.resolve())
    args.output.write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result, indent=2))
    if result['status'] != 'PASS':
        raise SystemExit(2)
