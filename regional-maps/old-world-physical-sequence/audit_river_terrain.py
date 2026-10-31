"""Read-only river graph/height diagnostics; never infer surveyed flow from RGB.

White pixels are inherited cartographic game anchors, not surveyed headwaters.
Only trees with one distinct water-adjacent terminal admit a diagnostic profile.
Branches and ambiguous exits are not assigned a hydrological flow direction.
"""
import argparse
from collections import deque
import json
from pathlib import Path
import sys

import numpy as np

import sequence as s
sys.path.insert(0, str(s.ROOT/'tools'))
from audit_physical_refinement import components, neighbors, rgbmask


def tree_profile(group, root, water, width, height):
    graph = {p: [q for q in neighbors(p, width, height) if q in group] for p in group}
    edges = sum(map(len, graph.values()))//2
    if edges != len(group)-1:
        return {'disposition': 'non_tree', 'nodes': len(group), 'edges': edges}
    terminals = [p for p, adjacent in graph.items() if len(adjacent) <= 1 and p != root]
    exits = [p for p in terminals if any(water[q//width, q%width] for q in neighbors(p, width, height))]
    if len(exits) != 1:
        return {'disposition': 'no_unique_water_terminal', 'nodes': len(group), 'edges': edges,
                'other_terminals': len(terminals), 'water_terminals': len(exits)}
    parent = {root: None}; pending = deque([root])
    while pending:
        p = pending.popleft()
        for q in graph[p]:
            if q not in parent:
                parent[q] = p; pending.append(q)
    path, point = [], exits[0]
    while point is not None:
        path.append(point); point = parent[point]
    return {'disposition': 'diagnostic_cartographic_anchor_to_unique_water_terminal',
            'nodes': len(group), 'edges': edges, 'path': path[::-1],
            'excluded_branch_nodes': len(group)-len(path)}


def profile_statistics(values):
    difference = np.diff(np.asarray(values, dtype='float64'))
    codes = np.rint(np.asarray(values, dtype='float64')*255/9511.272).astype('int16')
    return {'nodes': len(values), 'rising_steps': int((difference > 0).sum()),
            'rising_steps_over_two_land_quanta': int((np.diff(codes) > 2).sum()),
            'maximum_rising_step_metres': float(max(0., difference.max(initial=0))),
            'total_rising_height_metres': float(np.maximum(difference, 0).sum()),
            'anchor_height_metres': float(values[0]), 'water_terminal_land_height_metres': float(values[-1])}


def audit(source, candidate):
    receipt, build = s.c.metadata(source)
    manifest = json.loads((candidate/'CANDIDATE.json').read_text())
    features = s.c.rgb(candidate/s.BASE/'map_features.tga')
    if s.c.sha(candidate/s.BASE/'map_features.tga') != build['native_data']['world/maps/base/map_features.tga']['sha256']:
        raise ValueError('Diagnostic requires the unchanged inherited feature graph')
    height_path = candidate/s.BASE/'map_heights.hgt'
    if s.c.sha(height_path) != manifest['maps']['map_heights.hgt']['after_sha256']:
        raise ValueError('Candidate height does not match its exact receipt')
    regions = s.c.rgb(source/s.BASE/'map_regions.tga')
    height, width = regions.shape[:2]; water = np.all(regions == [41, 140, 233], axis=2)
    shape = (2*height+1, 2*width+1)
    before = np.memmap(source/s.BASE/'map_heights.hgt', mode='r', dtype='<f4', offset=8, shape=shape)[::-1][1::2, 1::2]
    after = np.memmap(height_path, mode='r', dtype='<f4', offset=8, shape=shape)[::-1][1::2, 1::2]
    river = rgbmask(features, {(0, 0, 255), (0, 255, 255), (255, 255, 255)})
    whites = set(map(int, np.flatnonzero(np.all(features == 255, axis=2))))
    rows = []; all_single_source = True
    for index, group in enumerate(components(river), 1):
        roots = sorted(group & whites)
        all_single_source &= len(roots) == 1
        if len(roots) != 1:
            rows.append({'component': index, 'disposition': 'ambiguous_anchor_count', 'source_count': len(roots)})
            continue
        result = tree_profile(group, roots[0], water, width, height)
        result.update(component=index, anchor_image_xy=[roots[0]%width, roots[0]//width])
        yy, xx = np.divmod(np.array(sorted(group)), width)
        result['component_height_nodes_changed'] = int((before[yy, xx] != after[yy, xx]).sum())
        if 'path' in result:
            yy, xx = np.divmod(np.array(result.pop('path')), width)
            old, new = before[yy, xx], after[yy, xx]
            result.update(path_image_xy=np.c_[xx, yy].tolist(),
                baseline=profile_statistics(old), candidate=profile_statistics(new),
                path_height_nodes_changed=int((old != new).sum()))
            if result['path_height_nodes_changed']:
                result.update(baseline_path_height_metres=old.tolist(), candidate_path_height_metres=new.tolist())
        rows.append(result)
    profiles = [r for r in rows if 'candidate' in r]
    changed = [r for r in profiles if r['path_height_nodes_changed']]
    checks = {'baseline_feature_and_candidate_height_identities_exact': True,
              'all_519_components_keep_exactly_one_inherited_white_anchor': len(rows) == len(whites) == 519 and all_single_source,
              'all_river_feature_nodes_remain_on_native_land': not np.any(river & water),
              'prior_accepted_source_fix_preserved': bool(np.array_equal(features[1021, 3478], [255, 255, 255]))}
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks': checks,
        'baseline_commit': receipt['baseline_commit'], 'candidate_id': manifest['id'],
        'candidate_manifest_sha256': s.c.sha(candidate/'CANDIDATE.json'),
        'feature_sha256': s.c.sha(candidate/s.BASE/'map_features.tga'),
        'counts': {'components': len(rows), 'unique_tree_profiles': len(profiles),
            'non_tree_components': sum(r['disposition'] == 'non_tree' for r in rows),
            'components_without_unique_water_terminal': sum(r['disposition'] == 'no_unique_water_terminal' for r in rows),
            'changed_components': sum(r.get('component_height_nodes_changed', 0) > 0 for r in rows),
            'changed_profiles': len(changed),
            'changed_profiles_with_increased_maximum_rising_step': sum(r['candidate']['maximum_rising_step_metres'] > r['baseline']['maximum_rising_step_metres'] for r in changed)},
        'components': rows,
        'limits': ['The inherited generator placed a white marker at a highest sampled endpoint, or repaired an unsourced fragment using a high sampled cell. These are cartographic graph anchors, not verified springs.',
            'A unique water-adjacent terminal and tree path permit a diagnostic height profile only. This does not establish surveyed flow direction, historical river routing or engine rendering.',
            'Branch nodes and ambiguous exits are excluded from oriented height profiles. Height increases along a profile are review cases, not an automatic instruction to incise terrain or move a source.',
            'Native region-centre heights can sample a river bank rather than the actual source-vector channel. Coarse routing, height quantization, protected platforms, coastal transitions and the declared all-water-below-sea-plane rule can affect the profile.'],
        'native_files_modified': False, 'native_runtime_tested': False}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source', type=Path, default=s.ROOT)
    p.add_argument('--candidate', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args(); result = audit(args.source.resolve(), args.candidate.resolve())
    s.c.dump(args.output, result)
    print(json.dumps({key: result[key] for key in ('status', 'checks', 'counts')}, indent=2))
    if result['status'] != 'PASS':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
