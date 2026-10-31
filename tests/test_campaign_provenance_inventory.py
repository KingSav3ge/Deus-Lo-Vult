from pathlib import Path
import copy,hashlib,json,subprocess,sys,unittest
import test_campaign_build_provenance as provenance
import test_campaign_candidates as base
b=base.b;a=provenance.a
class ProvenanceInventoryTests(unittest.TestCase):
    setUp=base.CampaignTests.setUp
    tearDown=base.CampaignTests.tearDown
    def build(self):
        out=Path(self.tmp.name)/'out';b.build(self.root,out);return out,b.read(out,'BUILD.json')
    def test_current_contract_is_complete27_without_receipt(self):
        expected=a.required_inputs(self.root);self.assertEqual(len(expected),27)
        self.assertIn(b.OVERLAY+'descr_strat.txt',expected)
        out,record=self.build();self.assertEqual(set(record['inputs']),expected);self.assertEqual(a.verify(self.root,out),{'inputs':27,'outputs':9})
    def test_delete_every_required_manifest_input_rejects(self):
        out,original=self.build()
        for key in a.required_inputs(self.root):
            with self.subTest(input=key):
                row=copy.deepcopy(original);del row['inputs'][key];(out/'BUILD.json').write_text(json.dumps(row))
                with self.assertRaisesRegex(ValueError,'input inventory differs'):a.verify(self.root,out)
    def test_duplicate_input_JSON_key_rejects(self):
        out,row=self.build();key=b.OVERLAY+'descr_strat.txt';text=(out/'BUILD.json').read_text();needle=json.dumps(key)+': '+json.dumps(row['inputs'][key]);self.assertEqual(text.count(needle),1)
        (out/'BUILD.json').write_text(text.replace(needle,needle+', '+needle))
        with self.assertRaisesRegex(ValueError,'duplicate JSON key'):a.verify(self.root,out)
    def test_unexpected_and_same_count_replacement_reject(self):
        out,original=self.build();extra='config/extra-input.txt';(self.root/extra).write_bytes(b'known-extra')
        for replace in [False,True]:
            row=copy.deepcopy(original);row['inputs'][extra]=hashlib.sha256(b'known-extra').hexdigest()
            if replace:del row['inputs'][b.OVERLAY+'descr_strat.txt']
            (out/'BUILD.json').write_text(json.dumps(row))
            with self.assertRaisesRegex(ValueError,'input inventory differs'):a.verify(self.root,out)
    def test_coordinator_unrelated_README_only_matching_owner_CLI_rejects(self):
        out,row=self.build();extra='campaigns/README.md';(self.root/extra).write_bytes(b'known-readme')
        row['inputs']={extra:hashlib.sha256(b'known-readme').hexdigest()};(out/'BUILD.json').write_text(json.dumps(row));owner=Path(self.tmp.name)/'owner.json';owner.write_text(json.dumps({'build_receipt':row}))
        result=subprocess.run([sys.executable,'-B',str(Path(a.__file__)),'--root',str(self.root),'--output',str(out),'--receipt',str(owner)],capture_output=True,text=True,timeout=20)
        self.assertNotEqual(result.returncode,0);self.assertIn('input inventory differs',result.stderr)
    def test_deleting_source_and_manifest_cannot_shrink_contract(self):
        out,row=self.build();key=b.OVERLAY+'descr_strat.txt';(self.root/key).unlink();del row['inputs'][key];(out/'BUILD.json').write_text(json.dumps(row))
        with self.assertRaisesRegex(ValueError,'missing inputs bytes'):a.verify(self.root,out)
    def test_exact_removed_overlay_reproducer_CLI_and_owner_reject(self):
        out,row=self.build();del row['inputs'][b.OVERLAY+'descr_strat.txt'];(out/'BUILD.json').write_text(json.dumps(row))
        with self.assertRaisesRegex(ValueError,'input inventory differs'):a.verify(self.root,out,{'build_receipt':row})
        result=subprocess.run([sys.executable,'-B',str(Path(a.__file__)),'--root',str(self.root),'--output',str(out)],capture_output=True,text=True,timeout=20)
        self.assertNotEqual(result.returncode,0);self.assertIn('input inventory differs',result.stderr)
if __name__=='__main__':unittest.main()
