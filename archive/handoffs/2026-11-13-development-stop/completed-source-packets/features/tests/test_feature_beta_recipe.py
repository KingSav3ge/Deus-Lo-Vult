"""Foundation recipe compatibility tests; no engine, map edit or deployment."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1] / 'tools/compose_feature_beta_recipe.py'
SPEC = importlib.util.spec_from_file_location('feature_recipe', TOOL)
f = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(f)


@unittest.skipUnless(os.environ.get('DLVA_FEATURE_RECIPE_INPUTS'), 'Explicit private fixture plan missing')
class RecipeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = Path(os.environ['DLVA_FEATURE_RECIPE_INPUTS']); cls.plan = json.loads(cls.inputs.read_bytes())
        cls.foundation = Path(cls.plan['foundation']); cls.restoration = Path(cls.plan['restoration'])
        cls.before = (cls.foundation / f.EDCT).read_bytes()
        cls.after = (cls.restoration / 'merged/payload' / f.EDCT).read_bytes()
        selection = json.loads(Path(cls.plan['selection']).read_bytes())
        cls.target = next(t for row in selection['components'] for t in json.loads(
            (Path(cls.plan['selection']).parent / row['path']).read_bytes())['targets'] if t['path'] == f.EDCT)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='dlva-feature-recipe-'); self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / 'new-recipe'

    def build(self, plan=None, output=None, expected=None):
        path = self.inputs
        if plan is not None:
            path = Path(self.tmp.name) / 'inputs.json'; path.write_bytes(f.packed(plan))
        return f.build(path, expected or f.sha(path.read_bytes()), output or self.out)

    def test_net_edct_uses_original_foundation_and_exact_reviewed_postimage(self):
        target = f.replacement(self.target, self.before, self.after)
        self.assertEqual(target['before'], f.pin(self.before)); self.assertEqual(target['after'], f.pin(self.after))
        span = target['spans'][0]
        self.assertEqual((span['offset'], bytes.fromhex(span['old_hex']), bytes.fromhex(span['new_hex'])),
                         (0, self.before, self.after))

    def test_changed_original_or_current_core_postimage_rejected(self):
        with self.assertRaisesRegex(ValueError, 'foundation EDCT'): f.replacement(self.target, self.before[:-1], self.after)
        changed = self.target | {'after': {'bytes': 1, 'sha256': '0' * 64}}
        with self.assertRaisesRegex(ValueError, 'core/Thorn'): f.replacement(changed, self.before, self.after)

    def test_changed_restoration_postimage_rejected(self):
        with self.assertRaisesRegex(ValueError, 'restoration postimage'): f.replacement(self.target, self.before, self.after[:-1])

    def test_actual_recipe_and_only_feature_payloads_with_truthful_limits(self):
        report = self.build()
        self.assertEqual((report['prior_components'], report['successor_components']), (8, 10))
        self.assertEqual((report['old_targets'], report['successor_targets'], report['feature_targets']), (12, 36, 25))
        self.assertEqual(len(report['prior_nonfeature_outputs_byte_exact']), 11)
        self.assertFalse(report['full_build']); self.assertEqual(report['native_tests'], 'not_run')
        self.assertFalse(report['external_asset_bytes_verified_here']); self.assertFalse(report['full_foundation_tree_verified_here'])
        payload = self.out / 'feature-payload'; names = [p.relative_to(payload).as_posix() for p in payload.rglob('*') if p.is_file()]
        self.assertEqual(len(names), 25); self.assertFalse(any('/maps/' in name or name.endswith('.exe') for name in names))
        self.assertEqual((payload / f.EDCT).read_bytes(), self.after)
        old_selection = json.loads(Path(self.plan['selection']).read_bytes())
        for item in old_selection['components']:
            old = (Path(self.plan['selection']).parent / item['path']).read_bytes()
            new = (self.out / 'recipe' / item['path']).read_bytes()
            before, after = json.loads(old), json.loads(new)
            if not any(t['path'] == f.EDCT for t in before['targets']): self.assertEqual(new, old)
            else:
                self.assertEqual([t for t in before['targets'] if t['path'] != f.EDCT],
                                 [t for t in after['targets'] if t['path'] != f.EDCT])
        self.assertEqual((self.out / 'recipe/beta-external-additions.json').read_bytes(), Path(self.plan['external_additions']).read_bytes())
        receipt = json.loads((self.out / 'RECIPE-RECEIPT.json').read_bytes())
        for name, expected in receipt['files'].items(): self.assertEqual(f.pin((self.out / name).read_bytes()), expected)

    def test_changed_plan_or_selection_hash_rejected_before_output(self):
        with self.assertRaisesRegex(ValueError, 'Changed input plan'): self.build(expected='0' * 64)
        with self.assertRaisesRegex(ValueError, 'Selection manifest hash'): self.build(plan=self.plan | {'selection_sha256': '0' * 64})
        self.assertFalse(self.out.exists())

    def test_changed_reviewed_payload_rejected_before_output(self):
        original = Path.read_bytes; wanted = self.restoration / 'merged/payload' / f.EDCT
        def altered(path):
            raw = original(path); return raw[:-1] if path == wanted else raw
        with patch.object(Path, 'read_bytes', altered), self.assertRaisesRegex(ValueError, 'Changed input'): self.build()
        self.assertFalse(self.out.exists())

    def test_changed_external_asset_metadata_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Changed input'): self.build(plan=self.plan | {'external_additions_sha256': '0' * 64})
        self.assertFalse(self.out.exists())

    def test_existing_or_protected_output_rejected(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError, 'New output'): self.build()
        with self.assertRaisesRegex(ValueError, 'New output'): self.build(output=self.foundation / 'forbidden-feature-recipe')

    def test_truncated_written_trait_payload_cannot_certify_success(self):
        original = Path.write_bytes
        def truncate(path, raw): return original(path, raw[:-1] if path.name == 'export_descr_character_traits.txt' else raw)
        with patch.object(Path, 'write_bytes', truncate), self.assertRaisesRegex(ValueError, 'Output readback'): self.build()
        self.assertTrue((self.out / 'feature-payload' / f.EDCT).exists())
        self.assertFalse((self.out / 'RECIPE-RECEIPT.json').exists())

    def test_receipt_truncation_prevents_success(self):
        original = Path.write_bytes
        def truncate(path, raw): return original(path, raw[:-1] if path.name == 'RECIPE-RECEIPT.pending.json' else raw)
        with patch.object(Path, 'write_bytes', truncate), self.assertRaisesRegex(ValueError, 'Receipt readback'): self.build()
        self.assertFalse((self.out / 'RECIPE-RECEIPT.json').exists())

    def test_postpublication_corruption_quarantines_receipt(self):
        original = Path.rename
        def corrupt(path, target):
            value = original(path, target)
            if path.name == 'RECIPE-RECEIPT.pending.json':
                p = self.out / 'feature-payload' / f.EDCT; p.write_bytes(p.read_bytes()[:-1])
            return value
        with patch.object(Path, 'rename', corrupt), self.assertRaisesRegex(ValueError, 'Final output'): self.build()
        self.assertFalse((self.out / 'RECIPE-RECEIPT.json').exists())
        self.assertTrue((self.out / 'FAILED-RECIPE-RECEIPT.json').exists())


if __name__ == '__main__': unittest.main()
