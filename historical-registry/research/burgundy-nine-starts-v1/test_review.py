"""Reject consequential flattening of dated identity and roster evidence."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import verify


class GapReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'packet'
        shutil.copytree(verify.ROOT, self.root)

    def mutate(self, name, mutation):
        path = self.root / name
        value = verify.read(path)
        mutation(value)
        path.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')

    def rejected(self, check):
        result = verify.verify(root=self.root)
        self.assertEqual('FAIL', result['status'])
        self.assertFalse(result['checks'][check])

    def test_complete_review_passes(self):
        self.assertEqual('PASS', verify.verify(root=self.root)['status'])

    def test_unlisted_framework_is_not_certified_absent(self):
        self.mutate('review.json', lambda r: r.update(not_listed_means_historically_absent=True))
        self.rejected('seven_unlisted_cells_do_not_assert_historical_absence')

    def test_conditionals_and_brabant_do_not_become_1428_members(self):
        for actor in ('holland', 'hainaut', 'brabant'):
            with self.subTest(actor=actor):
                def promote(rows):
                    row = next(r for r in rows if r['year'] == 1428 and r['Actor ID'] == actor)
                    row['Role'] = 'Constituent'
                    row['Crown / group'] = 'Burgundian composite state'
                self.mutate('constituent-comparison.json', promote)
                self.rejected('1428_conditionals_and_imperial_brabant_not_promoted_to_burgundian_members')
                self.rejected('bounded_rows_also_match_original_uploaded_workbook')

    def test_1378_shared_rule_is_not_backfilled(self):
        def change(rows):
            row = next(r for r in rows if r['year'] == 1378 and r['entity_id'] == 'DLVA-0057')
            row['relationship_context'] = 'POST_1384_SHARED_RULE_NOT_ABSORPTION_INTO_FRENCH_DUCHY'
        self.mutate('nine-start-gaps.json', change)
        self.rejected('1378_county_duchy_union_interruption_retained')

    def test_inherited_dates_do_not_become_verified_foundations(self):
        self.mutate('review.json', lambda r: r.update(inherited_dates_newly_verified=True))
        self.rejected('gap_review_does_not_certify_inherited_dates_or_titles')

    def test_rewritten_attributed_claim_is_rejected(self):
        self.mutate('evidence-anchors.json', lambda r: r['anchors'][0]['claim_snapshot'].update(
            claim='All Burgundy existed as one sovereign kingdom throughout every start.'))
        self.rejected('prior_evidence_receipts_and_payloads_match_immutable_pins')

    def test_framework_cannot_acquire_blanket_overlord(self):
        self.mutate('review.json', lambda r: r.update(framework_single_legal_overlord_id='france'))
        self.rejected('no_blanket_overlord_native_assignment_or_automatic_activation')

    def test_protected_receipt_inventory_is_not_self_declared(self):
        original = verify.read(self.root / 'input-receipts.json')
        for rows in ([], original['files'][:-1], [original['files'][0]] * len(original['files'])):
            with self.subTest(count=len(rows)):
                self.mutate('input-receipts.json', lambda r: r.update(files=rows))
                self.rejected('fixed_ten_source_inputs_keep_exact_bytes')


if __name__ == '__main__':
    unittest.main()
