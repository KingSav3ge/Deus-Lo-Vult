"""Synthetic builder integration tests. Never invokes native controls or a game."""
import copy,io,json,sys,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from contextlib import ExitStack,redirect_stdout,redirect_stderr,contextmanager
sys.path.insert(0,str(Path(__file__).resolve().parent))
from test_current_1180_builder import BuilderTests,builder,metadata

@contextmanager
def patched_module(name,value):
 # Restore only our key; patch.dict clears newly loaded NumPy binary modules.
 missing=object();previous=sys.modules.get(name,missing);sys.modules[name]=value
 try:yield
 finally:
  if previous is missing:sys.modules.pop(name,None)
  else:sys.modules[name]=previous

def args(**kw):
 d=dict(region_optimization='americas',repair=['host5','ireland-model-case'],terrain=['etna','eryri'],map_component=['ometepe-rincon'],site_repair=[],saved_user_edits=False,output_new=None,controls='observed');d.update(kw);return SimpleNamespace(**d)

class MetadataTests(unittest.TestCase):
 def test_exact_selection(self):builder.region_policy(args())
 def test_missing_duplicate_or_extra_selection_rejected(self):
  for key,val in [('repair',[]),('repair',['host5','host5','ireland-model-case']),('terrain',['etna']),('map_component',[]),('map_component',['ometepe-rincon','ometepe-rincon']),('site_repair',['pecs-east']),('saved_user_edits',True)]:
   with self.subTest(key=key,val=val),self.assertRaises(builder.BuildError):builder.region_policy(args(**{key:val}))
 def test_default_off(self):
  with mock.patch.object(builder.Path,'read_bytes',side_effect=AssertionError('no metadata read')):
   self.assertIsNone(builder.region_metadata({},args(region_optimization=None)))
 def fixture_plan(self):
  root=Path(builder.__file__).resolve().parents[1];c=json.loads((root/builder.REGION_PLAN_PATH).read_bytes());m=json.loads((root/builder.REGION_CONSUMER_PATH).read_bytes());files={n:{} for n in set(c['files'])|set(c['guard_files'])}
  for n,r in m['files'].items():
   if not r.get('absent'):files[n]=dict(r)
  return {'files':files}
 def test_metadata_only_opens_no_provider(self):
  p=self.fixture_plan()
  with mock.patch.object(builder,'transfer',side_effect=AssertionError('payload')),mock.patch.object(builder,'existing_root',side_effect=AssertionError('provider')),mock.patch.object(builder,'_region_adapter',side_effect=AssertionError('numpy adapter')):
   self.assertIsNotNone(builder.region_metadata(p,args()))
 def test_absent_consumer_rejected(self):
  p=self.fixture_plan();p['files']['data/world/maps/campaign/imperial_campaign/campaign_script.txt']={}
  self.assertRaisesRegex(builder.BuildError,'absent.*present',builder.region_metadata,p,args())
 def test_changed_consumer_rejected(self):
  p=self.fixture_plan();p['files']['data/export_descr_ancillaries.txt']['sha256']='0'*64
  self.assertRaisesRegex(builder.BuildError,'metadata drift',builder.region_metadata,p,args())
 def test_pinned_import_ignores_cached_helper(self):
  fake=SimpleNamespace(sha=lambda p:'attacker')
  with patched_module('current_map_composite',fake):
   adapter=builder._region_adapter();self.assertIs(sys.modules['current_map_composite'],fake)
   self.assertIsNot(adapter.sha,fake.sha)

 def test_negative_import_sentinel_restored_on_success_and_failure(self):
  with patched_module('current_map_composite',None):
   builder._region_adapter();self.assertIn('current_map_composite',sys.modules);self.assertIsNone(sys.modules['current_map_composite'])
   with mock.patch.object(builder,'_load_reviewed_adapter',side_effect=[SimpleNamespace(),builder.BuildError('adapter failure')]):
    self.assertRaisesRegex(builder.BuildError,'adapter failure',builder._region_adapter)
   self.assertIn('current_map_composite',sys.modules);self.assertIsNone(sys.modules['current_map_composite'])

