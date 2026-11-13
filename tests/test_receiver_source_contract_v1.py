"""Actual bounded receiver cohorts and adversarial consumer checks; no native tests."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import receiver_source_contract_v1 as api

BASELINE='7b02538bc09df8cfa0f101d2ae77b183cbf6a31f'


class ReceiverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.roots=dict(zip(api.EPOCHS,(Path(sys.receiver_donor),Path(sys.receiver_standard))))
        cls.evidence=Path(sys.receiver_evidence)
        cls.historical=Path(sys.receiver_historical)
        cls.contract=json.loads((cls.roots[api.EPOCHS[0]]/api.CONTRACT_PATH).read_bytes())
        cls.catalogue=json.loads((cls.roots[api.EPOCHS[0]]/api.CATALOGUE).read_bytes())
        cls.mapping=api.full_owner_map(cls.catalogue)
        cls.report=json.loads((cls.evidence/'SELECTED-EPOCH-EVIDENCE.json').read_bytes())

    def review(self,epoch,root=None,evidence=None):
        return api.review_root(root or self.roots[epoch],BASELINE,epoch,evidence or self.evidence)

    def cli(self,root,*extra):
        return subprocess.run([sys.executable,'-B',str(root/'tools/review_1180_faction_acceptance.py'),
            '--root',str(root),'--baseline-commit',BASELINE,*extra],capture_output=True,text=True)

    def test_actual_two_cohorts_preserve_actor_units_and_references(self):
        for epoch in api.EPOCHS:
            with self.subTest(epoch=epoch):
                r=self.review(epoch)
                self.assertTrue(r['source_contract_valid'])
                self.assertEqual(r['counts']['character_headers'],1616)
                self.assertEqual(r['counts']['unit_records'],1624)
                self.assertEqual(r['counts']['settlements'],1613)
                self.assertEqual(r['definition_ownership_queries'],115)
                self.assertEqual(len(r['rows']),93)
                self.assertEqual(sum(not row['selected_ordinary_definition_count'] for row in r['rows']),40)
                self.assertFalse(any(row['TRAINED_role_admission'] or row['beta_qualified'] for row in r['rows']))
                self.assertEqual(sum(len(p['typed_refs']) for p in r['historical_reference_projections']),298)
                self.assertFalse(r['historical_EDB_and_asset_routes_reused_as_current_eligibility'])

    def test_actual_cli_explicit_mode_exits_two_for_holds(self):
        for epoch in api.EPOCHS:
            result=self.cli(self.roots[epoch],'--receiver-source-epoch',epoch,'--receiver-evidence-directory',str(self.evidence))
            self.assertEqual(result.returncode,2,result.stderr)
            self.assertEqual(json.loads(result.stdout)['result'],'SOURCE_AND_DEFINITION_EVIDENCE_VALID_BETA_HELD')

    def test_default_historical_mode_still_runs_and_selected_default_rejects(self):
        self.assertEqual(self.cli(self.historical).returncode,2)
        for epoch in api.EPOCHS:
            result=self.cli(self.roots[epoch]);self.assertEqual(result.returncode,1)
            reason=('stale asset eligibility evidence: data/export_descr_buildings.txt' if epoch==api.EPOCHS[0]
                    else 'Legacy authoring cannot read a migrated or mixed native receiver; explicit v3 binding required')
            self.assertIn(reason,result.stderr)

    def test_each_active_source_mixed_epoch_or_tampering_rejected(self):
        final=self.roots[api.EPOCHS[1]];donor=self.roots[api.EPOCHS[0]]
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'root';shutil.copytree(final,root)
            for path in self.contract['source_epochs'][api.EPOCHS[1]]['inputs']:
                with self.subTest(path=path):
                    target=root/path;original=target.read_bytes();other=(donor/path).read_bytes()
                    target.write_bytes(other if other!=original else original+b'\n')
                    with self.assertRaisesRegex(ValueError,'Wrong source cohort'):self.review(api.EPOCHS[1],root=root)
                    target.write_bytes(original)

    def test_wrong_explicit_epoch_does_not_use_lexical_overlap(self):
        for epoch,other in zip(api.EPOCHS,reversed(api.EPOCHS)):
            with self.assertRaisesRegex(ValueError,'Wrong source cohort'):self.review(epoch,root=self.roots[other])

    def test_contract_repin_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'root';shutil.copytree(self.roots[api.EPOCHS[1]],root)
            path=root/api.CONTRACT_PATH;c=json.loads(path.read_bytes())
            c['historical_reference_inputs'][api.ASSETS]['pin']=self.contract['Assets_evidence']['report_pin']
            path.write_text(json.dumps(c))
            with self.assertRaisesRegex(ValueError,'Wrong source cohort'):self.review(api.EPOCHS[1],root=root)

    def test_historical_metadata_or_scene_replacement_rejected(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)/'root';shutil.copytree(self.roots[api.EPOCHS[1]],root)
            for name in self.contract['historical_reference_inputs']:
                with self.subTest(path=name):
                    path=root/name;raw=path.read_bytes();path.write_bytes(raw+b'\n')
                    with self.assertRaisesRegex(ValueError,'Wrong source cohort'):self.review(api.EPOCHS[1],root=root)
                    path.write_bytes(raw)

    def test_external_evidence_and_API_pin_required(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);shutil.copytree(self.evidence,root/'evidence');directory=root/'evidence'
            for name in ('rejoin.py','SELECTED-EPOCH-EVIDENCE.json'):
                path=directory/name;path.chmod(0o644);raw=path.read_bytes();path.write_bytes(raw+b'\n')
                with self.assertRaises(ValueError):self.review(api.EPOCHS[1],evidence=directory)
                path.write_bytes(raw)

    def test_explicit_evidence_epoch_flags_paired_and_classes_not_admitted(self):
        root=self.roots[api.EPOCHS[1]]
        for flags in (['--receiver-source-epoch',api.EPOCHS[1]],['--receiver-evidence-directory',str(self.evidence)],
            ['--receiver-source-epoch',api.EPOCHS[1],'--receiver-evidence-directory',str(self.evidence),'--classifications','unused']):
            self.assertEqual(self.cli(root,*flags).returncode,1)

    def test_full_map_collisions_keep_all_six_identities_distinct(self):
        expected={'spain':'castile','dlva_spain_formed':'spain','russia':'novgorod','dlva_russia_formed':'russia',
                  'timurids':'georgia','dlva_timurid_empire':'timurids'}
        self.assertEqual({old:self.mapping[old] for old in expected},expected)
        old,new=api.validate_typed_evidence(self.report,self.contract,self.mapping)
        for legacy,current in expected.items():
            self.assertEqual(api.project_typed_atoms(old[legacy],self.mapping,self.contract['source_epochs'][api.EPOCHS[0]]['Assets_epoch'],
                self.contract['source_epochs'][api.EPOCHS[1]]['Assets_epoch']),new[current])

    def test_collision_pair_misjoin_rejected_despite_same_key_set(self):
        bad=copy.deepcopy(self.report)
        rows={r['before']['value']:r for r in bad['owner_join']['rows']}
        rows['spain']['after'],rows['dlva_spain_formed']['after']=rows['dlva_spain_formed']['after'],rows['spain']['after']
        with self.assertRaisesRegex(ValueError,'collision or epoch misjoin'):api.validate_typed_evidence(bad,self.contract,self.mapping)

    def test_reordered_actors_and_invalid_ordinals_do_not_join_by_position(self):
        bad=copy.deepcopy(self.report);bad['owner_join']['rows'].reverse()
        for epoch in bad['epochs']:bad['epochs'][epoch]['actors'].reverse()
        catalogue=copy.deepcopy(self.catalogue);catalogue['factions'].reverse()
        for row in catalogue['factions']:row['slot_ordinal']=999
        self.assertEqual(api.full_owner_map(catalogue),self.mapping)
        old,new=api.validate_typed_evidence(bad,self.contract,self.mapping)
        self.assertEqual(len(old),len(new));self.assertEqual(len(old),93)

    def test_duplicate_evidence_actor_or_owner_rejected(self):
        for kind in ('actor','owner'):
            bad=copy.deepcopy(self.report)
            if kind=='owner':bad['owner_join']['rows'].append(copy.deepcopy(bad['owner_join']['rows'][0]))
            else:
                epoch=self.contract['source_epochs'][api.EPOCHS[1]]['Assets_epoch']
                bad['epochs'][epoch]['actors'].append(copy.deepcopy(bad['epochs'][epoch]['actors'][0]))
            with self.assertRaisesRegex(ValueError,'Duplicate'):api.validate_typed_evidence(bad,self.contract,self.mapping)

    def test_non_ID_descriptor_metadata_drift_rejected(self):
        bad=copy.deepcopy(self.report);epoch=self.contract['source_epochs'][api.EPOCHS[1]]['Assets_epoch']
        bad['epochs'][epoch]['actors'][0]['descriptor']['culture']='bogus'
        with self.assertRaisesRegex(ValueError,'non-ID actor metadata'):api.validate_typed_evidence(bad,self.contract,self.mapping)

    def test_native_culture_is_not_remapped_as_faction(self):
        atom={'type':'native_culture','value':'spain'}
        self.assertEqual(api.project_typed_atoms(atom,self.mapping,'old','new'),atom)

    def test_unknown_owner_or_wrong_origin_epoch_is_not_guessed(self):
        for atom in ({'type':'native_faction','value':'unknown'},
                     {'type':'native_faction','epoch':'wrong','value':'spain'}):
            with self.assertRaises(ValueError):api.project_typed_atoms(atom,self.mapping,'old','new')

    def test_catalogue_duplicate_identity_rejected(self):
        for key in ('legacy_native_id','native_id'):
            bad=copy.deepcopy(self.catalogue);bad['factions'][1][key]=bad['factions'][0][key]
            with self.assertRaisesRegex(ValueError,'coverage differs'):api.full_owner_map(bad)

    def test_json_duplicate_key_rejected(self):
        with self.assertRaisesRegex(ValueError,'Duplicate JSON'):api.unique_json('{"epoch":1,"epoch":2}')


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('donor','standard','historical','evidence'):parser.add_argument('--'+key+'-root',required=True)
    args,rest=parser.parse_known_args()
    sys.receiver_donor=args.donor_root;sys.receiver_standard=args.standard_root
    sys.receiver_historical=args.historical_root;sys.receiver_evidence=args.evidence_root
    unittest.main(argv=[sys.argv[0]]+rest,verbosity=2)
