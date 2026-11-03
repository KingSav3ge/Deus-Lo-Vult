"""Only source-reviewed inert event policies may enter candidate bundles."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
import test_campaign_candidates as base
b=base.b
class PolicyTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def reject_policy_on_every_event(self,key,value):
        p=self.root/'campaigns/events/catalogue.json';original=json.loads(p.read_text())
        for index in range(len(original)):
            with self.subTest(event=original[index]['id'],policy=key):
                rows=copy.deepcopy(original);rows[index]['execution'][key]=value;p.write_text(json.dumps(rows))
                with self.assertRaises(ValueError):b.load_validate(self.root)
                out=Path(self.tmp.name)/f'out-{index}'
                with self.assertRaises(ValueError):b.build(self.root,out)
                self.assertFalse(out.exists())
                cli=subprocess.run([sys.executable,'-B',str(self.root/'tools/build_campaign_candidates.py'),'--root',str(self.root),'--output',str(out)],capture_output=True,text=True,timeout=20)
                self.assertNotEqual(cli.returncode,0,cli.stdout);self.assertFalse(out.exists())
    def test_unsupported_pre_start_policy(self):self.reject_policy_on_every_event('pre_start','execute_before_start')
    def test_unsupported_on_boundary_policy(self):self.reject_policy_on_every_event('on_boundary','fire_on_boundary')
    def test_reviewed_inert_policies_preserved_in_all_outputs(self):
        out=Path(self.tmp.name)/'valid';self.assertEqual(b.build(self.root,out),(9,25))
        for file in out.glob('campaign_*/scenario-inputs.json'):
            data=json.loads(file.read_text(encoding='utf-8'));self.assertTrue(data['engine_audit']['native_adapter_blocked'])
            for row in data['timeline']:
                self.assertEqual(row['event']['execution']['pre_start'],'context_only')
                self.assertEqual(row['event']['execution']['on_boundary'],'review_only')
if __name__=='__main__':unittest.main()
