"""Regression checks for native records, identity guards and source preservation."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from integrate_reconciliation import append_text, building_records, code, keyed_strings, sections, trigger_problems
from integrate_religions import descriptor, region_zeros, validate_pip
from normalize_religion_shares import normalize


class ReconciliationIntegration(unittest.TestCase):
    def test_guild_actions_are_not_parsed_as_guild_declarations(self):
        got = sections('Guild smiths\n building guild_smiths\nTrigger recruit\n WhenToTest UnitTrained\n Guild smiths s 10\n', ['Guild', 'Trigger'])
        self.assertEqual([(r['kind'], r['id']) for r in got], [('guild', 'smiths'), ('trigger', 'recruit')])

    def test_definition_does_not_absorb_following_trigger(self):
        got = sections('Ancillary quill\n Type scribe\nTrigger grant\n WhenToTest CharacterTurnEnd\n', ['Ancillary', 'Trigger'])
        self.assertNotIn('WhenToTest', got[0]['text'])

    def test_duplicate_native_identity_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            sections('Trigger one\n WhenToTest A\nTrigger one\n WhenToTest B\n', ['Trigger'])

    def test_braced_building_capture_ignores_quoted_and_commented_braces(self):
        data = 'building one\n{\n levels x\n { x { label "}" ; }\n } }\n}\nbuilding two\n{\n}\n'
        got = building_records(data)
        self.assertEqual(set(got), {'one', 'two'})
        self.assertNotIn('building two', got['one'])

    def test_unbalanced_building_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unclosed'):
            building_records('building one\n{\n levels x\n')

    def test_semicolon_inside_quotes_remains_data(self):
        self.assertEqual(code('label "one;two" ; comment'), 'label "one;two" ')

    def test_no_implicit_faction_alias(self):
        body = 'Trigger one\n WhenToTest FactionTurnStart\n Condition FactionType lithuania\n'
        self.assertIn('faction:lithuania', trigger_problems(body, set(), set(), set(), {'lit'}, set()))

    def test_missing_unit_is_quarantined(self):
        body = 'Trigger one\n WhenToTest UnitTrained\n Condition UnitType New Unit\n Guild smiths s 10\n'
        self.assertEqual(trigger_problems(body, {'Old Unit'}, set(), {'smiths'}, set(), set()), ['unit:New Unit'])

    def test_unbound_counter_cannot_be_installed(self):
        body = 'Trigger one\n WhenToTest SettlementTurnStart\n Condition I_CompareCounter unknown > 1\n'
        self.assertEqual(trigger_problems(body, set(), set(), set(), set(), set()), ['counter_requires_port:unknown'])

    def test_appended_utf16_strings_preserve_original_bytes(self):
        original = '\ufeff{old}Original\r\n'.encode('utf-16le')
        result = append_text(original, ['{new}New\n'])
        self.assertTrue(result.startswith(original))
        self.assertEqual(result.count(b'\xff\xfe'), 1)
        self.assertIn('{new}New', result.decode('utf-16'))
        self.assertNotIn('DLVA staged', result.decode('utf-16'))

    def test_conflicting_localization_keys_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate localization'):
            keyed_strings('{key}one\n{key}two\n')

    def test_inherited_unrelated_localization_is_untouched(self):
        self.assertEqual(set(keyed_strings('{old}one\n{old}two\n{new}value\n', {'new'})), {'new'})

    def test_native_religion_indices_append_after_existing_six(self):
        source = b'religions\n{\n catholic\n orthodox\n islam\n judaism\n pagan\n heretic\n}\n'
        result, transform = descriptor(source)
        restored = result.decode().removesuffix(transform['appendix']).replace(transform['insertion'], '', 1).encode()
        self.assertEqual(restored, source)
        self.assertIn(b'heretic\n\tshia\n', result)

    def test_region_registration_preserves_percentages_and_all_other_bytes(self):
        source = b'Example\r\nreligions { catholic 25 pagan 75 }\r\n'
        result, meta = region_zeros(source)
        self.assertIn(b'catholic 25 pagan 75 ', result)
        restored = result
        for suffix in sorted(meta['insertions'], key=len, reverse=True):
            restored = restored.replace(suffix.encode(), b'')
        self.assertEqual(restored, source)
        self.assertEqual(meta['region_lines'], 1)

    def test_new_religion_pip_rejects_32bit_or_LFS_pointer(self):
        import struct
        data = bytearray(18 + 16 * 16 * 4);data[2] = 2;data[16] = 32;struct.pack_into('<HH', data, 12, 16, 16)
        with self.assertRaisesRegex(ValueError, '24-bit'):
            validate_pip(data)
        with self.assertRaisesRegex(ValueError, '24-bit'):
            validate_pip(b'version https://git-lfs.github.com/spec/v1')

    def test_percent_normalization_conserves_total_and_zero_shares(self):
        source = {'a': 5, 'b': 5, 'c': 5, 'd': 5, 'e': 5, 'f': 5, 'zero': 0, 'majority': 65}
        result = normalize(source)
        self.assertEqual(sum(result.values()), 100)
        self.assertEqual(result['zero'], 0)
        self.assertEqual(result['majority'], 69)
        self.assertEqual(source['majority'], 65)
        self.assertTrue(all(abs(result[k] - source[k] * 100 / 95) < 1 for k in source))

    def test_already_complete_shares_stay_identical(self):
        self.assertEqual(normalize({'a': 80, 'b': 20}), {'a': 80, 'b': 20})

    def test_empty_and_negative_population_cannot_be_normalized(self):
        for value in [{}, {'a': 0}, {'a': -5, 'b': 100}]:
            with self.assertRaises(ValueError):
                normalize(value)


if __name__ == '__main__':
    unittest.main()
