"""Semantic negative controls for incomplete pools and forced historical outcomes."""
import copy
import unittest

from verify_pool import check_model, load_model


class PoolDesignTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = load_model()

    def rejected(self, mutation, expected_check):
        model = copy.deepcopy(self.original)
        mutation(model)
        self.assertFalse(check_model(model)[expected_check])

    def test_complete_model_passes(self):
        self.assertTrue(all(check_model(self.original).values()))

    def test_unlisted_later_polity_cannot_be_dropped(self):
        # Duchy of Florence is absent from all nine openings but belongs in the wider pool.
        self.rejected(lambda m: m['faction_research_pool'].__setitem__(slice(None), [r for r in m['faction_research_pool'] if r['research_key'] != 'DLVA-0080']),
                      'all_366_registry_records_preserved')

    def test_historical_date_cannot_become_a_trigger(self):
        self.rejected(lambda m: m['italian_lifecycle_routes'][0].update(activation_year=1447),
                      'routes_have_conditions_not_hardcoded_activation_dates')

    def test_restoration_target_must_resolve(self):
        self.rejected(lambda m: m['italian_lifecycle_routes'][0].update(target_research_key='DLVA-UNKNOWN'),
                      'seven_routes_have_valid_targets_and_claims')

    def test_framework_is_not_silently_promoted_to_state(self):
        self.rejected(lambda m: next(r for r in m['faction_research_pool'] if r['research_key'] == 'DLVA-0365').update(record_scope='political_entity'),
                      'registry_names_dates_scopes_and_citations_preserved')

    def test_constituent_is_not_silently_moved_to_another_crown(self):
        self.rejected(lambda m: m['constituent_fragmentation_review'][0].update(group_as_supplied='Invented common empire'),
                      'constituent_grouping_and_qualifications_preserved')

    def test_research_pool_does_not_activate_native_factions(self):
        self.rejected(lambda m: m['faction_research_pool'][0].update(native_slot='england', runtime_activation_implemented=True),
                      'unallocated_pool_has_no_native_activation')

    def test_no_false_historical_absence_from_omitted_roster(self):
        self.rejected(lambda m: next(r for r in m['nine_start_presence'] if r['research_key'] == 'DLVA-0080').update({'1444': 'historically_absent'}),
                      'not_listed_does_not_mean_historically_absent')

    def test_registry_alias_is_not_guessed_from_roster_id(self):
        def mutate(model):
            actor = next(a for a in model['roster_actor_crosswalk'] if not a['registry_references'])
            actor.update(registry_references=['DLVA-0021'], pool_research_keys=['DLVA-0021'])
        self.rejected(mutate, 'no_unasserted_registry_join')

    def test_subordinate_polity_is_not_disqualified(self):
        self.rejected(lambda m: m['lifecycle_policy'].update(sovereignty_required_for_design_faction=True),
                      'important_subordinate_polities_are_not_excluded_for_lack_of_sovereignty')

    def test_burgundian_duchy_and_county_are_distinct(self):
        self.rejected(lambda m: next(r for r in m['faction_research_pool'] if r['research_key'] == 'DLVA-0057').update(design_inclusion_status='ABSORBED_INTO_DUCHY'),
                      'duchy_county_and_composite_burgundy_remain_distinct_design_factions')

    def test_faction_territory_cannot_be_finalized_before_map_and_locations(self):
        self.rejected(lambda m: m['lifecycle_policy'].update(territorial_assignments_finalized=True),
                      'geography_locations_then_territorial_assignment_gate_preserved')


if __name__ == '__main__':
    unittest.main(verbosity=2)
