"""Policy, metadata, roster, economy, publication and full-source regressions."""
import copy
import hashlib
import json
import sys
import tempfile
import types
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent
source = ROOT / 'tiered_garrisons.py'
if not source.is_file():
    source = ROOT.parent / 'tools/review_1180_garrison_progression.py'
ALLOW_FULL_SOURCE_FIXTURE = '--allow-recursive-fixture' in sys.argv
if ALLOW_FULL_SOURCE_FIXTURE:
    sys.argv.remove('--allow-recursive-fixture')
if '--fixtures' in sys.argv:
    position = sys.argv.index('--fixtures')
    ROOT = Path(sys.argv[position + 1]).resolve()
    del sys.argv[position:position + 2]
    source = Path(__file__).resolve().parent.parent / 'tools/review_1180_garrison_progression.py'
POLICY_PATH = ROOT / 'POLICY.json'
if not POLICY_PATH.is_file():
    POLICY_PATH = Path(__file__).resolve().parents[1] / 'authoring/campaigns/1180/garrison-progression-policy.json'

t = types.ModuleType('verified_tier_policy_test_source')
t.__file__ = str(source)
exec(compile(source.read_bytes(), str(source), 'exec'), t.__dict__)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads(POLICY_PATH.read_bytes())

    def levels(self, kind, level, count, extra):
        site = {'kind': kind, 'level': level, 'buildings': []}
        normal = t.target(self.p, site, False)
        capital = t.target(self.p, site, True)
        unknown = t.target(self.p, site, None)
        self.assertEqual(len(normal['slots']), count)
        self.assertEqual(len(capital['slots']), count + 1)
        self.assertEqual(capital['slots'][-1], extra)
        self.assertEqual(unknown['slots'], normal['slots'])
        self.assertTrue(unknown['capital_authority_hold'])
        self.assertFalse(normal['capital_authority_hold'])

    def test_city_tier1_basic_even_capital(self):
        self.levels('city', 'village', 1, 'BASIC')
        self.assertEqual(t.target(self.p, {'kind':'city','level':'village','buildings':[]}, True)['slots'], ['BASIC','BASIC'])

    def test_city_tier2(self): self.levels('city', 'town', 2, 'TRAINED')
    def test_city_tier3(self): self.levels('city', 'large_town', 3, 'TRAINED')
    def test_city_tier4(self): self.levels('city', 'city', 4, 'ELITE')
    def test_city_tier5(self): self.levels('city', 'large_city', 5, 'ELITE')
    def test_city_tier6(self): self.levels('city', 'huge_city', 6, 'ELITE')
    def test_castle_tier1(self): self.levels('castle', 'village', 2, 'TRAINED')
    def test_castle_tier2(self): self.levels('castle', 'town', 3, 'TRAINED')
    def test_castle_tier3(self): self.levels('castle', 'large_town', 4, 'ELITE')
    def test_castle_tier4(self): self.levels('castle', 'city', 5, 'ELITE')
    def test_castle_tier5(self): self.levels('castle', 'large_city', 6, 'ELITE')

    def test_castle_huge_city_is_unsupported(self):
        with self.assertRaises(ValueError):
            t.target(self.p, {'kind':'castle','level':'huge_city','buildings':[]}, False)

    def test_level_one_capital_cannot_bypass_basic_limit(self):
        self.p['city']['village']['capital_extra'] = ['ELITE']
        with self.assertRaises(ValueError):
            t.target(self.p, {'kind':'city','level':'village','buildings':[]}, True)

    def test_missing_class_rejected(self):
        with self.assertRaises(ValueError): t.target(self.p, {'level':'village'}, False)

    def test_missing_level_rejected(self):
        with self.assertRaises(ValueError): t.target(self.p, {'kind':'city'}, False)

    def test_wrong_capital_type_rejected(self):
        with self.assertRaises(ValueError):
            t.target(self.p, {'kind':'city','level':'village','buildings':[]}, 'London')

    def test_contradictory_city_castle_core_rejected(self):
        for kind, core in [('city','core_castle_building castle'),('castle','core_building wooden_wall')]:
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                t.target(self.p, {'kind':kind,'level':'town','buildings':[core]}, False)

    def test_both_core_types_rejected(self):
        with self.assertRaises(ValueError):
            t.target(self.p, {'kind':'city','level':'town','buildings':['core_building wooden_wall','core_castle_building castle']}, False)


