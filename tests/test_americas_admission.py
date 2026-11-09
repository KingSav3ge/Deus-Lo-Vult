"""Portable negative checks. Optional real fixture args add full replay/readback."""
import unittest,copy,json,argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import export_americas_admission as e
class AdmissionTests(unittest.TestCase):
 def consumers(self,raw=b'neutral\n'):
  rel='data/export_descr_ancillaries.txt';m={'files':{p:{'absent':True} for p in e.CONSUMERS}};b={p:None for p in e.CONSUMERS};m['files'][rel]={'bytes':len(raw),'sha256':e.digest(raw)};b[rel]=raw;return m,b,rel
 def test_clean_consumers(self):
  m,b,_=self.consumers();self.assertEqual(len(e.inspect_consumers(m,b,{'Retired_Province'})),15)
 def test_changed_consumer(self):
  m,b,r=self.consumers();b[r]=b'changed';self.assertRaisesRegex(ValueError,'fingerprint',e.inspect_consumers,m,b,{'Retired_Province'})
 def test_added_script(self):
  m,b,r=self.consumers();b['data/world/maps/campaign/imperial_campaign/campaign_script.txt']=b'new script';self.assertRaisesRegex(ValueError,'appeared',e.inspect_consumers,m,b,{'Retired_Province'})
 def test_missing_consumer_inventory(self):
  m,b,r=self.consumers();del m['files'][r];self.assertRaisesRegex(ValueError,'inventory',e.inspect_consumers,m,b,{'Retired_Province'})
 def test_retired_active_reference(self):
  m,b,r=self.consumers(b'condition Region Retired_Province\n');self.assertRaisesRegex(ValueError,'Retired identity',e.inspect_consumers,m,b,{'Retired_Province'})
 def test_retired_passive_alias(self):
  m,b,r=self.consumers();p=sorted(e.PASSIVE)[0];raw=b'Retired_Province\n';m['files'][p]={'bytes':len(raw),'sha256':e.digest(raw)};b[p]=raw;self.assertEqual(e.inspect_consumers(m,b,{'Retired_Province'})[p]['status'],'PASSIVE_ALIASES_RETAINED')
 def test_prefix_not_false_hit(self):
  m,b,r=self.consumers(b'Retired_Province_extra\n');e.inspect_consumers(m,b,{'Retired_Province'})
 def test_comment_not_active_hit(self):
  m,b,r=self.consumers(b'; Retired_Province\n');e.inspect_consumers(m,b,{'Retired_Province'})
 def test_legacy_non_ascii(self):
  m,b,r=self.consumers(b'; note\x96\nneutral\n');e.inspect_consumers(m,b,{'Retired_Province'})
 def defs(self):
  raw=b'Test_Province\n\tTest_City\n\tengland\n\tScots_Rebels\n\t1 2 3\n\tresource\n\t5\n\t2\n\treligions { catholic 100 }\n';r={'region':'Test_Province','settlement':'Test_City','rgb':[1,2,3],'native_definition_ordinal':1,'active':True};return raw,[r]
 def test_definition_identity(self):
  raw,rows=self.defs();self.assertEqual(e.parse_defs(raw,rows)['Test_Province']['sha256'],e.digest(raw))
 def test_definition_wrong_ordinal(self):
  raw,rows=self.defs();rows[0]['native_definition_ordinal']=2;self.assertRaisesRegex(ValueError,'ordinal',e.parse_defs,raw,rows)
 def test_definition_unknown(self):
  raw,rows=self.defs();self.assertRaisesRegex(ValueError,'Unknown',e.parse_defs,raw+b'Other\n',rows)
 def test_definition_duplicate(self):
  raw,rows=self.defs();self.assertRaisesRegex(ValueError,'duplicate',e.parse_defs,raw+raw,rows)
 def test_definition_wrong_city(self):
  raw,rows=self.defs();rows[0]['settlement']='Other';self.assertRaisesRegex(ValueError,'identity',e.parse_defs,raw,rows)
 def test_definition_wrong_color(self):
  raw,rows=self.defs();rows[0]['rgb']=[2,2,3];self.assertRaisesRegex(ValueError,'RGB',e.parse_defs,raw,rows)
 def test_missing_active_definition(self):
  raw,rows=self.defs();rows[0]['native_definition_ordinal']=None;self.assertRaisesRegex(ValueError,'Active definition missing',e.parse_defs,raw,rows)
 def test_absent_inactive_definition_preserved(self):
  raw,rows=self.defs();rows.append({'region':'Absent','active':False,'native_definition_ordinal':None});self.assertEqual(len(e.parse_defs(raw,rows)),1)

def fixture(w,receiver):
 o=w/'aggregate-ledger-rebase-v1';plan=json.loads((o/'americas.COMPOSITE.json').read_bytes());m=json.loads((w/'AMERICAS-CONSUMER-PINS-20261109.json').read_bytes());source=o/'receiver-snapshot'
 inputs={p:(source/p).read_bytes() for p in set(plan['files'])|set(plan['guard_files'])};cb={p:((receiver/p).read_bytes() if (receiver/p).is_file() else None) for p in e.CONSUMERS}
 pr=(o/'americas.COMPOSITE.json').read_bytes();cr=(w/'AMERICAS-CONSUMER-PINS-20261109.json').read_bytes();outputs,manifest=e.build_from_bytes(pr,inputs,cr,cb);assert manifest['counts']==[1618,1613,568];assert manifest['new_retirements']==64
 for rel,raw in outputs.items():assert (w/'americas-source-admission-20261109'/rel).read_bytes()==raw
 bad=dict(inputs);bad[e.BASE+'descr_regions.txt']+=b' ';rejected=0
 for desc,fn,phrase in [('stale guard',lambda:e.build_from_bytes(pr,bad,cr,cb),'Guard fingerprint'),('false native',lambda:e.build_from_bytes(json.dumps({**plan,'native_runtime_tested':True}).encode(),inputs,cr,cb),'plan pin'),('wrong selection',lambda:e.build_from_bytes(json.dumps({**plan,'selection':'all_selected'}).encode(),inputs,cr,cb),'plan pin'),('removed guards',lambda:e.build_from_bytes(json.dumps({**plan,'guard_files':{}}).encode(),inputs,cr,cb),'plan pin'),('changed consumers',lambda:e.build_from_bytes(pr,inputs,b'{}',cb),'Consumer manifest pin')]:
  try:fn()
  except ValueError as ex:assert phrase in str(ex);rejected+=1
  else:raise AssertionError(desc)
 print(json.dumps({'fixture':'PASS','outputs_readback':len(outputs),'counts':manifest['counts'],'definitions':manifest['definition_count'],'tombstones':manifest['tombstone_count'],'negative_fixture_cases':rejected,'native_tested':False}))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--workspace',type=Path);p.add_argument('--receiver',type=Path);a=p.parse_args();result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(AdmissionTests))
 if not result.wasSuccessful():raise SystemExit(1)
 if a.workspace and a.receiver:fixture(a.workspace,a.receiver)
