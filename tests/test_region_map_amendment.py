"""Adversarial rollback fixtures; synthetic geometry is not a map-owner candidate."""
import copy
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify_region_map_amendment as guard


def encoded(value):
    return (json.dumps(value, indent=2) + '\n').replace('\n', '\r\n').encode('utf-8')


def tga(colors, width=4, height=3):
    header = struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 24, 0)
    body = b''.join(bytes(color[::-1]) for row in reversed(colors) for color in row)
    return header + body + b'\0' * 8 + b'TRUEVISION-XFILE.\0'


class RegionAmendment(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.colors = [(10, 20, 30), (40, 50, 60), (70, 80, 90)]
        self.before_image = [[self.colors[y]] * 4 for y in range(3)]
        self.before_map = tga(self.before_image)
        image = copy.deepcopy(self.before_image)
        image[0][0] = self.colors[1]
        self.map = tga(image)
        self.before_rows = [dict(index=i + 1, region='Region' + str(i + 1),
                                 rgb=list(color), candidate_tiles=4, owner='')
                            for i, color in enumerate(self.colors)]
        self.rows = copy.deepcopy(self.before_rows)
        self.rows[0]['candidate_tiles'] = 3
        self.rows[1]['candidate_tiles'] = 5
        native = {'unchanged/' + str(i): guard.fingerprint(b'unchanged') for i in range(390)}
        native[guard.REGIONS] = guard.fingerprint(self.before_map)
        self.before_build = dict(frame=dict(width=4, height=3),
            counts=dict(native_data_files=391, region_definitions=3, city_markers=0, port_markers=0),
            native_data=native, native_data_changed_from_previous_edition=False)
        self.build = copy.deepcopy(self.before_build)
        self.build['native_data'][guard.REGIONS] = guard.fingerprint(self.map)
        self.build.update(region_map_amendment=guard.RECEIPT,
                          region_map_amendment_owner_commit='a' * 40,
                          native_data_changed_from_previous_edition=True)
        self.receipt = dict(schema='dlva-b3-region-map-amendment/1',
            baseline_commit=guard.BASELINE_COMMIT, owner_commit='a' * 40,
            region_map=dict(before=guard.fingerprint(self.before_map), after=guard.fingerprint(self.map)),
            crosswalk=dict(before=guard.fingerprint(encoded(self.before_rows)),
                           after=guard.fingerprint(encoded(self.rows)), area_changes=[
                dict(index=1, region='Region1', before_tiles=4, after_tiles=3),
                dict(index=2, region='Region2', before_tiles=4, after_tiles=5)]),
            pixels=[dict(image_xy=[0, 0], game_xy=[0, 2],
                         before_RGB=list(self.colors[0]), after_RGB=list(self.colors[1]))])
        profile = {'CURRENT-BUILD.json': guard.fingerprint(encoded(self.before_build)),
                   guard.CROSSWALK: guard.fingerprint(encoded(self.before_rows))}
        # Only unit fixtures replace pinned fingerprints; production has no override.
        mock_profile = patch.dict(guard.BASELINE_RECORDS, profile, clear=True)
        mock_profile.start(); self.addCleanup(mock_profile.stop)
        self.write(guard.FOLDER + '/baseline/CURRENT-BUILD.json', encoded(self.before_build))
        self.write(guard.FOLDER + '/baseline/' + guard.CROSSWALK, encoded(self.before_rows))
        self.flush()

    def write(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def flush(self):
        self.write('CURRENT-BUILD.json', encoded(self.build))
        self.write('data/' + guard.REGIONS, self.map)
        self.write(guard.CROSSWALK, encoded(self.rows))
        self.write(guard.RECEIPT, encoded(self.receipt))

    def rejected(self, pattern=None):
        self.flush()
        with self.assertRaisesRegex(ValueError, pattern or '.'):
            guard.reconstruct(self.root)

    def refresh_map_claims(self):
        self.build['native_data'][guard.REGIONS] = guard.fingerprint(self.map)
        self.receipt['region_map']['after'] = guard.fingerprint(self.map)

    def refresh_crosswalk_claims(self):
        self.receipt['crosswalk']['after'] = guard.fingerprint(encoded(self.rows))

    def test_complete_delta_restores_exact_tga_and_crlf_crosswalk(self):
        proof = guard.reconstruct(self.root)
        self.assertEqual(proof.regions, self.before_map)
        self.assertEqual(proof.crosswalk, encoded(self.before_rows))
        self.assertEqual(proof.build, self.before_build)
        self.assertFalse(proof.report['actual_all_native_hashes_checked_here'])
        self.assertFalse(proof.report['geographic_or_editor_native_runtime_qualification'])

    def test_actual_bottom_up_bgr_layout_and_game_coordinates(self):
        proof = guard.reconstruct(self.root)
        self.assertEqual(proof.regions[18:21], bytes(self.colors[2][::-1]))
        self.assertEqual(proof.regions[18 + 3 * 8:18 + 3 * 9], bytes(self.colors[0][::-1]))

    def test_extra_current_pixel_rejects_even_after_resealing_manifest(self):
        self.map = self.map[:18] + bytes(self.colors[0][::-1]) + self.map[21:]
        self.refresh_map_claims()
        self.rejected('does not reconstruct b3')

    def test_missing_and_duplicate_pixels_reject(self):
        original = copy.deepcopy(self.receipt['pixels'])
        for pixels in ([], original * 2):
            with self.subTest(pixels=len(pixels)):
                self.receipt['pixels'] = pixels
                self.rejected()

    def test_out_of_bounds_and_boolean_coordinates_reject(self):
        for point in ([4, 0], [-1, 0], [0, 3], [False, 0], [0.0, 0]):
            with self.subTest(point=point):
                self.receipt['pixels'][0]['image_xy'] = point
                self.rejected()

    def test_game_coordinate_mismatch_and_boolean_reject(self):
        for game in ([0, 0], [False, 2], [0, 2.0]):
            self.receipt['pixels'][0]['game_xy'] = game
            self.rejected('coordinates')

    def test_wrong_before_value_cannot_restore_baseline(self):
        self.receipt['pixels'][0]['before_RGB'] = list(self.colors[2])
        self.rejected('does not reconstruct b3')

    def test_wrong_after_value_rejects(self):
        self.receipt['pixels'][0]['after_RGB'] = list(self.colors[2])
        self.rejected('after-value')

    def test_reserved_marker_and_water_changes_reject(self):
        for color in ([0, 0, 0], [255, 255, 255], [41, 140, 233]):
            self.receipt['pixels'][0]['before_RGB'] = color
            self.rejected('reserved')

    def test_unregistered_and_malformed_rgb_reject(self):
        for color in ([1, 2, 3], [True, 20, 30], [256, 20, 30], [10, 20]):
            self.receipt['pixels'][0]['before_RGB'] = color
            self.rejected()

    def test_unchanged_pixel_or_extra_row_field_rejects(self):
        self.receipt['pixels'][0]['before_RGB'] = list(self.colors[1])
        self.rejected('unchanged')
        self.receipt['pixels'][0]['before_RGB'] = list(self.colors[0])
        self.receipt['pixels'][0]['ignored'] = True
        self.rejected('pixel row')

    def test_tga_header_and_footer_tamper_reject_after_resealing(self):
        original = self.map
        for offset in (17, len(original) - 1):
            raw = bytearray(original); raw[offset] ^= 1; self.map = bytes(raw)
            self.refresh_map_claims()
            self.rejected()

    def test_unhydrated_map_rejects(self):
        self.map = b'version https://git-lfs.github.com/spec/v1\n'
        self.refresh_map_claims()
        self.rejected('Unhydrated')

    def test_baseline_bytes_cannot_impersonate_declared_successor(self):
        self.map = self.before_map
        self.rejected('Current region bytes')

    def test_verification_is_repeatable_and_does_not_write_inputs(self):
        before = {p.relative_to(self.root).as_posix(): guard.fingerprint(p.read_bytes())
                  for p in self.root.rglob('*') if p.is_file()}
        one, two = guard.reconstruct(self.root), guard.reconstruct(self.root)
        self.assertEqual(one, two)
        after = {p.relative_to(self.root).as_posix(): guard.fingerprint(p.read_bytes())
                 for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)

    def test_normalized_manifest_requires_the_actual_declared_input(self):
        self.assertEqual(guard.predecessor_native_manifest(self.root, self.build['native_data']),
                         self.before_build['native_data'])
        wrong = copy.deepcopy(self.build['native_data'])
        wrong['unchanged/0']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'Caller native manifest'):
            guard.predecessor_native_manifest(self.root, wrong)

    def test_undeclared_native_manifest_change_and_file_inventory_reject(self):
        self.build['native_data']['unchanged/0']['sha256'] = '0' * 64
        self.rejected('Undeclared native')
        self.build['native_data']['unchanged/0'] = guard.fingerprint(b'unchanged')
        del self.build['native_data']['unchanged/1']
        self.rejected('Undeclared native')

    def test_noninteger_native_size_cannot_pass_equality(self):
        self.build['native_data']['unchanged/0']['bytes'] = 9.0
        self.rejected('file identity')

    def test_baseline_pin_or_snapshot_tamper_rejects(self):
        self.receipt['baseline_commit'] = '0' * 40
        self.rejected('schema or baseline')
        self.receipt['baseline_commit'] = guard.BASELINE_COMMIT
        self.write(guard.FOLDER + '/baseline/' + guard.CROSSWALK,
                   encoded(self.before_rows) + b' ')
        self.rejected('Frozen b3 snapshot')

    def test_owner_selection_or_change_flag_cannot_be_forged_by_coercion(self):
        for owner in ('b' * 40, guard.BASELINE_COMMIT, 'A' * 40):
            self.receipt['owner_commit'] = owner
            self.rejected('Owner delivery')
        self.receipt['owner_commit'] = 'a' * 40
        for flag in (False, 1, None):
            self.build['native_data_changed_from_previous_edition'] = flag
            self.rejected('declaration')

    def test_wrong_crosswalk_area_rejects_after_resealing(self):
        self.rows[0]['candidate_tiles'] = 2
        self.refresh_crosswalk_claims()
        self.rejected('area differs')

    def test_missing_duplicate_extra_area_receipts_reject(self):
        original = copy.deepcopy(self.receipt['crosswalk']['area_changes'])
        for rows in ([], original[:1], original + original[:1], original[::-1]):
            self.receipt['crosswalk']['area_changes'] = rows
            self.rejected('inventory incomplete')

    def test_boolean_area_receipt_rejects(self):
        self.receipt['crosswalk']['area_changes'][0]['index'] = True
        self.rejected('change row')

    def test_unrelated_crosswalk_owner_field_rejects(self):
        self.rows[0]['owner'] = 'england'
        self.refresh_crosswalk_claims()
        self.rejected('Unrelated crosswalk')

    def test_crosswalk_formatting_cannot_be_silently_normalized(self):
        raw = json.dumps(self.rows).encode('utf-8')
        self.write(guard.CROSSWALK, raw)
        self.receipt['crosswalk']['after'] = guard.fingerprint(raw)
        self.write(guard.RECEIPT, encoded(self.receipt))
        with self.assertRaisesRegex(ValueError, 'outside declared tokens'):
            guard.reconstruct(self.root)

    def test_duplicate_and_nonfinite_json_reject(self):
        for raw in (b'{"a":1,"a":2}', b'{"a":NaN}', b'{"a":1e999}'):
            with self.assertRaises(ValueError):
                guard.strict_json(raw)

    def test_non_object_current_build_is_a_controlled_rejection(self):
        for value in ([], None, True, 'not a build'):
            self.write('CURRENT-BUILD.json', encoded(value))
            with self.assertRaisesRegex(ValueError, 'JSON object'):
                guard.reconstruct(self.root)
            with self.assertRaisesRegex(ValueError, 'JSON object'):
                guard.predecessor_native_manifest(self.root, {})

    def test_numeric_frame_or_count_coercion_rejects(self):
        self.build['frame']['width'] = 4.0
        self.rejected('declaration')
        self.build['frame']['width'] = 4
        self.build['counts']['city_markers'] = False
        self.rejected('declaration')

    def test_unselected_amendment_rejects_without_implicit_normalization(self):
        del self.build['region_map_amendment']
        self.rejected('not selected')
        self.assertEqual(guard.predecessor_native_manifest(self.root, self.build['native_data']),
                         self.build['native_data'])


class RouteFeatureAmendment(unittest.TestCase):
    """Full consumer fixtures for the closed six-cell route profile."""
    write = RegionAmendment.write
    rejected = RegionAmendment.rejected

    def setUp(self):
        RegionAmendment.setUp(self)
        image = [[(0, 0, 0)] * 4 for _ in range(3)]
        points = [(x, y) for y in range(2) for x in range(3)]
        for i, (x, y) in enumerate(points):
            image[y][x] = (0, 0, 255) if i % 2 else (0, 0, 0)
        self.before_features = tga(image)
        self.feature_pixels = []
        for x, y in points:
            before = image[y][x]
            after = (0, 0, 0) if before[2] else (0, 0, 255)
            image[y][x] = after
            self.feature_pixels.append(dict(image_xy=[x, y], game_xy=[x, 2 - y],
                before_RGB=list(before), after_RGB=list(after)))
        self.features = tga(image)
        for build in (self.before_build, self.build):
            del build['native_data']['unchanged/389']
            build['native_data'][guard.FEATURES] = guard.fingerprint(self.before_features)
        self.build['native_data'][guard.FEATURES] = guard.fingerprint(self.features)
        self.receipt.update(feature_map=dict(before=guard.fingerprint(self.before_features),
            after=guard.fingerprint(self.features), kind='six_route_only_black_blue_cells'),
            feature_pixels=self.feature_pixels)
        guard.BASELINE_RECORDS['CURRENT-BUILD.json'] = guard.fingerprint(encoded(self.before_build))
        self.write(guard.FOLDER + '/baseline/CURRENT-BUILD.json', encoded(self.before_build))
        self.flush()

    def flush(self):
        RegionAmendment.flush(self)
        if hasattr(self, 'features'):
            self.write('data/' + guard.FEATURES, self.features)

    def reseal(self):
        self.build['native_data'][guard.FEATURES] = guard.fingerprint(self.features)
        self.receipt['feature_map']['after'] = guard.fingerprint(self.features)

    def test_both_rasters_restore_exact_predecessors(self):
        proof = guard.reconstruct(self.root)
        self.assertEqual(proof.regions, self.before_map)
        self.assertEqual(proof.features, self.before_features)
        self.assertEqual(proof.report['changed_feature_pixels'], 6)
        self.assertEqual(proof.report['changed_native_paths'], sorted([guard.REGIONS, guard.FEATURES]))

    def test_feature_fields_require_complete_pair_and_closed_profile(self):
        original = copy.deepcopy(self.receipt)
        for key in ('feature_map', 'feature_pixels'):
            self.receipt = copy.deepcopy(original)
            del self.receipt[key]
            self.rejected('schema or baseline')
        self.receipt = original
        self.receipt['feature_map']['kind'] = 'arbitrary_new_rivers'
        self.rejected('profile differs')

    def test_missing_duplicate_and_boolean_feature_coordinates_reject(self):
        original = copy.deepcopy(self.receipt['feature_pixels'])
        for pixels in (original[:-1], original[:5] + original[:1]):
            self.receipt['feature_pixels'] = pixels
            self.rejected()
        self.receipt['feature_pixels'] = original
        self.receipt['feature_pixels'][0]['image_xy'][0] = False
        self.rejected('coordinates')

    def test_feature_sources_crossings_or_wrong_after_values_reject(self):
        original = copy.deepcopy(self.receipt['feature_pixels'])
        for color in ([255, 255, 255], [0, 255, 0], [0, 0, 0]):
            self.receipt['feature_pixels'] = copy.deepcopy(original)
            self.receipt['feature_pixels'][0]['after_RGB'] = color
            self.rejected('black/blue')
        self.receipt['feature_pixels'] = original
        self.receipt['feature_pixels'][0]['before_RGB'], self.receipt['feature_pixels'][0]['after_RGB'] = (
            self.receipt['feature_pixels'][0]['after_RGB'], self.receipt['feature_pixels'][0]['before_RGB'])
        self.rejected('after-value')

    def test_extra_feature_pixel_rejects_even_when_resealed(self):
        raw = bytearray(self.features)
        raw[18] = 255  # undeclared bottom-left blue channel
        self.features = bytes(raw)
        self.reseal()
        self.rejected('Feature delta does not reconstruct b3')

    def test_feature_header_footer_and_pointer_reject(self):
        original = self.features
        for offset in (17, len(original) - 1):
            raw = bytearray(original); raw[offset] ^= 1; self.features = bytes(raw)
            self.reseal()
            self.rejected()
        self.features = b'version https://git-lfs.github.com/spec/v1\n'
        self.reseal()
        self.rejected('Unhydrated')


class ProvisionalPortAssociation(unittest.TestCase):
    """A tiny closed-profile fixture; no real map or historical harbor is created."""
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.a, self.b, self.c = (10, 20, 30), (40, 50, 60), (70, 80, 90)
        sea, white = (41, 140, 233), (255, 255, 255)
        image = [[self.a, sea, sea, sea], [self.b, self.a, white, sea],
                 [self.c, self.c, sea, sea]]
        self.before_map = tga(image)
        image[1][1] = self.b
        self.map = tga(image)
        self.before_rows = [dict(index=i + 1, region='Region' + str(i + 1),
             settlement='Town' + str(i + 1), rgb=list(color), candidate_tiles=area,
             ports_game_xy=[[2, 1]] if i == 0 else [], owner='byzantium')
             for i, (color, area) in enumerate(zip((self.a, self.b, self.c), (3, 1, 2)))]
        self.rows = copy.deepcopy(self.before_rows)
        self.rows[0].update(candidate_tiles=1, ports_game_xy=[])
        self.rows[1].update(candidate_tiles=3, ports_game_xy=[[2, 1]])
        self.before_contract = dict(schema_version=4, scenario='unchanged', baseline_marker_pins=[
            dict(region='Region1', settlement='Town1', owner='byzantium', kind='port',
                 port_ordinal=0, game_xy=[2, 1])])
        self.contract_raw = guard.amended_region_contract(encoded(self.before_contract),
            self.before_rows[0], self.before_rows[1], dict(game_xy=[2, 1]))
        self.contract = guard.strict_json(self.contract_raw)
        self.assertEqual(encoded(self.contract), self.contract_raw)
        native = {'unchanged/' + str(i): guard.fingerprint(b'unchanged') for i in range(390)}
        native[guard.REGIONS] = guard.fingerprint(self.before_map)
        self.before_build = dict(frame=dict(width=4, height=3),
            counts=dict(native_data_files=391, region_definitions=3, city_markers=0, port_markers=1),
            native_data=native, native_data_changed_from_previous_edition=False)
        self.build = copy.deepcopy(self.before_build)
        self.build['native_data'][guard.REGIONS] = guard.fingerprint(self.map)
        self.build.update(region_map_amendment=guard.RECEIPT,
            region_map_amendment_owner_commit='a' * 40, native_data_changed_from_previous_edition=True)
        self.association = dict(guard.PROVISIONAL_TIOS_ASSOCIATION, from_index=1,
            from_region='Region1', to_index=2, to_region='Region2', image_xy=[2, 1], game_xy=[2, 1])
        self.receipt = dict(schema='dlva-b3-region-map-amendment/1', baseline_commit=guard.BASELINE_COMMIT,
            owner_commit='a' * 40,
            region_map=dict(before=guard.fingerprint(self.before_map), after=guard.fingerprint(self.map)),
            crosswalk=dict(before=guard.fingerprint(encoded(self.before_rows)),
                after=guard.fingerprint(encoded(self.rows)), area_changes=[
                    dict(index=1, region='Region1', before_tiles=3, after_tiles=1),
                    dict(index=2, region='Region2', before_tiles=1, after_tiles=3)]),
            pixels=[dict(image_xy=[1, 1], game_xy=[1, 1], before_RGB=list(self.a), after_RGB=list(self.b))],
            port_associations=[self.association], region_count_contract=dict(
                before=guard.fingerprint(encoded(self.before_contract)),
                after=guard.fingerprint(encoded(self.contract))))
        for target, replacement in [(guard.BASELINE_RECORDS, {
                'CURRENT-BUILD.json': guard.fingerprint(encoded(self.before_build)),
                guard.CROSSWALK: guard.fingerprint(encoded(self.before_rows))}),
                (guard.BASELINE_REGION_CONTRACT, guard.fingerprint(encoded(self.before_contract))),
                (guard.PROVISIONAL_TIOS_ASSOCIATION, self.association)]:
            mocked = patch.dict(target, replacement, clear=True)
            mocked.start(); self.addCleanup(mocked.stop)
        self.write(guard.FOLDER + '/baseline/CURRENT-BUILD.json', encoded(self.before_build))
        self.write(guard.FOLDER + '/baseline/' + guard.CROSSWALK, encoded(self.before_rows))
        self.write(guard.FOLDER + '/baseline/' + guard.REGION_CONTRACT, encoded(self.before_contract))
        self.flush()

    def write(self, name, raw):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(raw)

    def flush(self):
        for name, raw in [('CURRENT-BUILD.json', encoded(self.build)),
                          ('data/' + guard.REGIONS, self.map),
                          (guard.CROSSWALK, encoded(self.rows)),
                          (guard.REGION_CONTRACT, encoded(self.contract)),
                          (guard.RECEIPT, encoded(self.receipt))]:
            self.write(name, raw)

    def test_answered_association_restores_marker_contract_and_crosswalk(self):
        proof = guard.reconstruct(self.root)
        self.assertEqual(proof.crosswalk, encoded(self.before_rows))
        self.assertEqual(proof.region_contract, encoded(self.before_contract))
        self.assertEqual(proof.regions, self.before_map)
        self.assertEqual(proof.report['provisional_port_associations'], 1)
        self.assertFalse(proof.report['geographic_or_editor_native_runtime_qualification'])

    def test_unknown_duplicate_or_null_association_is_rejected(self):
        original = copy.deepcopy(self.receipt['port_associations'])
        wrong = copy.deepcopy(original); wrong[0]['user_message'] = 'unanswered'
        for value in (wrong, original * 2, [], None):
            self.receipt['port_associations'] = value
            self.flush()
            with self.assertRaises(ValueError):
                guard.reconstruct(self.root)

    def test_area_updates_must_include_the_unchanged_white_marker_carrier(self):
        self.rows[0]['candidate_tiles'] = 2
        self.rows[1]['candidate_tiles'] = 2
        self.receipt['crosswalk']['after'] = guard.fingerprint(encoded(self.rows))
        self.flush()
        with self.assertRaisesRegex(ValueError, 'area differs'):
            guard.reconstruct(self.root)

    def test_duplicate_port_or_owner_changes_cannot_be_blessed(self):
        self.rows[0]['ports_game_xy'] = [[2, 1]]
        self.receipt['crosswalk']['after'] = guard.fingerprint(encoded(self.rows))
        self.flush()
        with self.assertRaisesRegex(ValueError, 'port list'):
            guard.reconstruct(self.root)
        self.rows[0]['ports_game_xy'] = []
        self.rows[1]['owner'] = 'england'
        self.receipt['crosswalk']['after'] = guard.fingerprint(encoded(self.rows))
        self.flush()
        with self.assertRaisesRegex(ValueError, 'Unrelated crosswalk'):
            guard.reconstruct(self.root)

    def test_port_requires_actual_white_pixel_target_carrier_and_sea(self):
        raw = bytearray(self.map)
        # Left cardinal neighbor becomes an unrelated registered region.
        offset = 18 + 3 * ((3 - 1 - 1) * 4 + 1)
        raw[offset:offset + 3] = bytes(self.c[::-1])
        with self.assertRaisesRegex(ValueError, 'carrier or sea adjacency'):
            guard.verify_port_fixture(self.root, bytes(raw), self.receipt, self.before_rows, 4, 3)
        offset = 18 + 3 * ((3 - 1 - 1) * 4 + 2)
        raw[offset:offset + 3] = bytes(self.b[::-1])
        with self.assertRaisesRegex(ValueError, 'port pixel'):
            guard.verify_port_fixture(self.root, bytes(raw), self.receipt, self.before_rows, 4, 3)

    def test_other_marker_contract_changes_reject_even_when_resealed(self):
        self.contract['scenario'] = 'changed'
        self.receipt['region_count_contract']['after'] = guard.fingerprint(encoded(self.contract))
        self.flush()
        with self.assertRaisesRegex(ValueError, 'outside the explicit fixture amendment'):
            guard.reconstruct(self.root)

    def test_frozen_marker_contract_cannot_be_replaced(self):
        self.write(guard.FOLDER + '/baseline/' + guard.REGION_CONTRACT,
                   encoded(self.before_contract) + b' ')
        with self.assertRaisesRegex(ValueError, 'Frozen b3 marker contract'):
            guard.reconstruct(self.root)


if __name__ == '__main__':
    unittest.main()