class CapitalTests(unittest.TestCase):
    def setUp(self):
        self.sites = {'r':{'owner':'a'},'s':{'owner':'a'},'t':{'owner':'b'}}
        self.scene = t.meta(b'scn')
        self.doc = {'schema':'dlva-explicit-capital-authority/1','scene':self.scene,'assignments':[]}

    def test_missing_authority_unknown_not_false(self):
        self.assertEqual(t.capital_map(self.doc,self.scene,self.sites,{}), {'r':None,'s':None,'t':None})

    def test_explicit_authority_and_other_owners_unknown(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'TEST_ONLY_ACCEPTED_METADATA.json'
            path.write_bytes(b'SYNTHETIC TEST EVIDENCE: a capital is r')
            row={'owner':'a','region':'r','authority':'accepted_campaign_metadata','locator':'synthetic row a','evidence':{'path':str(path),**t.meta(path.read_bytes())}}
            self.doc['assignments']=[row]
            self.assertEqual(t.capital_map(self.doc,self.scene,self.sites,{}), {'r':True,'s':False,'t':None})

    def test_wrong_scene_rejected(self):
        with self.assertRaises(ValueError): t.capital_map(self.doc,{'bytes':4,'sha256':'other'},self.sites)

    def test_foreign_capital_rejected(self):
        self.doc['assignments']=[{'owner':'a','region':'t'}]
        with self.assertRaises(ValueError): t.capital_map(self.doc,self.scene,self.sites,{})

    def test_unproven_name_based_assignment_rejected(self):
        self.doc['assignments']=[{'owner':'a','region':'r','authority':'looks_like_capital'}]
        with self.assertRaises(ValueError): t.capital_map(self.doc,self.scene,self.sites,{})

    def test_missing_region_rejected(self):
        self.doc['assignments']=[{'owner':'a','region':'nonexistent'}]
        with self.assertRaises(ValueError): t.capital_map(self.doc,self.scene,self.sites,{})

    def test_duplicate_capitals_for_owner_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'TEST_ONLY_EVIDENCE.txt';path.write_bytes(b'synthetic')
            row={'owner':'a','region':'r','authority':'accepted_campaign_metadata','locator':'synthetic','evidence':{'path':str(path),**t.meta(path.read_bytes())}}
            second=copy.deepcopy(row);second['region']='s'
            self.doc['assignments']=[row,second]
            with self.assertRaises(ValueError): t.capital_map(self.doc,self.scene,self.sites,{})

    def test_drifted_capital_evidence_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'TEST_ONLY_EVIDENCE.txt';path.write_bytes(b'synthetic')
            row={'owner':'a','region':'r','authority':'accepted_campaign_metadata','locator':'synthetic','evidence':{'path':str(path),**t.meta(path.read_bytes())}}
            self.doc['assignments']=[row];path.write_bytes(b'changed')
            with self.assertRaises(ValueError): t.capital_map(self.doc,self.scene,self.sites,{})


class RosterAndEconomyTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads(POLICY_PATH.read_bytes())
        self.site={'kind':'city','level':'town','buildings':[],'owner':'a','region':'r','xy':[1,2]}
        self.defs={'Peasants':{'sha256':'a'*64,'ownership':['a'],'category':'infantry','attributes':[],'nominal_upkeep':59,'recruit_cost':590}}
        self.row={'owner':'a','regions':['r'],'unit':'Peasants','band':'BASIC','definition_sha256':'a'*64,'suitability':'EXACT_EXISTING_LOCAL_SOURCE_ROLE','physical_source_binding':{'path':'SYNTHETIC_PLAN_ONLY','bytes':1,'sha256':'b'*64},'historical_local_uniform_claim':False}

    def test_exact_basic_roster_and_actual_costs_size(self):
        result=t.plan_site(self.p,self.site,False,Counter(),Counter(Peasants=1),[self.row],self.defs,{'Peasants':80})
        self.assertEqual(result['proposed_desired_added_companies'], {'Peasants':2})
        self.assertEqual(result['proposed_desired_added_economy'], {'replacement_value_not_debited':1180,'nominal_upkeep_not_native_charges':118,'nominal_EDU_soldiers_not_native_unit_scale':160})
        self.assertEqual(result['quantity_difference_from_current_if_all_roles_supported'],1)

    def test_original_strength_separate_not_double_added(self):
        result=t.plan_site(self.p,self.site,False,Counter(Peasants=2),Counter(),[self.row],self.defs,{'Peasants':80})
        self.assertEqual(result['proposed_desired_added_companies'],{})
        self.assertEqual(result['original_company_count'],2)
        self.assertFalse(result['full_tiered_garrison_qualified'])

    def test_unknown_capital_retains_hold(self):
        result=t.plan_site(self.p,self.site,None,Counter(),Counter(Peasants=2),[self.row],self.defs,{'Peasants':80})
        self.assertTrue(result['capital_authority_hold'])
        self.assertFalse(result['full_tiered_garrison_qualified'])

    def test_capital_missing_trained_role_explicit(self):
        result=t.plan_site(self.p,self.site,True,Counter(),Counter(),[self.row],self.defs,{'Peasants':80})
        self.assertEqual(result['missing_exact_roster_bands'],['TRAINED'])

    def test_wrong_region_no_fallback(self):
        self.row['regions']=['elsewhere']
        self.assertIsNone(t.choose('BASIC','a','r',[self.row],self.defs))

    def test_wrong_faction_no_fallback(self):
        self.row['owner']='b'
        self.assertIsNone(t.choose('BASIC','a','r',[self.row],self.defs))

    def test_actual_ownership_rejected(self):
        self.defs['Peasants']['ownership']=['b']
        with self.assertRaises(ValueError): t.choose('BASIC','a','r',[self.row],self.defs)

    def test_wrong_definition_rejected(self):
        self.row['definition_sha256']='stale'
        with self.assertRaises(ValueError): t.choose('BASIC','a','r',[self.row],self.defs)

    def test_mounted_or_mercenary_or_general_not_ordinary_foot(self):
        for attr in ['mercenary_unit','general_unit','gunpowder_unit']:
            self.defs['Peasants']['attributes']=[attr]
            with self.subTest(attr=attr), self.assertRaises(ValueError): t.choose('BASIC','a','r',[self.row],self.defs)
        self.defs['Peasants']['attributes']=[]
        self.defs['Peasants']['category']='cavalry'
        with self.assertRaises(ValueError): t.choose('BASIC','a','r',[self.row],self.defs)

    def test_known_unit_not_relabelled_to_evade_tier(self):
        self.row['band']='TRAINED'
        with self.assertRaises(ValueError): t.choose('TRAINED','a','r',[self.row],self.defs)

    def test_source_appearance_or_cheapness_not_basic_proof(self):
        self.assertEqual(t.QUALITY['Native Archers'],'TRAINED')
        self.assertEqual(t.QUALITY['Sudanese Javelinmen'],'TRAINED')

    def test_missing_physical_binding_rejected(self):
        self.row['physical_source_binding']=None
        with self.assertRaises(ValueError): t.choose('BASIC','a','r',[self.row],self.defs)

    def test_deterministic_selection_order(self):
        other=copy.deepcopy(self.row);other['unit']='Southern Peasants'
        self.defs['Southern Peasants']=copy.deepcopy(self.defs['Peasants'])
        self.assertEqual(t.choose('BASIC','a','r',[self.row,other],self.defs)['unit'], t.choose('BASIC','a','r',[other,self.row],self.defs)['unit'])


class PublicationTests(unittest.TestCase):
    def test_second_payload_failure_no_success_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'output'
            original=Path.open
            def failing(path,*args,**kwargs):
                if path.name=='b.json': raise OSError('TEST_ONLY second write failure')
                return original(path,*args,**kwargs)
            with mock.patch.object(Path,'open',failing), self.assertRaises(OSError):
                t.publish(out,{'a.json':b'{}\n','b.json':b'{}\n','SOURCE-RECEIPT.json':b'{}\n'})
            self.assertEqual((out/'a.json').read_bytes(),b'{}\n')
            self.assertFalse((out/'SOURCE-RECEIPT.json').exists())

    def test_truncated_payload_no_success_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'output'
            original=Path.read_bytes
            def truncated(path):
                data=original(path)
                return data[:-1] if path.name=='a.json' else data
            with mock.patch.object(Path,'read_bytes',truncated), self.assertRaises(ValueError):
                t.publish(out,{'a.json':b'{}\n','SOURCE-RECEIPT.json':b'{}\n'})
            self.assertFalse((out/'SOURCE-RECEIPT.json').exists())

    def test_existing_evidence_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            out=Path(directory)/'output';out.mkdir()
            with self.assertRaises(ValueError): t.publish(out,{'SOURCE-RECEIPT.json':b'{}'})


@unittest.skipUnless(ALLOW_FULL_SOURCE_FIXTURE, 'Recursive parent fixture is blocked; requires separately admitted closed replay and explicit coordination')
class FullSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.outputs=t.produce(ROOT/'INPUTS.json')

    def test_all_1613_sites_and_71_original_units_accounted(self):
        report=json.loads(self.outputs['TIER-AUDIT.json'])
        self.assertEqual((report['settlements'],report['current_added_companies'],report['original_unit_records_preserved_including_field_armies']),(1613,1160,71))
        self.assertEqual(report['quality_conflict_companies'],259)
        self.assertEqual(report['unknown_capital_sites'],1613)
        self.assertEqual(report['missing_roster_sites'],650)
        self.assertEqual(report['full_tiered_qualified_sites'],0)

    def test_all_current_higher_tiers_and_actual_costs(self):
        rows=json.loads(self.outputs['LOWER-BOUND-1613-PLAN.json'])
        by={r['region']:r for r in rows}
        for region in ['Yorkshire_Province','Normandy_Province']:
            self.assertEqual(by[region]['proposed_desired_added_companies'],{'Peasants':2})
        self.assertEqual(by['London_Province']['original_company_count'],7)
        self.assertEqual(by['London_Province']['proposed_desired_added_companies'],{})

    def test_native_source_classification_and_pending_scopes_honest(self):
        request=json.loads(self.outputs['ASSETS-TIER-REQUEST.json'])
        self.assertEqual(Counter(r['owner'] for r in request['exact_current_quality_conflict_rows']),{'slave':241,'mayans':18})
        self.assertTrue(request['pending_bow_requests_must_not_be_called_basic_tier_qualified'])
        self.assertEqual(request['placements'],0)
        self.assertEqual(request['native_tests'],0)

    def test_repeated_full_producer_byte_identical(self):
        self.assertEqual(self.outputs,t.produce(ROOT/'INPUTS.json'))


class CorrectiveAdmissionTests(unittest.TestCase):
    def setUp(self):
        RosterAndEconomyTests.setUp(self)
        self.site['level'] = 'village'
        self.context = {'scene': t.meta(b'SYNTHETIC_SCENE'), 'units': t.meta(b'SYNTHETIC_EDU')}
        self.sizes = {'Peasants': 80}
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def bundle(self, mutate=None, unit='Peasants', band='BASIC', limit=2):
        identity = {'owner':'a','region':'r','unit':unit,'definition_sha256':self.defs[unit]['sha256'],'band':band}
        def document(schema, rows):
            return {'schema':schema,'status':'ACCEPTED_SOURCE_ONLY',**copy.deepcopy(self.context),'rows':rows}
        physical = document('dlva-tier-physical-role-admission/1', [{**identity,'physical_source_accepted':True,
            'dependency_manifest':t.meta(b'SYNTHETIC_DEPENDENCY_RECEIPT'),'readback_receipt':t.meta(b'SYNTHETIC_READBACK_RECEIPT')}])
        quality = document('dlva-tier-quality-admission/1', [{'unit':unit,'definition_sha256':identity['definition_sha256'],
            'band':band,'decision_locator':'Synthetic source design decision','variant_of':None if unit=='Peasants' else 'Peasants'}])
        d = self.defs[unit]
        budget = document('dlva-tier-budget-admission/1', [{**identity,'max_companies':limit,
            'recruit_per_company':d['recruit_cost'],'upkeep_per_company':d['nominal_upkeep'],
            'nominal_soldiers':self.sizes[unit],'replacement_total_not_debited':limit*d['recruit_cost'],
            'nominal_upkeep_total':limit*d['nominal_upkeep']}])
        bundle = document('dlva-tier-roster-admission/1', [identity])
        docs={'physical':physical,'quality':quality,'budget':budget,'bundle':bundle}
        if mutate:mutate(docs)
        def save(name, value):
            path=self.directory/(name+'.json');path.write_bytes(t.encoded(value))
            return {'path':str(path),**t.meta(path.read_bytes())}
        for key in ['physical','quality','budget']:bundle[key]=save(key,docs[key])
        pin=save('bundle',bundle);held={}
        return t.load_tier_admissions([pin],self.context['scene'],self.context['units'],self.defs,self.sizes,held),held,docs

    def plan(self, admissions=None, roster=None, context=None, added=None):
        return t.plan_site(self.p,self.site,False,Counter(),Counter(Peasants=1) if added is None else added,
                           [self.row] if roster is None else roster,self.defs,self.sizes,admissions,context)

    def test_review_repro_truthy_nonsense_binding_is_rejected(self):
        self.row['physical_source_binding']={'nonsense':True}
        with self.assertRaisesRegex(ValueError,'typed evidence'):
            self.plan()

    def test_typed_candidate_without_budget_cannot_qualify(self):
        result=self.plan()
        self.assertFalse(result['full_tiered_garrison_qualified'])
        self.assertTrue(result['role_and_budget_admission_hold'])

    def test_caller_asserted_admission_dictionary_is_rejected(self):
        with self.assertRaises(ValueError):self.plan({'approved':True})

    def test_malformed_source_context_rejects_before_receipt_reads(self):
        bad_pins=[{'nonsense':True},None,{'bytes':True,'sha256':'a'*64},
                  {'bytes':0,'sha256':'a'*64},{'bytes':1,'sha256':'A'*64},
                  {'bytes':1,'sha256':'not-a-hash'},{'bytes':1,'sha256':'a'*64,'extra':True}]
        for field in ['scene','units']:
            for pin in bad_pins:
                context=copy.deepcopy(self.context);context[field]=pin
                with self.subTest(field=field,pin=pin),mock.patch.object(t,'read_bound') as read:
                    with self.assertRaisesRegex(ValueError,'source fingerprint'):
                        t.load_tier_admissions([{'nonsense':True}],context['scene'],context['units'],self.defs,self.sizes,{})
                    read.assert_not_called()

    def test_review_malformed_both_context_receipts_cannot_qualify(self):
        self.context={'scene':{'nonsense':True},'units':{'nonsense':True}}
        with self.assertRaisesRegex(ValueError,'source fingerprint'):self.bundle()

    def test_complete_receipt_bound_positive_source_case(self):
        admissions,held,_=self.bundle()
        result=self.plan(admissions,admissions.roster(),self.context)
        self.assertTrue(result['full_tiered_garrison_qualified'])
        self.assertFalse(result['native_or_historical_qualification'])
        self.assertEqual(len(held),4)
        t.recheck_inputs(held)

    def test_wrong_or_missing_source_context_never_qualifies(self):
        admissions,_,_=self.bundle()
        for context in [None,{'scene':t.meta(b'OTHER'),'units':self.context['units']}]:
            with self.subTest(context=context):
                result=self.plan(admissions,admissions.roster(),context)
                self.assertFalse(result['full_tiered_garrison_qualified'])
                self.assertTrue(result['role_and_budget_admission_hold'])

    def test_unapproved_physical_receipt_pin_cannot_self_approve(self):
        admissions,_,_=self.bundle();rows=admissions.roster()
        rows[0]['physical_source_binding']={'path':'UNAPPROVED','bytes':1,'sha256':'d'*64}
        result=self.plan(admissions,rows,self.context)
        self.assertFalse(result['full_tiered_garrison_qualified'])

    def test_reordered_context_keys_remain_the_same_exact_context(self):
        admissions,_,_=self.bundle()
        context={'units':self.context['units'],'scene':self.context['scene']}
        self.assertTrue(self.plan(admissions,admissions.roster(),context)['full_tiered_garrison_qualified'])

    def test_caller_cannot_broaden_a_validated_roster_row(self):
        admissions,_,_=self.bundle();rows=admissions.roster();rows[0]['regions'].append('foreign')
        with self.assertRaises(ValueError):self.plan(admissions,rows,self.context)

    def test_budget_company_limit_is_not_expandable(self):
        self.site['level']='town';admissions,_,_=self.bundle(limit=1)
        result=self.plan(admissions,admissions.roster(),self.context,Counter(Peasants=2))
        self.assertFalse(result['full_tiered_garrison_qualified'])
        self.assertTrue(result['role_and_budget_admission_hold'])

    def test_wrong_receipt_scene_or_EDU_rejected(self):
        for field in ['scene','units']:
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs['physical'].__setitem__(field,t.meta(b'OTHER')))

    def test_role_scope_identity_drift_rejected(self):
        for field,value in [('owner','foreign'),('region','elsewhere'),('unit','UNKNOWN'),('definition_sha256','c'*64),('band','ELITE')]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs['physical']['rows'][0].__setitem__(field,value))

    def test_missing_or_false_physical_acceptance_rejected(self):
        for value in [False,'yes',{'accepted':True}]:
            with self.subTest(value=value),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs['physical']['rows'][0].__setitem__('physical_source_accepted',value))

    def test_missing_dependency_or_readback_pin_rejected(self):
        for field in ['dependency_manifest','readback_receipt']:
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs['physical']['rows'][0].__setitem__(field,{'nonsense':True}))

    def test_receipt_status_and_missing_budget_are_rejected(self):
        with self.assertRaises(ValueError):self.bundle(lambda docs:docs['budget'].__setitem__('status','PENDING'))
        with self.assertRaises(ValueError):self.bundle(lambda docs:docs['budget'].__setitem__('rows',[]))

    def test_budget_discounts_sizes_and_totals_rejected(self):
        for field,value in [('recruit_per_company',1),('upkeep_per_company',1),('nominal_soldiers',1),
                            ('replacement_total_not_debited',1),('nominal_upkeep_total',1),('max_companies',True)]:
            with self.subTest(field=field),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs['budget']['rows'][0].__setitem__(field,value))

    def test_duplicate_or_broadened_receipt_membership_rejected(self):
        for kind in ['physical','budget','bundle']:
            with self.subTest(kind=kind),self.assertRaises(ValueError):
                self.bundle(lambda docs:docs[kind]['rows'].append(copy.deepcopy(docs[kind]['rows'][0])))
        def extra(docs):
            row=copy.deepcopy(docs['physical']['rows'][0]);row['region']='extra';docs['physical']['rows'].append(row)
        with self.assertRaises(ValueError):self.bundle(extra)

    def test_fixed_unit_band_cannot_be_relabelled_by_receipt(self):
        with self.assertRaises(ValueError):self.bundle(band='TRAINED')

    def test_future_variant_requires_exact_quality_role_and_budget_receipts(self):
        unit='SYNTHETIC_BASIC_VARIANT';self.defs[unit]={**copy.deepcopy(self.defs['Peasants']),'sha256':'c'*64}
        self.sizes[unit]=80
        row={**self.row,'unit':unit,'definition_sha256':'c'*64}
        with self.assertRaises(ValueError):t.choose('BASIC','a','r',[row],self.defs)
        admissions,_,_=self.bundle(unit=unit)
        result=self.plan(admissions,admissions.roster(),self.context,Counter({unit:1}))
        self.assertTrue(result['full_tiered_garrison_qualified'])

    def test_changed_definition_cost_after_admission_cannot_qualify(self):
        admissions,_,_=self.bundle();self.defs['Peasants']['nominal_upkeep']=1
        self.assertFalse(self.plan(admissions,admissions.roster(),self.context)['full_tiered_garrison_qualified'])

    def test_receipt_post_read_drift_is_rechecked(self):
        _,held,_=self.bundle();path=self.directory/'budget.json';path.write_bytes(b'changed')
        with self.assertRaises(ValueError):t.recheck_inputs(held)

    def test_same_path_pin_refresh_cannot_replace_held_bytes(self):
        path=self.directory/'pin.json';path.write_bytes(b'first');held={}
        t.read_bound({'path':str(path),**t.meta(path.read_bytes())},held)
        path.write_bytes(b'second')
        with self.assertRaises(ValueError):t.read_bound({'path':str(path),**t.meta(path.read_bytes())},held)


