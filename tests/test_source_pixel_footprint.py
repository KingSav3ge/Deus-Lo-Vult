"""Source influence counts every contributing node and excludes zero-weight edges."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from audit_source_pixel_footprint import pixel_influence
from replay_terrain_point import sample_point


class SourcePixelFootprintTests(unittest.TestCase):
    def test_centre_and_support_boundary(self):
        x=np.array([[9.,9.5,10.,10.5,11.]])
        actual=pixel_influence(x,np.full(x.shape,20.),10,20)
        np.testing.assert_array_equal(actual,[[0,.5,1,.5,0]])

    def test_two_axis_weight_and_no_region_centre_assumption(self):
        x=np.array([[10.5,10.5],[10.5,10.5]])
        y=np.array([[20.5,21.],[19.5,20.]])
        np.testing.assert_array_equal(pixel_influence(x,y,10,20),[[.25,0],[.25,.5]])

    def test_agrees_with_independent_scalar_corner_weights(self):
        r=sample_point(0,0,1,lambda x,y:(128,0,0))
        sx,sy=r['source_pixel_xy']
        for c in r['corners']:
            px,py=c['world_pixel_xy']
            self.assertEqual(float(pixel_influence(np.array([sx]),np.array([sy]),px,py)[0]),c['weight'])

    def test_invalid_shapes_and_nonfinite_rejected(self):
        a=np.zeros((2,2))
        for b in [a[:1],np.full((2,2),np.nan)]:
            with self.assertRaises(ValueError):pixel_influence(a,b,0,0)


if __name__=='__main__':unittest.main()
