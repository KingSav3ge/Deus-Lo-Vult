"""Analytical polygon guards and exact frozen legacy-mask replay; no plotting."""
import ast
import hashlib
import json
from pathlib import Path
import unittest
import numpy as np
from geo import polygon_mask, ll_for_nodes, in_bbox

HERE = Path(__file__).resolve().parent
SQUARE = [[0,0],[4,0],[4,4],[0,4],[0,0]]


class PolygonPortabilityTests(unittest.TestCase):
    def test_core_has_no_plotting_imports(self):
        for name in ['geo.py','benchmark.py','verify_evidence.py','independent_review.py']:
            for node in ast.walk(ast.parse((HERE/name).read_text(encoding='utf-8'))):
                if isinstance(node,ast.Import):
                    self.assertFalse(any(n.name.split('.')[0]=='matplotlib' for n in node.names),name)
                elif isinstance(node,ast.ImportFrom):
                    self.assertNotEqual((node.module or '').split('.')[0],'matplotlib',name)

    def test_legacy_tiny_margin_preserves_both_windings(self):
        points=np.array([[0,0],[2,0],[4,2],[2,4],[0,2],[2,2],
                         [-1e-13,2],[-1e-12,2],[1e-13,2],[1e-12,2],[-4e-13,-4e-13]])
        for ring,expected in [(SQUARE,[1,1,1,1,1,1,1,0,1,1,1]),
                              (SQUARE[::-1],[0,0,0,0,0,1,0,0,0,1,0])]:
            np.testing.assert_array_equal(polygon_mask({'type':'Polygon','coordinates':[ring]},points),expected)

    def test_hole_subtraction_retains_legacy_directed_margin(self):
        hole=[[1,1],[3,1],[3,3],[1,3],[1,1]]
        points=np.array([[.5,.5],[2,2],[1,2],[.99,2],[1.01,2]])
        for h,expected in [(hole,[1,0,0,1,0]),(hole[::-1],[1,0,1,1,0])]:
            np.testing.assert_array_equal(polygon_mask({'type':'Polygon','coordinates':[SQUARE,h]},points),expected)

    def test_implicit_closure_and_duplicate_vertices(self):
        points=np.array([[2,2],[5,2],[0,2]])
        a=polygon_mask({'type':'Polygon','coordinates':[SQUARE]},points)
        for ring in [SQUARE[:-1],SQUARE[:2]+[SQUARE[1]]+SQUARE[2:]]:
            np.testing.assert_array_equal(polygon_mask({'type':'Polygon','coordinates':[ring]},points),a)

    def test_concavity_and_disjoint_polygon_union(self):
        elbow=[[0,0],[3,0],[3,1],[1,1],[1,3],[0,3],[0,0]]
        second=[[6,0],[7,0],[7,1],[6,1],[6,0]]
        points=np.array([[.5,2],[2,.5],[2,2],[5,.5],[6.5,.5]])
        np.testing.assert_array_equal(polygon_mask({'type':'MultiPolygon','coordinates':[[elbow],[second]]},points),[1,1,0,0,1])

    def test_empty_points_and_invalid_inputs(self):
        self.assertEqual(polygon_mask({'type':'Polygon','coordinates':[SQUARE]},np.empty((0,2))).shape,(0,))
        for geometry,points in [({'type':'LineString','coordinates':SQUARE},np.zeros((1,2))),
                                ({'type':'Polygon','coordinates':[SQUARE]},np.array([[np.nan,2]])),
                                ({'type':'Polygon','coordinates':[[[0,0],[1,0],[0,0]]]},np.zeros((1,2)))]:
            with self.assertRaises(ValueError):polygon_mask(geometry,points)

    def test_actual_43215_halo_and_25043_in_bbox_masks_exact(self):
        file=HERE/'portability-v1/LEGACY-POLYGON-MASKS.json'
        self.assertEqual(hashlib.sha256(file.read_bytes()).hexdigest(),
                         'e0d65d982f2b2649fa4e3d9bd048c052162c6e8ac4f5cf0454b676e33e85b4e9')
        frozen=json.loads(file.read_text(encoding='utf-8'))
        self.assertEqual(frozen['source_commit'],'6c5ad00df2a915651604ab236ad3a82a287c9281')
        source=HERE/'inputs/ne50-lakes.geojson'
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(),frozen['NE50_lakes_sha256'])
        features=json.loads(source.read_text(encoding='utf-8'))['features']
        y,x=np.mgrid[1740:1955,7244:7445];lon,lat=ll_for_nodes(x,y)
        points=np.column_stack((lon.ravel(),lat.ravel()));valid=in_bbox(lon,lat).ravel()
        self.assertEqual(int(valid.sum()),25043)
        for row in frozen['features']:
            with self.subTest(lake=row['name']):
                actual=polygon_mask(features[row['feature_index']]['geometry'],points)
                packed=bytes.fromhex(row['halo_packbits_little_hex'])
                legacy=np.unpackbits(np.frombuffer(packed,dtype='u1'),bitorder='little')[:43215].astype(bool)
                self.assertEqual(actual.dtype,np.dtype(bool))
                np.testing.assert_array_equal(actual,legacy)
                np.testing.assert_array_equal(actual[valid],legacy[valid])
                self.assertEqual(int(np.count_nonzero(actual)),row['halo_true'])
                self.assertEqual(sum(bool(v) for v in actual[valid]),row['in_bbox_true'])
                self.assertLessEqual(row['in_bbox_true'],row['halo_true'])


if __name__=='__main__':unittest.main()
