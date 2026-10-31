import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from urllib.parse import urlencode
import zipfile

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location('feature_swiss_reference_tests', HERE/'candidate.py')
candidate = importlib.util.module_from_spec(spec)
spec.loader.exec_module(candidate)


def fixture(root, mode='valid'):
    feature = {'featureId': 'river1', 'layerBodId': 'ch.swisstopo.vec200-hydrography',
        'properties': {'name': 'Le Rhône  ', 'hoc': 'Natural'},
        'geometry': {'type': 'LineString', 'coordinates': [[7., 46.1], [7.1, 46.2]]}}
    bbox = [6.8, 46., 8.4, 46.65]
    selected = json.dumps({'type': 'FeatureCollection', 'features': [feature],
        'acquisition_complete': True, 'bounded_geographic_extent': bbox}).encode()
    pages = [[feature]]
    if mode == 'full_final':
        pages = [[feature]*200]
    if mode == 'conflict':
        changed = copy.deepcopy(feature); changed['geometry']['coordinates'][0][0] += .01
        pages = [[feature]*200, [changed]]
    names = []; archive_path = root/'snapshot.zip'
    with zipfile.ZipFile(archive_path, 'w') as archive:
        archive.writestr('selection.json', selected)
        for index, rows in enumerate(pages):
            raw = json.dumps({'results': rows}).encode()
            q = {'geometry': '6.8,46.0,8.4,46.65', 'geometryType': 'esriGeometryEnvelope',
                'layers': 'all:ch.swisstopo.vec200-hydrography', 'tolerance': 0,
                'returnGeometry': 'true', 'geometryFormat': 'geojson', 'sr': 4326,
                'limit': 200, 'offset': index*200}
            receipt = {'url': 'https://api3.geo.admin.ch/rest/services/ech/MapServer/identify?'+urlencode(q),
                       'sha256': hashlib.sha256(raw).hexdigest()}
            if mode == 'raw_hash':
                receipt['sha256'] = '0'*64
            name = f'page{index}.receipt.json'; names.append(name)
            archive.writestr(name, json.dumps(receipt)); archive.writestr(name.replace('.receipt.json', '.json'), raw)
    return {'source_attributions': ['©swisstopo'], 'source_snapshot_archive_path': archive_path.name,
        'source_snapshot_archive_sha256': candidate.c.sha(archive_path),
        'source_geometry_archive_path': 'selection.json',
        'source_geometry_sha256': hashlib.sha256(selected).hexdigest(),
        'source_query_receipt_paths': names, 'reference_bbox_degrees': bbox,
        'source_feature_selector': {'name_stripped': 'Le Rhône', 'hydrographic_origin': 'Natural',
                                    'geometry_type': 'LineString', 'feature_count': 1}}


class SwissReferenceTests(unittest.TestCase):
    def test_selection_reconstructs_from_hashed_complete_raw_responses(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); receipt = fixture(root)
            lines, selection = candidate.swiss_reference(root, receipt)
            self.assertEqual(lines, [[[7., 46.1], [7.1, 46.2]]])
            self.assertEqual(len(selection['features']), 1)

    def test_raw_response_hash_is_verified_inside_the_pinned_snapshot(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); receipt = fixture(root, 'raw_hash')
            with self.assertRaisesRegex(ValueError, 'raw response differs'):
                candidate.swiss_reference(root, receipt)

    def test_a_full_last_page_cannot_be_declared_complete(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); receipt = fixture(root, 'full_final')
            with self.assertRaisesRegex(ValueError, 'first exhausted page'):
                candidate.swiss_reference(root, receipt)

    def test_conflicting_repeated_object_ids_cannot_be_silently_deduplicated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary); receipt = fixture(root, 'conflict')
            with self.assertRaisesRegex(ValueError, 'changed during paginated acquisition'):
                candidate.swiss_reference(root, receipt)

    def test_source_attribution_cannot_be_dropped(self):
        with self.assertRaisesRegex(ValueError, 'preserved source attribution'):
            candidate.swiss_reference(Path('/unused'), {'source_attributions': []})

    def test_unknown_primary_source_does_not_fall_back_to_another_provider(self):
        with self.assertRaisesRegex(ValueError, 'Unsupported primary river reference kind'):
            candidate.reference(Path('/unused'), Path('/unused/spec'), {'source_kind': 'unknown'})


if __name__ == '__main__':
    unittest.main()
