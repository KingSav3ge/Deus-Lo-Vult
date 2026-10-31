import importlib.util
import json
from pathlib import Path
import sys
import unittest

import numpy as np

folder=Path(__file__).resolve().parents[1];sys.path.insert(0,str(folder))
spec=importlib.util.spec_from_file_location('sampling_grid_test',folder/'sampling_grid.py')
g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)


class SamplingGridTests(unittest.TestCase):
    def setUp(self):
        self.config={'proj_string':'+proj=robin +lon_0=-60 +R=6371008.8 +units=m +over',
            'projected_top_left_edge':[4.,20.],'metres_per_projected_pixel':2.,
            'frame_crop':{'image_columns_half_open':[2,6]}}
        self.spec={'sampling_coordinate_arithmetic':'original-pre-crop','physical_node_box_half_open':[0,0,4,4],
            'original_sampling_projection':{'proj_string':self.config['proj_string'],
                'projected_top_left_edge':[0.,20.],'metres_per_projected_pixel':2.}}

    def test_original_indices_and_edge_give_exact_same_physical_grid(self):
        actual=g.sampling_coordinates(self.spec,self.config)
        expected=g.s.c.coordinates(self.config,self.spec['physical_node_box_half_open'])
        self.assertTrue(all(np.array_equal(a,b) for a,b in zip(actual,expected)))

    def test_wrong_original_crop_identity_is_rejected_without_tolerance(self):
        self.spec['original_sampling_projection']['projected_top_left_edge'][0]=1e-6
        with self.assertRaisesRegex(ValueError,'identities disagree'):
            g.sampling_coordinates(self.spec,self.config)

    def test_legacy_specs_keep_their_existing_coordinate_arithmetic(self):
        self.spec.pop('sampling_coordinate_arithmetic')
        actual=g.sampling_coordinates(self.spec,self.config)
        expected=g.s.c.coordinates(self.config,self.spec['physical_node_box_half_open'])
        self.assertTrue(all(np.array_equal(a,b) for a,b in zip(actual,expected)))


if __name__=='__main__':unittest.main()