class CorrectiveCapitalTests(unittest.TestCase):
    def test_capital_evidence_is_in_held_and_post_read_drift_fails(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'SYNTHETIC_CAPITAL.txt';path.write_bytes(b'accepted synthetic mapping')
            scene=t.meta(b'synthetic scene');doc={'schema':'dlva-explicit-capital-authority/1','scene':scene,
                'assignments':[{'owner':'a','region':'r','authority':'accepted_campaign_metadata',
                'locator':'synthetic row','evidence':{'path':str(path),**t.meta(path.read_bytes())}}]}
            held={};self.assertEqual(t.capital_map(doc,scene,{'r':{'owner':'a'}},held),{'r':True})
            self.assertIn(path,held)
            self.assertEqual(t.meta(held[path]),t.meta(path.read_bytes()))
            path.write_bytes(b'changed after capital read')
            with self.assertRaises(ValueError):t.recheck_inputs(held)

    def test_nonempty_capital_evidence_requires_shared_readset(self):
        scene=t.meta(b'scene');doc={'schema':'dlva-explicit-capital-authority/1','scene':scene,
            'assignments':[{'owner':'a','region':'r','authority':'accepted_campaign_metadata','locator':'x',
                            'evidence':{'path':'UNREAD','bytes':1,'sha256':'a'*64}}]}
        with self.assertRaises(ValueError):t.capital_map(doc,scene,{'r':{'owner':'a'}})


class OriginalQualityCreditTests(unittest.TestCase):
    def setUp(self):RosterAndEconomyTests.setUp(self)

    def test_castle_unknown_original_cannot_hide_trained_requirement(self):
        self.site.update(kind='castle',level='village')
        result=t.plan_site(self.p,self.site,False,Counter(Peasants=1),Counter(Peasants=1),[self.row],self.defs,{'Peasants':80})
        self.assertIn('TRAINED',result['missing_exact_roster_bands'])
        self.assertIn('TRAINED',result['unresolved_original_quality_bands'])
        self.assertFalse(result['full_tiered_garrison_qualified'])
        self.assertEqual(result['quantity_difference_from_current_if_all_roles_supported'],0)

    def test_capital_town_keeps_quality_evidence_request_and_quantity_credit(self):
        result=t.plan_site(self.p,self.site,True,Counter(Peasants=1),Counter(Peasants=2),[self.row],self.defs,{'Peasants':80})
        self.assertIn('TRAINED',result['missing_exact_roster_bands'])
        self.assertIn('TRAINED',result['unresolved_original_quality_bands'])
        self.assertEqual(result['original_quantity_credit'],1)
        self.assertFalse(result['missing_roster_bands_are_complete_quality_requirements'])

    def test_London_style_quantity_surplus_is_not_quality_evidence_or_duplicate_armies(self):
        self.site['level']='large_town'
        result=t.plan_site(self.p,self.site,None,Counter({'ORIGINAL_TEST_UNIT':7}),Counter(),[self.row],self.defs,{'Peasants':80})
        self.assertEqual(result['proposed_desired_added_companies'],{})
        self.assertEqual(result['quantity_difference_from_current_if_all_roles_supported'],0)
        self.assertEqual(result['unresolved_original_quality_bands'],['TRAINED'])
        self.assertFalse(result['full_tiered_garrison_qualified'])


class OriginalRecordPreservationTests(unittest.TestCase):
    BASE=(b'faction a, balanced smith\ncharacter Bob, named character, male, leader, age 30, x 1, y 2\n'
          b'traits GoodCommander 1\nancillaries test_retainer\narmy\n'
          b'unit Peasants exp 0 armour 0 weapon_lvl 0\n\nscript\ncampaign_script.txt\n')

    def test_unchanged_original_state_and_complete_line_pass(self):
        result=t.preserve_original_characters(self.BASE,self.BASE)
        self.assertEqual(result['original_unit_records'],1)
        self.assertTrue(result['exact_character_state_and_unit_lines_preserved'])

    def test_experience_armour_and_weapon_mutations_are_individually_rejected(self):
        for old,new in [(b'exp 0',b'exp 9'),(b'armour 0',b'armour 3'),(b'weapon_lvl 0',b'weapon_lvl 2')]:
            with self.subTest(field=old),self.assertRaises(ValueError):
                t.preserve_original_characters(self.BASE,self.BASE.replace(old,new),allow_reviewed_appends=True)

    def test_character_identity_state_role_trait_and_movement_mutations_rejected(self):
        for old,new in [(b'Bob',b'Other'),(b'age 30',b'age 31'),(b'leader',b'heir'),(b'x 1',b'x 9'),
                        (b'GoodCommander 1',b'GoodCommander 9'),(b'test_retainer',b'other_retainer'),
                        (b'faction a,',b'faction b,')]:
            with self.subTest(field=old),self.assertRaises(ValueError):
                t.preserve_original_characters(self.BASE,self.BASE.replace(old,new),allow_reviewed_appends=True)

    def test_original_unit_omission_and_duplicate_character_rejected(self):
        line=b'unit Peasants exp 0 armour 0 weapon_lvl 0\n'
        with self.assertRaises(ValueError):t.preserve_original_characters(self.BASE,self.BASE.replace(line,b''),allow_reviewed_appends=True)
        char=self.BASE[self.BASE.index(b'character '):self.BASE.index(b'script\n')]
        with self.assertRaises(ValueError):t.preserve_original_characters(self.BASE,self.BASE.replace(b'script\n',char+b'script\n'),allow_reviewed_appends=True)

    def test_original_duplicate_unit_multiplicity_is_preserved(self):
        line=b'unit Peasants exp 0 armour 0 weapon_lvl 0\n';before=self.BASE.replace(line,line+line)
        with self.assertRaises(ValueError):t.preserve_original_characters(before,self.BASE,allow_reviewed_appends=True)

    def test_only_explicitly_reviewed_appended_character_is_allowed(self):
        new=b'character New, general, male, age 20, x 3, y 4\narmy\nunit Peasants exp 0 armour 0 weapon_lvl 0\n\n'
        current=self.BASE.replace(b'script\n',new+b'script\n')
        with self.assertRaises(ValueError):t.preserve_original_characters(self.BASE,current)
        self.assertTrue(t.preserve_original_characters(self.BASE,current,allow_reviewed_appends=True)['exact_character_state_and_unit_lines_preserved'])

    def test_only_explicitly_reviewed_appended_unit_is_allowed(self):
        line=b'unit Peasants exp 0 armour 0 weapon_lvl 0\n';current=self.BASE.replace(line,line+line)
        with self.assertRaises(ValueError):t.preserve_original_characters(self.BASE,current)
        t.preserve_original_characters(self.BASE,current,allow_reviewed_appends=True)

    def test_CRLF_global_script_framing_allows_only_reviewed_character_append(self):
        before=self.BASE.replace(b'\n',b'\r\n')
        new=b'character New, general, male, age 20, x 3, y 4\r\narmy\r\nunit Peasants exp 0 armour 0 weapon_lvl 0\r\n\r\n'
        current=before.replace(b'script\r\n',new+b'script\r\n')
        self.assertIn(b'\r\nscript\r\n',before)
        t.preserve_original_characters(before,current,allow_reviewed_appends=True)

    def test_family_record_cannot_move_between_faction_owners(self):
        family=b'character_record Mother, female, age 40, alive\nrelative Bob, Mother, Son, end\n'
        tail=b'faction b, balanced smith\n'
        before=self.BASE.replace(b'script\n',family+tail+b'script\n')
        current=self.BASE.replace(b'script\n',tail+family+b'script\n')
        with self.assertRaises(ValueError):t.preserve_original_characters(before,current,allow_reviewed_appends=True)

    def test_all_family_additions_and_duplicates_reject_both_garrison_append_flags(self):
        record=b'character_record Mother, female, age 40, alive\n'
        relation=b'relative Bob, Mother, Son, end\n'
        before=self.BASE.replace(b'script\n',record+relation+b'script\n')
        for extra in [b'character_record Other, female, age 35, alive\n',record,
                      b'relative Other, Mother, Son, end\n',relation]:
            for flag in [False,True]:
                current=before.replace(b'script\n',extra+b'script\n')
                with self.subTest(extra=extra,flag=flag),self.assertRaises(ValueError):
                    t.preserve_original_characters(before,current,allow_reviewed_appends=flag)

    def test_original_unit_order_and_army_framing_are_preserved(self):
        first=b'unit Peasants exp 0 armour 0 weapon_lvl 0\n'
        second=b'unit Peasants exp 1 armour 0 weapon_lvl 0\n'
        before=self.BASE.replace(first,first+second)
        for current in [before.replace(first+second,second+first),
                        before.replace(b'army\n'+first,first+b'army\n')]:
            with self.subTest(current=current),self.assertRaises(ValueError):
                t.preserve_original_characters(before,current,allow_reviewed_appends=True)

    def test_original_family_line_mutation_is_rejected(self):
        family=b'character_record Mother, female, age 40, alive\nrelative Bob, Mother, Son, end\n'
        before=self.BASE.replace(b'script\n',family+b'script\n')
        with self.assertRaises(ValueError):t.preserve_original_characters(before,before.replace(b'Mother, Son',b'Mother, Other'),allow_reviewed_appends=True)


class ZeroByteLogPinTests(unittest.TestCase):
    def test_genuine_empty_log_reads_and_remains_in_held_rechecks(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'MERGER-VALID.stderr.txt';path.write_bytes(b'')
            evidence={'path':str(path),**t.meta(path.read_bytes())};held={}
            self.assertEqual(evidence['bytes'],0)
            self.assertEqual(evidence['sha256'],'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855')
            self.assertEqual(t.read_bound(evidence,held),b'')
            self.assertIn(path,held);self.assertEqual(held[path],b'')
            t.recheck_inputs(held)

    def test_empty_log_source_drift_and_pin_refresh_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'MERGER-INVALID.stdout.txt';path.write_bytes(b'')
            evidence={'path':str(path),**t.meta(path.read_bytes())};held={}
            t.read_bound(evidence,held);path.write_bytes(b'unexpected diagnostics')
            with self.assertRaises(ValueError):t.recheck_inputs(held)
            with self.assertRaises(ValueError):t.read_bound(evidence,{})
            with self.assertRaises(ValueError):t.read_bound({'path':str(path),**t.meta(path.read_bytes())},held)

    def test_zero_log_pin_requires_exact_size_hash_and_path_types(self):
        valid={'path':'SYNTHETIC_EMPTY_LOG.txt','bytes':0,'sha256':t.EMPTY_SHA256}
        bad=[{**valid,'bytes':False},{**valid,'bytes':True},{**valid,'bytes':-1},
             {**valid,'bytes':0.0},{**valid,'bytes':'0'},{**valid,'bytes':1},
             {**valid,'sha256':'a'*64},{**valid,'sha256':t.EMPTY_SHA256.upper()},
             {**valid,'sha256':''},{**valid,'path':''},{**valid,'path':None},
             {**valid,'extra':True}]
        for pin in bad:
            with self.subTest(pin=pin),self.assertRaises(ValueError):t.checked_evidence_pin(pin)

    def test_semantic_source_and_definition_pins_remain_nonempty(self):
        empty={'path':'SYNTHETIC_EMPTY.json','bytes':0,'sha256':t.EMPTY_SHA256}
        with self.assertRaises(ValueError):t.checked_evidence_pin(empty,require_content=True)
        for source in [{'bytes':0,'sha256':t.EMPTY_SHA256},{'bytes':1,'sha256':t.EMPTY_SHA256}]:
            with self.subTest(source=source),self.assertRaises(ValueError):t.checked_source_fingerprint(source)
        with self.assertRaises(ValueError):t.admission_key({'owner':'a','region':'r','unit':'Peasants',
                                                          'definition_sha256':t.EMPTY_SHA256,'band':'BASIC'})

    def test_empty_capital_evidence_cannot_authorize_a_mapping(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'EMPTY_CAPITAL.json';path.write_bytes(b'');scene=t.meta(b'scene')
            doc={'schema':'dlva-explicit-capital-authority/1','scene':scene,'assignments':[
                {'owner':'a','region':'r','authority':'accepted_campaign_metadata','locator':'not substantive',
                 'evidence':{'path':str(path),**t.meta(b'')}}]}
            held={}
            with self.assertRaisesRegex(ValueError,'Nonempty semantic'):
                t.capital_map(doc,scene,{'r':{'owner':'a'}},held)
            self.assertEqual(held,{})

    def test_empty_roster_bundle_rejects_before_read(self):
        pin={'path':'EMPTY_BUNDLE.json','bytes':0,'sha256':t.EMPTY_SHA256}
        with mock.patch.object(t,'read_bound') as read:
            with self.assertRaisesRegex(ValueError,'Nonempty semantic'):
                t.load_tier_admissions([pin],t.meta(b'scene'),t.meta(b'units'),{}, {}, {})
            read.assert_not_called()

    def test_empty_physical_candidate_binding_is_not_admission(self):
        fixture=RosterAndEconomyTests();fixture.setUp()
        fixture.row['physical_source_binding']={'path':'EMPTY_ROLE.json','bytes':0,'sha256':t.EMPTY_SHA256}
        with self.assertRaisesRegex(ValueError,'Nonempty semantic'):
            t.choose('BASIC','a','r',[fixture.row],fixture.defs)

    @unittest.skipUnless((ROOT/'INPUTS.json').is_file() and (ROOT/'final/SOURCE-RECEIPT.json').is_file(),
                         'Named closed receipt/manifest metadata fixture is not supplied')
    def test_two_direct_parent_zero_logs_are_bound_by_closed_metadata(self):
        config=json.loads((ROOT/'INPUTS.json').read_bytes())
        receipt=json.loads((ROOT/'final/SOURCE-RECEIPT.json').read_bytes())
        manifest_pin=config['inputs']['manifest'];raw=Path(manifest_pin['path']).read_bytes()
        self.assertEqual(t.meta(raw),{k:manifest_pin[k] for k in ['bytes','sha256']})
        manifest=json.loads(raw);empty={name:pin for name,pin in manifest['files'].items() if pin['bytes']==0}
        self.assertEqual(set(empty),{'MERGER-INVALID.stdout.txt','MERGER-VALID.stderr.txt'})
        parent=Path(manifest_pin['path']).parent
        for name,pin in empty.items():
            self.assertEqual(pin,{'bytes':0,'sha256':t.EMPTY_SHA256})
            self.assertEqual(receipt['inputs'][str(parent/name)],pin)
            t.checked_evidence_pin({'path':str(parent/name),**pin})
        # Metadata only: no manifest member, parent loader or external provider is opened.


if __name__=='__main__':
    unittest.main(verbosity=2)
