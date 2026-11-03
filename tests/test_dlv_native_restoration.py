import copy
import hashlib
import os
from pathlib import Path
import re
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parents[1]
_SOURCE_ENV = os.environ.get('DLVA_RESTORATION_SOURCE')
_DONOR_ENV = os.environ.get('DLVA_RESTORATION_DONOR')
SOURCE = Path(_SOURCE_ENV) if _SOURCE_ENV else HERE
DONOR = Path(_DONOR_ENV) if _DONOR_ENV else None
_FIXTURES_AVAILABLE = bool(_SOURCE_ENV and _DONOR_ENV and all(path.is_file() for path in (
    DONOR, SOURCE / 'data/export_descr_character_traits.txt',
    SOURCE / 'data/export_descr_buildings.txt', SOURCE / 'data/text/export_VnVs.txt',
)))
_FIXTURE_SKIP = ('Explicit DLVA_RESTORATION_SOURCE and DLVA_RESTORATION_DONOR '
                 'with the named native/donor fixture files are required')
sys.path.insert(0, str(SOURCE / 'tools'))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import restore_dlv_native_features as restore
from absorb_campaign_features import decode, encode, inspect_script
from audit_native_trait_closure import blocks


class ReferenceRepairTests(unittest.TestCase):
    def fixture(self, extra=''):
        return ('Trait WifeisEnglish\r\nCharacters family\r\n' + extra +
                'Trigger Relation\r\nWhenToTest CharacterComesOfAge\r\n'
                'Condition FatherTrait WifeIsEnglish > 0 ; WifeIsEnglish stays in comments\r\n'
                'Affects WifeisEnglish 1 Chance 100\r\n').encode()

    def repair(self, raw):
        return restore.repair_references(raw, {'WifeIsEnglish': 'WifeisEnglish'}, {'Relation': 'WifeIsEnglish'})

    def test_reference_resolves_under_exact_identifier_lookup(self):
        raw = self.fixture(); after, changes = self.repair(raw)
        before_blocks, after_blocks = blocks(decode(raw)[0]), blocks(decode(after)[0])
        self.assertNotIn('WifeIsEnglish', before_blocks['Trait'])
        self.assertIn(changes[0]['after'], after_blocks['Trait'])
        self.assertIn('FatherTrait WifeisEnglish > 0', after_blocks['Trigger']['Relation']['code'])

    def test_case_insensitive_identifier_meaning_is_preserved(self):
        after, changes = self.repair(self.fixture())
        self.assertEqual(changes[0]['before'].casefold(), changes[0]['after'].casefold())
        self.assertIn(b'Chance 100', after)

    def test_comments_definitions_other_statements_and_line_endings_stay(self):
        raw = self.fixture(); after, _ = self.repair(raw)
        self.assertEqual(after, raw.replace(b'FatherTrait WifeIsEnglish', b'FatherTrait WifeisEnglish'))
        self.assertIn(b'; WifeIsEnglish stays in comments', after)
        self.assertEqual(blocks(decode(raw)[0])['Trait'], blocks(decode(after)[0])['Trait'])

    def test_utf16_round_trip_preserved(self):
        raw = encode(self.fixture().decode(), 'utf-16-le-bom')
        after, _ = self.repair(raw)
        self.assertEqual(len(raw), len(after)); self.assertTrue(after.startswith(b'\xff\xfe'))

    def test_already_repaired_source_is_rejected(self):
        after, _ = self.repair(self.fixture())
        with self.assertRaises(ValueError): self.repair(after)

    def test_case_colliding_declarations_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            self.repair(self.fixture('Trait WIFEISENGLISH\r\nCharacters family\r\n'))

    def test_existing_original_declaration_blocks_alias_guess(self):
        with self.assertRaises(ValueError):
            self.repair(self.fixture('Trait WifeIsEnglish\r\nCharacters family\r\n'))

    def test_missing_trigger_is_rejected(self):
        with self.assertRaises(ValueError): self.repair(self.fixture().replace(b'Trigger Relation', b'Trigger Other'))

    def test_missing_declaration_is_rejected(self):
        with self.assertRaises(ValueError): self.repair(self.fixture().replace(b'Trait WifeisEnglish', b'Trait Other'))

    def test_multiple_selected_references_are_rejected(self):
        with self.assertRaises(ValueError):
            self.repair(self.fixture() + b'and SpouseTrait WifeIsEnglish > 0\r\n')


