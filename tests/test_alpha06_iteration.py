"""Focused Alpha06 layer/dispatch controls; not a full-source or native pass."""
from pathlib import Path
import copy
import importlib.util
import json
import os
import unittest

ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))

def module(name,relative):
    spec=importlib.util.spec_from_file_location(name,ROOT/relative)
    api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);return api

api=module('alpha06_layer_under_test','tools/alpha06_iteration.py')
current=module('alpha06_current_dispatch_under_test','tools/current_authoring.py')

class Alpha06LayerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata=json.loads((ROOT/'CURRENT-SOURCE-BASELINE.json').read_bytes())
        cls.spec=json.loads((ROOT/'CURRENT-ITERATION.json').read_bytes())
        names={'CURRENT-ITERATION.json',cls.spec['assets_disposition']}
        for key in ['base_native_reference','base_provider_reference','map_component','runtime_target_map']:names.add(cls.spec[key]['path'])
        for paths in cls.spec['contributions'].values():names.update(paths)
        cls.payload={n:(ROOT/n).read_bytes() for n in names}
        component=json.loads(cls.payload[cls.spec['map_component']['path']])
        cls.manifest={'files':{}}
        for row in component['targets']:
            n=row['runtime_target'];physical='authoring/current-source36/'+n
            cls.payload[n]=(ROOT/physical).read_bytes();cls.manifest['files'][n]={'repository_path':physical}
        cls.routes=json.loads(cls.payload[cls.spec['runtime_target_map']['path']])

    def go(self,metadata=None,payload=None,manifest=None,routes=None):
        return api.review(self.metadata if metadata is None else metadata,self.manifest if manifest is None else manifest,
                          self.payload if payload is None else payload,self.routes if routes is None else routes)

    def test_positive_exact_layer(self):
        r=self.go();self.assertEqual((r['active_data_files'],r['provider_routes'],r['native_table_changes']),(414,40,2));self.assertFalse(r['sound_patch_selected'])
    def test_old_source70_dispatch_still_separate(self):
        self.assertFalse(current.alpha06_dispatch({'native_source_result':current.PROJECTION_RESULT}))
    def test_missing_or_wrong_dispatch_refused(self):
        m=copy.deepcopy(self.metadata);del m['alpha06_integration']
        with self.assertRaises(ValueError):current.alpha06_dispatch(m)
        m=copy.deepcopy(self.metadata);m['alpha06_integration']['baseline']='wrong'
        with self.assertRaises(ValueError):current.alpha06_dispatch(m)
    def test_unreviewed_spec_refused(self):
        p=dict(self.payload);p['CURRENT-ITERATION.json']+=b'\n'
        with self.assertRaises(ValueError):self.go(payload=p)
    def test_cross_table_substitution_refused(self):
        p=dict(self.payload);a='data/text/imperial_campaign_regions_and_settlement_names.txt';b='data/text/english/imperial_campaign_regions_and_settlement_names.txt';p[a]=p[b]
        with self.assertRaises(ValueError):self.go(payload=p)
    def test_stale_source70_table_refused(self):
        p=dict(self.payload);n='data/text/imperial_campaign_regions_and_settlement_names.txt';p[n]=p[n][:-42]
        with self.assertRaises(ValueError):self.go(payload=p)
    def test_unrelated_native_core_pin_change_refused(self):
        m=copy.deepcopy(self.metadata);m['active_authoring_data']['data/descr_sm_factions.txt']['sha256']='0'*64
        with self.assertRaises(ValueError):self.go(metadata=m)
    def test_legacy_root_mapping_refused(self):
        m=copy.deepcopy(self.manifest);n='data/text/english/imperial_campaign_regions_and_settlement_names.txt';m['files'][n]['repository_path']=n
        with self.assertRaises(ValueError):self.go(manifest=m)
    def test_old_provider_route_change_refused(self):
        r=copy.deepcopy(self.routes);r['targets'][0]['after']['sha256']='0'*64
        with self.assertRaises(ValueError):self.go(routes=r)
    def test_native_pass_promotion_refused(self):
        m=copy.deepcopy(self.metadata);m['native_qualified']=True
        with self.assertRaises(ValueError):self.go(metadata=m)
    def test_qa_template_remains_unrun(self):
        p=dict(self.payload);n='reports/systems-alpha06-halfpoint-qa-20261116/EVIDENCE-TEMPLATE.json';v=json.loads(p[n]);v['stages'][0]['outcome']='OBSERVED_PASS';p[n]=json.dumps(v).encode()
        with self.assertRaises(ValueError):self.go(payload=p)
    def test_sound_proposal_cannot_become_patch(self):
        p=dict(self.payload);n=self.spec['assets_disposition'];v=json.loads(p[n]);v['runtime_patch_selected']=True;p[n]=json.dumps(v).encode()
        with self.assertRaises(ValueError):self.go(payload=p)

if __name__=='__main__':unittest.main()
