"""Actual-source static guards; no fixture is native or engine evidence."""
import copy
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy import ndimage as ndi

import audit_readiness as a

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class ReadinessGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.land=~np.all(a.rgb(ROOT/'data/world/maps/base/map_regions.tga')==[41,140,233],axis=2)
        cls.ref=a.binary(ROOT/'validation/map-refinement-v1/reference-land-with-lakes.png')
        cls.channels=a.binary(ROOT/'validation/map-refinement-v1/gameplay-channel-water.png')
        cls.suez=a.select_suez(cls.channels)
        features=a.rgb(ROOT/'data/world/maps/base/map_features.tga');gl,_=ndi.label(np.all(features==[0,255,0],axis=2))
        ids=[int(k) for k in np.unique(gl[cls.suez]) if k];assert len(ids)==1;cls.bridge=gl==ids[0]

    def test_real162_cell_counterfactual_has_exact_scope_and_boolean_reverse(self):
        after,changed=a.counterfactual(self.land,self.ref,self.suez)
        self.assertEqual(int(changed.sum()),162);self.assertTrue(np.array_equal(after!=self.land,changed))
        back=after.copy();back[changed]=self.land[changed];self.assertTrue(np.array_equal(back,self.land))

    def test_approved_six_cell_bridge_alone_joins_two_real_source_land_banks(self):
        lab,_=ndi.label(self.land);self.assertNotEqual(lab[639,2879],lab[1027,3484])
        joined,_=ndi.label(self.land|self.bridge);self.assertEqual(joined[639,2879],joined[1027,3484])
        self.assertEqual((int(self.bridge.sum()),int((self.bridge&self.land).sum()),int((self.bridge&~self.land).sum())),(6,2,4))

    def test_removing_one_actual_wet_bridge_cell_breaks_THIS_static_link(self):
        broken=self.bridge.copy();self.assertTrue(broken[1007,3498]);broken[1007,3498]=False
        lab,_=ndi.label(self.land|broken);self.assertNotEqual(lab[639,2879],lab[1027,3484])
        self.assertIsNone(a.route(broken,(3496,1007),(3501,1007)))

    def test_virtual_closure_loses_only_the_bounded_direct_water_route(self):
        _,restore=a.counterfactual(self.land,self.ref,self.suez)
        start,end=(3494,995),(3511,1033)
        # Use the actual component's extrema instead of inventing terminal pixels.
        y,x=np.where(self.suez);p=sorted(zip(x.tolist(),y.tolist()),key=lambda p:(p[1],p[0]));start,end=p[0],p[-1]
        self.assertEqual(len(a.route(self.suez,start,end))-1,55)
        self.assertIsNone(a.route(self.suez&~restore,start,end))

    def test_reference_tampering_cannot_be_presented_as_the_same162_cells(self):
        ref=self.ref.copy();y,x=np.argwhere(self.suez&~ref)[0];ref[y,x]=True
        with self.assertRaisesRegex(ValueError,'162 reference-dry cells'):a.counterfactual(self.land,ref,self.suez)

    def test_authorization_is_derived_from_original_code_not_a_new_historical_label(self):
        spec=a.read(HERE/'inputs/corridor-method.json');a.validate_intent(ROOT,spec)
        bad=copy.deepcopy(spec);bad['suez_design']['geographic_intent']='A geographically exact medieval canal'
        with self.assertRaisesRegex(ValueError,'Preserve existing user-approved exception'):a.validate_intent(ROOT,bad)

    def test_existing_evidence_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);f=p/'receipt';f.write_bytes(b'preserve')
            with self.assertRaisesRegex(ValueError,'output must be new'):a.main(ROOT,p)
            self.assertEqual(f.read_bytes(),b'preserve');self.assertEqual(list(p.iterdir()),[f])


if __name__=='__main__':unittest.main(verbosity=2)
