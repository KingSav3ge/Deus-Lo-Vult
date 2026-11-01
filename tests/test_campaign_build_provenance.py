import importlib.util
import json
from pathlib import Path
import unittest
import test_campaign_candidates as base
spec=importlib.util.spec_from_file_location('provenance',Path(__file__).resolve().parents[1]/'tools/audit_campaign_build.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
b=base.b
class BuildProvenanceTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def build(self):
        out=Path(self.tmp.name)/'out';b.build(self.root,out);return out
    def test_exact_control_and_owner_receipt_match(self):
        out=self.build();self.assertEqual(a.verify(self.root,out)['outputs'],9)
        a.verify(self.root,out,{'build_receipt':b.read(out,'BUILD.json')})
    def test_terminal_LF_is_not_silently_normalized(self):
        out=self.build();p=self.root/(b.OVERLAY+'descr_strat.txt');p.write_bytes(p.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'inputs byte mismatch'):a.verify(self.root,out)
    def test_CRLF_and_LF_are_distinct_recorded_inputs(self):
        out=self.build();p=self.root/(b.OVERLAY+'descr_events.txt');v=p.read_bytes();p.write_bytes(v.replace(b'\r\n',b'\n') if b'\r\n' in v else v.replace(b'\n',b'\r\n'))
        with self.assertRaisesRegex(ValueError,'inputs byte mismatch'):a.verify(self.root,out)
    def test_substituting_owner_hash_without_build_rejects(self):
        out=self.build();record=b.read(out,'BUILD.json');record['inputs'][b.OVERLAY+'descr_strat.txt']='0'*64
        with self.assertRaisesRegex(ValueError,'owner receipt differs'):a.verify(self.root,out,record)
    def test_output_tamper_and_missing_source_reject(self):
        out=self.build();p=out/'campaign_1066/scenario-inputs.json';p.write_bytes(p.read_bytes()+b' ')
        with self.assertRaisesRegex(ValueError,'outputs byte mismatch'):a.verify(self.root,out)
        (self.root/(b.OVERLAY+'descr_events.txt')).unlink()
        with self.assertRaisesRegex(ValueError,'missing inputs'):a.verify(self.root,out)
    def test_original011_overlay_hash_rejects_exact_Git_bytes(self):
        out=self.build();record=b.read(out,'BUILD.json');key=b.OVERLAY+'descr_strat.txt'
        self.assertEqual(record['inputs'][key],'5b1da5af9f007fcafea600bbc9125789194902c3b28e3c9f9fe9518e0550ac85')
        record['inputs'][key]='67bbf08a98d73b4493fe1fb65d3877abd759ae2d7ed1344d4e2d0a8efd5d9d12';(out/'BUILD.json').write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError,'inputs byte mismatch'):a.verify(self.root,out)
    def test_already_LF_overlay_requires_terminal_LF_recipe(self):
        import hashlib
        raw=(self.root/(b.OVERLAY+'descr_strat.txt')).read_bytes()
        self.assertNotIn(b'\r',raw);self.assertEqual(raw.replace(b'\r\n',b'\n'),raw)
        self.assertEqual(hashlib.sha256(raw[:-1]).hexdigest(),'67bbf08a98d73b4493fe1fb65d3877abd759ae2d7ed1344d4e2d0a8efd5d9d12')
        self.assertNotEqual(hashlib.sha256(raw).hexdigest(),hashlib.sha256(raw[:-1]).hexdigest())
    def test_both_CRLF_inputs_keep_original_and_transformed_identities(self):
        import hashlib
        for key,original,transformed in [('CURRENT-REGION-CROSSWALK.json','45edac643488fe285635e8daad9bc2ff973ec703118eb74412883d9d5c8813fe','db1a233a688126bceeb5dd7eeb314e96682a1f9c96cff2710a9bc600d937428f'),(b.OVERLAY+'descr_events.txt','f81be0bc329bf19c5f8d892d347639f639ac80dc60e7edf11e9881758400c447','eca9698af4511f0a1fa29ed2d9f7d4115f36992376dcf6d25d5792e2bb255c0e')]:
            # These fixed identities describe the preserved b3 control input.
            frozen=base.ROOT/'validation/region-map-amendment-b3/baseline'/key
            raw=(frozen if key=='CURRENT-REGION-CROSSWALK.json' and frozen.exists()
                 else self.root/key).read_bytes();self.assertIn(b'\r\n',raw)
            self.assertEqual(hashlib.sha256(raw).hexdigest(),original);self.assertEqual(hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest(),transformed)
    def test_current_crosswalk_keeps_its_new_raw_identity_not_a_normalized_hash(self):
        import hashlib
        raw=(self.root/'CURRENT-REGION-CROSSWALK.json').read_bytes()
        out=self.build();record=b.read(out,'BUILD.json')
        self.assertEqual(record['inputs']['CURRENT-REGION-CROSSWALK.json'],hashlib.sha256(raw).hexdigest())
        normalized=hashlib.sha256(raw.replace(b'\r\n',b'\n')).hexdigest()
        self.assertNotEqual(record['inputs']['CURRENT-REGION-CROSSWALK.json'],normalized)
        record['inputs']['CURRENT-REGION-CROSSWALK.json']=normalized
        (out/'BUILD.json').write_text(json.dumps(record),encoding='utf-8')
        with self.assertRaisesRegex(ValueError,'inputs byte mismatch'):a.verify(self.root,out)
    def test_unsafe_receipt_path_rejects(self):
        out=self.build();record=b.read(out,'BUILD.json');record['inputs']={'../escape':'0'*64};(out/'BUILD.json').write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError,'escapes root'):a.verify(self.root,out)
if __name__=='__main__':unittest.main()
