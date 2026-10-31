"""Diagnose held-out errors over ALL changed nodes, including transition aprons."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import numpy as np


def outliers(before, after, reference, origin=(0, 0)):
    if before.shape != after.shape or before.shape != reference.shape or before.ndim != 2:
        raise ValueError('Before, after and reference grids must share a 2D shape')
    if not all(np.isfinite(a).all() for a in (before, after, reference)):
        raise ValueError('Nonfinite reference or heights')
    changed = before != after
    yy, xx = np.nonzero(changed)
    old = np.abs(before[changed].astype('float64') - reference[changed])
    new = np.abs(after[changed].astype('float64') - reference[changed])
    worst = []
    for i in np.argsort(new-old, kind='stable')[-10:][::-1]:
        y, x = int(yy[i]), int(xx[i])
        worst.append({'node_xy': [x+origin[0], y+origin[1]], 'before': float(before[y,x]),
                      'after': float(after[y,x]), 'reference': float(reference[y,x]),
                      'absolute_error_increase': float(new[i]-old[i])})
    return {'changed_nodes': len(xx), 'nodes_with_larger_absolute_error': int((new > old).sum()),
            'before_mean_absolute_error': float(old.mean()) if len(old) else None,
            'after_mean_absolute_error': float(new.mean()) if len(new) else None,
            'before_maximum_absolute_error': float(old.max()) if len(old) else None,
            'after_maximum_absolute_error': float(new.max()) if len(new) else None,
            'largest_error_increases': worst,
            'scope': 'All encoded-height changes, including transition aprons. Same-provider held-out '
                     'reference only; diagnostic does not prescribe edits or certify surveyed accuracy.'}


def decode(rgb, low, high):
    land = np.all(rgb == rgb[..., :1], axis=2) & (rgb[..., 0] > 0)
    return np.where(land, rgb[..., 0].astype('float64')*(high/255),
                    low*(255-rgb[..., 2].astype('float64'))/255).astype('float32')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--delta', type=Path, required=True)
    p.add_argument('--reference', type=Path, required=True)
    p.add_argument('--terrain', type=Path, required=True)
    args = p.parse_args()
    terrain = args.terrain.read_text(encoding='utf-8-sig')
    low = float(re.search(r'min_sea_height\s+(-?[\d.]+)', terrain)[1])
    high = float(re.search(r'max_land_height\s+(-?[\d.]+)', terrain)[1])
    with np.load(args.delta, allow_pickle=False) as delta, np.load(args.reference, allow_pickle=False) as ref:
        if not np.array_equal(delta['box'], ref['box']):
            raise ValueError('Reference/delta node boxes differ')
        result = outliers(decode(delta['height_before'], low, high),
                          decode(delta['height_after'], low, high), ref['z8'], delta['box'][:2].tolist())
    result['inputs'] = {}
    for label, path in [('delta', args.delta), ('reference', args.reference), ('terrain', args.terrain)]:
        with path.open('rb') as stream:
            result['inputs'][label] = {'bytes': path.stat().st_size,
                                      'sha256': hashlib.file_digest(stream, 'sha256').hexdigest()}
    result['native_tested'] = False
    print(json.dumps(result, indent=2))
