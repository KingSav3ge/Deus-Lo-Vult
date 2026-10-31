import importlib.util
from pathlib import Path
import sys
import unittest

import numpy as np

folder=Path(__file__).resolve().parents[1];sys.path.insert(0,str(folder))
spec=importlib.util.spec_from_file_location('coast_provenance',folder/'audit_coast_provenance.py')
c=importlib.util.module_from_spec(spec);spec.loader.exec_module(c)


class CoastProvenanceTests(unittest.TestCase):
    def test_documented_crop_translates_archived_pixel_to_current_frame(self):
        raw=b'image_x,image_y,classification\n522,4,NATURAL_STRAIT_REPAIR\n'
        self.assertEqual(set(c.csv_positions(raw,521)),{(1,4)})

    def test_exact_declared_cut_is_accounted_without_inventing_land(self):
        reference=np.ones((3,3),dtype=bool);native=reference.copy();native[1,2]=False
        result=c.compare(reference,native,{(2,1):[]})
        self.assertFalse(result['unexplained']);self.assertFalse(result['unrealized_declarations'])
        self.assertEqual(result['added_land'],0)

    def test_unexplained_water_and_unrealized_declaration_are_distinct(self):
        reference=np.ones((3,3),dtype=bool);native=reference.copy();native[1,2]=False
        result=c.compare(reference,native,{(1,1):[]})
        self.assertEqual(result['unexplained'],{(2,1)})
        self.assertEqual(result['unrealized_declarations'],{(1,1)})

    def test_land_added_over_reference_water_is_reported(self):
        reference=np.ones((3,3),dtype=bool);reference[0,0]=False;native=reference.copy();native[0,0]=True
        self.assertEqual(c.compare(reference,native,{})['added_land'],1)

    def test_outside_crop_declarations_do_not_count_as_in_frame_defects(self):
        land=np.ones((3,3),dtype=bool)
        result=c.compare(land,land,{(-1,0):[],(3,0):[]})
        self.assertFalse(result['declared']);self.assertFalse(result['unrealized_declarations'])


if __name__=='__main__':unittest.main()
