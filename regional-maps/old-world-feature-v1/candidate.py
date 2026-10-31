"""Build an isolated, reversible river-feature overlay over exact terrain control.

No native source file, terrain height, coastline, marker or runtime is modified.
"""
import argparse
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys
import zipfile
from urllib.parse import parse_qs, urlparse

import numpy as np
from pyproj import Proj

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT/'regional-maps/old-world-physical-sequence'))
import sequence as terrain
from route_model import BLUE, WHITE, component_path, distance_field, reroute, reroute_with_coverage
c = terrain.c
BASE = c.BASE
FEATURE = 'map_features.tga'
TERRAIN_MAPS = set(c.CHANGED)
NATIVE_REVIEW_HOLD = ('Chur protected footprint is exact, but adjacent edge step447.59->745.98m needs native access review. '
    'Remaining large river-centre height steps need native rendering/representation review. '
    'No protected terrain/coast/marker constraint is relaxed.')


def native_hold_retained(manifest):
    return (manifest.get('native_access_hold') == NATIVE_REVIEW_HOLD
            and manifest.get('native_runtime_tested') is False)


def inventory(root):
    return {p.relative_to(root/'data').as_posix(): {'bytes': p.stat().st_size, 'sha256': c.sha(p)}
            for p in (root/'data').rglob('*') if p.is_file()}


