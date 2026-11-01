"""Actual frozen Greenland admission and adversarial source-contract regressions."""
import copy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import verify_greenland_map_amendment as gr


class GreenlandAdmission(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.current = gr.load(ROOT, 'CURRENT-BUILD.json')
        cls.before = gr.load(ROOT, gr.FOLDER+'/BASELINE-CURRENT-BUILD.json')

    def setUp(self):
        self.build = copy.deepcopy(self.current)

    def rejected(self, pattern='.'):
        with self.assertRaisesRegex(ValueError, pattern):
            gr.unwind(ROOT, self.build)

    def test_actual_model_reversal_and_explicit_platform_profile(self):
        view, proof = gr.unwind(ROOT, self.build)
        self.assertEqual(view, self.before)
        self.assertEqual(proof['status'], 'PASS_EXACT_2C_GREENLAND_ROLLBACK')
        self.assertEqual(proof['model_and_reversal']['model_nodes'], 523818)
        self.assertEqual(proof['model_and_reversal']['platform_positive_nodes'], 262)
        self.assertEqual(proof['model_and_reversal']['changed_platform_nodes'], 161)
        self.assertFalse(proof['actual_all_native_hashes_checked_here'])
        self.assertFalse(proof['editor_or_gameplay_qualified_here'])
        self.assertEqual(self.build, self.current)

    def test_unselected_profile_never_normalizes_native_claims(self):
        del self.build['greenland_surface_amendment']
        view, proof = gr.unwind(ROOT, self.build)
        self.assertIs(view, self.build)
        self.assertIsNone(proof)

    def test_wrong_owner_selector_and_platform_profile_reject(self):
        for key in ('greenland_surface_amendment', 'greenland_surface_amendment_owner_commit',
                    'greenland_surface_amendment_profile'):
            with self.subTest(key=key):
                self.build = copy.deepcopy(self.current); self.build[key] = 'unselected'
                self.rejected('selected owner/profile')

    def test_accepted_old_world_bindings_are_not_replaced(self):
        for key in ('region_map_amendment_owner_commit', 'kizilirmak_map_amendment_owner_commit', 'map_refinement'):
            self.build = copy.deepcopy(self.current); self.build[key] = 'different'
            self.rejected('predecessor binding')
        self.build = copy.deepcopy(self.current); self.build['frame']['width'] = 4080.0
        self.rejected('predecessor binding')

    def test_missing_native_and_extra_physical_changes_reject(self):
        self.build['native_data'].pop(gr.NATIVE+'map_ground_types.tga')
        self.rejected('inventory')
        self.build = copy.deepcopy(self.current)
        self.build['native_data'][gr.NATIVE+'map_ground_types.tga']['sha256'] = '0'*64
        self.rejected('undeclared native')

    def test_noninteger_and_boolean_file_identity_sizes_reject(self):
        for size in (99915167.0, True):
            self.build = copy.deepcopy(self.current)
            self.build['native_data'][gr.NATIVE+'map_heights.tga']['bytes'] = size
            self.rejected('file identity')

    def test_declared_current_payload_cannot_be_resealed_to_another_map(self):
        self.build['native_data'][gr.NATIVE+'map_heights.tga']['sha256'] = 'a'*64
        self.rejected('undeclared native')

    def tampered_read(self, target, alter):
        original = gr.read_file
        return patch.object(gr, 'read_file', side_effect=lambda root, name:
                            alter(original(root, name)) if name == target else original(root, name))

    def test_actual_current_native_tamper_rejects_without_touching_source(self):
        name = 'data/'+gr.NATIVE+'map_heights.tga'
        with self.tampered_read(name, lambda raw: raw[:-1]+bytes([raw[-1]^1])):
            self.rejected('Frozen Greenland bytes differ')

    def test_actual_current_lfs_pointer_rejects(self):
        with self.tampered_read('data/'+gr.NATIVE+'map_heights.hgt',
                               lambda raw: b'version https://git-lfs.github.com/spec/v1\n'):
            self.rejected('Frozen Greenland bytes differ')

    def test_frozen_baseline_and_packet_inventory_cannot_be_resealed(self):
        for name, pattern in ((gr.FOLDER+'/BASELINE-CURRENT-BUILD.json', 'Frozen Greenland 2c build'),
                              (gr.FOLDER+'/PACKET-INVENTORY.json', 'Frozen Greenland inventory')):
            with self.subTest(name=name), self.tampered_read(name, lambda raw: raw+b' '):
                self.rejected(pattern)

    def test_ledger_and_platform_receipt_tamper_rejects_before_normalization(self):
        for name in ('height-before-f32bits.npy', 'PLATFORMS.json'):
            with self.subTest(name=name), self.tampered_read(gr.FOLDER+'/evidence/'+name, lambda raw: raw+b' '):
                self.rejected('Frozen Greenland bytes differ')

    def test_inventory_paths_are_portable_and_bounded(self):
        for name in ('../outside', '/absolute', 'C:/outside', 'a\\b', 'a//b', 'a/./b'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                gr.safe_path(name)

    def test_source_json_is_strict_utf8_and_rejects_duplicate_keys(self):
        for raw in (b'{"x":1,"x":2}', b'{"x":NaN}', '{"x":1}'.encode('utf-16')):
            with patch.object(gr, 'read_file', return_value=raw), self.assertRaises((ValueError, UnicodeError)):
                gr.load(ROOT, 'probe.json')

    def test_interpolation_ledger_tamper_is_detected_by_model_recomputation(self):
        original = gr.np.load
        def altered(path, **kwargs):
            value = original(path, **kwargs)
            if Path(path).name == 'node-field-metres.npy':
                value = value.copy(); value[0] += 37
            return value
        with patch.object(gr.np, 'load', side_effect=altered), self.assertRaisesRegex(ValueError, 'land-normalized node field'):
            gr.model_and_reversal(ROOT, self.before['native_data'])

    def test_platform_whitelist_does_not_authorize_wrong_selected_model_level(self):
        original = gr.load
        def altered(root, name):
            value = original(root, name)
            if name.endswith('/PLATFORMS.json'):
                value['groups'][0]['positive_input_median_metres'] += 37
            return value
        with patch.object(gr, 'load', side_effect=altered), self.assertRaisesRegex(ValueError, 'explicit platform model/profile'):
            gr.model_and_reversal(ROOT, self.before['native_data'])


if __name__ == '__main__':
    unittest.main()
