"""Analytical geometry, receipt and Windows text-policy regressions.

Synthetic rejection/geometry cases do not certify native navigation or history.
"""
import ast
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np
import area_support as geo
import verify_area

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class AreaGuards(unittest.TestCase):
    def test_segment_crossing_and_parallel_policy(self):
        self.assertTrue(np.array_equal(geo.segment_intersection([0,0],[2,0],[1,-1],[1,1]),[1,0]))
        self.assertIsNone(geo.segment_intersection([0,0],[2,0],[0,1],[2,1]))
        self.assertIsNone(geo.segment_intersection([0,0],[2,0],[3,-1],[3,1]))
        self.assertIsNone(geo.segment_intersection([0,0],[2,0],[1,0],[3,0]))

    def test_clip_does_not_discard_segment_entering_from_outside(self):
        self.assertTrue(np.array_equal(geo.clip_segment([-2,1],[4,1],(0,0,2,2)),[[0,1],[2,1]]))
        self.assertIsNone(geo.clip_segment([-2,-1],[4,-1],(0,0,2,2)))

    def test_real_anchor_roundtrip_uses_cell_centres(self):
        xy=geo.region_xy([31.5858565],[40.7561925])[0]
        lon,lat=geo.ll_for_nodes(2*xy[0]+1,2*xy[1]+1)
        self.assertAlmostEqual(lon,31.5858565,places=10);self.assertAlmostEqual(lat,40.7561925,places=10)
        self.assertTrue(np.allclose(xy,[3420.3299404471427,804.0259417539678],atol=1e-10,rtol=0))

    def test_owned_text_reads_explicitly_declare_UTF8(self):
        for n in ['build_candidate.py','verify_candidate.py','audit_area.py','area_dependencies.py','verify_area.py','audit_region_routes.py']:
            tree=ast.parse((HERE/n).read_text(encoding='utf-8'))
            for node in ast.walk(tree):
                if isinstance(node,ast.Call) and isinstance(node.func,ast.Attribute) and node.func.attr in ('read_text','write_text'):
                    encoding=next((k.value for k in node.keywords if k.arg=='encoding'),None)
                    self.assertIsInstance(encoding,ast.Constant,n)
                    self.assertIn(encoding.value,('utf-8','utf-8-sig'),n)

    def test_actual_supplied_area_consumer_with_cp1252_default(self):
        native_read=Path.read_text;implicit=[]
        def cp1252_read(path,*args,**kwargs):
            if not args and kwargs.get('encoding') is None:
                implicit.append(str(path));kwargs['encoding']='cp1252'
            return native_read(path,*args,**kwargs)
        with mock.patch.object(Path,'read_text',cp1252_read):
            result=verify_area.verify(ROOT,HERE/'area-measured')
        self.assertEqual(implicit,[]);self.assertEqual(result['status'],'PASS')

    def test_area_receipt_does_not_accept_backslash_keys(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=Path(temp)/'copy';shutil.copytree(HERE/'area-measured',dst)
            r=json.loads((dst/'AREA-RECEIPT.json').read_text(encoding='utf-8'))
            first=next(iter(r['files']));r['files']['nested\\'+first]=r['files'].pop(first)
            (dst/'AREA-RECEIPT.json').write_text(json.dumps(r),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'complete_POSIX_twelve_file_inventory'):
                verify_area.verify(ROOT,dst)

    def test_numeric_tolerance_does_not_relax_counts_or_bools(self):
        self.assertTrue(verify_area.subset_equal({'a':1.}, {'a':1.+9e-6}))
        self.assertFalse(verify_area.subset_equal({'a':1.}, {'a':1.+2e-5}))
        self.assertFalse(verify_area.subset_equal({'a':64}, {'a':65}))
        self.assertFalse(verify_area.subset_equal({'a':False}, {'a':True}))


if __name__=='__main__':unittest.main(verbosity=2)
