"""Validate a research annex without assigning any active map or locality binding."""
import hashlib
import json
import math
from pathlib import Path
import unicodedata

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[2]
PLACE_IDS = {'648614', '844944', '844879'}
PROTECTED_INPUTS = frozenset({
    'CURRENT-REGION-CROSSWALK.json', 'regional-maps/world-redraw-review/projection.json',
    'regional-maps/anatolian-region-v1/inputs/pleiades-anchors.json',
    'data/world/maps/base/descr_regions.txt',
    'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt',
    'data/world/maps/campaign/Ascendance_Editing/descr_regions_and_settlement_name_lookup.txt',
    'historical-registry/faction-registry.json', 'CURRENT-BUILD.json',
})


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def alias_candidates(places, value):
    """Annex consistency helper only; not a native or production alias resolver."""
    def fold(s):
        return ''.join(c for c in unicodedata.normalize('NFKD', s.casefold()) if not unicodedata.combining(c))
    return {p['id'] for p in places for alias in p['aliases'] if fold(alias['name']) == fold(value)}


def distance_km(a, b):
    lon1, lat1, lon2, lat2 = map(math.radians, [*a, *b])
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371.0088 * math.asin(min(1, math.sqrt(h)))


def protected_match(receipt, repo):
    rows = receipt.get('files')
    if not isinstance(rows, list) or len(rows) != len(PROTECTED_INPUTS):
        return False
    seen = set()
    for row in rows:
        if not isinstance(row, dict) or set(row) != {'path', 'bytes', 'sha256'}:
            return False
        path, size, digest = row['path'], row['bytes'], row['sha256']
        if not isinstance(path, str) or path not in PROTECTED_INPUTS or path in seen:
            return False
        if type(size) is not int or size < 0 or not isinstance(digest, str) or len(digest) != 64 \
                or any(c not in '0123456789abcdef' for c in digest):
            return False
        seen.add(path)
    if seen != PROTECTED_INPUTS:
        return False
    return all(len(raw := (repo / row['path']).read_bytes()) == row['bytes']
               and hashlib.sha256(raw).hexdigest() == row['sha256'] for row in rows)


