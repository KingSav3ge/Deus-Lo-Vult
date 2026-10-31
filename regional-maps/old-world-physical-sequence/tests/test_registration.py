import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np

folder=Path(__file__).resolve().parents[1];sys.path.insert(0,str(folder))
spec=importlib.util.spec_from_file_location('reference_registration',folder/'register_reference.py')
r=importlib.util.module_from_spec(spec);spec.loader.exec_module(r)


class RegistrationTests(unittest.TestCase):
    def test_odd_node_indices_are_current_region_centres(self):
        reference=np.arange(36,dtype='float32').reshape(6,6)
        samples=np.zeros((4,4),dtype='float32');samples[1::2,1::2]=reference[1:3,2:4]
        self.assertTrue(r.registered_centres(reference,samples,[4,2,8,6]))

    def test_half_node_or_region_shift_is_not_tolerated(self):
        reference=np.arange(36,dtype='float32').reshape(6,6)
        samples=np.zeros((4,4),dtype='float32');samples[::2,::2]=reference[1:3,2:4]
        self.assertFalse(r.registered_centres(reference,samples,[4,2,8,6]))

    def test_misaligned_crop_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'even'):
            r.registered_centres(np.zeros((6,6)),np.zeros((4,4)),[3,2,7,6])


if __name__=='__main__':unittest.main()
