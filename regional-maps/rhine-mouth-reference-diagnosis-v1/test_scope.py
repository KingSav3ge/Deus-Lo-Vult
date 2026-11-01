"""Real-source identity, registration, chronology and preservation guards."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

import diagnose_scope as d

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


class ScopeGuards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.consumer=d.old_consumer(ROOT)
        cls.config=d.read(ROOT/'regional-maps/old-world-physical-v1/inputs/projection.json')
        cls.features=d.raw_features(ROOT)
        cls.path=cls.consumer.river_path(cls.consumer.decode(ROOT/'data/world/maps/base/map_features.tga'))

    def test_actual_excluded_feature_explains_a_different_question_not_a_replacement_score(self):
        selected=[f for f in self.features if f['properties'].get('name','').strip() in ['Rhein','Rein Anteriur'] and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
        excluded=[f for f in self.features if f['properties'].get('name','').strip()=='Alter Rhein' and f['properties'].get('hoc')=='Natural' and f['geometry']['type']=='LineString']
        self.assertEqual((len(selected),len(excluded)),(19,7))
        a=d.nearest(d.TARGET,d.projected_segments(selected,self.config),self.config['metres_per_projected_pixel'])
        b=d.nearest(d.TARGET,d.projected_segments(excluded,self.config),self.config['metres_per_projected_pixel'])
        self.assertAlmostEqual(a['distance_projected_m'],16330.714011791892,places=7)
        self.assertAlmostEqual(b['distance_projected_m'],946.1624172167398,places=7)
        self.assertEqual((a['segment_index_zero_based'],b['segment_index_zero_based']),(12,3))
        self.assertNotEqual(a['featureId'],b['featureId'])

    def test_primary_source_reproduces_all35_native_nodes_without_a_new_raster(self):
        r=d.replay_primary_generator(ROOT,self.config,self.consumer,self.path)
        self.assertTrue(r['exact_35_node_sequence_reproduced'])
        self.assertEqual(r['image_xy'],[list(p) for p in self.path])
        self.assertEqual(r['primary_River_line1_last2_vertices'][-1],[9.554384,47.511157])

    def test_changed_primary_source_is_rejected_despite_a_recovery_claim(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);(p/'inputs').mkdir()
            for name in ['ne50-generator.geojson','archived-generator-source-receipt.json']:
                shutil.copy2(HERE/'inputs'/name,p/'inputs'/name)
            f=p/'inputs/ne50-generator.geojson';raw=f.read_bytes();f.write_bytes(raw.replace(b'9.554384',b'9.654384',1))
            with mock.patch.object(d,'HERE',p):
                with self.assertRaisesRegex(ValueError,'Recovered primary source must match archived exact bytes'):
                    d.replay_primary_generator(ROOT,self.config,self.consumer,self.path)

    def test_requested_map_year_is_not_automatically_its_sheet_publication_year(self):
        r=d.map_dates(HERE/'inputs/maps')
        self.assertEqual(r['siegfried-1890']['point_sheet_metadata']['releasekey'],1885)
        self.assertEqual(r['siegfried-1930']['point_sheet_metadata']['releasekey'],1928)
        self.assertFalse(r['siegfried-1890']['whole_mosaic_uniform_sheet_date_certified'])

    def test_wrong_time_request_cannot_be_relabelled_as1890_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);shutil.copytree(HERE/'inputs/maps',p/'maps');shutil.copy2(HERE/'inputs/map-layer-definitions.json',p/'map-layer-definitions.json')
            f=p/'maps/siegfried-1890.png.receipt.json';r=json.loads(f.read_text());r['url']=r['url'].replace('TIME=1890','TIME=1930');f.write_text(json.dumps(r))
            with self.assertRaisesRegex(ValueError,'Historical map time request changed'):d.map_dates(p/'maps')

    def test_metadata_must_be_queried_at_the_actual_endpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);shutil.copytree(HERE/'inputs/maps',p/'maps');shutil.copy2(HERE/'inputs/map-layer-definitions.json',p/'map-layer-definitions.json')
            f=p/'maps/dufour-metadata.json.receipt.json';r=json.loads(f.read_text());r['url']=r['url'].replace('9.5476833','8.5476833');f.write_text(json.dumps(r))
            with self.assertRaisesRegex(ValueError,'Actual endpoint metadata query'):d.map_dates(p/'maps')

    def test_existing_evidence_is_preserved_before_any_output(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp);f=p/'existing-receipt';f.write_bytes(b'preserve')
            with self.assertRaisesRegex(ValueError,'output must be new'):d.main(ROOT,p)
            self.assertEqual(f.read_bytes(),b'preserve')
            self.assertEqual(list(p.iterdir()),[f])


if __name__=='__main__':unittest.main(verbosity=2)
