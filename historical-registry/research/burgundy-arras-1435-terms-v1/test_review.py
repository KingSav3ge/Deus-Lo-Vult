import copy
import unittest

from verify import REPO, check_model, load_model, read


class ArrasScopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = load_model()
        cls.ids = {r['id'] for r in read(REPO / 'historical-registry/faction-registry.json')['records']}

    def rejected(self, mutation, check):
        model = copy.deepcopy(self.original)
        mutation(model)
        self.assertFalse(check_model(model, self.ids)[check])

    def test_current_research_joins_preserve_scope(self):
        self.assertTrue(all(check_model(self.original, self.ids).values()))

    def test_henry_v_is_not_assigned_to_1435_from_editorial_regest(self):
        self.rejected(lambda m: m['actor-citation-review'].update(candidate_person_name='Henry V'),
                      'editorial_ordinal_rejected_by_dated_chronology')

    def test_two_dependent_editions_do_not_become_two_primary_witnesses(self):
        self.rejected(lambda m: m['review'].update(independent_surviving_primary_witness_groups=2),
                      'dependent_edition_pages_not_double_counted_as_witnesses')

    def test_offer_does_not_become_accepted_territorial_state(self):
        self.rejected(lambda m: m['terms'][0].update(english_acceptance_observed_in_this_packet=True),
                      'english_offer_not_reported_as_accepted_settlement')

    def test_historical_ecus_do_not_become_native_currency(self):
        self.rejected(lambda m: m['terms'][1].update(engine_currency_value=400000),
                      'historical_redemption_not_engine_currency_or_activation')

    def test_peronne_exception_does_not_remove_it_from_all_burgundian_possessions(self):
        self.rejected(lambda m: m['terms'][2].update(exclusion_scope='ALL_BURGUNDIAN_POSSESSIONS'),
                      'peronne_exception_keeps_instrument_scope')

    def test_1435_terms_cannot_silently_fill_1428_starting_state(self):
        self.rejected(lambda m: m['review'].update(historical_1428_start_state_evidence_added=True),
                      'later_reference_not_backdated_to_1428_campaign')


if __name__ == '__main__':
    unittest.main(verbosity=2)
