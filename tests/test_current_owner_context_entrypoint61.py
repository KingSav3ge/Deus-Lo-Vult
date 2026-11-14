from pathlib import Path
import copy,importlib.util,json,os,unittest
ROOT=Path(os.environ.get('DLVA_CURRENT_ROOT',Path(__file__).resolve().parents[1]))
s=importlib.util.spec_from_file_location('held_current_owner61',ROOT/'tools/current_authoring.py');api=importlib.util.module_from_spec(s);s.loader.exec_module(api)
class OwnerEntrypoint61(unittest.TestCase):
    def test_exact_explicit_dispatch(self):
        _,m,_=api.load(ROOT);self.assertEqual(api.owner_dispatch(m),api.OWNER60)
    def test_missing_dispatch_cannot_fallback(self):
        _,m,_=api.load(ROOT);m.pop('owner_context60')
        with self.assertRaisesRegex(ValueError,'Missing explicit'):api.owner_dispatch(m)
    def test_wrong_dispatch_fields_refuse(self):
        _,m,_=api.load(ROOT)
        for field in api.OWNER60:
            bad=copy.deepcopy(m);bad['owner_context60'][field]='wrong'
            with self.subTest(field=field),self.assertRaises(ValueError):api.owner_dispatch(bad)
    def test_result_cannot_promote(self):
        _,m,_=api.load(ROOT);m['native_source_result']='BETA_PASS'
        with self.assertRaises(ValueError):api.owner_dispatch(m)
    def test_old_source_mode_preserved(self):
        self.assertIsNone(api.owner_dispatch({'native_source_result':'SOURCE_AND_PLACEMENT_CONTEXT_VALID_BETA_HELD'}))
    def test_exact_inverse_both_targets(self):
        c=json.loads((ROOT/'references/OWNER-COMPONENT60.json').read_bytes())
        for t in c['targets']:
            p=ROOT/('authoring/current-source36/'+t['path'] if t['path'].startswith('data/')else t['path'])
            body=p.read_bytes()
            if api.reserved_dispatch(api.load(ROOT)[1]):body=api.reserved_before_body(ROOT,t['path'],body)
            raw=api.restore_owner60_before(body,t);self.assertEqual(api.pin(raw),t['before'])
    def test_changed_postimage_refuses(self):
        t=json.loads((ROOT/'references/OWNER-COMPONENT60.json').read_bytes())['targets'][0]
        p=ROOT/('authoring/current-source36/'+t['path'] if t['path'].startswith('data/')else t['path'])
        with self.assertRaises(ValueError):api.restore_owner60_before(p.read_bytes()+b'\n',t)
    def test_strict_predecessor_files_preserved(self):
        expected={'config/1180-prague17-receiver-source-contract-v3.json':'02a4ec89ee683591047afb7d05502c2baeadb5688df5daccd374bef10d8c0e55',
            'tools/receiver_prague_contract_v3.py':'59fccd062b38cec71d2ef51ef66ebcca066b2db77b17a8a80424639c8bca75ce',
            'validation/current-source36/prague-owner-context/prague_context.py':'cbb7f7e4cdd94f7173944d3fcbdbd8ec2c16e6d8c5433a4795cd48e9fbf0258b'}
        for p,sha in expected.items():self.assertEqual(api.pin((ROOT/p).read_bytes())['sha256'],sha)
if __name__=='__main__':unittest.main()
