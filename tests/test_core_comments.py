"""Lexical regressions: no source scenes or runtime files are written."""
import importlib.util
import json
import os
from pathlib import Path
import types
import unittest

STAGE = Path(__file__).resolve().parents[1]
ROOT = Path(os.environ.get('DLVA_NATIVE_CONTROL_RETAINED_ROOT',
    r'C:\Users\ian_c\Documents\DLVA\work\beta-integration-20261109'))


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


core = module('comment_regression_core', STAGE / 'tools/validate_settlement_cores.py')
t = module('comment_regression_controls', STAGE / 'tools/native_1180_controls.py')
W = types.SimpleNamespace(_native_control_core_validator=core)


def small_scene(declarations=b'', level=b'village'):
    return (b'faction england, balanced smith\nsettlement\n{\n'
            b' level ' + level + b'\n region Test_Province\n population 2000\n' +
            declarations + b'}\n')


def building(type_row):
    return b' building\n {\n  ' + type_row + b'\n }\n'


class CommentCoreTests(unittest.TestCase):
    def test_legal_inline_core_comment_accepted(self):
        raw = small_scene(building(b'type core_building wooden_pallisade ; } fake comment'), b'town')
        self.assertTrue(core.validate_all_cores(raw)['compatible'])

    def test_full_comment_core_and_braces_ignored(self):
        raw = small_scene(b'; building { type core_building wooden_wall }\n' +
                          building(b'type core_building wooden_pallisade'))
        self.assertTrue(core.validate_all_cores(raw)['compatible'])

    def test_header_body_and_field_comments_preserve_original_slices(self):
        raw = (b'; top }\r\nfaction england, balanced smith ; faction note {\r\n'
               b'settlement ; header }\r\n{ ; opening {\r\n'
               b' level town ; level note\r\n region Test_Province ; region note\r\n'
               b' population 2000 ; population note\r\n building ; building note }\r\n'
               b' { ; note {\r\n  type core_building wooden_wall ; wrong rank\r\n }\r\n}\r\n')
        rows = core.parse_settlements(raw)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['raw'], raw[rows[0]['start']:rows[0]['end']])
        self.assertEqual(rows[0]['start'], raw.index(b'settlement ;'))
        self.assertEqual(rows[0]['level'], 'town')
        report = core.validate_all_cores(raw, strict=False)
        self.assertFalse(report['compatible'])
        offset = raw.index(b'  type core_building')
        self.assertEqual(report['errors'][0]['core_lines'], [raw[:offset].count(b'\n') + 1])

    def test_comment_brace_cannot_hide_later_bad_core(self):
        raw = small_scene(building(b'type core_building wooden_pallisade') +
                          b' ; comment brace }\n' + building(b'type core_building wooden_wall'))
        with self.assertRaises(ValueError):
            core.validate_all_cores(raw)

    def test_village_commented_wrong_rank_is_not_optional_missing_core(self):
        with self.assertRaises(ValueError):
            core.validate_all_cores(small_scene(building(b'type core_building wooden_wall ; comment')))

    def test_inline_commented_duplicate_is_counted(self):
        raw = small_scene(building(b'type core_building wooden_pallisade') +
                          building(b'type core_building wooden_pallisade ; second'))
        report = core.validate_all_cores(raw, strict=False)
        self.assertEqual(len(report['errors'][0]['actual_cores']), 2)

    def test_malformed_critical_types_fail_even_for_village(self):
        declarations = (
            b'type core_building ; missing level',
            b'type core_building wooden_wall extra_token',
            b'type "core_building" wooden_pallisade',
            b'type core_building "wooden_pallisade"',
            b'type\n  core_building wooden_pallisade',
            b'garbage type core_building wooden_pallisade',
            b'core_building wooden_pallisade',
        )
        for declaration in declarations:
            with self.subTest(declaration=declaration):
                with self.assertRaises(ValueError):
                    core.validate_all_cores(small_scene(building(declaration)))

    def test_malformed_duplicate_does_not_disappear(self):
        raw = small_scene(building(b'type core_building wooden_pallisade') +
                          building(b'type core_building ; missing level'))
        with self.assertRaises(ValueError):
            core.validate_all_cores(raw)

    def test_critical_type_requires_building_scope(self):
        with self.assertRaises(ValueError):
            core.validate_all_cores(small_scene(b' type core_building wooden_pallisade\n'))

    def test_critical_type_outside_settlement_rejected(self):
        with self.assertRaises(ValueError):
            core.validate_all_cores(small_scene() + b'type core_building wooden_wall\n')

    def test_cross_chain_inline_comment_is_not_dropped(self):
        with self.assertRaises(ValueError):
            core.validate_all_cores(small_scene(building(b'type core_castle_building wooden_castle ; note')))

    def test_non_core_comment_is_harmless(self):
        raw = small_scene(building(b'type market corn_exchange ; core_building }'))
        self.assertTrue(core.validate_all_cores(raw)['compatible'])

    def test_quotes_preserve_semicolon_and_ignore_brace_structure(self):
        raw = b'{\nname "literal; } {"\n}\n'
        self.assertIn(b'"literal; } {"', core.syntax_view(raw))
        self.assertEqual(core.balanced(raw, 0), raw.rindex(b'}') + 1)

    def test_ambiguous_quote_fails_closed(self):
        with self.assertRaises(ValueError):
            core.validate_all_cores(small_scene(b' note "unterminated\n'))

    def test_selected_edb_inline_comments_normalized(self):
        edb = b''
        for chain, levels in core.CORE_ORDERS.items():
            edb += (b'building ' + chain.encode() + b' ; header }\n{ ; brace note {\n levels ' +
                    b' '.join(v.encode() for v in levels) + b' ; level comment }\n}\n')
        self.assertTrue(core.validate_all_cores(small_scene(), edb=edb)['compatible'])

    def test_missing_body_before_later_brace_fails_closed(self):
        raw = small_scene().replace(b'settlement\n{', b'settlement\nnot_a_body\n{')
        with self.assertRaises(ValueError):
            core.validate_all_cores(raw)


