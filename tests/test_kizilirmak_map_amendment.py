"""Synthetic admission/rollback checks, separate from owner geography and bank QA."""
import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'tools'))
import verify_region_map_amendment as guard


def encoded(value):
    return (json.dumps(value, indent=2)+'\n').encode('utf-8')


def tga(image):
    h, w = len(image), len(image[0])
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, w, h, 24, 0)
    return header+b''.join(bytes(c[::-1]) for row in reversed(image) for c in row)+b'\0'*8+b'TRUEVISION-XFILE.\0'


class ActualKizilirmakAdmission(unittest.TestCase):
    def test_actual_prefix_precedes_frozen_b3_and_older_feature_proofs(self):
        before = (ROOT/'CURRENT-BUILD.json').read_bytes()
        current = guard.strict_json(before)
        self.assertEqual(current['native_data'][guard.FEATURES], guard.KIZ_FEATURE_OUTPUT)
        proof = guard.reconstruct(ROOT)
        self.assertEqual(proof.report['upstream_Kizilirmak_amendment']['owner_commit'], guard.KIZ_OWNER_COMMIT)
        self.assertEqual(proof.report['total_changed_feature_pixels_from_b3'], 207)
        self.assertEqual(proof.report['changed_feature_pixels'], 6)
        self.assertEqual(guard.fingerprint(proof.features), proof.build['native_data'][guard.FEATURES])
        self.assertEqual(guard.fingerprint((ROOT/guard.RECEIPT).read_bytes()), guard.KIZ_PARENT_RECEIPT)
        self.assertEqual((ROOT/'CURRENT-BUILD.json').read_bytes(), before)


