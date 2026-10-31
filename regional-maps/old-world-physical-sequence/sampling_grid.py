"""Preserve the original acquisition arithmetic without changing the map frame."""
import numpy as np
from pyproj import Proj

import sequence as s


def sampling_coordinates(spec,config):
    if spec.get('sampling_coordinate_arithmetic','cropped-origin')=='cropped-origin':
        return s.c.coordinates(config,spec['physical_node_box_half_open'])
    if spec['sampling_coordinate_arithmetic']!='original-pre-crop':
        raise ValueError('Unknown sampling arithmetic')
    original=spec['original_sampling_projection'];left=config['frame_crop']['image_columns_half_open'][0]
    resolution=config['metres_per_projected_pixel']
    ox,oy=original['projected_top_left_edge'];cx,cy=config['projected_top_left_edge']
    if (original['proj_string']!=config['proj_string']
            or original['metres_per_projected_pixel']!=resolution
            or ox+left*resolution!=cx or oy!=cy):
        raise ValueError('Original and cropped projection identities disagree')
    x1,y1,x2,y2=spec['physical_node_box_half_open']
    xx,yy=np.meshgrid(np.arange(x1,x2)+2*left,np.arange(y1,y2))
    return Proj(config['proj_string'])(ox+(xx/2)*resolution,oy-(yy/2)*resolution,inverse=True)
