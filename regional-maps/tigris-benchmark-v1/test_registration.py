"""Fault injections and analytical grid tests; not native candidate evidence."""
import copy
import unittest
from unittest.mock import patch
import numpy as np
from geo import (Copernicus,point_keys,validate_tags,polygon_mask,clip_segment,
                 clipped_segments,distances,stats)
from verify_evidence import compare_json


class GridTests(unittest.TestCase):
    def test_integer_point_has_no_half_pixel_shift(self):
        c,r,fx,fy=point_keys(np.array([43.]),np.array([36.]))
        self.assertEqual((int(c[0]),int(r[0]),float(fx[0]),float(fy[0])),(51600,64800,0.,0.))

    def test_cross_tile_bilinear_both_axes(self):
        class Plane(Copernicus):
            def tile(self,south,west):
                # Globally continuous analytical surface: 2*column+3*row.
                y,x=np.mgrid[:1200,:1200]
                return 2*(west*1200+x)+3*((89-south)*1200+y)
        dem=Plane('.')
        lon=np.array([43-0.25/1200,43+0.25/1200])
        lat=np.array([36+0.25/1200,36-0.25/1200])
        np.testing.assert_allclose(dem.sample(lon,lat),2*lon*1200+3*(90-lat)*1200,rtol=0,atol=1e-9)

    def test_shared_row_owned_by_northern_edge_of_southern_tile(self):
        dem=Copernicus('.')
        calls=[]
        def tile(s,w):calls.append((s,w));return np.zeros((1200,1200))
        dem.tile=tile
        dem.integer_points(np.array([51600]),np.array([64800]))
        self.assertEqual(calls,[(35,43)])

    def test_missing_tile_is_not_zero_ocean(self):
        with self.assertRaises(FileNotFoundError):Copernicus('/path/that/does/not/exist').sample(np.array([43.]),np.array([36.]))

    def test_area_and_nodata_metadata_are_rejected(self):
        tags={34735:(1,1,0,2,1025,0,1,2,2048,0,1,4326),339:(3,),33550:(1/1200,1/1200,0),33922:(0,0,0,43,36,0)}
        validate_tags(tags,(1200,1200),'F',35,43)
        wrong=dict(tags);wrong[34735]=(1,1,0,2,1025,0,1,1,2048,0,1,4326)
        with self.assertRaises(ValueError):validate_tags(wrong,(1200,1200),'F',35,43)
        wrong=dict(tags);wrong[42113]='-32767'
        with self.assertRaises(ValueError):validate_tags(wrong,(1200,1200),'F',35,43)

    def test_wrong_half_pixel_tiepoint_rejected(self):
        tags={34735:(1,1,0,2,1025,0,1,2,2048,0,1,4326),339:(3,),33550:(1/1200,1/1200,0),33922:(0,0,0,43-1/2400,36+1/2400,0)}
        with self.assertRaises(ValueError):validate_tags(tags,(1200,1200),'F',35,43)

    def test_polygon_holes_and_multipolygon_not_bbox(self):
        a={'type':'MultiPolygon','coordinates':[[[[0,0],[4,0],[4,4],[0,4],[0,0]],[[1,1],[3,1],[3,3],[1,3],[1,1]]],[[[6,0],[7,0],[7,1],[6,1],[6,0]]]]}
        np.testing.assert_array_equal(polygon_mask(a,np.array([[.5,.5],[2,2],[5,.5],[6.5,.5]])),[1,0,0,1])

    def test_disjoint_curves_are_not_joined(self):
        feature={'geometry':{'type':'MultiLineString','coordinates':[[[42,33],[42,34]],[[45,33],[45,34]]]}}
        seg=np.array(clipped_segments(feature))
        self.assertEqual(len(seg),2)
        self.assertGreater(distances(np.array([[43.5,33.5]]),seg)[0],1)

    def test_bbox_crossing_retained_and_outside_rejected(self):
        np.testing.assert_allclose(clip_segment([40,35],[47,35]),[[42,35],[45.5,35]])
        self.assertIsNone(clip_segment([40,30],[41,31]))

    def test_strict_counts_cannot_be_normalized(self):
        with self.assertRaises(ValueError):compare_json({'count':25043},{'count':25042})
        with self.assertRaises(ValueError):compare_json({'files':{'a/b':1}},{'files':{'a\\b':1}})
        with self.assertRaises(ValueError):compare_json({'candidate':False},{'candidate':True})

    def test_all_raw_samples_and_exclusion_strata_remain_in_report(self):
        from benchmark import terrain_strata
        a=np.array([10.,20.,30.,40.]);valid=np.ones(4,bool)
        water=np.array([1,0,0,0],bool);platform=np.array([0,1,0,0],bool);shore=np.array([0,0,1,0],bool)
        report,dry=terrain_strata(a,np.zeros(4),valid,water,platform,shore,np.zeros(4,bool),np.full(4,35.))
        self.assertEqual(report['all_in_bbox']['native_metres']['count'],4)
        self.assertEqual(report['dry_unprotected']['native_metres']['count'],1)
        self.assertEqual(report['native_water']['native_metres']['count'],1)


if __name__=='__main__':unittest.main()
