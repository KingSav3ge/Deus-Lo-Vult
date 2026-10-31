"""Retain exact baseline at the sole supported excluded fine-source node."""
import numpy as np


def excluded_nodes_mask(box, exclusions):
    expected = [{'source_zoom': 7, 'world_pixel_xy': [18134, 11097],
        'native_positive_support_nodes': [[6278, 1228]],
        'replacement': 'retain-exact-qualified-published-baseline-native-height',
        'raw_tile_sha256': 'b43679dafae2861877ec81afb9eb50452863e5f86f23666d465e873711276965'}]
    if exclusions != expected:
        raise ValueError('This recipe supports only the reviewed one-node non-centre source exclusion')
    x1, y1, x2, y2 = box
    if not (0 <= x1 < x2 <= 8161 and 0 <= y1 < y2 <= 4081):
        raise ValueError('Exclusion window is outside the unchanged native physical grid')
    result = np.zeros((y2-y1, x2-x1), dtype=bool)
    if x1 <= 6278 < x2 and y1 <= 1228 < y2:
        result[1228-y1, 6278-x1] = True
    return result


def retain_exclusions(previous, new, box, exclusions):
    mask = excluded_nodes_mask(box, exclusions)
    previous, new = previous.copy(), new.copy()
    if previous.shape != mask.shape or new.shape != mask.shape:
        raise ValueError('Source exclusion and weight grids differ')
    previous[mask] = 0; new[mask] = 0
    return previous, new, mask
