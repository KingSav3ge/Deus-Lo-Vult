import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('faction_ids',ROOT/'tools/faction_ids.py')
m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
DATA=json.loads((ROOT/'config/faction-id-aliases-v1.json').read_bytes())

class FactionIdTests(unittest.TestCase):
    def setUp(self):self.ids=m.FactionIds(DATA)
    def test_complete_counts(self):
        self.assertEqual((len(self.ids.project),len(self.ids.pool)),(93,526))
        self.assertEqual(DATA['counts']['changed_project_spellings'],44)
    def test_current_misleading_slots_have_explicit_ids(self):
        for old,new in [('spain','castile'),('milan','lombard_league'),('russia','novgorod'),('timurids','georgia'),('elo','jerusalem'),('lit','lithuania')]:
            self.assertEqual(self.ids.resolve(old,namespace='native',context=self.ids.context),new)
    def test_all_native_aliases_roundtrip(self):
        for native,project in self.ids.native.items():
            self.assertEqual(self.ids.to_native(project,context=self.ids.context),native)
    def test_all_pool_aliases_roundtrip(self):
        for legacy,canonical in self.ids.pool_legacy.items():
            self.assertEqual(self.ids.resolve(legacy,namespace='pool_legacy'),canonical)
            self.assertEqual(self.ids.to_legacy_research(canonical),legacy)
    def test_namespaces_are_required_even_for_unique_tokens(self):
        with self.assertRaises(m.NamespaceRequired):self.ids.resolve('england')
    def test_spain_overlap_does_not_redirect_formed_spain(self):
        self.assertEqual(self.ids.resolve('spain',namespace='project'),'spain')
        self.assertEqual(self.ids.resolve('spain',namespace='native',context=self.ids.context),'castile')
        self.assertEqual(self.ids.to_native('spain',context=self.ids.context),'dlva_spain_formed')
    def test_russia_overlap_does_not_redirect_formed_russia(self):
        self.assertEqual(self.ids.resolve('russia',namespace='project'),'russia')
        self.assertEqual(self.ids.resolve('russia',namespace='native',context=self.ids.context),'novgorod')
        self.assertEqual(self.ids.to_native('russia',context=self.ids.context),'dlva_russia_formed')
    def test_timurids_overlap_does_not_redirect_formed_timurids(self):
        self.assertEqual(self.ids.resolve('timurids',namespace='project'),'timurids')
        self.assertEqual(self.ids.resolve('timurids',namespace='native',context=self.ids.context),'georgia')
        self.assertEqual(self.ids.to_native('timurids',context=self.ids.context),'dlva_timurid_empire')
    def test_wrong_or_missing_native_context_rejected(self):
        for context in [None,'1060','some_other_donor_mod']:
            with self.assertRaises(m.ContextRequired):self.ids.resolve('england',namespace='native',context=context)
            with self.assertRaises(m.ContextRequired):self.ids.to_native('england',context=context)
    def test_display_labels_and_case_are_not_identifiers(self):
        for value in ['England','England - Kingdom of England',' england','england ']:
            with self.assertRaises(KeyError):self.ids.resolve(value,namespace='project')
    def test_unknown_namespace_or_key_rejected(self):
        with self.assertRaises(m.NamespaceRequired):self.ids.resolve('england',namespace='auto')
        with self.assertRaises(KeyError):self.ids.resolve('invented_faction',namespace='project')
    def test_no_new_native_allocation_or_rewrite(self):
        self.assertEqual(DATA['native_allocations'],[])
        self.assertEqual(DATA['native_rewrites'],[])
        self.assertTrue(all(not x['runtime_key_changed'] and not x['display_label_changed'] for x in DATA['factions']))
    def test_all_original_actor_records_preserved(self):
        original=json.loads((ROOT/'config/faction-display-names.json').read_bytes())['actors']
        self.assertEqual({x['native_slot_key']:x['source_record'] for x in DATA['factions']},{x['canonical_id']:x for x in original})
    def test_all_original_pool_records_and_dates_preserved(self):
        original=json.loads((ROOT/'historical-registry/research/dynamic-faction-pool-v1/faction_research_pool.json').read_bytes())
        self.assertEqual({x['legacy_research_key']:x['source_record'] for x in DATA['pool_records']},{x['research_key']:x for x in original})
    def test_standard_keys_are_ascii_snake_case(self):
        for key in [*self.ids.project,*self.ids.pool]:
            self.assertTrue(key.isascii());self.assertRegex(key,r'^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$')
            self.assertFalse(key.startswith('dlva_'))
    def test_source_record_digests_are_exact(self):
        for row in [*DATA['factions'],*DATA['pool_records']]:
            raw=json.dumps(row['source_record'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()
            self.assertEqual(hashlib.sha256(raw).hexdigest(),row['source_record_sha256'])
    def test_project_duplicate_or_native_duplicate_rejected(self):
        for field in ['project_id','native_slot_key']:
            data=copy.deepcopy(DATA);data['factions'][1][field]=data['factions'][0][field]
            with self.assertRaises(ValueError):m.FactionIds(data)
    def test_pool_duplicate_or_legacy_duplicate_rejected(self):
        for field in ['pool_id','legacy_research_key']:
            data=copy.deepcopy(DATA);data['pool_records'][1][field]=data['pool_records'][0][field]
            with self.assertRaises(ValueError):m.FactionIds(data)
    def test_native_alias_cannot_be_detached_from_source_record(self):
        data=copy.deepcopy(DATA);data['factions'][0]['source_record']['canonical_id']='invented'
        with self.assertRaises(ValueError):m.FactionIds(data)
    def test_pool_cannot_allocate_a_native_slot(self):
        data=copy.deepcopy(DATA);data['pool_records'][0]['native_slot']='england'
        with self.assertRaises(ValueError):m.FactionIds(data)
    def test_invalid_new_id_and_incomplete_count_rejected(self):
        for key in ['Invalid Name','../england','england__two','england-2']:
            data=copy.deepcopy(DATA);data['factions'][0]['project_id']=key
            with self.assertRaises(ValueError):m.FactionIds(data)
        data=copy.deepcopy(DATA);data['counts']['factions']=92
        with self.assertRaises(ValueError):m.FactionIds(data)
    def test_frozen_ids_do_not_follow_presentation_changes(self):
        data=copy.deepcopy(DATA);data['factions'][0]['display_label_override']='Changed label'
        self.assertEqual(m.FactionIds(data).resolve('england',namespace='project'),'england')
    def test_missing_context_cannot_disable_guard(self):
        for context in [None,'','invalid context']:
            data=copy.deepcopy(DATA);data['native_alias_context']=context
            with self.assertRaises(ValueError):m.FactionIds(data)
    def test_original_metadata_drift_rejected(self):
        for domain in ['factions','pool_records']:
            data=copy.deepcopy(DATA);data[domain][0]['source_record']['unexpected']='change'
            with self.assertRaises(ValueError):m.FactionIds(data)
    def test_baseline_source_pins_exact(self):
        self.assertTrue(m.check_source_pins(DATA,ROOT))
    def test_source_drift_or_path_escape_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'x').write_bytes(b'bad')
            d=dict(baseline_file_pins=[dict(repository_path='x',bytes=3,sha256='0'*64)])
            with self.assertRaises(ValueError):m.check_source_pins(d,root)
            d['baseline_file_pins'][0]['repository_path']='../outside'
            with self.assertRaises(ValueError):m.check_source_pins(d,root)

if __name__=='__main__':unittest.main(verbosity=2)
