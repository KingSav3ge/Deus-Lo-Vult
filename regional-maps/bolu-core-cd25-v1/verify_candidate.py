"""Independent native consumer. Does not import or execute the producer."""
import argparse
import copy
import hashlib
import io
import json
import re
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Proj
from scipy import ndimage as nd

HERE = Path(__file__).resolve().parent
BASELINE = 'cd25dcbf4a99e652f0adf759a3afed986041047a'


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def read_json(p):
    return json.loads(p.read_text(encoding='utf-8-sig'))


def native_labels(im, rows):
    code = np.asarray(im, dtype=np.uint32) @ np.array([65536, 256, 1], dtype=np.uint32)
    mapping = np.zeros(16777216, dtype=np.uint16)
    for r in rows:
        mapping[int(np.dot(r['rgb'], [65536, 256, 1]))] = r['index']
    labels = mapping[code]
    for r in rows:
        pins = ([r['city_game_xy']] if r['city_game_xy'] else []) + r['ports_game_xy']
        for x, y in pins:
            labels[im.shape[0] - 1 - y, x] = r['index']
    return labels


def adjacency(labels):
    edges = set()
    for a, b in ((labels[:, :-1], labels[:, 1:]), (labels[:-1, :], labels[1:, :])):
        include = (a > 0) & (b > 0) & (a != b)
        pairs = np.unique(np.minimum(a[include], b[include]).astype(np.uint32) * 65536
                          + np.maximum(a[include], b[include]).astype(np.uint32))
        edges.update((int(p) // 65536, int(p) % 65536) for p in pairs)
    return edges


def metrics(labels, row):
    y, x = np.where(labels == row['index'])
    local = labels[y.min():y.max()+1, x.min():x.max()+1] == row['index']
    components, count = nd.label(local)
    city_x, city_gy = row['city_game_xy']
    city_y = labels.shape[0] - 1 - city_gy
    component = components[city_y - y.min(), city_x - x.min()]
    eigen = np.linalg.eigvalsh(np.cov([x, y]))
    padded = np.pad(local, 1).astype(np.int8)
    perimeter = int(np.abs(np.diff(padded, axis=0)).sum() + np.abs(np.diff(padded, axis=1)).sum())
    return dict(tiles=int(len(x)), components_4connected=count,
                town_component_tiles=int((components == component).sum()),
                bbox_image_xy=[int(x.min()), int(y.min()), int(x.max()), int(y.max())],
                axis_ratio=float(np.sqrt(eigen[-1]/eigen[0])),
                perimeter_grid_edges=perimeter,
                maximum_inscribed_diameter_tiles=float(2*nd.distance_transform_edt(padded).max()))


def verify(root, delivery):
    baseline = read_json(HERE / 'inputs/baseline.json')
    require(baseline['commit'] == BASELINE, 'Exact cd25 baseline required')
    checks = {}
    def check(name, value):
        require(value, name)
        checks[name] = True
    for path, expected in list(baseline['metadata'].items()) + [
            ('data/' + p, v) for p, v in baseline['native_data'].items()]:
        raw = (root / path).read_bytes()
        require(not raw.startswith(b'version https://git-lfs.github.com/spec/v1'), 'Pointer baseline: ' + path)
        require(len(raw) == expected['bytes'] and digest(raw) == expected['sha256'], 'Baseline identity: ' + path)
    check('pinned_391_native_inputs_and_metadata_exact', len(baseline['native_data']) == 391)
    receipt = read_json(delivery / 'CANDIDATE.json')
    check('receipt_is_held_review_on_exact_baseline', receipt['baseline_commit'] == baseline['commit']
          and receipt['promotable'] is False and receipt['native_runtime_tested'] is False
          and receipt['kind'] == 'optional_review_only')
    check('receipt_native_and_metadata_scope_explicit', receipt['changed_native_paths'] == ['data/world/maps/base/map_regions.tga']
          and receipt['changed_metadata_paths'] == ['map_regions.native.png', 'CURRENT-REGION-CROSSWALK.json']
          and receipt['changed_region_ids'] == ['Eregli_Province', 'Bithynium_Province'])
    expected_files = {'candidate/map_regions.tga', 'candidate/map_regions.native.png',
                      'candidate/CURRENT-REGION-CROSSWALK.json', 'changes.json', 'protected-mask.png'}
    check('candidate_receipt_inventory_complete', set(receipt['files']) == expected_files)
    for path, item in receipt['files'].items():
        require(len((delivery/path).read_bytes()) == item['bytes']
                and digest((delivery/path).read_bytes()) == item['sha256'], 'Candidate receipt identity: ' + path)
    check('all_delivered_payload_hashes_match', True)
    check('captured_input_bindings_match', all(digest((HERE/p).read_bytes()) == h for p, h in receipt['source_inputs'].items())
          and set(receipt['source_inputs']) == {'inputs/baseline.json', 'inputs/pleiades-anchors.json'})
    native = (delivery/'candidate/map_regions.tga').read_bytes()
    check('native_uncompressed_type2_24bit_exact_frame', len(native) == 24969644 and native[2] == 2
          and native[16] == 24 and int.from_bytes(native[12:14], 'little') == 4080
          and int.from_bytes(native[14:16], 'little') == 2040)
    original_native = (root/'data/world/maps/base/map_regions.tga').read_bytes()
    check('only_192_raw_native_color_bytes_change_header_and_footer_exact',
          len(original_native) == len(native)
          and sum(a != b for a,b in zip(original_native,native)) == 192
          and native[:18] == original_native[:18]
          and native[18+4080*2040*3:] == original_native[18+4080*2040*3:])
    before = np.asarray(Image.open(root/'data/world/maps/base/map_regions.tga').convert('RGB'))
    after = np.asarray(Image.open(delivery/'candidate/map_regions.tga').convert('RGB'))
    check('native_png_exact', np.array_equal(after, np.asarray(Image.open(delivery/'candidate/map_regions.native.png').convert('RGB'))))
    original_rows = read_json(root/'CURRENT-REGION-CROSSWALK.json')
    rows = read_json(delivery/'candidate/CURRENT-REGION-CROSSWALK.json')
    definitions = (root/'data/world/maps/base/descr_regions.txt').read_text(encoding='utf-8-sig')
    lines = [t for line in definitions.splitlines() if (t:=line.split(';',1)[0].strip()) and not t.lower().startswith('legion:')]
    parsed = [(lines[i], lines[i+1], list(map(int, lines[i+4].split())))
              for i in range(len(lines)-8) if re.fullmatch(r'\d{1,3}\s+\d{1,3}\s+\d{1,3}', lines[i+4])
              and lines[i+8].startswith('religions')]
    check('all_1874_definition_names_settlements_colors_complete', len(rows) == len(parsed) == 1874
          and parsed == [(r['region'], r['settlement'], r['rgb']) for r in rows])
    changed = np.any(before != after, axis=2)
    yy, xx = np.where(changed)
    count = int(changed.sum())
    ledger = read_json(delivery/'changes.json')
    require(len(ledger['pixels']) == count > 0, 'Delta count')
    observed = {(int(x), int(y)) for y,x in zip(yy,xx)}
    declared = {tuple(r['image_xy']) for r in ledger['pixels']}
    check('full_native_diff_equals_64_unique_ledger_pixels', count == 64 == ledger['changed_pixels']
          and observed == declared and len(declared) == len(ledger['pixels'])
          and ledger['baseline_commit'] == baseline['commit'])
    check('all_changes_only_source_to_existing_target_color', np.all(before[changed] == [89,189,101])
          and np.all(after[changed] == [222,122,27]))
    expected_rows = copy.deepcopy(original_rows)
    for r in expected_rows:
        if r['index'] == 347: r['candidate_tiles'] -= count
        if r['index'] == 756: r['candidate_tiles'] += count
    check('only_two_crosswalk_area_values_changed_all_contract_fields_retained', rows == expected_rows)
    source_labels = native_labels(before, original_rows)
    labels = native_labels(after, rows)
    filled_counts = np.bincount(labels.ravel(), minlength=1875)
    check('every_region_area_agrees_including_inactive_and_wasteland', all(int(filled_counts[r['index']]) == r['candidate_tiles'] for r in rows))
    check('ids_active_regions_and_1844_town_625_port_marker_arrays_unchanged',
          set(np.unique(labels)) == set(np.unique(source_labels))
          and np.array_equal(np.all(before == 0, axis=2), np.all(after == 0, axis=2))
          and np.array_equal(np.all(before == 255, axis=2), np.all(after == 255, axis=2))
          and int(np.all(after == 0, axis=2).sum()) == 1844 and int(np.all(after == 255, axis=2).sum()) == 625)
    # Construct protections independently from baseline native bytes and compare the artifact.
    marker = np.all(before == 0, axis=2) | np.all(before == 255, axis=2)
    f = np.asarray(Image.open(root/'data/world/maps/base/map_features.tga').convert('RGB'))
    barrier = np.asarray(Image.open(root/'validation/world-redraw-v3/physical-barrier-mask.png').convert('L')) != 0
    protection = (nd.binary_dilation(marker, structure=np.ones((3,3)))
                  | nd.binary_dilation(np.any(f != 0, axis=2), structure=np.ones((3,3)))
                  | nd.binary_dilation(source_labels == 0, structure=np.ones((5,5))) | barrier)
    check('protected_mask_artifact_reconstructed', np.array_equal(protection, np.asarray(Image.open(delivery/'protected-mask.png')) != 0)
          and int(protection.sum()) == receipt['protected_tiles'])
    check('all_marker_rings_features_river_rings_coast_rings_and_barriers_exact', not np.any(changed & protection))
    # Geographic capture supplies a core, never a frontier. Independently reproduce its grid position.
    gazetteer = read_json(HERE/'inputs/pleiades-anchors.json')
    site = next(r for r in gazetteer['places'] if r['id'] == '844879')
    projection = read_json(root/'regional-maps/world-redraw-review/projection.json')
    project = Proj(projection['proj_string'])
    px, py = project(float(site['reprLong']), float(site['reprLat']))
    edge_x, edge_y = projection['projected_top_left_edge']; step = projection['metres_per_projected_pixel']
    ax, ay = (px-edge_x)/step-.5, (edge_y-py)/step-.5
    check('core_projects_from_captured_scholarly_coordinates', np.allclose(ledger['geographic_core_image_xy'], [ax,ay], atol=1e-10, rtol=0))
    xg, yg = np.meshgrid(np.arange(before.shape[1]), np.arange(before.shape[0]))
    vx, vy = 3429-ax, 804-ay
    t = np.clip(((xg-ax)*vx+(yg-ay)*vy)/(vx*vx+vy*vy),0,1)
    distance = np.hypot(xg-ax-t*vx, yg-ay-t*vy)
    scope = (xg>=3414)&(xg<3432)&(yg>=796)&(yg<812)
    policy = (distance <= 3) & scope & (source_labels == 347) & ~protection
    check('independent_buffer_policy_exactly_matches_native_diff', np.array_equal(policy, changed)
          and ledger['radius_tiles'] == 3 and ledger['image_scope_half_open'] == [3414,796,3432,812])
    core_x, core_y = int(np.floor(ax+.5)), int(np.floor(ay+.5))
    check('documented_core_gains_its_existing_region_without_moving_town', source_labels[core_y,core_x] == 347
          and labels[core_y,core_x] == 756 and original_rows[755]['city_game_xy'] == rows[755]['city_game_xy'] == [3429,1235])
    bbox = list(map(float, site['bbox'].split(',')))
    samples=[]
    for lon in np.linspace(bbox[0],bbox[2],9):
        for lat in np.linspace(bbox[1],bbox[3],3):
            px,py=project(lon,lat); x=int(np.floor((px-edge_x)/step)); y=int(np.floor((edge_y-py)/step));samples.append(int(labels[y,x]))
    check('full_captured_site_extent_samples_in_bithynium', set(samples) == {756})
    before_metrics={}; after_metrics={}
    for index in (347,756):
        row=next(r for r in rows if r['index']==index)
        before_metrics[row['region']]=metrics(source_labels,row)
        after_metrics[row['region']]=metrics(labels,row)
    check('both_changed_regions_remain_single_town_connected_components',
          all(v['components_4connected']==1 and v['town_component_tiles']==v['tiles'] for v in after_metrics.values()))
    comps,_=nd.label(labels==347)
    check('protected_eregli_town_port_same_region_route_retained', comps[871,3487]>0 and comps[871,3487]==comps[790,3417])
    edges_before,edges_after=adjacency(source_labels),adjacency(labels)
    additions=sorted(edges_after-edges_before); removals=sorted(edges_before-edges_after)
    check('no_region_adjacency_added_or_lost', not additions and not removals)
    strat=(root/'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt').read_text(encoding='utf-8-sig')
    owners=re.findall(r'(?m)^\s*region\s+(\w+)\s*$',strat)
    check('all_547_assignments_retained_existing_ids_only', len(owners)==len(set(owners))==547
          and set(owners)=={r['region'] for r in rows if r['owner']})
    restored=after.copy()
    for pixel in ledger['pixels']:
        x,y=pixel['image_xy']
        require(before[y,x].tolist()==pixel['before_RGB'] and after[y,x].tolist()==pixel['after_RGB'], 'Ledger color mismatch')
        restored[y,x]=pixel['before_RGB']
    buf=io.BytesIO();Image.fromarray(restored).save(buf,format='TGA',compression=None)
    check('exact_native_reverse_to_qualified_baseline_bytes', buf.getvalue()==(root/'data/world/maps/base/map_regions.tga').read_bytes())
    restored_rows=copy.deepcopy(rows)
    for r in restored_rows:
        if r['index']==347:r['candidate_tiles']+=count
        if r['index']==756:r['candidate_tiles']-=count
    check('crosswalk_reversal_exact_and_390_other_native_files_bound', restored_rows==original_rows and len(baseline['native_data'])-1==390)
    restored_bytes=(delivery/'candidate/CURRENT-REGION-CROSSWALK.json').read_bytes()
    for name,after_count,before_count in [('Eregli_Province',1997,2061),('Bithynium_Province',141,77)]:
        pattern=(rb'("region": "'+name.encode('ascii')+rb'"[\s\S]*?"candidate_tiles": )'
                 +str(after_count).encode('ascii')+rb'\b')
        restored_bytes,hits=re.subn(pattern,lambda m:m[1]+str(before_count).encode('ascii'),restored_bytes)
        require(hits==1,'One exact crosswalk rollback token required')
    check('crosswalk_rollback_restores_exact_current_UTF8_CRLF_bytes',
          restored_bytes==(root/'CURRENT-REGION-CROSSWALK.json').read_bytes())
    return dict(status='PASS', qualification='offline_source_candidate_only', checks=checks,
                baseline_commit=baseline['commit'], candidate_native_sha256=digest(native),
                changed_pixels=count, before=before_metrics, after=after_metrics,
                adjacency_added=additions, adjacency_removed=removals,
                physical_and_ownership_data_unchanged=True, native_compilation_tested=False,
                editor_render_tested=False, native_gameplay_tested=False,
                inherited_core_marker_offset_tiles=ledger['geographic_core_marker_offset_tiles'],
                source_site_extent_checked_samples=len(samples),
                holds=receipt['larger_holds'])


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root',required=True,type=Path)
    p.add_argument('--delivery',required=True,type=Path)
    a=p.parse_args()
    print(json.dumps(verify(a.baseline_root.resolve(),a.delivery.resolve()),indent=2))