class RegionBuilderTests(BuilderTests):
 def region_flags(self):return ['--region-optimization','americas','--repair','host5','--repair','ireland-model-case','--terrain','etna','--terrain','eryri','--map-component','ometepe-rincon','--controls','observed']
 def layers(self):
  name='data/example.txt';return [
   ('preflight_repairs',{'selected':['host5','ireland-model-case'],'outputs':{name:b'repair'},'reports':[]}),
   ('preflight_terrain',{'selected':['etna','eryri'],'outputs':{name:b'terrain'},'report':{}}),
   ('preflight_map_components',{'selected':['ometepe-rincon'],'outputs':{name:b'geography'},'report':{}}),
   ('preflight_region_optimization',{'selected':['americas'],'outputs':{name:b'final americas'},'report':{'native_tested':False}})]
 def test_region_targets_written_once_after_observed_proof(self):
  proof=[];writes=[];real_verify=builder.verify_output;real_write=Path.write_bytes
  def verify(*a,**kw):r=real_verify(*a,**kw);proof.append(True);return r
  def write(p,raw):
   if p==self.output()/'data/example.txt':self.assertTrue(proof);writes.append(raw)
   return real_write(p,raw)
  with ExitStack() as stack:
   for n,v in self.layers():stack.enter_context(mock.patch.object(builder,n,return_value=v))
   stack.enter_context(mock.patch.object(builder,'verify_output',side_effect=verify));stack.enter_context(mock.patch.object(Path,'write_bytes',new=write))
   status,out,err=self.run_builder(*self.region_flags(),'--output-new',self.output())
  self.assertEqual((status,err),(0,''));self.assertEqual(writes,[b'final americas']);r=json.loads((self.output()/builder.RECEIPT_NAME).read_bytes());self.assertTrue(r['exact_observed_replay']['passed']);self.assertEqual(r['native_activation'],'HELD');self.assertEqual(r['native_tests'],'UNRUN');self.assertEqual(r['region_optimization']['source_builder']['sha256'],metadata(Path(builder.__file__).read_bytes())['sha256']);self.assertEqual(r['final_manifest']['data/example.txt'],metadata(b'final americas'))
 def test_region_preflight_failure_creates_no_destination(self):
  with ExitStack() as stack:
   for n,v in self.layers()[:-1]:stack.enter_context(mock.patch.object(builder,n,return_value=v))
   stack.enter_context(mock.patch.object(builder,'preflight_region_optimization',side_effect=builder.BuildError('guard mismatch')))
   status,out,err=self.run_builder(*self.region_flags(),'--output-new',self.output())
  self.assertEqual(status,1);self.assertFalse(self.output().exists());self.assertIn('guard mismatch',err)
 def test_portable_output_rejected_early(self):
  with mock.patch.object(builder,'load_plan',side_effect=AssertionError('no provider read')):
   status,out,err=self.run_builder(*self.region_flags(),'--controls','portable','--output-new',self.output())
  self.assertEqual(status,1);self.assertIn('observed controls',err);self.assertFalse(self.output().exists())
 def test_game_root_output_rejected(self):
  game=self.base/'game';game.mkdir();(game/'M2EX.exe').write_bytes(b'never executed');out=game/'new'
  with self.assertRaisesRegex(builder.BuildError,'game installation'):builder.region_policy(args(output_new=str(out)))
 def test_direct_build_cannot_bypass_controls(self):
  with self.assertRaisesRegex(builder.BuildError,'observed controls'):builder.build({},[],{},'x',args(output_new=str(self.output()),controls='portable'))
 def test_in_memory_preimage_uses_geography_over_repair(self):
  c={'raw':b'plan','consumer_raw':b'consumers','plan':{'files':{'data/example.txt':{}},'guard_files':{}},'consumers':{'files':{'data/example.txt':{},'absent':{'absent':True}}}}
  r,t,g=[v for _,v in self.layers()[:3]];captured=[]
  adapter=SimpleNamespace(build_from_bytes=lambda pr,source,cr,cons:(captured.append((source,cons)) or ({'data/example.txt':b'final'},{})))
  with mock.patch.object(builder,'region_metadata',return_value=c),mock.patch.object(builder,'_region_adapter',return_value=adapter),mock.patch.object(builder,'transfer',side_effect=AssertionError('composed target read from provider')):
   result=builder.preflight_region_optimization({},[{'name':'data/example.txt'}],args(),r,t,g)
  self.assertEqual(captured,[({'data/example.txt':b'geography'},{'data/example.txt':b'geography','absent':None})]);self.assertEqual(result['selected'],['americas'])

if __name__=='__main__':unittest.main()
