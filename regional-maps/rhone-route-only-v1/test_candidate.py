"""Guard fixtures/cold rebuilds; distinct from the delivered native evidence."""
import hashlib
import json
from pathlib import Path,PureWindowsPath
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

import build_candidate as producer
import qualify_candidate as consumer

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DELIVERY=HERE/'delivery'


class RouteCandidateGuards(unittest.TestCase):
    def test_real_cold_producer_with_windows_path_keys_passes_strict_consumer(self):
        original=Path.relative_to
        def windows_relative(path,*args,**kwargs):
            return PureWindowsPath(*original(path,*args,**kwargs).parts)
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'cold'
            with mock.patch.object(Path,'relative_to',windows_relative):producer.build(ROOT,output)
            manifest=json.loads((output/'CANDIDATE.json').read_text(encoding='utf-8'))
            self.assertEqual(set(manifest['files']),{'candidate/map_features.tga','changes.json'})
            self.assertEqual(consumer.qualify(ROOT,output)['status'],'PASS_SOURCE_REVIEW_NATIVE_HELD')
            self.assertEqual((output/'candidate/map_features.tga').read_bytes(),(DELIVERY/'candidate/map_features.tga').read_bytes())

    def test_already_applied_route_cannot_be_stacked(self):
        after=np.asarray(Image.open(DELIVERY/'candidate/map_features.tga').convert('RGB'))
        with self.assertRaisesRegex(ValueError,'already-applied'):producer.apply_pixels(after)

    def test_pointer_source_is_rejected_without_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'base';root.mkdir()
            (root/'CURRENT-BUILD.json').write_text('version https://git-lfs.github.com/spec/v1\n')
            with self.assertRaisesRegex(ValueError,'Pointer input'):producer.build(root,Path(temp)/'out')
            self.assertFalse((Path(temp)/'out').exists())

    def test_full_frame_sampling_includes_geometry_outside_old_routing_roi(self):
        unit=consumer.UNITS
        points=consumer.full_frame_samples([[(2000*unit,1000*unit),(2001*unit,1000*unit)]])
        self.assertEqual(len(points),21)
        self.assertIn((2000*unit,1000*unit),points)

    def test_disjoint_reference_lines_do_not_gain_an_invented_connector(self):
        u=consumer.UNITS
        points=consumer.full_frame_samples([[(100*u,100*u),(100*u+u//4,100*u)],
                                            [(102*u,100*u),(102*u+u//4,100*u)]])
        self.assertNotIn((101*u,100*u),points)

    def test_actual_held_F01_missing_bend_is_detected(self):
        old=consumer.river_path(consumer.decode(ROOT/'data/world/maps/base/map_features.tga'))
        bad=old.copy()
        historic=json.loads((ROOT/'regional-maps/old-world-feature-v1/evidence/geometry-review.json').read_text(encoding='utf-8'))
        for route in historic['routes']:
            before=[tuple(p) for p in route['old_path']];after=[tuple(p) for p in route['new_path']]
            offsets=[i for i in range(len(bad)-len(before)+1) if bad[i:i+len(before)]==before]
            self.assertEqual(len(offsets),1)
            i=offsets[0];bad[i:i+len(before)]=after
        self.assertEqual(len(bad),33)
        # Actual frozen southern-bend point; a one-way mean must not hide its loss.
        point=(2973318516,693990765)
        old_distance=consumer.point_to_segments(point,consumer.native_segments(old))
        bad_distance=consumer.point_to_segments(point,consumer.native_segments(bad))
        self.assertGreater(bad_distance,old_distance)
        with np.load(ROOT/'regional-maps/old-world-feature-v1/inputs/projected-reference.npz',allow_pickle=False) as z:
            ref=z['region_centre_microtiles'].tolist()
        self.assertIn(point,consumer.full_frame_samples(list(zip(ref[:-1],ref[1:]))))

    def test_resealed_out_of_scope_native_pixel_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            copy=Path(temp)/'delivery';shutil.copytree(DELIVERY,copy)
            image=np.array(Image.open(copy/'candidate/map_features.tga').convert('RGB'))
            image[10,10]=[0,0,255]
            Image.fromarray(image).save(copy/'candidate/map_features.tga',compression=None)
            manifest=json.loads((copy/'CANDIDATE.json').read_text(encoding='utf-8'))
            p=copy/'candidate/map_features.tga';raw=p.read_bytes()
            manifest['files']['candidate/map_features.tga']={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
            (copy/'CANDIDATE.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'entire_native_frame_diff_exactly_four_proposed_pixels'):
                consumer.qualify(ROOT,copy)


if __name__=='__main__':unittest.main(verbosity=2)
