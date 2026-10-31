"""Explicit source exclusion; never a general terrain smoothing classifier."""
import numpy as np


def flagged_pixel_evidence(rgb, xy, expected, minimum_jump, maximum_neighbour_range):
    x, y = xy
    if (rgb.shape != (256, 256, 3) or not (0 < x < 255 and 0 < y < 255)
            or tuple(map(int, rgb[y, x])) != tuple(expected)):
        raise ValueError('Flagged source pixel identity differs')
    patch = rgb[y-1:y+2, x-1:x+2].astype('float64')
    heights = patch[..., 0]*256+patch[..., 1]+patch[..., 2]/256-32768
    neighbours = np.delete(heights.ravel(), 4)
    if (heights[1, 1]-neighbours.max() < minimum_jump
            or np.ptp(neighbours) > maximum_neighbour_range):
        raise ValueError('Pinned isolated-pixel evidence no longer holds; do not smooth terrain')
    return {'raw_pixel_height_metres': float(heights[1, 1]),
            'raw_three_by_three_metres': heights.tolist(),
            'eight_neighbour_minimum_metres': float(neighbours.min()),
            'eight_neighbour_maximum_metres': float(neighbours.max()),
            'interpretation': 'Evidence for one explicit source-data hold, not a claim about provider cause or surveyed ground.'}