def load(source, parent, specpath):
    _, build = c.metadata(source)
    spec = json.loads(specpath.read_text())
    if c.sha(source/'CURRENT-BUILD.json') != spec['baseline_build_sha256']:
        raise ValueError('Wrong published baseline')
    control_path = terrain.HERE/'increments/06-british-isles/evidence/CANDIDATE.json'
    if c.sha(control_path) != spec['terrain_control_manifest_sha256']:
        raise ValueError('Pinned terrain control receipt differs')
    control = json.loads(control_path.read_text())
    if control['id'] != spec['terrain_control_id']:
        raise ValueError('Wrong terrain control identity')
    manifest = json.loads((parent/'CANDIDATE.json').read_text())
    if spec['index'] == 1:
        if c.sha(parent/'CANDIDATE.json') != spec['terrain_control_manifest_sha256']:
            raise ValueError('First overlay requires exact candidate06, not another cumulative packet')
        chain = []
    else:
        if (manifest.get('kind') != 'FEATURE_OVERLAY_SOURCE_CANDIDATE'
                or c.sha(parent/'CANDIDATE.json') != spec['parent_feature_manifest_sha256']
                or manifest['id'] != spec['parent_feature_id']
                or manifest['terrain_control_manifest_sha256'] != spec['terrain_control_manifest_sha256']):
            raise ValueError('Wrong named feature parent')
        chain = manifest['feature_refinement_chain']
    if len(chain)+1 != spec['index']:
        raise ValueError('Feature sequence index differs from exact parent')
    expected = dict(build['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    actual = inventory(parent)
    if actual != expected or len(actual) != 391:
        raise ValueError('Parent native inventory differs from its exact receipt')
    if any(c.sha(parent/BASE/name) != control['maps'][name]['after_sha256'] for name in TERRAIN_MAPS):
        raise ValueError('Feature overlay cannot change or rebase the terrain control')
    fixed_policy = {'reference_fixed_units_per_regional_tile': 1000000,
        'routing_node_cost_scale': 1000000, 'routing_squared_distance_weight': 4,
        'routing_maximum_reference_distance_tiles_numerator': 3,
        'routing_maximum_reference_distance_tiles_denominator': 4,
        'protected_new_feature_marker_buffer_region_tiles': 1}
    if any(spec.get(k) != v for k, v in fixed_policy.items()):
        raise ValueError('Unsupported or weakened routing/marker policy')
    if 'source_curve_coverage_policy' in spec:
        required = {'mode': 'bounded-exact-pointwise-c06-v1',
            'control_feature_sha256': '801a173e7a58eee729ddc04cee45bdc8eb107dba832e86695d645e47d74a1d88',
            'sampling_step_fixed_units': 50000, 'sampling_cover_bound_fixed_units': 40000}
        secondary = spec.get('source_curve_secondary_reference')
        supported = (spec['index'] == 2 and secondary is None) or (spec['index'] == 3 and secondary == {
            'source_receipt_path': 'regional-maps/old-world-feature-v1/inputs/sources.json',
            'source_receipt_sha256': chain[0]['source_receipt_sha256'], 'source_kind': 'natural-earth-archive-v1'})
        if spec['source_curve_coverage_policy'] != required or not supported:
            raise ValueError('Unsupported or weakened primary-curve coverage policy')
    return spec, build, control, manifest, chain


def swiss_reference(source, spec):
    """Reconstruct a frozen Swiss selection from complete, hashed API pages."""
    if '\u00a9swisstopo' not in spec.get('source_attributions', []):
        raise ValueError('Swiss geometry requires its preserved source attribution')
    relative = Path(spec['source_snapshot_archive_path'])
    if relative.is_absolute() or '..' in relative.parts:
        raise ValueError('Reference snapshot must stay within the repository')
    snapshot = source/relative
    if c.sha(snapshot) != spec['source_snapshot_archive_sha256']:
        raise ValueError('Swiss reference snapshot differs')
    selector = spec['source_feature_selector']; merged = {}
    receipts = spec['source_query_receipt_paths']
    if not receipts:
        raise ValueError('Swiss source requires its bounded acquisition receipts')
    with zipfile.ZipFile(snapshot) as archive:
        raw = archive.read(spec['source_geometry_archive_path'])
        if hashlib.sha256(raw).hexdigest() != spec['source_geometry_sha256']:
            raise ValueError('Swiss reference selection differs')
        selected_data = json.loads(raw)
        if (selected_data.get('acquisition_complete') is not True
                or selected_data.get('bounded_geographic_extent') != spec['reference_bbox_degrees']):
            raise ValueError('Swiss reference acquisition is incomplete or out of scope')
        for index, receipt_path in enumerate(receipts):
            receipt = json.loads(archive.read(receipt_path))
            response = archive.read(receipt_path.replace('.receipt.json', '.json'))
            if hashlib.sha256(response).hexdigest() != receipt['sha256']:
                raise ValueError('Swiss raw response differs from its acquisition receipt')
            url = urlparse(receipt['url']); query = parse_qs(url.query)
            expected = {'geometryType': 'esriGeometryEnvelope', 'layers': 'all:ch.swisstopo.vec200-hydrography',
                        'tolerance': '0', 'returnGeometry': 'true', 'geometryFormat': 'geojson',
                        'sr': '4326', 'limit': '200', 'offset': str(index*200)}
            bbox = list(map(float, query.get('geometry', [''])[0].split(',')))
            if (url.scheme != 'https' or url.netloc != 'api3.geo.admin.ch'
                    or url.path != '/rest/services/ech/MapServer/identify'
                    or any(query.get(k) != [v] for k, v in expected.items())
                    or bbox != spec['reference_bbox_degrees']):
                raise ValueError('Swiss source query frame or pagination differs')
            rows = json.loads(response)['results']
            if (index == len(receipts)-1) != (len(rows) < 200):
                raise ValueError('Swiss acquisition does not end at its first exhausted page')
            for feature in rows:
                key = (feature['layerBodId'], str(feature['featureId']))
                if key in merged and merged[key] != feature:
                    raise ValueError('Swiss source object changed during paginated acquisition')
                merged[key] = feature
    selected = [feature for feature in merged.values()
        if feature.get('properties', {}).get('name', '').strip() == selector['name_stripped']
        and feature['properties'].get('hoc') == selector['hydrographic_origin']
        and feature['geometry']['type'] == selector['geometry_type']]
    cached_selection = [feature for feature in selected_data['features']
        if feature.get('properties', {}).get('name', '').strip() == selector['name_stripped']
        and feature['properties'].get('hoc') == selector['hydrographic_origin']
        and feature['geometry']['type'] == selector['geometry_type']]
    if len(selected) != selector['feature_count'] or selected != cached_selection:
        raise ValueError('Swiss primary selection does not reconstruct from its raw pages')
    return [feature['geometry']['coordinates'] for feature in selected], {'type': 'FeatureCollection', 'features': selected}


def reference(source, specpath, spec):
    kind = spec.get('source_kind', 'natural-earth-archive-v1')
    if kind not in ('natural-earth-archive-v1', 'swisstopo-regio-snapshot-v1'):
        raise ValueError('Unsupported primary river reference kind')
    archive = source/'regional-maps/world-redraw-review/DLVA-world-redraw-method-and-audit-v3.zip'
    if c.sha(archive) != spec['method_archive_sha256']:
        raise ValueError('Source method archive differs')
    if kind == 'swisstopo-regio-snapshot-v1':
        selected, expected = swiss_reference(source, spec)
    else:
        with zipfile.ZipFile(archive) as opened:
            raw = opened.read(spec['source_geometry_archive_path'])
        if hashlib.sha256(raw).hexdigest() != spec['source_geometry_sha256']:
            raise ValueError('Primary river geometry differs')
        selector = spec['source_feature_selector']
        matches = [f for f in json.loads(raw)['features']
                   if all(f['properties'].get(k) == selector[k] for k in ('name', 'rivernum', 'featurecla'))]
        if len(matches) != 1:
            raise ValueError('Primary river selector is not unique')
        feature = matches[0]; geometry = feature['geometry']
        lines = geometry['coordinates'] if geometry['type'] == 'MultiLineString' else [geometry['coordinates']]
        selected = [lines[i] for i in selector['line_indices']]
        expected = {'properties': feature['properties'], 'geometry':
            {'type': 'LineString' if len(selected) == 1 else 'MultiLineString',
             'coordinates': selected[0] if len(selected) == 1 else selected}}
    subset = specpath.parent/'upper-rhone-reference.json'
    subset = specpath.parent/spec.get('selected_reference_filename', subset.name)
    fixed_path = specpath.parent/'projected-reference.npz'
    if (c.sha(subset) != spec['selected_reference_sha256']
            or json.loads(subset.read_text()) != expected
            or c.sha(fixed_path) != spec['fixed_projected_reference_sha256']):
        raise ValueError('Pinned primary subset or projected reference differs')
    projection = terrain.V1/'inputs/projection.json'
    if c.sha(projection) != spec['projection_sha256']:
        raise ValueError('Current cropped projection differs')
    config = json.loads(projection.read_text()); p = Proj(config['proj_string'])
    x0, y0 = config['projected_top_left_edge']; resolution = config['metres_per_projected_pixel']
    arrays = []
    for line in selected:
        line = np.asarray(line); px, py = p(line[:, 0], line[:, 1])
        arrays.append(np.rint(np.c_[(px-x0)/resolution-.5, (y0-py)/resolution-.5]
                              *spec['reference_fixed_units_per_regional_tile']).astype('int64'))
    reproduced = arrays[0] if len(arrays) == 1 else np.concatenate(
        [np.stack([a[:-1], a[1:]], axis=1) for a in arrays])
    with np.load(fixed_path, allow_pickle=False) as cached:
        fixed = cached['region_centre_microtiles']
    if fixed.dtype != np.dtype('int64') or not np.array_equal(fixed, reproduced):
        raise ValueError('Fixed-point primary coordinates do not reproduce exactly')
    return fixed, config


def path_metrics(path, distances, box, units, resolution):
    x1, y1, x2, _ = box; width = x2-x1
    values = [math.sqrt(float(distances[(y-y1)*width+x-x1]))/units*resolution for x, y in path]
    return {'nodes': len(path), 'mean_reference_distance_projected_metres': float(np.mean(values)),
            'maximum_reference_distance_projected_metres': max(values)}


def geometry_measurements_agree(observed, recorded):
    """Compare only the scalar geometry report; paths and native bytes stay exact."""
    metrics = {'mean_reference_distance_projected_metres', 'maximum_reference_distance_projected_metres'}
    keys = metrics | {'nodes'}
    if set(observed) != keys or set(recorded) != keys:
        return False
    if type(observed['nodes']) is not int or type(recorded['nodes']) is not int or observed['nodes'] != recorded['nodes']:
        return False
    for key in metrics:
        a, b = observed[key], recorded[key]
        if (isinstance(a, bool) or isinstance(b, bool) or not isinstance(a, (int, float))
                or not isinstance(b, (int, float)) or not math.isfinite(a) or not math.isfinite(b)
                or abs(a-b) > c.MEASUREMENT_ABSOLUTE_TOLERANCE_METRES
                    + c.MEASUREMENT_RELATIVE_TOLERANCE*max(abs(a), abs(b))):
            return False
    return True


def recipe(source, parent, specpath):
    spec, build, control, parent_manifest, chain = load(source, parent, specpath)
    fixed, config = reference(source, specpath, spec)
    secondary_references = []
    if spec.get('source_curve_secondary_reference'):
        item = spec['source_curve_secondary_reference']; relative = Path(item['source_receipt_path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Secondary source receipt must stay within the repository')
        path = source/relative
        if c.sha(path) != item['source_receipt_sha256']:
            raise ValueError('Pinned original Natural Earth source receipt differs')
        secondary_spec = json.loads(path.read_text())
        if (secondary_spec.get('source_kind', 'natural-earth-archive-v1') != item['source_kind']
                or secondary_spec['projection_sha256'] != spec['projection_sha256']
                or secondary_spec['reference_fixed_units_per_regional_tile'] != spec['reference_fixed_units_per_regional_tile']):
            raise ValueError('Secondary reference kind or fixed native frame differs')
        secondary_fixed, _ = reference(source, path, secondary_spec)
        secondary_references.append(secondary_fixed)
    before = c.rgb(parent/BASE/FEATURE); regions = c.rgb(parent/BASE/'map_regions.tga')
    box = spec['region_box_half_open']; x1, y1, x2, y2 = box
    if not (0 <= x1 < x2 <= regions.shape[1] and 0 <= y1 < y2 <= regions.shape[0]):
        raise ValueError('Review box is outside the existing frame')
    units = spec['reference_fixed_units_per_regional_tile']
    cost, within, distances = distance_field(fixed, box, units, spec['routing_node_cost_scale'],
        spec['routing_squared_distance_weight'], Fraction(3, 4))
    old_path = component_path(before, spec['source_component_anchor_image_xy'])
    coverage = None
    if 'source_curve_coverage_policy' in spec:
        original_path = source/BASE/FEATURE
        if c.sha(original_path) != spec['source_curve_coverage_policy']['control_feature_sha256']:
            raise ValueError('Primary-curve fidelity requires the exact original qualified feature control')
        # Reconsider the original qualified route, since F01's shorter path may
        # already have removed a bend. Preserve every feature outside this box.
        routing_before = before.copy()
        routing_before[y1:y2, x1:x2] = c.rgb(original_path)[y1:y2, x1:x2]
        routing_path = component_path(routing_before, spec['source_component_anchor_image_xy'])
        after, routes, coverage = reroute_with_coverage(routing_before, regions, routing_path,
            box, cost, within, fixed, units, secondary_references)
    else:
        after, routes = reroute(before, regions, old_path, box, cost, within)
    new_path = component_path(after, spec['source_component_anchor_image_xy'])
    resolution = config['metres_per_projected_pixel']
    improved = 0
    for run in routes:
        run['before'] = path_metrics(run['old_path'], distances, box, units, resolution)
        run['after'] = path_metrics(run['new_path'], distances, box, units, resolution)
        run['changed'] = run['old_path'] != run['new_path']
        keys = ('mean_reference_distance_projected_metres', 'maximum_reference_distance_projected_metres')
        if run['changed']:
            if any(run['after'][k] > run['before'][k] for k in keys):
                raise ValueError('A changed run worsens its reference-distance comparison; retain original constraints')
            improved += all(run['after'][k] < run['before'][k] for k in keys)
    if not improved or np.array_equal(before, after):
        raise ValueError('No verified geometry improvement under the unchanged constraints')
    return {'spec': spec, 'build': build, 'control': control, 'parent_manifest': parent_manifest,
        'chain': chain, 'fixed': fixed, 'config': config, 'box': box, 'regions': regions,
        'before': before, 'after': after, 'old_path': old_path, 'new_path': new_path,
        'within': within, 'routes': routes, 'whole_path_before': path_metrics(old_path, distances, box, units, resolution),
        'whole_path_after': path_metrics(new_path, distances, box, units, resolution),
        'source_curve_coverage': coverage, 'secondary_references': secondary_references}


def build(source, parent, specpath, output, evidence):
    if output.exists() or source in output.parents or parent in output.parents:
        raise ValueError('Use a new external output; never overwrite source, parent or an existing candidate')
    r = recipe(source, parent, specpath)
    output.mkdir(parents=True)
    shutil.copytree(parent/'data', output/'data'); shutil.copytree(parent/'validation', output/'validation')
    for name in ('CURRENT-BUILD.json', 'CURRENT-REGION-CROSSWALK.json', 'REGION-COUNT-CONTRACT.json',
                 'PHYSICAL-ACCESS-CONTRACT.json', 'map_regions.native.png'):
        shutil.copyfile(parent/name, output/name)
    (output/BASE/FEATURE).write_bytes(c.tga_bytes(r['after']))
    evidence.mkdir(parents=True, exist_ok=True)
    x1, y1, x2, y2 = r['box']; sl = (slice(y1, y2), slice(x1, x2))
    np.savez_compressed(evidence/'feature-delta.npz', box=r['box'], before=r['before'][sl], after=r['after'][sl])
    maps = {name: {'before_sha256': c.sha(source/BASE/name), 'parent_sha256': c.sha(parent/BASE/name),
        'after_sha256': c.sha(output/BASE/name), 'bytes': (output/BASE/name).stat().st_size}
        for name in sorted(TERRAIN_MAPS | {FEATURE})}
    spec = r['spec']
    entry = {'id': spec['id'], 'box': r['box'], 'delta_path': (evidence/'feature-delta.npz').relative_to(ROOT).as_posix(),
        'delta_sha256': c.sha(evidence/'feature-delta.npz'), 'before_feature_sha256': c.sha(parent/BASE/FEATURE),
        'after_feature_sha256': c.sha(output/BASE/FEATURE), 'source_receipt_sha256': c.sha(specpath)}
    changed = np.any(r['before'] != r['after'], axis=2)
    yy, xx = np.where(changed)
    ledger = [{'image_xy': [int(x), int(y)], 'game_xy': [int(x), r['regions'].shape[0]-1-int(y)],
               'before': r['before'][y, x].tolist(), 'after': r['after'][y, x].tolist()} for x, y in zip(xx, yy)]
    manifest = {'kind': 'FEATURE_OVERLAY_SOURCE_CANDIDATE', 'format_version': 1, 'id': spec['id'], 'index': spec['index'],
        'baseline_commit': spec['baseline_commit'], 'baseline_edition': spec['baseline_edition'],
        'baseline_build_sha256': spec['baseline_build_sha256'], 'terrain_control_id': spec['terrain_control_id'],
        'terrain_control_commit': spec['terrain_control_commit'], 'terrain_control_manifest_sha256': spec['terrain_control_manifest_sha256'],
        'parent_candidate_manifest_sha256': c.sha(parent/'CANDIDATE.json'), 'source_receipt_sha256': c.sha(specpath),
        'maps': maps, 'terrain_refinement_chain': r['control']['refinement_chain'],
        'feature_refinement_chain': r['chain']+[entry], 'increment_feature_pixels_changed': int(changed.sum()),
        'all_390_other_native_files_exact_to_parent': True,
        'packet_application': 'Cumulative feature-only overlay requires exact terrain candidate06. It already includes earlier feature increments. Never apply directly to main or stack cumulative feature packets. Each incremental delta requires its named parent.',
        'published_native_and_current_package_unchanged': True,
        'native_access_hold': NATIVE_REVIEW_HOLD,
        'native_runtime_tested': False}
    for key in ('source_attributions', 'source_quality_holds'):
        combined = sorted(set(r['parent_manifest'].get(key, [])+spec.get(key, [])))
        if combined:
            manifest[key] = combined
    c.dump(output/'CANDIDATE.json', manifest); c.dump(evidence/'CANDIDATE.json', manifest)
    geometry = {'status': 'PASS', 'routes': r['routes'], 'whole_path_before': r['whole_path_before'],
        'whole_path_after': r['whole_path_after'], 'height_used_in_routing_cost': False, 'native_runtime_tested': False}
    if r['source_curve_coverage'] is not None:
        geometry['source_curve_coverage'] = r['source_curve_coverage']
    c.dump(evidence/'geometry-review.json', geometry)
    c.dump(evidence/'pixel-ledger.json', ledger)
    return manifest


def reverse_features(source, candidate, manifest):
    features = c.rgb(candidate/BASE/FEATURE); steps = []
    for entry in reversed(manifest['feature_refinement_chain']):
        relative = Path(entry['delta_path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('Feature delta must remain within repository')
        delta = ROOT/relative
        if c.sha(delta) != entry['delta_sha256']:
            raise ValueError('Feature delta hash differs')
        with np.load(delta, allow_pickle=False) as patch:
            x1, y1, x2, y2 = patch['box']; sl = (slice(y1, y2), slice(x1, x2))
            if not np.array_equal(features[sl], patch['after']):
                raise ValueError('Feature delta chain order differs')
            features[sl] = patch['before']
        steps.append({'id': entry['id'], 'exact_parent_feature_reconstructed':
                      hashlib.sha256(c.tga_bytes(features)).hexdigest() == entry['before_feature_sha256']})
    baseline = hashlib.sha256(c.tga_bytes(features)).hexdigest() == c.sha(source/BASE/FEATURE)
    return {'status': 'PASS' if baseline and all(v['exact_parent_feature_reconstructed'] for v in steps) else 'FAIL',
            'steps': steps, 'exact_original_feature_raster_reconstructed': baseline}


def verify(source, parent, specpath, output, evidence):
    r = recipe(source, parent, specpath)
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    expected = dict(r['build']['native_data'])
    for name, row in manifest['maps'].items():
        expected['world/maps/base/'+name] = {'bytes': row['bytes'], 'sha256': row['after_sha256']}
    actual = inventory(output); inherited = inventory(parent)
    features = c.rgb(output/BASE/FEATURE); changed = np.any(features != r['before'], axis=2)
    marker = np.all(r['regions'] == 0, axis=2) | np.all(r['regions'] == 255, axis=2)
    nonblue = np.any(r['before'] != 0, axis=2) & ~np.all(r['before'] == BLUE, axis=2)
    from scipy import ndimage as ndi
    protected = ndi.binary_dilation(marker, structure=np.ones((3, 3), bool))
    new_blue = changed & np.all(features == BLUE, axis=2)
    removed_blue = changed & np.all(r['before'] == BLUE, axis=2)
    restored_qualified_blue = np.zeros(new_blue.shape, dtype=bool)
    if r['spec'].get('source_curve_secondary_reference'):
        original_features = c.rgb(source/BASE/FEATURE)
        restored_qualified_blue = new_blue & np.all(original_features == BLUE, axis=2)
    novel_blue = new_blue & ~restored_qualified_blue
    x1, y1, x2, y2 = r['box']; outside = changed.copy(); outside[y1:y2, x1:x2] = False
    geometry = json.loads((evidence/'geometry-review.json').read_text())
    report_exact = (len(geometry['routes']) == len(r['routes']) and all(
        old['old_path'] == new['old_path'] and old['new_path'] == new['new_path']
        and geometry_measurements_agree(old['before'], new['before'])
        and geometry_measurements_agree(old['after'], new['after'])
        for old, new in zip(geometry['routes'], r['routes']))
        and geometry_measurements_agree(geometry['whole_path_before'], r['whole_path_before'])
        and geometry_measurements_agree(geometry['whole_path_after'], r['whole_path_after']))
    feature_reversal = reverse_features(source, output, manifest)
    terrain_reversal = terrain.reverse_chain(source, output, {'refinement_chain': manifest['terrain_refinement_chain']})
    sys.path.insert(0, str(ROOT/'tools'))
    from audit_physical_refinement import audit, components
    from verify_runtime_map import verify as legacy
    physical = audit(output); original = legacy(source)
    river = np.all(features == BLUE, axis=2) | np.all(features == (0, 255, 255), axis=2) | np.all(features == WHITE, axis=2)
    whites = set(map(int, np.flatnonzero(np.all(features == WHITE, axis=2))))
    groups = list(components(river))
    checks = {
        'exact_baseline_named_parent_primary_reference_and_fixedpoint_projection': True,
        'candidate_manifest_matches_evidence_and_source_receipt': c.sha(output/'CANDIDATE.json') == c.sha(evidence/'CANDIDATE.json') and manifest['source_receipt_sha256'] == c.sha(specpath),
        'all_391_native_files_match_cumulative_four_map_receipt': actual == expected and len(actual) == 391 and set(manifest['maps']) == TERRAIN_MAPS | {FEATURE},
        'all_390_other_native_files_exact_to_parent_including_every_terrain_and_coast_layer': all(actual[name] == value for name, value in inherited.items() if name != 'world/maps/base/'+FEATURE),
        'feature_recipe_reproduces_exact_full_native_raster': np.array_equal(features, r['after']) and hashlib.sha256(c.tga_bytes(r['after'])).hexdigest() == c.sha(output/BASE/FEATURE),
        'baseline_parent_result_map_hashes_pinned': all(row['before_sha256'] == c.sha(source/BASE/name) and row['parent_sha256'] == c.sha(parent/BASE/name) for name, row in manifest['maps'].items()),
        'only_blue_black_changes_inside_bounded_review': not outside.any() and np.all(new_blue | removed_blue | ~changed) and np.all(r['before'][new_blue] == 0) and np.all(features[removed_blue] == 0),
        'all_nonblue_features_sources_fords_crossings_and_town_port_feature_pixels_exact': np.array_equal(features[nonblue | marker], r['before'][nonblue | marker]),
        ('novel_geometry_blue_avoids_unchanged_marker_buffer_and_remains_inside_reference_bound'
         if r['spec'].get('source_curve_secondary_reference') else
         'new_blue_avoids_unchanged_marker_buffer_and_remains_inside_reference_bound'):
            not np.any(novel_blue & protected) and not np.any(novel_blue[y1:y2, x1:x2] & ~r['within']),
        'all_519_components_keep_one_exact_inherited_white_source': len(groups) == len(whites) == 519 and all(len(group & whites) == 1 for group in groups),
        'prior_accepted_river_source_repair_exact': bool(np.array_equal(features[1021, 3478], WHITE)),
        'geometry_report_reproduces_with_only_scalar_measurement_tolerance': report_exact,
        'each_feature_delta_reverses_then_exact_original_feature_raster': feature_reversal['status'] == 'PASS',
        'all_six_terrain_deltas_reverse_to_exact_original_baseline': terrain_reversal['status'] == 'PASS',
        'all_16_physical_topology_passage_water_marker_checks_pass': physical['status'] == 'PASS',
        'original_18_plus_8_baseline_source_marker_proofs_pass': original['status'] == 'PASS',
        'explicit_Chur_and_river_native_review_hold_retained': native_hold_retained(manifest),
    }
    checks = {key: bool(value) for key, value in checks.items()}
    if r['source_curve_coverage'] is not None:
        coverage = r['source_curve_coverage']
        checks['exact_original_control_primary_curve_sample_coverage_is_pointwise_nonworsening'] = (
            coverage['exact_pointwise_nonworsening'] is True
            and geometry.get('source_curve_coverage') == coverage
            and all(int(b) <= int(a) for a, b in zip(coverage['before_squared_fixed_units'], coverage['after_squared_fixed_units'])))
        if r['spec'].get('source_curve_secondary_reference'):
            checks['both_Swiss1284_and_original_NaturalEarth533_samples_are_retained'] = coverage.get('separate_reference_sample_counts') == [1284, 533] and len(coverage['sample_points_microtiles']) == 1817
            checks['restored_out_of_cap_blue_is_exact_qualified_baseline_geometry_only'] = (
                bool(np.array_equal(features[restored_qualified_blue], original_features[restored_qualified_blue])
                and np.all(r['before'][restored_qualified_blue] == 0)))
            cumulative_novel_blue = np.all(features == BLUE, axis=2) & ~np.all(original_features == BLUE, axis=2)
            novel_outside = cumulative_novel_blue.copy(); novel_outside[y1:y2, x1:x2] = False
            checks['every_cumulative_novel_blue_pixel_keeps_the_original_reference_marker_and_box_constraints'] = (
                not bool(novel_outside.any()) and not bool(np.any(cumulative_novel_blue & protected))
                and not bool(np.any(cumulative_novel_blue[y1:y2, x1:x2] & ~r['within'])))
    for key in ('source_attributions', 'source_quality_holds'):
        required = set(r['parent_manifest'].get(key, [])+r['spec'].get(key, []))
        if required:
            checks['declared_'+key+'_retained'] = set(manifest.get(key, [])) == required
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'id': manifest['id'], 'baseline_commit': manifest['baseline_commit'],
        'terrain_control_commit': manifest['terrain_control_commit'], 'candidate_manifest_sha256': c.sha(output/'CANDIDATE.json'),
        'feature_pixels_changed_from_parent': int(changed.sum()), 'feature_reversal': feature_reversal,
        'terrain_reversal': terrain_reversal, 'physical': physical, 'original_chain': original,
        'measurement_report_tolerance': {'absolute_metres': c.MEASUREMENT_ABSOLUTE_TOLERANCE_METRES,
            'relative': c.MEASUREMENT_RELATIVE_TOLERANCE,
            'fixedpoint_reference_integer_costs_paths_counts_native_bytes_hashes_and_reversal': 'exact'},
        'native_access_hold': manifest['native_access_hold'], 'native_runtime_tested': False}


def package(output, evidence):
    manifest = json.loads((output/'CANDIDATE.json').read_text())
    name = f'DLVA-{manifest["id"]}-feature-overlay.zip'
    path = evidence/name; files = [BASE/FEATURE, Path('CANDIDATE.json')]
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for relative in files:
            archive.write(output/relative, relative.as_posix())
    with zipfile.ZipFile(path) as archive:
        checks = {'CRC_verified': archive.testzip() is None,
            'all_member_SHA256_exact': all(hashlib.sha256(archive.read(p.as_posix())).hexdigest() == c.sha(output/p) for p in files),
            'feature_only_overlay_has_no_terrain_or_region_members': set(archive.namelist()) == {p.as_posix() for p in files}}
    result = {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'bytes': path.stat().st_size, 'sha256': c.sha(path), 'id': manifest['id'],
        'included_feature_increments': [row['id'] for row in manifest['feature_refinement_chain']],
        'terrain_control_manifest_sha256': manifest['terrain_control_manifest_sha256'],
        'application': manifest['packet_application'], 'native_runtime_tested': False}
    c.dump(path.with_suffix('.zip.receipt.json'), result)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['build', 'verify', 'package'])
    p.add_argument('--source', type=Path, default=ROOT); p.add_argument('--parent', type=Path, required=True)
    p.add_argument('--spec', type=Path, default=HERE/'inputs/sources.json'); p.add_argument('--candidate', type=Path, required=True)
    args = p.parse_args(); specpath = args.spec.resolve()
    source, parent, output = args.source.resolve(), args.parent.resolve(), args.candidate.resolve()
    evidence = specpath.parent.parent/'evidence'
    if args.action == 'build':
        result = build(source, parent, specpath, output, evidence)
    elif args.action == 'verify':
        result = verify(source, parent, specpath, output, evidence); c.dump(evidence/'validation.json', result)
    else:
        result = package(output, evidence)
    print(json.dumps(result, indent=2))
    if result.get('status') == 'FAIL':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
