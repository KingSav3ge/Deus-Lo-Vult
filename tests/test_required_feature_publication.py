"""Publication regression only; real selected bodies, controlled compose boundary.

These tests do NOT claim a new execution of the private donor-backed composer.
"""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
PLAN = Path(os.environ.get('DLVA_GAMEPLAY_PLAN', ROOT/'.missing-gameplay-plan'))
MODULE = Path(os.environ.get('DLVA_BASE_BUILDER_UNDER_TEST', ROOT/'tools/build_base_mod_systems.py'))
spec = importlib.util.spec_from_file_location('base_under_test', MODULE)
base = importlib.util.module_from_spec(spec); spec.loader.exec_module(base)
CONFIG = {'schema': 'dlva-mod-features/1', 'optional_features': {}}


@unittest.skipUnless(os.environ.get('DLVA_GAMEPLAY_PLAN') and
    (PLAN/'package/after-sparse/data/export_descr_character_traits.txt').is_file(),
    'Explicit verified DLVA_GAMEPLAY_PLAN fixture required; publication cases not run')
class PublicationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name); self.output = self.root/'output'
        self.source = self.root/'source'; self.source.mkdir()
        self.input = self.source/'input'; self.input.write_bytes(b'unchanged source marker')
        self.payload = {}
        for rel in ['data/export_descr_character_traits.txt','data/export_descr_ancillaries.txt','data/world/maps/campaign/imperial_campaign/campaign_script.txt']:
            self.payload['native-candidate/'+rel] = (PLAN/'package/after-sparse'/rel).read_bytes()
        self.receipt = {'core_features': ['dlv_royal_references','dlv_player_ai_context','bb_player_bonus_cleanup','ku_diplomat_language_practice','roc_fortification_loyalty','dlv_title_ancillaries','dlv_education'],
                        'native_activation': False, 'source_inputs': {str(self.input): base.digest(self.input.read_bytes())}}
        # Isolate only build() publication, retaining its real config normalization.
        core = types.SimpleNamespace(INPUT_PATHS=('source_root','prior_builder','ku_builder','roc_builder'), normalize=lambda c: {})
        self.addCleanup(patch.stopall)
        patch.object(base,'load_core',return_value=core).start()
        patch.object(base,'compose',side_effect=lambda *a: (self.payload, json.loads(json.dumps(self.receipt)))).start()

    def build(self):
        inputs={'source_root':str(self.source),'writer_inventory':{}}
        inputs.update({n:str(self.source/(n+'.py')) for n in ('prior_builder','ku_builder','roc_builder')})
        return base.build(CONFIG, inputs, self.source/'core.py', self.output)

    def no_success(self):
        self.assertFalse((self.output/'BASE-MOD-SYSTEMS-RECEIPT.json').exists())

    def test_valid_real_selected_bodies_roundtrip(self):
        result=self.build()
        self.assertEqual(json.loads((self.output/'BASE-MOD-SYSTEMS-RECEIPT.json').read_text()),result)
        for n,b in self.payload.items():self.assertEqual((self.output/n).read_bytes(),b)
        self.assertEqual(result['core_features'],self.receipt['core_features'])
        self.assertFalse(result['native_activation'])

    def test_unchanged_valid_receipt_matches_previous_builder(self):
        before=ROOT/'before/build_base_mod_systems.py'
        if not before.is_file():before=Path(os.environ['DLVA_PREVIOUS_BASE_BUILDER'])
        oldspec=importlib.util.spec_from_file_location('previous_base_control',before)
        old=importlib.util.module_from_spec(oldspec);oldspec.loader.exec_module(old)
        oldcore=base.load_core(None)
        with patch.object(old,'load_core',return_value=oldcore),patch.object(old,'compose',side_effect=lambda *a:(self.payload,json.loads(json.dumps(self.receipt)))):
            inputs={'source_root':str(self.source),'writer_inventory':{}}
            inputs.update({n:str(self.source/(n+'.py')) for n in ('prior_builder','ku_builder','roc_builder')})
            old.build(CONFIG,inputs,self.source/'core.py',self.root/'old-output')
        self.build()
        self.assertEqual((self.output/'BASE-MOD-SYSTEMS-RECEIPT.json').read_bytes(),(self.root/'old-output/BASE-MOD-SYSTEMS-RECEIPT.json').read_bytes())

    def test_short_payload_write_cannot_publish_success(self):
        original=Path.write_bytes
        def short(path,raw):return original(path,raw[:-1]) if path.name=='export_descr_character_traits.txt' else original(path,raw)
        with patch.object(Path,'write_bytes',short):
            with self.assertRaises((ValueError,OSError)):self.build()
        self.no_success()
        self.assertTrue(self.output.exists())

    def test_same_length_payload_corruption_cannot_publish_success(self):
        original=Path.write_bytes
        def corrupt(path,raw):return original(path,b'X'+raw[1:]) if path.name=='export_descr_ancillaries.txt' else original(path,raw)
        with patch.object(Path,'write_bytes',corrupt):
            with self.assertRaises((ValueError,OSError)):self.build()
        self.no_success()

    def test_input_drift_during_output_cannot_publish_success(self):
        original=Path.write_bytes
        def drift(path,raw):
            n=original(path,raw)
            if path.name=='export_descr_character_traits.txt': original(self.input,b'changed')
            return n
        with patch.object(Path,'write_bytes',drift):
            with self.assertRaises((ValueError,OSError)):self.build()
        self.no_success()

    def test_receipt_short_write_quarantines_partial_receipt(self):
        original=Path.write_bytes
        def short(path,raw):return original(path,raw[:-1]) if path.name=='BASE-MOD-SYSTEMS-RECEIPT.json' else original(path,raw)
        with patch.object(Path,'write_bytes',short):
            with self.assertRaises((ValueError,OSError)):self.build()
        self.no_success()
        self.assertTrue((self.output/'FAILED-BASE-MOD-SYSTEMS-RECEIPT.json').exists())

    def test_payload_changed_during_receipt_write_quarantines_receipt(self):
        original=Path.write_bytes
        def drift(path,raw):
            n=original(path,raw)
            if path.name=='BASE-MOD-SYSTEMS-RECEIPT.json':
                original(self.output/'native-candidate/data/export_descr_character_traits.txt',b'changed during receipt')
            return n
        with patch.object(Path,'write_bytes',drift):
            with self.assertRaises((ValueError,OSError)):self.build()
        self.no_success()

    def test_existing_output_unchanged(self):
        self.output.mkdir();(self.output/'keep').write_bytes(b'original')
        with self.assertRaises(ValueError):self.build()
        self.assertEqual((self.output/'keep').read_bytes(),b'original')
        self.assertEqual([p.name for p in self.output.iterdir()],['keep'])

    def test_output_inside_source_refused(self):
        self.output=self.source/'child'
        with self.assertRaises(ValueError):self.build()
        self.assertFalse(self.output.exists())


if __name__=='__main__':unittest.main()
