"""Exercise complete packet verification against consequential misreadings."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest

import verify


class ScopeRegressionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'packet'
        shutil.copytree(verify.ROOT, self.root)

    def mutate_review(self, mutate):
        model = verify.read(self.root / 'review.json')
        mutate(model)
        (self.root / 'review.json').write_text(
            json.dumps(model, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def assert_rejected(self, check):
        result = verify.verify(root=self.root)
        self.assertEqual('FAIL', result['status'])
        self.assertFalse(result['checks'][check])

    def test_complete_preserved_packet_passes(self):
        result = verify.verify(root=self.root)
        self.assertEqual('PASS', result['status'])
        self.assertEqual(result['checks_total'], result['checks_passed'])

    def test_single_ruler_lifetime_or_duplicate_branch_is_rejected(self):
        original = verify.read(self.root / 'review.json')
        for branches in [original['homage']['succession_branches'][:1],
                         original['homage']['succession_branches'][1:],
                         [original['homage']['succession_branches'][0]] * 2]:
            with self.subTest(branches=branches):
                self.mutate_review(lambda r: r['homage'].update(succession_branches=branches))
                self.assert_rejected('homage_has_both_personal_succession_endpoints')

    def test_personal_privilege_cannot_become_hereditary(self):
        self.mutate_review(lambda r: r['homage'].update(hereditary_exemption=True))
        self.assert_rejected('homage_has_both_personal_succession_endpoints')

    def test_french_relationship_cannot_be_assigned_to_entire_composite(self):
        self.mutate_review(lambda r: r['recognition'].update(all_composite_possessions_given_one_overlord=True))
        self.assert_rejected('french_land_scope_not_extended_to_imperial_county')

    def test_editorial_date_cannot_close_royal_instrument_hold(self):
        self.mutate_review(lambda r: r['ratification'].update(
            royal_instrument_inspected=True, final_royal_ratification_hold_closed=True))
        self.assert_rejected('editorial_ratification_report_not_promoted_to_inspected_instrument')

    def test_two_editions_cannot_be_counted_as_independent_manuscripts(self):
        self.mutate_review(lambda r: r['witness_review'].update(independent_manuscript_corroboration_claimed=True))
        self.assert_rejected('printed_pages_not_claimed_as_independent_manuscript_inspection')

    def test_original_variant_and_quote_cannot_be_silently_normalized(self):
        fake_repo = Path(self.temp.name) / 'repo'
        for name in verify.PROTECTED_INPUTS:
            target = fake_repo / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(verify.REPO / name, target)
        path = fake_repo / 'historical-registry/research/burgundy-arras-1435-terms-v1/terms.json'
        path.write_text(path.read_text(encoding='utf-8').replace('"sors"', '"fors"'), encoding='utf-8')
        result = verify.verify(root=self.root, repo=fake_repo)
        self.assertEqual('FAIL', result['status'])
        self.assertFalse(result['checks']['sommes_reservation_does_not_erase_older_variant'])
        self.assertFalse(result['checks']['fixed_protected_inventory_and_exact_bytes'])
        # A new short quote must also match the preserved excerpt file.
        self.mutate_review(lambda r: r['claims'][0].update(excerpt='sans les'))
        self.assert_rejected('source_excerpts_preserved_with_explicit_utf8')

    def test_full_verifier_rejects_omitted_or_duplicate_protected_receipts(self):
        original = verify.read(self.root / 'input-receipts.json')
        for rows in [[], original['files'][:-1], [original['files'][0]] * len(original['files'])]:
            with self.subTest(row_count=len(rows)):
                changed = copy.deepcopy(original)
                changed['files'] = rows
                (self.root / 'input-receipts.json').write_text(json.dumps(changed), encoding='utf-8')
                self.assert_rejected('fixed_protected_inventory_and_exact_bytes')


if __name__ == '__main__':
    unittest.main()
