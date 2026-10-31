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
    def test_unsafe_receipt_path_rejects(self):
        out=self.build();record=b.read(out,'BUILD.json');record['inputs']={'../escape':'0'*64};(out/'BUILD.json').write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError,'escapes root'):a.verify(self.root,out)
if __name__=='__main__':unittest.main()
