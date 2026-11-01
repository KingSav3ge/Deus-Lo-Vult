"""Actual increment and negative scope/baseline guards; no engine claims."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import rebuild_region_body_increment as producer
import build_coherent_map as coherent_producer
import build_european_feature_increment as feature_producer
import verify_european_feature_increment as feature_consumer
import verify_coherent_map as consumer


class OldWorldMapGuards(unittest.TestCase):
    def fixture(self,temp):
        dst=Path(temp)/'review';dst.mkdir()
        # Copy only the consumer's actual readset. In particular every mutated
        # crosswalk/map/PNG/receipt is an independent file. No symlink privilege,
        # hardlink aliasing, admin mode or source-tree write is required.
        for name in ('CURRENT-REGION-CROSSWALK.json','map_regions.native.png'):
            shutil.copy2(ROOT/name,dst/name)
        for p in (ROOT/'data').rglob('*'):
            if not p.is_file():continue
            target=dst/p.relative_to(ROOT);target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(p,target)
        for name in ('CURRENT-BUILD.json','CURRENT-REGION-CROSSWALK.json','map_regions.tga','map_features.tga'):
            target=dst/consumer.FOLDER/'baseline'/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/consumer.FOLDER/'baseline'/name,target)
        for name in (consumer.FOLDER+'/TAIF-FIRST-CORRECTION.json',
                     consumer.FOLDER+'/COHERENT-REGION-CORRECTIONS.json',
                     consumer.FOLDER+'/EUROPEAN-FEATURE-CORRECTION.json',
                     'validation/world-redraw-v3/physical-barrier-mask.png'):
            target=dst/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/name,target)
        return dst

    def test_actual_native_increment_passes_independent_consumer(self):
        result=consumer.verify(ROOT)
        self.assertEqual(result['status'],'PASS')
        self.assertFalse(result['editor_opened']);self.assertFalse(result['native_gameplay_tested'])

    def test_cold_recipe_reproduces_coherent_native_and_CRLF_bytes(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'cold';coherent_producer.build(ROOT,output)
            self.assertEqual(hashlib.sha256((output/'map_regions.tga').read_bytes()).hexdigest(),
                             '6c490c73f9c91825a142a27f801f6f8efeb794d8c631a15d4c1e5269e8c50419')
            self.assertEqual((output/'CURRENT-REGION-CROSSWALK.json').read_bytes(),(ROOT/'CURRENT-REGION-CROSSWALK.json').read_bytes())
            self.assertEqual((output/'map_features.tga').read_bytes(),(ROOT/'data/world/maps/base/map_features.tga').read_bytes())
            self.assertTrue(np.array_equal(np.asarray(Image.open(output/'map_regions.native.png')),
                                           np.asarray(Image.open(ROOT/'map_regions.native.png'))))

    def test_pointer_baseline_rejected_before_output(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir();(source/'map_regions.tga').write_bytes(b'version https://git-lfs.github.com/spec/v1\n')
            with self.assertRaisesRegex(ValueError,'Exact qualified b3'):
                producer.build(source,Path(temp)/'new')
            self.assertFalse((Path(temp)/'new').exists())

    def test_cumulative_or_already_applied_baseline_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            source=Path(temp)/'source';source.mkdir();shutil.copy2(ROOT/'data/world/maps/base/map_regions.tga',source/'map_regions.tga')
            with self.assertRaisesRegex(ValueError,'no stacking'):
                producer.build(source,Path(temp)/'new')

    def test_existing_cold_output_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            output=Path(temp)/'existing';output.mkdir();keep=output/'keep';keep.write_bytes(b'unchanged')
            with self.assertRaisesRegex(ValueError,'must be NEW'):
                producer.build(ROOT/consumer.FOLDER/'baseline',output)
            self.assertEqual(keep.read_bytes(),b'unchanged')

    def test_silent_owner_change_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);p=root/'CURRENT-REGION-CROSSWALK.json';rows=json.loads(p.read_text(encoding='utf-8'))
            rows[429]['owner']='byzantium';p.write_text(json.dumps(rows),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'only_nine_areas'):
                consumer.verify(root)

    def test_resealed_protected_cell_instead_of_satellite_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);p=root/'data/world/maps/base/map_regions.tga';image=np.array(Image.open(p).convert('RGB'))
            rp=root/consumer.FOLDER/'COHERENT-REGION-CORRECTIONS.json';receipt=json.loads(rp.read_text(encoding='utf-8'))
            first=next(p for p in receipt['pixels'] if p['image_xy'][1]>1100);x,y=first['image_xy'];image[y,x]=first['before_RGB']
            # A real source town-halo cell of Taif; no actual source file is edited.
            image[1239,3739]=first['after_RGB'];first['image_xy']=[3739,1239]
            Image.fromarray(image).save(p,compression=None);Image.fromarray(image).save(root/'map_regions.native.png')
            receipt['after_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();rp.write_text(json.dumps(receipt),encoding='utf-8')
            with patch.object(consumer,'EXPECTED_MAP_SHA',receipt['after_sha256']),self.assertRaisesRegex(ValueError,'Taif_exact_whole_satellite|zero_marker_feature_coast'):
                consumer.verify(root)

    def test_unprivileged_copy_fixture_has_no_source_aliases(self):
        source=ROOT/'CURRENT-REGION-CROSSWALK.json';original=source.read_bytes()
        with tempfile.TemporaryDirectory() as temp,patch.object(Path,'symlink_to',side_effect=PermissionError('Windows privilege not held')):
            root=self.fixture(temp);(root/'CURRENT-REGION-CROSSWALK.json').write_bytes(b'independent negative-test bytes')
            self.assertEqual(source.read_bytes(),original)

    def test_unapproved_port_rebinding_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);p=root/'CURRENT-REGION-CROSSWALK.json';rows=json.loads(p.read_text(encoding='utf-8'))
            rows[821]['ports_game_xy']=[];rows[755]['ports_game_xy']=[[3417,1249]]
            p.write_text(json.dumps(rows),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'only_nine_areas|approved_amendment_is_exact_154_cell_coastal_component'):
                consumer.verify(root)

    def test_coherent_cold_builder_rejects_changed_physical_input(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);p=root/'data/world/maps/base/map_ground_types.tga'
            with p.open('r+b') as f:f.seek(30);f.write(b'BAD')
            with self.assertRaisesRegex(ValueError,'Exact b3 physical input required'):
                coherent_producer.build(root,Path(temp)/'new')
            self.assertFalse((Path(temp)/'new').exists())

    def test_feature_builder_rejects_cumulative_native_input(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaisesRegex(ValueError,'no sequential/cumulative'):
                feature_producer.build(ROOT/'data/world/maps/base/map_features.tga',Path(temp)/'new.tga',Path(temp)/'receipt.json')
            self.assertFalse((Path(temp)/'new.tga').exists())

    def test_resealed_extra_feature_pixel_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            root=self.fixture(temp);p=root/'data/world/maps/base/map_features.tga';image=np.array(Image.open(p).convert('RGB'));image[0,0]=[0,0,255]
            Image.fromarray(image).save(p,compression=None)
            receipt=root/consumer.FOLDER/'EUROPEAN-FEATURE-CORRECTION.json';v=json.loads(receipt.read_text(encoding='utf-8'));v['after_sha256']=hashlib.sha256(p.read_bytes()).hexdigest();receipt.write_text(json.dumps(v),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'six_disjoint_pixels_exact_whole_frame_scope'):
                feature_consumer.verify(root,full_references=False)


if __name__=='__main__':unittest.main(verbosity=2)
