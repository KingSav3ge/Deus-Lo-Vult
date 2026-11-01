import copy
import unittest

from verify import REPO, check_model, load_model, read


class BurgundyReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = load_model()
        cls.canonical = {r['id']: r for r in read(REPO / 'historical-registry/faction-registry.json')['records']}
        cls.starts = read(REPO / 'historical-registry/research/dynamic-faction-pool-v1/starting_roster_evidence.json')

    def rejected(self, mutation, check):
        model = copy.deepcopy(self.model)
        mutation(model)
        self.assertFalse(check_model(model, self.canonical, self.starts)[check])

    def test_current_review_preserves_evidence_and_boundaries(self):
        self.assertTrue(all(check_model(self.model, self.canonical, self.starts).values()))

    def test_county_is_not_reclassified_as_the_duchy(self):
        self.rejected(lambda m: m['review']['identities'][1]['canonical_snapshot'].update(classification='Duchy'),
                      'canonical_names_aliases_dates_and_classifications_preserved')

    def test_county_does_not_inherit_the_duchys_french_dependency(self):
        self.rejected(lambda m: m['relationships'][1].update(target_id='DLVA-0039'),
                      'duchy_and_county_keep_different_overlord_contexts')

    def test_1428_treaty_date_cannot_become_the_campaign_start(self):
        self.rejected(lambda m: m['review'].update(campaign_exact_start_date='1428-07-03'),
                      'exact_campaign_day_and_activation_not_invented')

    def test_conflicting_institutional_summary_cannot_disappear(self):
        self.rejected(lambda m: m['review'].update(conflicts=[]),
                      'contradictory_1428_summaries_retained')

    def test_personal_homage_mandate_is_not_permanent_independence(self):
        self.rejected(lambda m: m['review'].update(homage_exception_scope='PERMANENT_ALL_POSSESSIONS'),
                      'personal_homage_exception_not_blanket_sovereignty')

    def test_historical_rationale_does_not_assign_native_personality_numbers(self):
        self.rejected(lambda m: m['personality-rationale'][0].update(numeric_controls={'invasion_priority': 500}),
                      'personality_rationale_is_attributed_inference')


if __name__ == '__main__':
    unittest.main(verbosity=2)
