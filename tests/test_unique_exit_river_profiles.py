"""Reject ambiguous geometry; quantify centres without calling it game flow."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from audit_unique_exit_river_profiles import source_path,profile


class UniqueExitRiverProfileTests(unittest.TestCase):
    def feature(self):
        a=np.zeros((3,5,3),dtype='uint8');a[1,1]=255;a[1,2:4]=[0,0,255];return a

    def water(self):
        water=np.zeros((3,5),dtype=bool);water[1,4]=True;return water

    def test_source_path_and_centre_step(self):
        path=source_path(self.feature(),[1,1],self.water());self.assertEqual(path,[(1,1),(2,1),(3,1)])
        a=np.ones((7,11));a[3,3],a[3,5],a[3,7]=10,12,8
        r=profile(a,path);self.assertEqual(r['maximum_positive_centre_step'],2)
        self.assertEqual(r['total_positive_centre_rise'],2)
        self.assertEqual(r['positive_centre_step_count'],1)
        self.assertEqual(r['largest_step_from_region_xy'],[1,1])

    def test_off_path_branch_excluded_but_ambiguous_exit_rejected(self):
        a=self.feature();a[0,2]=[0,0,255]
        self.assertEqual(source_path(a,[1,1],self.water()),[(1,1),(2,1),(3,1)])
        water=self.water();water[0,1]=True
        with self.assertRaises(ValueError):source_path(a,[1,1],water)
        a=self.feature();a[1,3]=255
        with self.assertRaises(ValueError):source_path(a,[1,1],self.water())

    def test_cycle_rejected_even_with_a_water_adjacent_exit(self):
        a=np.zeros((5,6,3),dtype='uint8');a[2,1]=255
        for x,y in [(2,2),(3,2),(3,1),(4,1),(4,2)]:a[y,x]=[0,0,255]
        water=np.zeros((5,6),dtype=bool);water[2,5]=True
        with self.assertRaisesRegex(ValueError,'not a tree'):source_path(a,[1,2],water)

    def test_bad_anchor_and_nonfinite_heights_rejected(self):
        with self.assertRaises(ValueError):source_path(self.feature(),[0,0],self.water())
        a=np.full((7,11),np.nan)
        with self.assertRaises(ValueError):profile(a,[(1,1),(2,1)])

    def test_descending_profile_has_no_positive_rise(self):
        a=np.ones((7,11));a[3,3],a[3,5],a[3,7]=10,9,8
        self.assertEqual(profile(a,[(1,1),(2,1),(3,1)])['maximum_positive_centre_step'],0)


if __name__=='__main__':unittest.main()