class KizilirmakPrefix(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.image = [[(0, 0, 0)]*201 for _ in range(3)]
        self.before_features = tga(self.image)
        self.crossings = []
        for i, x in enumerate(range(24, 201, 16)):
            self.crossings.append(dict(anchor_image_xy=[x, 1], span_image_xy=
                [[x, 1], [x+1, 1]] if i < 8 else [[x, 1]]))
        cyan = {tuple(p) for s in self.crossings for p in s['span_image_xy']}
        self.pixels = []
        for x in range(201):
            color = [255, 255, 255] if x == 0 else [0, 255, 255] if (x, 1) in cyan else [0, 0, 255]
            self.image[1][x] = tuple(color)
            self.pixels.append(dict(image_xy=[x, 1], game_xy=[x, 1], before_RGB=[0, 0, 0], after_RGB=color))
        self.features = tga(self.image)
        native = {'unchanged/'+str(i): guard.fingerprint(b'unchanged') for i in range(390)}
        native[guard.FEATURES] = guard.fingerprint(self.before_features)
        self.baseline = dict(frame=dict(width=201, height=3), counts=dict(native_data_files=391),
            native_data=native, region_map_amendment=guard.RECEIPT,
            region_map_amendment_owner_commit='b'*40, map_refinement='existing/unchanged.json',
            native_data_changed_from_previous_edition=True)
        self.current = copy.deepcopy(self.baseline)
        self.current['native_data'][guard.FEATURES] = guard.fingerprint(self.features)
        self.current.update(kizilirmak_map_amendment=guard.KIZ_RECEIPT,
                           kizilirmak_map_amendment_owner_commit=guard.KIZ_OWNER_COMMIT)
        self.parent_receipt = b'{"old_receipt":"unchanged accepted predecessor"}\r\n'
        self.receipt = dict(schema='dlva-kizilirmak-feature-amendment/1',
            baseline_commit=guard.KIZ_BASELINE_COMMIT, owner_commit=guard.KIZ_OWNER_COMMIT,
            feature_map=dict(before=guard.fingerprint(self.before_features), after=guard.fingerprint(self.features)),
            pixels=self.pixels, generic_crossings=self.crossings)
        for name, value in [('KIZ_BASELINE_BUILD', guard.fingerprint(encoded(self.baseline))),
                            ('KIZ_PARENT_RECEIPT', guard.fingerprint(self.parent_receipt)),
                            ('KIZ_FEATURE_OUTPUT', guard.fingerprint(self.features))]:
            mocked = patch.dict(getattr(guard, name), value, clear=True)
            mocked.start(); self.addCleanup(mocked.stop)
        for name, value in [('KIZ_SOURCE', (0, 1)), ('KIZ_TERMINAL', (200, 1))]:
            mocked = patch.object(guard, name, value); mocked.start(); self.addCleanup(mocked.stop)
        self.write(guard.KIZ_FOLDER+'/baseline/CURRENT-BUILD.json', encoded(self.baseline))
        self.write(guard.RECEIPT, self.parent_receipt)
        self.flush()

    def write(self, name, raw):
        p = self.root/name; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(raw)

    def flush(self):
        self.write('data/'+guard.FEATURES, self.features)
        self.write(guard.KIZ_RECEIPT, encoded(self.receipt))

    def rejected(self, pattern='.'):
        self.flush()
        with self.assertRaisesRegex(ValueError, pattern):
            guard.unwind_kizilirmak(self.root, self.current)

    def reseal(self):
        self.current['native_data'][guard.FEATURES] = guard.fingerprint(self.features)
        self.receipt['feature_map']['after'] = guard.fingerprint(self.features)
        guard.KIZ_FEATURE_OUTPUT.update(guard.fingerprint(self.features))

    def test_exact_prefix_restores_parent_without_mutating_current_build_or_files(self):
        before = copy.deepcopy(self.current)
        raw = {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        view, restored, report = guard.unwind_kizilirmak(self.root, self.current)
        self.assertEqual(view['native_data'], self.baseline['native_data'])
        self.assertEqual(restored, self.before_features)
        self.assertEqual(self.current, before)
        self.assertEqual(raw, {p.relative_to(self.root).as_posix(): p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
        self.assertEqual(report['changed_pixels'], 201)
        self.assertEqual(report['generic_crossing_opportunities'], 12)
        self.assertFalse(report['physical_banks_or_navigation_qualified_here'])
        self.assertFalse(report['actual_all_native_hashes_checked_here'])

    def test_unselected_prefix_does_not_normalize_any_manifest(self):
        del self.current['kizilirmak_map_amendment']
        view, restored, report = guard.unwind_kizilirmak(self.root, self.current)
        self.assertIs(view, self.current); self.assertIsNone(restored); self.assertIsNone(report)

    def test_wrong_selector_or_owner_rejects(self):
        self.current['kizilirmak_map_amendment'] = 'elsewhere.json'; self.rejected('selected exact owner')
        self.current['kizilirmak_map_amendment'] = guard.KIZ_RECEIPT
        self.current['kizilirmak_map_amendment_owner_commit'] = 'a'*40; self.rejected('selected exact owner')

    def test_missing_extra_or_wrong_receipt_identity_rejects(self):
        original = copy.deepcopy(self.receipt)
        for change in ('missing', 'extra', 'baseline', 'owner'):
            self.receipt = copy.deepcopy(original)
            if change == 'missing': del self.receipt['pixels']
            elif change == 'extra': self.receipt['ignored'] = True
            elif change == 'baseline': self.receipt['baseline_commit'] = '0'*40
            else: self.receipt['owner_commit'] = '0'*40
            self.rejected('schema or identity')

    def test_frozen_parent_build_and_receipt_cannot_be_replaced(self):
        self.write(guard.KIZ_FOLDER+'/baseline/CURRENT-BUILD.json', encoded(self.baseline)+b' ')
        self.rejected('Frozen b2 build')
        self.write(guard.KIZ_FOLDER+'/baseline/CURRENT-BUILD.json', encoded(self.baseline))
        self.write(guard.RECEIPT, self.parent_receipt+b' '); self.rejected('accepted b2')

    def test_frame_type_and_old_receipt_binding_changes_reject(self):
        self.current['frame']['width'] = 201.0; self.rejected('predecessor binding')
        self.current['frame']['width'] = 201
        self.current['region_map_amendment_owner_commit'] = 'c'*40; self.rejected('predecessor binding')

    def test_native_inventory_and_other_native_identity_changes_reject(self):
        item = self.current['native_data'].pop('unchanged/0'); self.rejected('inventory')
        self.current['native_data']['unchanged/0'] = item
        self.current['native_data']['unchanged/0']['sha256'] = '0'*64; self.rejected('undeclared native')

    def test_actual_hash_and_noninteger_manifest_sizes_reject(self):
        self.features += b' '; self.rejected('Actual Kizilirmak')
        self.features = self.features[:-1]
        self.current['native_data']['unchanged/0']['bytes'] = 9.0; self.rejected('file identity')

    def test_missing_or_extra_pixel_rejects(self):
        original = copy.deepcopy(self.receipt['pixels'])
        for pixels in (original[:-1], original+original[:1]):
            self.receipt['pixels'] = pixels; self.rejected('201 declared')

    def test_boolean_game_coordinates_and_duplicate_pixels_reject(self):
        self.receipt['pixels'][1]['game_xy'][1] = True; self.rejected('coordinates')
        self.receipt['pixels'][1]['game_xy'][1] = 1
        self.receipt['pixels'][1] = self.receipt['pixels'][0]; self.rejected('duplicate')

    def test_wrong_after_and_nonblack_before_reject(self):
        self.receipt['pixels'][1]['after_RGB'] = [0, 255, 255]; self.rejected('after-value')
        self.receipt['pixels'][1]['after_RGB'] = [0, 0, 255]
        self.receipt['pixels'][1]['before_RGB'] = [0, 0, 255]; self.rejected('feature category')

    def test_green_crossing_and_second_source_reject_even_when_resealed(self):
        original = self.features
        for color, pattern in [([0, 255, 0], 'feature category'), ([255, 255, 255], 'source/color')]:
            self.image[1][1] = tuple(color); self.features = tga(self.image)
            self.receipt['pixels'][1]['after_RGB'] = color; self.reseal(); self.rejected(pattern)
        self.features = original

    def test_same_cells_in_wrong_order_reject(self):
        self.receipt['pixels'][10], self.receipt['pixels'][11] = self.receipt['pixels'][11], self.receipt['pixels'][10]
        self.rejected('not cardinal')

    def test_undeclared_pixel_and_footer_reject_even_when_resealed(self):
        original = self.features
        raw = bytearray(original); raw[18] = 255; self.features = bytes(raw); self.reseal()
        self.rejected('does not reconstruct exact b2')
        raw = bytearray(original); raw[-1] ^= 1; self.features = bytes(raw); self.reseal()
        self.rejected('does not reconstruct exact b2')

    def test_missing_or_duplicate_crossing_inventory_rejects(self):
        self.receipt['generic_crossings'] = self.crossings[:-1]; self.rejected('requires12')
        self.receipt['generic_crossings'] = self.crossings[:-1]+self.crossings[:1]; self.rejected('exactly20')

    def test_crossing_span_cannot_include_source_or_unlisted_cells(self):
        self.receipt['generic_crossings'][0]['span_image_xy'][0] = [0, 1]; self.rejected('cyan span')

    def test_anchor_spacing_is_a_path_distance_not_a_pixel_distance_claim(self):
        self.receipt['generic_crossings'][1]['anchor_image_xy'] = [41, 1]
        self.rejected('16-edge spacing')

    def test_pointer_only_new_feature_payload_rejects(self):
        self.features = b'version https://git-lfs.github.com/spec/v1\n'; self.reseal(); self.rejected('Unhydrated')


if __name__ == '__main__':
    unittest.main()