@unittest.skipUnless(_FIXTURES_AVAILABLE, _FIXTURE_SKIP)
class RealSourceRestorationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (SOURCE / 'data/export_descr_character_traits.txt').read_bytes()
        cls.donor = DONOR.read_bytes()
        cls.candidate, cls.changes = restore.repair_references(cls.raw, restore.PAIRS, restore.TRIGGER_REFERENCES)
        cls.bridge, cls.bridge_receipt = restore.ai_context_script(cls.donor)

    def test_exact_native_preimage_and_27_changed_bytes(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), restore.TRAITS_SHA)
        self.assertEqual(len(self.changes), 27)
        self.assertEqual(sum(a != b for a, b in zip(self.raw, self.candidate)), 27)

    def test_all_670_definitions_and_2098_trigger_identities_remain(self):
        old, new = blocks(decode(self.raw)[0]), blocks(decode(self.candidate)[0])
        self.assertEqual(len(old['Trait']), 670); self.assertEqual(len(old['Trigger']), 2098)
        self.assertEqual(old['Trait'], new['Trait'])
        self.assertEqual(set(old['Trigger']), set(new['Trigger']))
        changes = {key for key in old['Trigger'] if old['Trigger'][key]['text'] != new['Trigger'][key]['text']}
        self.assertEqual(changes, set(restore.TRIGGER_REFERENCES))

    def test_bridge_is_two_exact_source_programs_in_order(self):
        parsed = inspect_script(self.bridge, 'candidate')
        self.assertEqual(parsed['errors'], [])
        self.assertEqual([p['code_sha256'] for p in parsed['programs']], list(restore.BRIDGE_SELECTORS))
        self.assertEqual(parsed['references']['event_writes'], ['is_the_ai'])
        self.assertEqual(parsed['references']['counter_writes'], [])

    def test_bridge_has_single_source_proven_wrapper_without_loader(self):
        lines = [line.strip() for line in decode(self.bridge)[0].splitlines()]
        self.assertEqual(lines.count('script'), 1); self.assertEqual(lines.count('end_script'), 1)
        self.assertNotIn('campaign_script.txt', decode(self.bridge)[0])

    def test_assignment_model_handles_player_ai_and_duplicate_observations(self):
        parsed = inspect_script(self.bridge, 'candidate')['programs']
        values = [int(re.search(r'set_event_counter is_the_ai (\d)', p['text'])[1]) for p in parsed]
        self.assertEqual(values, [0, 1])
        # Model only: real callback timing/building evaluation is a native gate.
        observations = [True, False, False, True, True]
        self.assertEqual([values[0 if local else 1] for local in observations], [0, 1, 1, 0, 0])

    def test_bridge_rejects_modified_donor(self):
        with self.assertRaises(ValueError): restore.ai_context_script(self.donor + b';changed')

    def test_staging_writes_only_the_two_native_candidates_and_evidence(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'candidate'
            receipt = restore.stage(SOURCE, DONOR, target)
            files = {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
            self.assertEqual(files, {'native-candidate/data/export_descr_character_traits.txt',
                'native-script/campaign_script.native-candidate.txt', 'NATIVE-TRAIT-REFERENCES.patch',
                'IMPLEMENTATION-RECEIPT.json'})
            self.assertTrue(receipt['after_reference_audit']['source_reference_closure_verified'])
            self.assertEqual(receipt['before_reference_audit']['missing']['traits'], sorted(restore.PAIRS))
            self.assertEqual(receipt['building_consumer_lines'], 35)
            self.assertFalse(receipt['native_loader_binding_created'])
            self.assertFalse(receipt['native_execution_performed'])

    def test_existing_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / 'already-there'; target.mkdir()
            sentinel = target / 'keep'; sentinel.write_bytes(b'unchanged')
            with self.assertRaises(ValueError): restore.stage(SOURCE, DONOR, target)
            self.assertEqual(sentinel.read_bytes(), b'unchanged')

    def test_output_under_native_source_is_rejected_before_creation(self):
        target = SOURCE / 'native-feature-review-not-created'
        with self.assertRaises(ValueError): restore.stage(SOURCE, DONOR, target)
        self.assertFalse(target.exists())

    def test_donor_hash_failure_leaves_no_partial_output(self):
        with tempfile.TemporaryDirectory() as temp:
            donor = Path(temp) / 'bad-donor.txt'; donor.write_bytes(b'not a donor')
            target = Path(temp) / 'candidate'
            with self.assertRaises(ValueError): restore.stage(SOURCE, donor, target)
            self.assertFalse(target.exists())


if __name__ == '__main__':
    unittest.main()