def verify(root=ROOT, repo=REPO):
    places = read(root / 'places.json')
    sources = read(root / 'sources.json')
    proposal = read(root / 'mapping-proposals.json')
    receipt = read(root / 'input-receipts.json')
    crosswalk = read(repo / 'CURRENT-REGION-CROSSWALK.json')
    projection = read(repo / 'regional-maps/world-redraw-review/projection.json')
    captured = read(repo / 'regional-maps/anatolian-region-v1/inputs/pleiades-anchors.json')
    anchors = {p['id']: p for p in captured['places']}
    native = {r['index']: r for r in crosswalk if r['index'] in (347, 756)}
    source_ids = {s['source_id'] for s in sources}
    markers = proposal['markers']
    index = {(m['index'], m['kind']): m for m in markers}
    expected_proposals = {(347, 'town'): '648614', (347, 'port'): '844944', (756, 'town'): '844879'}
    fixed_lonlat = {(347, 'town'): [34.04827103427218, 37.51317537432324],
                    (347, 'port'): [31.720866518027055, 41.4375277889292],
                    (756, 'town'): [32.101474506616235, 40.757451883991976]}
    all_aliases = [a for p in places for a in p['aliases']]
    core_relay = proposal['windows_core_cell_relay']
    checks = {
        'three_distinct_research_place_ids_not_native_renames': len(places) == 3
        and {p['id'] for p in places} == PLACE_IDS,
        'unqualified_eregli_remains_ambiguous_in_this_local_scope':
        alias_candidates(places, 'Eregli') == alias_candidates(places, 'Ereğli') == {'648614', '844944'}
        and all(a.get('requires_geographic_context') is True for a in all_aliases if a['name'] == 'Ereğli')
        and proposal['unqualified_alias_index_is_global_or_exhaustive'] is False,
        'bithynium_claudiopolis_bolu_link_and_editorial_boli_layer_preserved':
        all(alias_candidates(places, a) == {'844879'} for a in ('Bithynion', 'Bithynium', 'Claudiopolis', 'Bolu'))
        and any(a['name'] == 'Boli' and a.get('evidence_layer') == 'MODERN_TRANSLATOR_NOTE' for a in all_aliases),
        'dated_contexts_do_not_invent_alias_start_or_end_dates':
        all(a['valid_from'] is None and a['valid_to'] is None and a['dated_context'] for a in all_aliases)
        and any(a['name'] == 'Pontoratoya' and a['reported_attestation']['date_as_source'] == '1404-03-24'
                and a['reported_attestation']['precision'] == 'day_reported_by_secondary_source'
                and a['reported_attestation']['calendar_conversion_performed'] is False for a in all_aliases),
        'eight_source_records_and_field_joins_resolve': len(sources) == len(source_ids) == 8
        and source_ids == {f'ANP-{i:02}' for i in range(1, 9)}
        and all(a['source_id'] in source_ids and a['locator'] for a in all_aliases),
        'representative_coordinates_match_captured_gazetteer_not_frontiers': all(
            p['representative_lon_lat'] == [float(anchors[p['id']]['reprLong']), float(anchors[p['id']]['reprLat'])]
            and p['precision_as_catalogued'] == anchors[p['id']]['locationPrecision']
            and p['precision_caveat'] for p in places),
        'native_crosswalk_binding_ids_names_and_positions_exact':
        proposal['existing_bindings_preserved'] == [r for r in crosswalk if r['index'] in (347, 756)]
        and proposal['stable_editor_refs_as_relayed'] == ['Eregli347', 'Bithynium756']
        and proposal['ownership_fields_in_snapshot_are_fixture_not_historical_claims'] is True,
        'relayed_windows_cell_matches_unique_crosswalk_without_local_raster_claim':
        core_relay['image_xy'] == [3420, 804] and core_relay['game_xy'] == [3420, 1235]
        and [r for r in crosswalk if r['rgb'] == core_relay['rgb']] == [native[347]]
        and core_relay['unique_crosswalk_region'] == native[347]['region']
        and core_relay['unique_crosswalk_index'] == 347
        and core_relay['hydrated_native_read_reported'] is True
        and core_relay['independently_read_native_payload_here'] is False,
        'three_model_grid_markers_preserve_tile_centres_and_axis_order':
        len(index) == len(markers) == 3 and set(index) == set(expected_proposals)
        and projection['region_dimensions'] == [4080, 2040]
        and all(m['game_xy'] == (native[m['index']]['city_game_xy'] if m['kind'] == 'town'
                                else native[m['index']]['ports_game_xy'][0])
                and m['image_xy'] == [m['game_xy'][0], 2039 - m['game_xy'][1]]
                and m['inverse_projected_lon_lat'] == fixed_lonlat[(m['index'], m['kind'])] for m in markers),
        'coordinate_distance_comparisons_reproduce_without_implying_site_identity': all(
            len(m['comparisons']) == 3 and {c['pleiades_id'] for c in m['comparisons']} == PLACE_IDS
            and all(abs(c['great_circle_km_to_representative'] - distance_km(m['inverse_projected_lon_lat'],
                [float(anchors[c['pleiades_id']]['reprLong']), float(anchors[c['pleiades_id']]['reprLat'])])) < 1e-7
                for c in m['comparisons']) for m in markers),
        'marker_identity_candidates_are_proposals_not_active_or_exact_site_bindings': all(
            m['researched_identity_candidate'] == expected_proposals[(m['index'], m['kind'])]
            and m['status'] == 'RESEARCHED_LOCALITY_PROPOSAL_NOT_ACTIVE_BINDING'
            and m['exact_historical_site_identified'] is False and m['active_binding_finalized'] is False for m in markers)
        and proposal['port_identity_is_uniquely_established_by_coordinate'] is False
        and proposal['eregli_active_two_place_binding_resolution'] == 'OPEN_MAP_AND_LOCATION_OWNER_DECISION',
        'bolu_identity_support_is_limited_to_core_attribution':
        proposal['identity_supports_bolu_locality_core_attribution'] is True
        and all(proposal[k] is False for k in ('supports_specific_64_cell_outline', 'establishes_medieval_frontier',
            'validates_corridor_to_inherited_marker', 'qualifies_distant_bithynium_marker')),
        'cibistra_kyzistra_is_negative_not_konya_corroboration':
        proposal['unqualified_cibistra_merge_allowed'] is False
        and proposal['transcription_exclusion']['external_place_id'] == '619195'
        and proposal['transcription_exclusion']['source_id'] == 'ANP-08'
        and proposal['transcription_exclusion']['is_positive_corroboration_of_konya_eregli'] is False,
        'no_native_or_location_activation_and_placement_order_retained':
        proposal['positions_moved'] == proposal['native_ids_renamed'] == []
        and proposal['region_binding_implemented'] is False
        and proposal['placement_dependency_order']
        == ['qualified_geography', 'qualified_locations_and_ports', 'territorial_faction_assignments'],
        'fixed_eight_input_inventory_and_payload_fingerprints_match': protected_match(receipt, repo),
    }
    return {'status': 'PASS' if all(checks.values()) else 'FAIL', 'checks_passed': sum(checks.values()),
            'checks_total': len(checks), 'checks': checks, 'native_tested': False,
            'scope': 'Annex joins, ambiguity and preserved metadata only; no medieval frontier, active binding or native gameplay certification.'}


if __name__ == '__main__':
    result = verify()
    (ROOT / 'validation.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    raise SystemExit(result['status'] != 'PASS')
