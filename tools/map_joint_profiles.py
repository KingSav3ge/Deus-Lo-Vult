"""Explicit joint town/harbor claims; no water or implicit level selection."""
import numpy as np


def land_stencil(land, tile):
    if len(tile) != 2 or any(type(v) is not int for v in tile):
        raise ValueError('Profile tile must contain two integer coordinates')
    x, y = tile
    if not (0 <= 2*x and 2*x+2 < land.shape[1] and 0 <= 2*y and 2*y+2 < land.shape[0]):
        raise ValueError('Profile tile is outside the physical frame')
    if not land[2*y+1, 2*x+1]:
        raise ValueError('Profile centre is water')
    return {(xx, yy) for yy in range(2*y, 2*y+3)
            for xx in range(2*x, 2*x+3) if land[yy, xx]}


def apply_joint_profiles(planted, land, city_records, joint_profiles):
    if planted.shape != land.shape or land.dtype != np.bool_:
        raise ValueError('Invalid joint profile field or sign mask')
    if not np.isfinite(planted).all() or np.any(planted == 0) or not np.array_equal(planted > 0, land):
        raise ValueError('Joint profile input sign/finite contract differs')
    cities = {r['id']: r for r in city_records}
    if len(cities) != len(city_records):
        raise ValueError('Duplicate city identity')
    claims = {}
    for r in city_records:
        for node in land_stencil(land, r['target_tile_image_xy']):
            level = r['retained_or_reviewed_level_metres']
            if node in claims and claims[node] != level:
                raise ValueError('Conflicting city levels')
            claims[node] = level
    result = planted.copy()
    evidence = []
    seen = set()
    for profile in joint_profiles:
        sid = profile['id']
        if sid in seen or sid not in cities:
            raise ValueError('Duplicate or inactive joint profile')
        seen.add(sid)
        r = cities[sid]
        level = r['retained_or_reviewed_level_metres']
        if profile['level_metres'] != level or profile['city_tile_image_xy'] != r['target_tile_image_xy']:
            raise ValueError('Joint level/city does not match the reviewed source-supported city')
        if not profile.get('review_reason'):
            raise ValueError('Joint profile needs explicit review provenance')
        city = land_stencil(land, profile['city_tile_image_xy'])
        port = land_stencil(land, profile['port_tile_image_xy'])
        if not city & port:
            raise ValueError('Joint city/port stencils do not share physical nodes')
        nodes = city | port
        if len(nodes) != profile['expected_land_nodes'] or len(city & port) != profile['expected_shared_nodes']:
            raise ValueError('Joint land/shared node count differs')
        deltas = []
        for x, y in sorted(nodes):
            if (x, y) in claims and claims[x, y] != level:
                raise ValueError('Joint harbor conflicts with another city platform')
            claims[x, y] = level
            deltas.append({'node_image_xy': [x, y], 'before_metres': float(result[y, x]),
                           'after_metres': level})
            result[y, x] = level
        evidence.append({'id': sid, 'level_metres': level, 'land_nodes': len(nodes),
                         'shared_nodes': len(city & port), 'nodes': deltas,
                         'review_reason': profile['review_reason']})
    if not np.array_equal(result[~land], planted[~land]):
        raise ValueError('Joint profile changed water')
    return result, evidence
