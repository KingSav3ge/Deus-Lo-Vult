"""Read-only diagnostics of land edges between changed and unchanged HGT nodes.

No numerical threshold here certifies a natural or historical seam as acceptable.
The CLI labels the legacy northwest diagnostic coordinates and can also emit
southwest raw HGT coordinates for the same endpoints.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct

import numpy as np


def seam_metrics(before, after):
    if before.shape != after.shape or before.ndim != 2:
        raise ValueError('Height grids must have the same two-dimensional shape')
    if not np.isfinite(before).all() or not np.isfinite(after).all():
        raise ValueError('Nonfinite heights cannot be assessed')
    if not np.array_equal(before > 0, after > 0):
        raise ValueError('Land/water classification changed; review geography first')
    changed = before != after
    old_edges, new_edges, largest = [], [], []
    for a, b in [((slice(None), slice(None, -1)), (slice(None), slice(1, None))),
                 ((slice(None, -1), slice(None)), (slice(1, None), slice(None)))]:
        edge = (changed[a] != changed[b]) & (before[a] > 0) & (before[b] > 0)
        old_values = np.abs(before[a].astype('float64') - before[b])[edge]
        new_values = np.abs(after[a].astype('float64') - after[b])[edge]
        old_edges.append(old_values)
        new_edges.append(new_values)
        if len(old_values):
            yy, xx = np.nonzero(edge)
            increase = new_values - old_values
            indices = np.argsort(increase, kind='stable')[-10:][::-1]
            horizontal = a[1].stop == -1
            for i in indices:
                x, y = int(xx[i]), int(yy[i])
                ex, ey = x + int(horizontal), y + int(not horizontal)
                largest.append({'start_node_xy': [x, y], 'end_node_xy': [ex, ey],
                                'before_heights': [float(before[y,x]), float(before[ey,ex])],
                                'after_heights': [float(after[y,x]), float(after[ey,ex])],
                                'increase_in_absolute_step': float(increase[i])})
    old, new = np.concatenate(old_edges), np.concatenate(new_edges)
    def describe(values):
        return {'mean': float(values.mean()), 'p95': float(np.percentile(values, 95)),
                'maximum': float(values.max())} if len(values) else None
    return {'land_change_boundary_edges': len(old),
            'largest_step_increases': sorted(largest, key=lambda r: -r['increase_in_absolute_step'])[:10], 'before_absolute_step': describe(old),
            'after_absolute_step': describe(new),
            'maximum_increase_in_absolute_step': float((new-old).max()) if len(old) else None,
            'maximum_decrease_in_absolute_step': float((old-new).max()) if len(old) else None,
            'notice': 'HGT encoded-height units. Only edges with one changed and one unchanged '
                      'land node are counted; coast/water edges and changed-interior edges are excluded. '
                      'These diagnostics do not certify visual seams, terrain accuracy or gameplay.'}


def open_hgt(path):
    with path.open('rb') as stream:
        width, height = struct.unpack('<II', stream.read(8))
    if not width or not height or path.stat().st_size != 8 + 4*width*height:
        raise ValueError('Invalid HGT dimensions/length')
    return np.memmap(path, mode='r', dtype='<f4', offset=8, shape=(height, width))[::-1]


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--before', type=Path, required=True)
    p.add_argument('--after', type=Path, required=True)
    p.add_argument('--include-raw-sw-endpoints', action='store_true',
                   help='Also emit start_node_raw_sw_xy and end_node_raw_sw_xy '
                        'with y increasing north from the stored southwest row.')
    args = p.parse_args()
    before = open_hgt(args.before)
    result = seam_metrics(before, open_hgt(args.after))
    result['inputs'] = {}
    for label, path in [('before', args.before), ('after', args.after)]:
        with path.open('rb') as stream:
            result['inputs'][label] = {'bytes': path.stat().st_size,
                                      'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}
    result['native_tested'] = False
    height, width = before.shape
    frames = {
        'grid_size_nodes_xy': [width, height],
        'index_base': 0,
        'legacy_node_xy': {
            'fields': ['start_node_xy', 'end_node_xy'],
            'origin': 'northwest', 'axes_xy': ['east', 'south'],
        },
    }
    if args.include_raw_sw_endpoints:
        frames['raw_sw_node_xy'] = {
            'fields': ['start_node_raw_sw_xy', 'end_node_raw_sw_xy'],
            'origin': 'southwest', 'axes_xy': ['east', 'north'],
        }
        for edge in result['largest_step_increases']:
            for endpoint in ('start', 'end'):
                x, y = edge[f'{endpoint}_node_xy']
                edge[f'{endpoint}_node_raw_sw_xy'] = [x, height - 1 - y]
    result['endpoint_coordinate_frames'] = frames
    print(json.dumps(result, indent=2))
