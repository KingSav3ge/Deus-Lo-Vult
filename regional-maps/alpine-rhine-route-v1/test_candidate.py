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

    def test_actual_Rhine_corner_with_better_height_metric_still_loses_reference_coverage(self):
        image=consumer.decode(ROOT/'data/world/maps/base/map_features.tga');old=consumer.river_path(image)
        trial=image.copy();trial[682,2998]=0;trial[683,2999]=[0,0,255];bad=consumer.river_path(trial)
        refs,config,_=consumer.references(ROOT)
        for name,count in [('Swiss',6),('NaturalEarth',30)]:
            g=consumer.fidelity(refs[name],old,bad,config['metres_per_projected_pixel'])
            self.assertFalse(g['reverse_pointwise_nonworsening'])
            self.assertEqual(g['reverse_regressions'],count)
        h=np.memmap(ROOT/'data/world/maps/base/map_heights.hgt',mode='r',dtype='<f4',offset=8,shape=(4081,8161))[::-1]
        self.assertLess(consumer.profile(bad,h)['accumulated_positive_rise_m'],consumer.profile(old,h)['accumulated_positive_rise_m'])

    def test_missing_raw_Swiss_page_cannot_be_declared_complete(self):
        original=ROOT/'regional-maps/rhone-height-diagnosis-v1/inputs/alpine-rhine-swiss-reference'
        with tempfile.TemporaryDirectory() as temp:
            copy=Path(temp)/'refs';shutil.copytree(original,copy);(copy/'page-16.json').unlink()
            with self.assertRaisesRegex(ValueError,'Exact raw Swiss capture inventory'):consumer.swiss_selection(copy)

    def test_resealed_wrong_pagination_offset_is_rejected(self):
        original=ROOT/'regional-maps/rhone-height-diagnosis-v1/inputs/alpine-rhine-swiss-reference'
        with tempfile.TemporaryDirectory() as temp:
            copy=Path(temp)/'refs';shutil.copytree(original,copy)
            p=copy/'page-01.receipt.json';r=json.loads(p.read_text(encoding='utf-8'));r['url']=r['url'].replace('offset=200','offset=0')
            p.write_text(json.dumps(r),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Frozen Swiss query scope/pagination'):consumer.swiss_selection(copy)

    def test_other_source_edition_is_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'base';root.mkdir();(root/'CURRENT-BUILD.json').write_text('{"checkpoint":"old"}',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Wrong baseline/reference'):producer.build(root,Path(temp)/'out')
            self.assertFalse((Path(temp)/'out').exists())

    def test_unreceipted_extra_native_file_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            copy=Path(temp)/'delivery';shutil.copytree(DELIVERY,copy)
            (copy/'candidate/unreceipted.tga').write_bytes(b'extra-native-file')
            with self.assertRaisesRegex(ValueError,'posix_inventory_and_each_actual_payload_hash_exact'):consumer.qualify(ROOT,copy)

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
            with self.assertRaisesRegex(ValueError,'entire_native_frame_diff_exactly_two_proposed_pixels'):
                consumer.qualify(ROOT,copy)


if __name__=='__main__':unittest.main(verbosity=2)
