"""Guard regressions using real candidate payloads, separate from native evidence."""
import hashlib
import json
from pathlib import Path, PureWindowsPath
import shutil
import tempfile
import unittest
from unittest import mock

import numpy as np
from PIL import Image

import build_candidate as producer
import verify_candidate as consumer

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DELIVERY = HERE/'delivery'


def reseal(folder):
    receipt = json.loads((folder/'CANDIDATE.json').read_text(encoding='utf-8'))
    for path in receipt['files']:
        raw=(folder/path).read_bytes()
        receipt['files'][path]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    (folder/'CANDIDATE.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')


class CandidateGuardTests(unittest.TestCase):
    def test_active_data_output_is_refused_before_any_write(self):
        with self.assertRaisesRegex(ValueError,'inside active data'):
            producer.build(ROOT,ROOT/'data/forbidden-bolu-candidate')
        self.assertFalse((ROOT/'data/forbidden-bolu-candidate').exists())

    def test_old_baseline_receipt_cannot_be_relabelled_current(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=self.copied_delivery(temp)
            receipt=json.loads((dst/'CANDIDATE.json').read_text(encoding='utf-8'))
            receipt['baseline_commit']='e39441e0552e20cfdfa2eb29151af509b75e2e60'
            (dst/'CANDIDATE.json').write_text(json.dumps(receipt),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'receipt_is_held_review_on_exact_baseline'):
                consumer.verify(ROOT,dst)

    def test_crosswalk_whitespace_normalization_breaks_exact_rollback(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=self.copied_delivery(temp)
            p=dst/'candidate/CURRENT-REGION-CROSSWALK.json'
            raw=p.read_bytes();self.assertIn(b'\r\n',raw)
            p.write_bytes(raw.replace(b'\r\n',b'\n'));reseal(dst)
            with self.assertRaisesRegex(ValueError,'crosswalk_rollback_restores_exact_current_UTF8_CRLF_bytes'):
                consumer.verify(ROOT,dst)

    def test_cumulative_height_input_rejected_before_output(self):
        native_read=Path.read_bytes
        def altered_read(path):
            raw=native_read(path)
            if path==ROOT/'data/world/maps/base/map_heights.tga':
                return raw[:100]+bytes([raw[100]^1])+raw[101:]
            return raw
        with tempfile.TemporaryDirectory() as temp, mock.patch.object(Path,'read_bytes',altered_read):
            output=Path(temp)/'new'
            with self.assertRaisesRegex(ValueError,'Wrong baseline bytes: data/world/maps/base/map_heights.tga'):
                producer.build(ROOT,output)
            self.assertFalse(output.exists())

    def copied_delivery(self, parent):
        dst=Path(parent)/'delivery'
        shutil.copytree(DELIVERY,dst)
        return dst

    def test_actual_delivery_passes_independent_consumer(self):
        result=consumer.verify(ROOT,DELIVERY)
        self.assertEqual(result['status'],'PASS')
        self.assertEqual(result['changed_pixels'],64)
        self.assertFalse(result['native_compilation_tested'])
        self.assertFalse(result['editor_render_tested'])

    def test_windows_relative_paths_emit_posix_keys_in_both_inventories(self):
        # Exercise the REAL producer, not a parallel reimplementation of its keys.
        # This reproduces Windows Path.relative_to semantics on any host. str()
        # on the returned object contains backslashes; as_posix() is portable.
        native_relative_to = Path.relative_to
        def windows_relative_to(path, *args, **kwargs):
            relative = native_relative_to(path, *args, **kwargs)
            return PureWindowsPath(*relative.parts)
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp)/'cold'
            with mock.patch.object(Path, 'relative_to', windows_relative_to):
                producer.build(ROOT, output)
            receipt = json.loads((output/'CANDIDATE.json').read_text(encoding='utf-8'))
            self.assertEqual(set(receipt['files']), {
                'candidate/map_regions.tga', 'candidate/map_regions.native.png',
                'candidate/CURRENT-REGION-CROSSWALK.json', 'changes.json', 'protected-mask.png'})
            self.assertEqual(set(receipt['source_inputs']), {
                'inputs/baseline.json', 'inputs/pleiades-anchors.json'})
            self.assertFalse(any('\\' in key for key in [*receipt['files'], *receipt['source_inputs']]))
            # Keep the consumer strict; the cold output must pass without repair.
            self.assertEqual(consumer.verify(ROOT, output)['status'], 'PASS')
            for name in ['candidate/map_regions.tga', 'candidate/CURRENT-REGION-CROSSWALK.json', 'changes.json']:
                self.assertEqual((output/name).read_bytes(), (DELIVERY/name).read_bytes())
            # Pillow/zlib versions can change lossless PNG encoding. Require
            # native pixel identity and each output's own strictly checked hashes.
            for name in ['candidate/map_regions.native.png', 'protected-mask.png']:
                self.assertTrue(np.array_equal(np.asarray(Image.open(output/name)),
                                               np.asarray(Image.open(DELIVERY/name))))

    def test_lfs_pointer_is_rejected_before_output_created(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'base';root.mkdir()
            (root/'CURRENT-BUILD.json').write_text('version https://git-lfs.github.com/spec/v1\n')
            with self.assertRaisesRegex(ValueError,'LFS pointer'):
                producer.build(root,Path(temp)/'new')
            self.assertFalse((Path(temp)/'new').exists())

    def test_already_applied_crosswalk_is_not_a_qualified_baseline(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'base';root.mkdir()
            shutil.copyfile(ROOT/'CURRENT-BUILD.json',root/'CURRENT-BUILD.json')
            shutil.copyfile(DELIVERY/'candidate/CURRENT-REGION-CROSSWALK.json',root/'CURRENT-REGION-CROSSWALK.json')
            with self.assertRaisesRegex(ValueError,'Wrong baseline bytes: CURRENT-REGION-CROSSWALK.json'):
                producer.build(root,Path(temp)/'new')
            self.assertFalse((Path(temp)/'new').exists())

    def test_existing_output_is_never_replaced(self):
        original=(DELIVERY/'CANDIDATE.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'Output must be a new directory'):
            producer.build(ROOT,DELIVERY)
        self.assertEqual((DELIVERY/'CANDIDATE.json').read_bytes(),original)

    def test_protected_pixel_attack_rejected_even_with_resealed_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=self.copied_delivery(temp)
            im=np.array(Image.open(dst/'candidate/map_regions.tga').convert('RGB'))
            ledger=json.loads((dst/'changes.json').read_text(encoding='utf-8'))
            row=ledger['pixels'][0];old_x,old_y=row['image_xy']
            im[old_y,old_x]=[89,189,101]
            # Move one real change beside the protected inland Ereğli town.
            self.assertTrue(np.all(im[871,3488]==[89,189,101]))
            im[871,3488]=[222,122,27];row['image_xy']=[3488,871]
            Image.fromarray(im).save(dst/'candidate/map_regions.tga',compression=None)
            Image.fromarray(im).save(dst/'candidate/map_regions.native.png')
            (dst/'changes.json').write_text(json.dumps(ledger,indent=2)+'\n',encoding='utf-8')
            reseal(dst)
            with self.assertRaisesRegex(ValueError,'all_marker_rings_features_river_rings_coast_rings_and_barriers_exact'):
                consumer.verify(ROOT,dst)

    def test_silent_id_or_name_migration_is_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            dst=self.copied_delivery(temp)
            cw=json.loads((dst/'candidate/CURRENT-REGION-CROSSWALK.json').read_text(encoding='utf-8'))
            cw[755]['settlement']='New_Bolu'
            (dst/'candidate/CURRENT-REGION-CROSSWALK.json').write_text(json.dumps(cw,indent=2)+'\n',encoding='utf-8')
            reseal(dst)
            with self.assertRaisesRegex(ValueError,'all_1874_definition_names_settlements_colors_complete'):
                consumer.verify(ROOT,dst)


if __name__=='__main__':
    unittest.main(verbosity=2)
