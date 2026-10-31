import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

spec=importlib.util.spec_from_file_location('physical_sequence',Path(__file__).resolve().parents[1]/'sequence.py')
s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)


class OrderedCandidateTests(unittest.TestCase):
    def test_union_preserves_higher_existing_reference_coverage(self):
        lon,lat=np.meshgrid(np.linspace(0,20,40),np.linspace(40,50,30))
        land=np.ones(lon.shape,dtype=bool);protected=np.zeros_like(land)
        old=s.union_weights(lon,lat,land,protected,[([5,41,12,49],.5)])
        joined=s.union_weights(lon,lat,land,protected,[([5,41,12,49],.5),([10,42,17,48],.5)])
        self.assertTrue(np.all(joined>=old))
        self.assertTrue(np.all(joined[old==1]==1))

    def test_repeated_same_scope_has_no_new_height_work(self):
        lon,lat=np.meshgrid(np.linspace(0,20,40),np.linspace(40,50,30))
        land=np.ones(lon.shape,dtype=bool);protected=np.zeros_like(land)
        coverage=s.union_weights(lon,lat,land,protected,[([5,41,12,49],.5)])
        twice=s.union_weights(lon,lat,land,protected,[([5,41,12,49],.5),([5,41,12,49],.5)])
        self.assertFalse(np.any(twice>coverage))

    def test_new_window_cannot_lower_existing_reference_weight(self):
        lon,lat=np.meshgrid(np.linspace(0,20,40),np.linspace(40,50,30))
        land=np.ones(lon.shape,dtype=bool);protected=np.zeros_like(land)
        old=s.c.weights(lon,lat,land,protected,[5,41,12,49],.5)
        new=s.c.weights(lon,lat,land,protected,[10,42,17,48],.5)
        selected=new>old
        self.assertFalse(np.any(selected[old==1]))
        self.assertTrue(np.any(selected))

    def test_wrong_named_parent_is_rejected_before_native_files_are_used(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);source=root/'source';parent=root/'parent';source.mkdir();parent.mkdir()
            (source/'CURRENT-BUILD.json').write_text('{}');(parent/'CANDIDATE.json').write_text('{"wrong":"parent"}')
            receipt=root/'spec.json';receipt.write_text(json.dumps({
                'baseline_build_sha256':s.c.sha(source/'CURRENT-BUILD.json'),
                'parent_candidate_manifest_sha256':'0'*64}))
            with patch.object(s.c,'metadata',return_value=({},{})):
                with self.assertRaisesRegex(ValueError,'Wrong parent'):
                    s.load(source,parent,receipt)

    def test_build_refuses_existing_output_without_altering_it(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);output=root/'existing';output.mkdir();sentinel=output/'keep';sentinel.write_text('keep')
            with self.assertRaisesRegex(ValueError,'new external'):
                s.build(root/'source',root/'parent',root/'spec',output,root/'evidence')
            self.assertEqual(sentinel.read_text(),'keep')

    def test_reversal_rejects_delta_path_outside_repository(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);base=root/s.BASE;base.mkdir(parents=True)
            Image.new('RGB',(2,2),(1,1,1)).save(base/'map_heights.tga')
            Image.new('RGB',(2,2)).save(base/'map_roughness.tga')
            for name in ['/tmp/unrelated.npz','../unrelated.npz']:
                manifest={'refinement_chain':[{'delta_path':name}]}
                with self.assertRaisesRegex(ValueError,'within the repository'):
                    s.reverse_chain(root,root,manifest)

    def test_reversal_rejects_changed_historical_delta_before_loading(self):
        with tempfile.TemporaryDirectory() as temporary:
            root=Path(temporary);base=root/s.BASE;base.mkdir(parents=True)
            Image.new('RGB',(2,2),(1,1,1)).save(base/'map_heights.tga')
            Image.new('RGB',(2,2)).save(base/'map_roughness.tga')
            manifest={'refinement_chain':[{'delta_path':'regional-maps/old-world-physical-v1/evidence/native-delta.npz','delta_sha256':'0'*64}]}
            with self.assertRaisesRegex(ValueError,'Historical delta changed'):
                s.reverse_chain(root,root,manifest)


if __name__=='__main__':unittest.main()
