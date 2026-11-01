"""Analytical sampling and actual local provenance/quality guards, no plotting."""
import unittest
import numpy as np
from diagnose_local import source_coordinates,source_bilinear,quality_at_corners,diagnose,HERE


class LocalTests(unittest.TestCase):
    def test_source_pixel_centre_registration_and_decoded_interpolation(self):
        x,y=5098,3174
        lon=(x+.5)/8192*360-180
        lat=np.rad2deg(np.arctan(np.sinh(np.pi*(1-2*(y+.5)/8192))))
        sx,sy=source_coordinates(lon,lat)
        self.assertAlmostEqual(float(sx),x,places=10);self.assertAlmostEqual(float(sy),y,places=10)
        value=source_bilinear(np.array([[0.,10.],[20.,30.]],'float32'),np.array([.25]),np.array([.75]))
        self.assertEqual(float(value[0]),17.5)

    def test_raw_target_quality_is_categorical_and_HEM_not_zero(self):
        q,metadata=quality_at_corners(np.array([44.06446715277157]),np.array([37.489017785004656]))
        np.testing.assert_array_equal(q['EDM'],[[2,2,2,2]])
        np.testing.assert_array_equal(q['FLM'],[[3,3,3,3]])
        np.testing.assert_array_equal(q['WBM'],[[0,0,0,0]])
        np.testing.assert_array_equal(q['HEM'],[[-32767]*4])
        self.assertEqual(float(next(v for k,v in metadata.items() if '_HEM.' in k)['nodata']),-32767)

    def test_actual_neighbourhood_not_a_point_fit_or_uniform_shift(self):
        r,a=diagnose(HERE.parents[1])
        self.assertEqual(r['status'],'PASS');self.assertEqual(a['nodes'].shape,(441,10))
        self.assertEqual(r['local_statistics']['native_minus_original_quantized_mismatches'],0)
        self.assertEqual(r['independent_Windows_25node_control']['negative'],8)
        self.assertEqual(r['independent_Windows_25node_control']['positive'],17)
        self.assertEqual(r['quality_evidence']['nodes_all_four_ASTER_infill'],107)
        self.assertEqual(r['quality_evidence']['nodes_all_four_HEM_NoData'],116)
        self.assertFalse(r['native_candidate']);self.assertEqual(r['native_files_modified'],0)


if __name__=='__main__':unittest.main()