@unittest.skipUnless((ROOT / 'control-plans-20261109/I-03/CONTROL-PLAN.json').is_file(),
                     'Explicit retained I03 source fixture unavailable')
class ActualDesiredCommentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder = ROOT / 'control-plans-20261109/I-03'
        plan = json.loads((folder / 'CONTROL-PLAN.json').read_bytes())
        cls.scene = (folder / 'payload' / t.SCENE).read_bytes()
        if t.fp(cls.scene) != plan['expected_manifest'][t.SCENE]:
            raise AssertionError('Retained I03 scene pin changed')
        rows = core.parse_settlements(cls.scene)
        cls.york = next(row for row in rows if row['region'] == 'Yorkshire_Province')
        cls.village = next(row for row in rows if row['kind'] == 'city' and row['level'] == 'village')

    def replace_row(self, row, new_raw):
        return self.scene[:row['start']] + new_raw + self.scene[row['end']:]

    def add_york_building(self, declaration, prefix=b''):
        row = self.york
        extra = prefix + building(declaration)
        new = row['raw'][:-1] + extra + b'}'
        return self.replace_row(row, new)

    def reject_desired(self, raw):
        report = core.validate_all_cores(raw, strict=False)
        self.assertEqual(report['settlements'], 1613)
        self.assertFalse(report['compatible'])
        with self.assertRaises(ValueError):
            t.validate_desired_cores({t.SCENE: raw}, W)

    def test_actual_duplicate_inline_comment_rejected(self):
        self.reject_desired(self.add_york_building(b'type core_building wooden_wall ; inline comment'))

    def test_actual_cross_chain_comment_rejected(self):
        self.reject_desired(self.add_york_building(b'type core_castle_building wooden_castle ; inline comment'))

    def test_actual_malformed_missing_level_rejected(self):
        self.reject_desired(self.add_york_building(b'type core_building ; missing level'))

    def test_actual_comment_brace_cannot_hide_plain_bad_core(self):
        self.reject_desired(self.add_york_building(b'type core_building wooden_wall', b' ; comment brace }\n'))

    def test_actual_village_commented_wrong_rank_rejected(self):
        old = b'type core_building wooden_pallisade'
        self.assertEqual(self.village['raw'].count(old), 1)
        new = self.village['raw'].replace(old, b'type core_building wooden_wall ; comment', 1)
        self.reject_desired(self.replace_row(self.village, new))

    def test_actual_valid_inline_comments_keep_world_and_offsets(self):
        new = self.york['raw'].replace(b'type core_building wooden_pallisade',
                                      b'type core_building wooden_pallisade ; legal comment }', 1)
        mutated = self.replace_row(self.york, new)
        report = t.validate_desired_cores({t.SCENE: mutated}, W)
        self.assertEqual(report['settlements'], 1613)
        self.assertEqual(report['errors'], [])
        row = next(row for row in core.parse_settlements(mutated) if row['region'] == 'Yorkshire_Province')
        self.assertEqual(row['start'], self.york['start'])
        self.assertEqual(row['raw'], new)


if __name__ == '__main__':
    unittest.main(verbosity=2)
