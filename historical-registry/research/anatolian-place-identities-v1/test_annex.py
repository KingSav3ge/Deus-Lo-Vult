import json
from pathlib import Path
import shutil
import tempfile
import unittest

import verify


class IdentityAnnexTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / 'annex'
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

    def test_original_and_reordered_inventory_pass(self):
        self.assertEqual('PASS', verify.verify(root=self.root)['status'])
        places = verify.read(self.root / 'places.json')
        for alias in ('Hirakle', 'Hirakliye', 'Irakliye'):
            self.assertEqual({'648614'}, verify.alias_candidates(places, alias))
        for alias in ('Bender Eregli', 'Bendereğli'):
            self.assertEqual({'844944'}, verify.alias_candidates(places, alias))
        self.mutate('input-receipts.json', lambda r: r['files'].reverse())
        self.assertEqual('PASS', verify.verify(root=self.root)['status'])

    def test_inland_and_coastal_ids_cannot_merge(self):
        self.mutate('places.json', lambda p: p[1].update(id='648614'))
        self.rejected('three_distinct_research_place_ids_not_native_renames')

    def test_unqualified_eregli_cannot_become_a_unique_match(self):
        def remove(p):
            p[1]['aliases'] = [a for a in p[1]['aliases'] if a['name'] != 'Ereğli']
        self.mutate('places.json', remove)
        self.rejected('unqualified_eregli_remains_ambiguous_in_this_local_scope')

    def test_attestation_is_not_a_continuous_alias_validity_range(self):
        self.mutate('places.json', lambda p: p[1]['aliases'][4].update(valid_from='1404-03-24'))
        self.rejected('dated_contexts_do_not_invent_alias_start_or_end_dates')

    def test_translator_boli_note_cannot_become_strabo_primary_text(self):
        self.mutate('places.json', lambda p: p[2]['aliases'][4].update(evidence_layer='PRIMARY_TEXT'))
        self.rejected('bithynium_claudiopolis_bolu_link_and_editorial_boli_layer_preserved')

    def test_bolu_identity_cannot_validate_outline_corridor_or_marker(self):
        for field in ('supports_specific_64_cell_outline', 'establishes_medieval_frontier',
                      'validates_corridor_to_inherited_marker', 'qualifies_distant_bithynium_marker'):
            with self.subTest(field=field):
                self.mutate('mapping-proposals.json', lambda p: p.update({field: True}))
                self.rejected('bolu_identity_support_is_limited_to_core_attribution')

    def test_port_proposal_cannot_become_active_or_inland(self):
        self.mutate('mapping-proposals.json', lambda p: p['markers'][1].update(
            researched_identity_candidate='648614', active_binding_finalized=True))
        self.rejected('marker_identity_candidates_are_proposals_not_active_or_exact_site_bindings')

    def test_inherited_bindings_cannot_silently_move(self):
        self.mutate('mapping-proposals.json', lambda p: p['existing_bindings_preserved'][0]['city_game_xy'].__setitem__(0, 3488))
        self.rejected('native_crosswalk_binding_ids_names_and_positions_exact')

    def test_windows_readback_is_not_silently_reclassified(self):
        self.mutate('mapping-proposals.json', lambda p: p['windows_core_cell_relay'].update(rgb=[222, 122, 27]))
        self.rejected('relayed_windows_cell_matches_unique_crosswalk_without_local_raster_claim')

    def test_cibistra_kyzistra_is_not_positive_konya_evidence(self):
        self.mutate('mapping-proposals.json', lambda p: p['transcription_exclusion'].update(
            is_positive_corroboration_of_konya_eregli=True))
        self.rejected('cibistra_kyzistra_is_negative_not_konya_corroboration')

    def test_empty_deleted_and_duplicate_protection_receipts_reject(self):
        original = verify.read(self.root / 'input-receipts.json')['files']
        for rows in ([], original[:-1], original[:-1] + [original[0]]):
            with self.subTest(count=len(rows)):
                self.mutate('input-receipts.json', lambda r: r.update(files=rows))
                self.rejected('fixed_eight_input_inventory_and_payload_fingerprints_match')


if __name__ == '__main__':
    unittest.main(verbosity=2)
