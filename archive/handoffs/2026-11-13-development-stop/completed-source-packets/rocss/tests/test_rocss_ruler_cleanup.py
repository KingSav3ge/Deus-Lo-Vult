"""Finite RoCSS source/recipe regressions, never native observations."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

TOOL = Path(__file__).resolve().parents[1] / 'tools/stage_rocss_ruler_cleanup.py'
SPEC = importlib.util.spec_from_file_location('ruler_cleanup', TOOL)
r = importlib.util.module_from_spec(SPEC); SPEC.loader.exec_module(r)


@unittest.skipUnless(os.environ.get('DLVA_ROCSS_RULER_INPUTS'), 'Explicit private input plan not supplied')
class RulerCleanupTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = Path(os.environ['DLVA_ROCSS_RULER_INPUTS']); cls.plan = json.loads(cls.inputs.read_bytes())
        cls.root = Path(cls.plan['recipe_root']); cls.h = r.load(Path(cls.plan['trait_helper']), r.HELPER)
        cls.native = (cls.root / 'feature-payload' / cls.h.TARGET).read_bytes()
        cls.donor = Path(cls.plan['rocss_traits']).read_bytes()
        cls.texts = [(cls.root / 'feature-payload' / name).read_bytes() for name in r.TEXTS]
        cls.after, cls.audit = r.amend(cls.native, cls.donor, *cls.texts, cls.h)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='dlva-rocss-role-'); self.addCleanup(self.tmp.cleanup)
        self.out = Path(self.tmp.name) / 'new-layer'

    def amend(self, **changes):
        return r.amend(**({'native': self.native, 'donor': self.donor, 'root_text': self.texts[0],
                           'english_text': self.texts[1], 'h': self.h} | changes))

    def build(self, plan=None, output=None, expected=None):
        path = self.inputs
        if plan is not None:
            path = Path(self.tmp.name) / 'plan.json'; path.write_bytes(r.packed(plan))
        return r.build(path, expected or r.sha(path.read_bytes()), output or self.out)

    def test_exact_source_body_role_scope_positive_guard_and_gradual_removal(self):
        before, after = self.h.parse(self.native), self.h.parse(self.after); source = self.h.parse(self.donor)
        for name, trait in r.RULES.items():
            code = self.h.one(after, 'Trigger', name)['code']
            self.assertEqual(code, self.h.one(source, 'Trigger', name)['code'])
            self.assertEqual(code[1:], ['WhenToTest CharacterTurnEnd', 'Condition IsFactionLeader',
                             'and Trait ' + trait + ' > 0', 'Affects ' + trait + ' -1 Chance 100'])
        self.assertEqual((len(before['Trait']), len(after['Trait'])), (672, 672))
        self.assertEqual((len(before['Trigger']), len(after['Trigger'])), (2098, 2102))
        self.assertFalse(self.audit['player_choice']); self.assertEqual(self.audit['native_tests'], 'not_run')

    def test_all_existing_raw_blocks_and_native_prefix_preserved(self):
        self.assertTrue(self.after.startswith(self.native)); b, a = self.h.parse(self.native), self.h.parse(self.after)
        for kind in b:
            for name, parts in b[kind].items():
                self.assertEqual([p['raw'] for p in parts], [p['raw'] for p in a[kind][name]])

    def test_no_authority_civil_war_locked_or_heir_rules_imported(self):
        added = self.after[len(self.native):]
        for text in [b'Authority_Loss_Over_Time', b'Affects Stripped', b'Affects Locked', b'IsFactionHeir', b'set_counter', b'CharacterIsLocal']:
            self.assertNotIn(text, added)

    def test_changed_donor_source_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Changed RoCSS'): self.amend(donor=self.donor + b' ')

    def test_repeated_or_case_aliased_rules_rejected(self):
        alias = self.after.replace(b'Trigger cleanup_the_king6', b'Trigger CLEANUP_THE_KING6')
        for raw in (self.after, alias):
            with self.subTest(size=len(raw)), self.assertRaisesRegex(ValueError, 'already exists/aliases'): self.amend(native=raw)

    def test_other_named_negative_writer_blocks_composition(self):
        raw = self.native + b'Trigger alternative_cleanup\nWhenToTest CharacterTurnStart\nCondition IsGeneral\nAffects Near_Loyalty -1 Chance 100\n'
        with self.assertRaisesRegex(ValueError, 'negative loyalty writer'): self.amend(native=raw)

    def test_missing_English_or_root_localization_rejected(self):
        for change in ({'english_text': b'{unrelated}text\n'}, {'root_text': b'{unrelated}text\n'}):
            with self.subTest(change=list(change)), self.assertRaisesRegex(ValueError, 'Missing loyalty localization'): self.amend(**change)

    def test_missing_required_education_program_not_silently_accepted(self):
        raw = self.native.replace(b'Trigger Graduation_Day', b'Trigger omitted_graduation', 1)
        with self.assertRaisesRegex(ValueError, 'Graduation_Day'): self.amend(native=raw)

    def test_actual_recipe_changes_only_traits_and_preserves_all_other_outputs(self):
        audit = self.build()
        self.assertEqual((audit['components'], audit['recipe_targets'], audit['other_recipe_targets_byte_exact']), (10, 36, 35))
        self.assertFalse(audit['full_build']); self.assertFalse(audit['installed_or_canonical_changes'])
        self.assertTrue(audit['all_inverses_restore_foundation'])
        payload = self.out / 'feature-payload'; files = [p.relative_to(payload).as_posix() for p in payload.rglob('*') if p.is_file()]
        self.assertEqual(files, [self.h.TARGET]); self.assertEqual((payload / self.h.TARGET).read_bytes(), self.after)
        selection = json.loads((self.root / 'recipe/beta-selection.json').read_bytes())
        for item in selection['components']:
            old = (self.root / 'recipe' / item['path']).read_bytes(); new = (self.out / 'recipe' / item['path']).read_bytes()
            before, after = json.loads(old), json.loads(new)
            if not any(t['path'] == self.h.TARGET for t in before['targets']): self.assertEqual(old, new)
            else:
                self.assertEqual([t for t in before['targets'] if t['path'] != self.h.TARGET],
                                 [t for t in after['targets'] if t['path'] != self.h.TARGET])
        receipt = json.loads((self.out / 'ROCSS-RECEIPT.json').read_bytes())
        for name, expected in receipt['files'].items(): self.assertEqual(r.pin((self.out / name).read_bytes()), expected)

    def test_changed_input_plan_and_optional_toggle_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Changed explicit input plan'): self.build(expected='0' * 64)
        with self.assertRaisesRegex(ValueError, 'no feature toggle'): self.build(plan=self.plan | {'enabled': False})
        self.assertFalse(self.out.exists())

    def test_changed_sealed_recipe_payload_rejected_before_output(self):
        original = Path.read_bytes; wanted = self.root / 'feature-payload' / self.h.TARGET
        def altered(path):
            raw = original(path); return raw[:-1] if path == wanted else raw
        with patch.object(Path, 'read_bytes', altered), self.assertRaisesRegex(ValueError, 'Changed input'): self.build()
        self.assertFalse(self.out.exists())

    def test_existing_or_protected_output_rejected(self):
        self.out.mkdir()
        with self.assertRaisesRegex(ValueError, 'Output must be new'): self.build()
        with self.assertRaisesRegex(ValueError, 'Output must be new'): self.build(output=self.root / 'forbidden-new-layer')

    def test_payload_truncation_never_certifies_success(self):
        original = Path.write_bytes
        def truncate(path, raw): return original(path, raw[:-1] if path.name == 'export_descr_character_traits.txt' else raw)
        with patch.object(Path, 'write_bytes', truncate), self.assertRaisesRegex(ValueError, 'Written output readback'): self.build()
        self.assertTrue((self.out / 'feature-payload' / self.h.TARGET).exists())
        self.assertFalse((self.out / 'ROCSS-RECEIPT.json').exists())

    def test_receipt_truncation_never_certifies_success(self):
        original = Path.write_bytes
        def truncate(path, raw): return original(path, raw[:-1] if path.name == 'ROCSS-RECEIPT.pending.json' else raw)
        with patch.object(Path, 'write_bytes', truncate), self.assertRaisesRegex(ValueError, 'Receipt readback'): self.build()
        self.assertFalse((self.out / 'ROCSS-RECEIPT.json').exists())

    def test_postpublication_payload_corruption_quarantines_receipt(self):
        original = Path.rename
        def corrupt(path, target):
            result = original(path, target)
            if path.name == 'ROCSS-RECEIPT.pending.json':
                p = self.out / 'feature-payload' / self.h.TARGET; p.write_bytes(p.read_bytes()[:-1])
            return result
        with patch.object(Path, 'rename', corrupt), self.assertRaisesRegex(ValueError, 'Final output readback'): self.build()
        self.assertFalse((self.out / 'ROCSS-RECEIPT.json').exists())
        self.assertTrue((self.out / 'FAILED-ROCSS-RECEIPT.json').exists())


if __name__ == '__main__': unittest.main()
