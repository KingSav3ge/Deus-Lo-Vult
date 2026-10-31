"""Binary and protection regressions for the real map candidate workflow."""
import importlib.util
import copy
from pathlib import Path
import struct
import tempfile
import unittest

import numpy as np

MODULE=Path(__file__).resolve().parents[1]/'candidate.py'
spec=importlib.util.spec_from_file_location('alpine_candidate',MODULE)
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)


class CandidateSafetyTests(unittest.TestCase):
    def test_measurement_comparison_accepts_last_bit_RMS_variation_only(self):
        a=np.array([[1.,2.],[3.,4.]],dtype='float32');mask=np.ones(a.shape,dtype=bool)
        report=c.metrics(a,a/2,np.zeros_like(a),mask);other=copy.deepcopy(report)
        other['after']['RMS_metres']+=7.1e-15
        self.assertTrue(c.measurements_agree(report,other))

    def test_measurement_comparison_rejects_material_difference_counts_and_nonfinite(self):
        a=np.array([[1.,2.],[3.,4.]],dtype='float32');mask=np.ones(a.shape,dtype=bool)
        report=c.metrics(a,a/2,np.zeros_like(a),mask)
        for replacement in [report['after']['RMS_metres']+1e-6,report['after']['RMS_metres']+1.,float('nan'),float('inf')]:
            other=copy.deepcopy(report);other['after']['RMS_metres']=replacement
            self.assertFalse(c.measurements_agree(report,other))
        other=copy.deepcopy(report);other['samples']+=1
        self.assertFalse(c.measurements_agree(report,other))
        other=copy.deepcopy(report);other['samples']=float(other['samples'])
        self.assertFalse(c.measurements_agree(report,other))

    def test_markers_protect_all_nine_nodes_including_window_edges(self):
        regions=np.full((5,5,3),[10,20,30],dtype='uint8')
        regions[1,1]=0;regions[3,3]=255
        land=np.ones((6,6),dtype=bool)
        mask=c.protection(regions,land,[2,2,8,8])
        self.assertTrue(mask[:3,:3].all())
        self.assertTrue(mask[4:,4:].all())
        self.assertFalse(mask[3,3])

    def test_shore_water_and_platform_bands_receive_zero_weight(self):
        land=np.ones((16,16),dtype=bool);land[:,:3]=False
        platforms=np.zeros_like(land);platforms[7:10,9:12]=True
        lon=np.full(land.shape,10.);lat=np.full(land.shape,46.)
        weights=c.weights(lon,lat,land,platforms,[5,43.5,17,48.5],.5)
        self.assertTrue(np.all(weights[:,:5]==0))
        self.assertTrue(np.all(weights[platforms]==0))
        self.assertTrue(np.any(weights==1))

    def test_geographic_apron_never_changes_exterior(self):
        lon,lat=np.meshgrid(np.linspace(4,18,40),np.linspace(43,49,40))
        land=np.ones(lon.shape,dtype=bool);platforms=np.zeros_like(land)
        weights=c.weights(lon,lat,land,platforms,[5,43.5,17,48.5],.5)
        outside=(lon<=5)|(lon>=17)|(lat<=43.5)|(lat>=48.5)
        self.assertFalse(np.any(weights[outside]))

    def test_signed_decode_keeps_water_negative_and_land_positive(self):
        a=np.array([[[1,1,1],[0,0,254]],[[100,100,100],[0,0,0]]],dtype='uint8')
        heights,land=c.decode(a,-3122.256,9511.272)
        self.assertTrue(np.all(heights[land]>0))
        self.assertTrue(np.all(heights[~land]<0))
        self.assertEqual(float(heights[1,1]),float(np.float32(-3122.256)))

    def test_HGT_patch_uses_bottom_up_rows_and_leaves_unselected_bytes_exact(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);original=root/'original.hgt';target=root/'after.hgt'
            # Sparse real-size container: no giant fixture allocation required.
            with original.open('wb') as stream:
                stream.write(struct.pack('<II',8161,4081));stream.truncate(8+4*8161*4081)
            patch=np.full((2,2,3),1,dtype='uint8');patch[0,0]=2
            c.write_hgt_patch(original,target,patch,[4,6,6,8],-3122.256,9511.272)
            values=np.memmap(target,mode='r',dtype='<f4',offset=8,shape=(4081,8161))
            decoded,_=c.decode(patch,-3122.256,9511.272)
            self.assertTrue(np.array_equal(values[4081-8:4081-6,4:6][::-1],decoded))
            self.assertEqual(float(values[0,0]),0.)
            self.assertEqual(float(values[-1,0]),0.)
            self.assertEqual(int(np.count_nonzero(values)),4)

    def test_build_refuses_existing_output_before_any_copy(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary);output=path/'keep';output.mkdir()
            sentinel=output/'keep.txt';sentinel.write_text('existing work')
            with self.assertRaisesRegex(ValueError,'existing data'):
                c.build_candidate(path,output,path/'evidence')
            self.assertEqual(sentinel.read_text(),'existing work')

    def test_roughness_never_paints_water_and_keeps_native_range(self):
        land=np.ones((6,6),dtype=bool);land[:,0]=False
        raw=np.zeros(land.shape,dtype='float32');raw[3,3]=5000
        rough=c.roughness(raw,land)
        self.assertEqual(rough.shape,(12,12))
        self.assertTrue(np.all(rough[:,:2]==0))
        self.assertLessEqual(int(rough.max()),47)


if __name__=='__main__':
    unittest.main()
