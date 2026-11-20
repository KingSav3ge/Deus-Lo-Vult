"""Tests for exact joins and refusal of ambiguous source census inputs."""

from copy import deepcopy
import csv
import io
import json
import os
from pathlib import Path
import runpy
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
AUDIT = SimpleNamespace(**runpy.run_path(str(HERE/'census.py')))
ROOT = Path(os.environ.get('DLVA_CENSUS_TEST_REPO', HERE.parents[2]))


def row(stable, region='First_Province', seat='First', owner='', active=True, wasteland=False):
    return {'index':stable, 'region':region, 'settlement':seat, 'owner':owner,
            'active':active, 'wasteland':wasteland}


def scene(*regions, header=b'faction alpha, balanced'):
    body = b'campaign test_scene\n'+header+b'\n'
    for region in regions:
        body += b'settlement\n{\nlevel village\nregion '+region+b'\npopulation 100\n}\n'
    return body


class CensusCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bodies = AUDIT.readset(ROOT)
        cls.parser = SimpleNamespace(**runpy.run_path(str(ROOT/AUDIT.PARSER)))

    def test_duplicate_stable_id_even_if_inactive(self):
        with self.assertRaisesRegex(ValueError, 'duplicate stable ID'):
            AUDIT.crosswalk_index([row(8), row(8, 'Other_Province', 'Other', active=False)])

    def test_region_alias_is_ambiguous(self):
        with self.assertRaisesRegex(ValueError, 'ambiguous region key'):
            AUDIT.crosswalk_index([row(8), row(9, 'first_province', 'other')])

    def test_seat_alias_is_ambiguous(self):
        with self.assertRaisesRegex(ValueError, 'Ambiguous active seat key'):
            AUDIT.crosswalk_index([row(8), row(9, 'Other_Province', 'FIRST')])

    def test_duplicate_scene_settlement_is_ambiguous(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate settlement region'):
            AUDIT.scene_index(self.parser, scene(b'First_Province', b'FIRST_Province'), 'test_scene')

    def test_missing_or_inactive_crosswalk_join_is_refused(self):
        active = AUDIT.crosswalk_index([row(1, active=False), row(2, 'Other_Province', 'Other')])
        with self.assertRaisesRegex(ValueError, 'lacks an exact active crosswalk key'):
            AUDIT.census_rows(active, {'First_Province':'alpha'}, {})

    def test_missing_faction_header_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'Settlement has no owner section'):
            AUDIT.scene_index(self.parser, scene(b'First_Province', header=b''), 'test_scene')

    def test_unparsed_faction_header_cannot_borrow_prior_owner(self):
        raw = scene(b'First_Province', header=b'faction alpha, balanced\n faction beta, balanced')
        with self.assertRaisesRegex(ValueError, 'Unsupported faction header'):
            AUDIT.scene_index(self.parser, raw, 'test_scene')

    def test_duplicate_faction_header_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate faction header'):
            AUDIT.scene_index(self.parser, scene(header=b'faction alpha, balanced\nfaction alpha, balanced'),
                              'test_scene')

    def test_ambiguous_region_field_is_refused(self):
        raw = scene(b'First_Province\nregion Second_Province')
        with self.assertRaisesRegex(ValueError, 'Ambiguous settlement field'):
            AUDIT.scene_index(self.parser, raw, 'test_scene')

    def test_masked_comment_does_not_create_record_or_owner(self):
        raw = scene(b'First_Province', header=b'faction alpha, balanced\n; faction beta, balanced\n; settlement')
        self.assertEqual(AUDIT.scene_index(self.parser, raw, 'test_scene'), ({'First_Province':'alpha'},{'alpha'}))

    def test_crosswalk_empty_explicit_slave_and_scene_absent_are_distinct(self):
        active = AUDIT.crosswalk_index([row(1), row(2, 'Other_Province', 'Other', owner='slave')])
        first, second = AUDIT.census_rows(active, {'First_Province':'slave', 'Other_Province':'slave'}, {})
        self.assertEqual((first['crosswalk_state'],first['imperial_state'],first['editing_state']),
                         ('UNSET','EXPLICIT_SLAVE','ABSENT'))
        self.assertEqual(second['crosswalk_state'], 'EXPLICIT_SLAVE')
        self.assertEqual(first['owner_conflicts'], 'NONE')
        self.assertEqual(first['mechanical_priority'], 'IMPERIAL_SLAVE_EDITING_ABSENT')
        self.assertEqual(second['mechanical_priority'], 'REVIEW_EDITING_ABSENCE')

    def test_conflicting_literal_owners_are_not_reconciled(self):
        active = AUDIT.crosswalk_index([row(1, owner='alpha')])
        observed, = AUDIT.census_rows(active, {'First_Province':'alpha'}, {'First_Province':'beta'})
        self.assertEqual(observed['owner_conflicts'],'CROSSWALK_EDITING|IMPERIAL_EDITING')
        self.assertEqual(observed['mechanical_priority'],'REVIEW_OWNER_CONFLICT')
        self.assertEqual(observed['editing_owner'],'beta')

    def test_named_owner_with_missing_imperial_is_a_coverage_review(self):
        active = AUDIT.crosswalk_index([row(1, owner='alpha')])
        observed, = AUDIT.census_rows(active, {}, {'First_Province':'alpha'})
        self.assertEqual(observed['imperial_state'],'ABSENT')
        self.assertEqual(observed['owner_conflicts'],'NONE')
        self.assertEqual(observed['mechanical_priority'],'REVIEW_IMPERIAL_ABSENCE')

    def test_unset_crosswalk_with_named_scene_is_a_binding_review(self):
        active = AUDIT.crosswalk_index([row(1)])
        observed, = AUDIT.census_rows(active, {'First_Province':'alpha'}, {})
        self.assertEqual(observed['mechanical_priority'],'REVIEW_UNSET_CARRIER')
        self.assertEqual(observed['owner_conflicts'],'NONE')

    def test_wasteland_placeholders_preserve_stable_id_and_absence(self):
        active = AUDIT.crosswalk_index([row(1, 'Wasteland_A', 'wasteland', wasteland=True),
                                        row(2, 'Wasteland_B', 'wasteland', wasteland=True)])
        ordinary, anomaly = AUDIT.census_rows(active, {'Wasteland_B':'slave'}, {})
        self.assertEqual(ordinary['mechanical_priority'],'WASTELAND')
        self.assertEqual(anomaly['mechanical_priority'],'REVIEW_WASTELAND_SEAT')
        self.assertEqual([ordinary['stable_id'],anomaly['stable_id']], [1,2])

    def test_exact_row_set_coverage_and_aggregates(self):
        rows, summary = AUDIT.build(ROOT)
        raw = json.loads(self.bodies[AUDIT.CROSSWALK])
        self.assertEqual([item['stable_id'] for item in rows],sorted(r['index'] for r in raw if r['active']))
        self.assertEqual(len(rows),1618)
        self.assertEqual(summary['classes'],{'PRESENT_BOTH_CARRIERS_AGREE':459,'REVIEW_EDITING_ABSENCE':2,
                                           'IMPERIAL_SLAVE_EDITING_ABSENT':1152,'WASTELAND':5})
        self.assertEqual(summary['source_review_ids'],{'REVIEW_EDITING_ABSENCE':[620,622]})
        self.assertEqual(summary['owner_conflicts'],{'NONE':1618})
        self.assertEqual(summary['scene_settlements'],{'imperial_campaign':1613,'Ascendance_Editing':459})
        self.assertEqual(len(list(csv.DictReader(io.StringIO(AUDIT.csv_text(rows))))),1618)

    def test_malformed_crosswalk_flags_fail_closed(self):
        changed = deepcopy(row(1))
        changed['active'] = 'true'
        with self.assertRaisesRegex(ValueError, 'Malformed flags'):
            AUDIT.crosswalk_index([changed])


if __name__ == '__main__':
    unittest.main()
