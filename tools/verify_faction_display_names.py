"""Verify a bounded English presentation change against the frozen editor source.

PASS is source consistency, not historical title certification or editor/runtime
execution. Canonical research names, IDs and source aliases remain unchanged.
"""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
CONTRACT = 'config/faction-display-names.json'
BASELINE = 'e39441e0552e20cfdfa2eb29151af509b75e2e60'
PRIOR_BUILD = 'reports/coordinator/history/2026.10.31.2/qualified-source/CURRENT-BUILD.json'
NATIVE_LABELS = {'text/expanded.txt', 'text/expanded_geo.txt'}
CSV_FIELDS = {'FACTION-ROSTER.csv': ('canonical_id', 'display_name'),
              'Ascendance_AI/canonical-faction-roster.csv': ('canonical_id', 'display_name'),
              'FACTION-ROSTER-WITH-HISTORY.csv': ('Editor faction ID', 'Display name')}
VIEW = 'historical-registry/faction-display-view.json'
KEY_LINE = re.compile(r'(?m)^(\{(?P<key>[^}\r\n]+)\}[ \t]*)(?P<value>[^\r\n]*)')


def require(value, message):
    if not value:
        raise ValueError(message)


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def strict_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'Duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs)


def clean_label(value):
    require(type(value) is str and value and value == value.strip() and value.isprintable()
            and not any(c in value for c in '{}\r\n\t\0'), 'Invalid display label')
    require(not re.search(r'\bDLVA(?:\b|_)', value, re.I), 'DLVA branding in display value')
    return value


def label_for(actor):
    basic = clean_label(actor['basic_name'])
    formal = actor['formal_name']
    description = actor['descriptive_suffix']
    require(not (formal and description), 'Formal title and aggregate description overlap')
    suffix = formal or description
    if suffix is not None:
        clean_label(suffix)
    require(actor['valid_for_all_bookmarks'] is False,
            'Undecided bookmarks cannot inherit one universal title')
    require(actor['context'] == '1180_editor_fixture_only_not_a_selected_historical_bookmark',
            'Wrong title context')
    if formal:
        require(actor['label_kind'] == 'conventional_polity_title'
                and actor['registry_display_entity'], 'Formal title lacks reviewed registry identity')
    elif description:
        require(actor['label_kind'] == 'aggregate_description', 'Description is not a formal title')
    else:
        require(actor['label_kind'] == 'documented_exception' and actor['review_note'],
                'Missing documented title exception')
    return basic + (' - ' + suffix if suffix else '')


def native_value_for(actor):
    """The observed editor prepends its own immutable technical key and hyphen."""
    value = actor['formal_name'] or actor['descriptive_suffix'] or actor['basic_name']
    clean_label(value)
    require(' - ' not in value, 'Composed label would duplicate the editor prefix')
    return value


def localization_values(raw, wanted):
    require(raw.startswith(b'\xff\xfe'), 'Localization must retain UTF-16LE BOM')
    result = {}
    for match in KEY_LINE.finditer(raw.decode('utf-16-le')):
        key = match['key']
        if key in wanted:
            require(key not in result, 'Duplicate selected localization key: ' + key)
            result[key] = match['value']
    require(set(result) == set(wanted), 'Missing selected localization keys')
    return result


def replace_localization(raw, values):
    # Re-encoding UTF-16LE preserves the decoded BOM and each original newline.
    localization_values(raw, values)
    return KEY_LINE.sub(lambda m: m[1] + values[m['key']] if m['key'] in values
                        else m[0], raw.decode('utf-16-le')).encode('utf-16-le')


def csv_rows(raw):
    return list(csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline='')))


def replace_csv(raw, id_field, display_field, values):
    require(raw.startswith(b'\xef\xbb\xbf') and b'\r\n' in raw,
            'Roster must retain UTF-8 BOM and CRLF')
    reader = csv.DictReader(io.StringIO(raw.decode('utf-8-sig'), newline=''))
    rows = list(reader)
    require(len(rows) == len(values) and {r[id_field] for r in rows} == set(values),
            'Roster ID coverage changed')
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=reader.fieldnames, lineterminator='\r\n')
    writer.writeheader()
    for row in rows:
        row[display_field] = values[row[id_field]]
        writer.writerow(row)
    return out.getvalue().encode('utf-8-sig')


def registry_view(contract, records):
    actors = {a['canonical_id']: a for a in contract['actors']}
    by_entity = {a['registry_display_entity']: a for a in actors.values()
                 if a['registry_display_entity']}
    result = []
    for record in records:
        actor = by_entity.get(record['id'])
        result.append({'entity_id': record['id'], 'canonical_research_name': record['canonical_name'],
            'display_name': actor['display_name'] if actor else record['canonical_name'],
            'basic_name': actor['basic_name'] if actor else None,
            'formal_name': actor['formal_name'] if actor else None,
            'context': actor['context'] if actor else 'research_identity_not_relabelled',
            'classification': record['classification'], 'record_scope': record['record_scope'],
            'start_year': record['start_year'], 'end_year': record['end_year'],
            'source_ids': record['source_ids'], 'chronology_requires_review': record['chronology_requires_review'],
            'caution': record['caution'],
            'label_review': 'source_based_owner_proposal_not_new_historical_certification' if actor
                else 'canonical_English_research_name_retained_pending_separate_display_review',
            'editor_links': [{'canonical_id': key, 'display_name': actors[key]['display_name']}
                             for key in record['editor_integration']['editor_faction_ids']],
            'valid_for_all_bookmarks': False})
    return {'schema': 'dlva-faction-display-view/1', 'baseline_source': BASELINE,
            'language': 'English', 'research_records': len(records), 'records': result,
            'historical_truth_certified': False, 'native_ownership_changed': False}


def verify(root=ROOT):
    root = Path(root)
    checks, details = {}, {}
    try:
        contract = strict_json((root / CONTRACT).read_bytes())
        require(contract['schema'] == 'dlva-English-faction-display/1'
                and contract['baseline_source'] == BASELINE
                and contract['language'] == 'English' and contract['separator'] == ' - ',
                'Wrong naming baseline or language policy')
        require(contract['context'] == {'kind': 'editor_fixture', 'year': 1180,
                'season': 'summer', 'historical_bookmark_certified': False},
                'Editor fixture is not a selected historical start')
        actors = contract['actors']
        roster = csv_rows((root / 'FACTION-ROSTER.csv').read_bytes())
        ids = [a['canonical_id'] for a in actors]
        require(len(actors) == len(set(ids)) == len(roster) == 93
                and set(ids) == {r['canonical_id'] for r in roster}, '93 actor identities changed')
        require(set(contract['baseline_files']) == set(BASELINE_FILE_RECORDS),
                'Naming input file set changed')
        keys = {key for actor in ids for key in (actor.upper(), 'ST_' + actor.upper())}
        values = {key: a['native_value'] if key == a['canonical_id'].upper() else a['basic_name']
                  for a in actors for key in (a['canonical_id'].upper(), 'ST_' + a['canonical_id'].upper())}
        for actor in actors:
            require(actor['basic_name'] == REVIEWED_BASIC_NAMES[actor['canonical_id']],
                    'Basic English name differs from the bounded reviewed mapping')
            require(actor['display_name'] == label_for(actor), 'Display convention differs: ' + actor['canonical_id'])
            require(actor['native_value'] == native_value_for(actor),
                    'Native value duplicates composition or differs from the English formal/exception value')
            reviewed = REVIEWED_TITLES.get(actor['canonical_id'])
            require((actor['formal_name'], actor['registry_display_entity']) ==
                    (reviewed if reviewed else (None, None)),
                    'Formal title outside the bounded owner review')
            require(actor['descriptive_suffix'] == ('Piast Principalities'
                    if actor['canonical_id'] == 'poland' else None), 'Unreviewed descriptive title')
            aliases = actor['legacy_display_search_aliases']
            require(type(aliases) is list and aliases and all(type(s) is str and s.strip() for s in aliases)
                    and len(aliases) == len(set(aliases)), 'Legacy aliases require a nonempty unique list of strings')
            require(actor['legacy_alias_status'] == 'Previously displayed/search compatibility only; not attested historical official names',
                    'Legacy alias attribution missing')
        checks['93_actor_mapping_and_context'] = True
        for name, entry in contract['baseline_files'].items():
            raw = (root / name).read_bytes()
            require(entry['before'] == BASELINE_FILE_RECORDS[name], 'Baseline source fingerprint changed: ' + name)
            if name not in CSV_FIELDS:
                require(entry['kind'] == 'localization' and set(entry['old_values']) == keys,
                        'Localization replacement key scope changed')
                require(localization_values(raw, keys) == values, 'Localization label mismatch: ' + name)
                restored = replace_localization(raw, entry['old_values'])
            else:
                require(entry['kind'] == 'csv' and (entry['id_field'], entry['display_field']) == CSV_FIELDS[name],
                        'CSV replacement field scope changed')
                require({x[entry['id_field']]: x[entry['display_field']] for x in csv_rows(raw)}
                        == {a['canonical_id']: a['display_name'] for a in actors}, 'Roster label mismatch: ' + name)
                restored = replace_csv(raw, entry['id_field'], entry['display_field'], entry['old_values'])
            require(fingerprint(restored) == BASELINE_FILE_RECORDS[name],
                    'Non-display bytes, IDs, aliases, keys, BOM or line endings changed: ' + name)
        checks['exact_value_only_reconstruction_of_seven_baseline_files'] = True
        for native, overlay in [('data/text/expanded.txt', 'runtime-overlay/files/data/text/english/expanded.txt'),
                                ('data/text/expanded_geo.txt', 'runtime-overlay/files/data/text/english/expanded_geo.txt')]:
            require((root / native).read_bytes() == (root / overlay).read_bytes(), 'Overlay label mirror differs')
        require((root / 'FACTION-ROSTER.csv').read_bytes()
                == (root / 'Ascendance_AI/canonical-faction-roster.csv').read_bytes(), 'AI roster mirror differs')
        for a in actors:
            old = {entry['old_values'][a['canonical_id']] if entry['kind'] == 'csv'
                   else entry['old_values'][a['canonical_id'].upper()]
                   for entry in contract['baseline_files'].values()}
            old.update(entry['old_values']['ST_' + a['canonical_id'].upper()]
                       for entry in contract['baseline_files'].values() if entry['kind'] == 'localization')
            require(old <= set(a['legacy_display_search_aliases']), 'Legacy display/search alias removed')
        checks['display_mirrors_and_legacy_search_alias_retention'] = True
        require(contract['unchanged_inputs'] == UNCHANGED_INPUT_RECORDS, 'Unchanged-input contract changed')
        admitted_inputs = []
        for name, record in UNCHANGED_INPUT_RECORDS.items():
            actual = fingerprint((root / name).read_bytes())
            admission = POST_NAMING_INPUT_ADMISSIONS.get(name)
            require(actual == record or (admission is not None and actual == admission['fingerprint']),
                    'Research, IDs, profiles, chronology or scenario changed: ' + name)
            if actual != record:
                admitted_inputs.append({'path': name, 'commit': admission['commit'],
                                        'fingerprint': actual})
        records = strict_json((root / 'historical-registry/faction-registry.json').read_bytes())['records']
        master = {r['id']: r for r in records}
        require(len(records) == len(master) == 366, 'Registry ID count changed')
        for a in actors:
            require(a['registry_reference_ids'] == [r['id'] for r in records
                    if a['canonical_id'] in r['editor_integration']['editor_faction_ids']],
                    'Registry/source reference links changed')
            if a['registry_display_entity']:
                require(a['registry_display_entity'] in a['registry_reference_ids'], 'Wrong display entity link')
                entity = master[a['registry_display_entity']]
                require((entity['start_year'] is None or entity['start_year'] <= 1180)
                        and (entity['end_year'] is None or entity['end_year'] >= 1180),
                        'Formal title outside supported editor context')
        require(strict_json((root / VIEW).read_bytes()) == registry_view(contract, records),
                'Derived registry display view differs')
        checks['366_research_IDs_references_and_date_scoped_display_view'] = True
        build = strict_json((root / 'CURRENT-BUILD.json').read_bytes())
        prior = strict_json((root / PRIOR_BUILD).read_bytes())['native_data']
        current = build['native_data']
        if build.get('region_map_amendment'):
            from verify_region_map_amendment import predecessor_native_manifest
            current = predecessor_native_manifest(root, current)
        require(set(current) == set(prior) and len(current) == 391
                and {n for n in current if current[n] != prior[n]} == NATIVE_LABELS,
                'Unexpected native file or geometry change')
        for n in NATIVE_LABELS:
            require(fingerprint((root / 'data' / n).read_bytes()) == current[n], 'Native text manifest differs')
            require(BASELINE_FILE_RECORDS['data/' + n] == prior[n], 'Frozen native baseline differs')
        checks['exact_two_native_text_changes_other_389_manifest_rows_unchanged'] = True
        details = {'reviewed_formal_titles': sum(bool(a['formal_name']) for a in actors),
                   'documented_title_exceptions': sum(not a['formal_name'] for a in actors),
                   'native_text_files_changed': sorted(NATIVE_LABELS), 'research_records_unchanged': 366,
                   'separately_admitted_post_naming_inputs': admitted_inputs}
    except (OSError, ValueError, KeyError, TypeError, UnicodeError) as exc:
        checks['naming_contract'] = False
        details['error'] = str(exc)
    return {'status': 'PASS' if checks and all(checks.values()) else 'FAIL', 'checks': checks,
            'details': details, 'historical_truth_certified': False,
            'editor_render_tested': False, 'native_runtime_tested': False}


POST_NAMING_INPUT_ADMISSIONS = {
    # Keep the original naming-only contract exact. This later source admission
    # changed only the selected campaign schedule, not native labels/identities.
    # Arbitrary later calendars and refreshed contract hashes remain rejected.
    'config/campaign-bookmarks.json': {
        'commit': '827078e6179b9f9de11e93ea5fb14155347b1ee1',
        'source_patch_sha256': '1ca514877f75c24b493ff74e8e11d4dc9cbbaaaaf3d5eca9fd95783e08118063',
        'evidence': 'docs/CAMPAIGN_SCHEDULE_1747_ADMISSION.md',
        'fingerprint': {'bytes': 9773,
                        'sha256': 'c85d06f0342fc86712e226455d96815d069b2473e0984dfd758099219fa8c745'},
    },
}


def historical_native_manifest(root, native):
    """Normalize only independently validated naming values for old map proofs."""
    if not (Path(root) / CONTRACT).exists():
        return native
    result = verify(root)
    require(result['status'] == 'PASS', 'Naming-only delta failed: ' + str(result['details']))
    from verify_region_map_amendment import predecessor_native_manifest
    restored = dict(predecessor_native_manifest(root, native))
    for name in NATIVE_LABELS:
        restored[name] = BASELINE_FILE_RECORDS['data/' + name]
    return restored


BASELINE_FILE_RECORDS = {'data/text/expanded.txt': {'bytes': 209250,
                            'sha256': '0693edbec431be0ca5354f23930f3390364c7de4713fdba0240e9ec7f068246a'},
 'data/text/expanded_geo.txt': {'bytes': 175388,
                                'sha256': '3759a01859c722c2be4d090ec725f4ede85aab6652ea909ea427ecaee99fda2c'},
 'runtime-overlay/files/data/text/english/expanded.txt': {'bytes': 209250,
                                                          'sha256': '0693edbec431be0ca5354f23930f3390364c7de4713fdba0240e9ec7f068246a'},
 'runtime-overlay/files/data/text/english/expanded_geo.txt': {'bytes': 175388,
                                                              'sha256': '3759a01859c722c2be4d090ec725f4ede85aab6652ea909ea427ecaee99fda2c'},
 'FACTION-ROSTER.csv': {'bytes': 36611,
                        'sha256': '7a90bf84daf446bd29a05d426fa80d6072312a4cff54ce9ecb95eb4867bc4e2c'},
 'Ascendance_AI/canonical-faction-roster.csv': {'bytes': 36611,
                                                'sha256': '7a90bf84daf446bd29a05d426fa80d6072312a4cff54ce9ecb95eb4867bc4e2c'},
 'FACTION-ROSTER-WITH-HISTORY.csv': {'bytes': 15574,
                                     'sha256': 'b4642ea65f59897351cb095b9f83ef01b6bc1b2481fa70b2a9370f6cfc08db44'}}

UNCHANGED_INPUT_RECORDS = {'historical-registry/faction-registry.json': {'bytes': 704846,
                                               'sha256': '1f44e5b8aebd9eeeb83e05da9e533f109352c309b78a91395de7ef900ee5ee9f'},
 'historical-registry/registry-datasets.json': {'bytes': 2225802,
                                                'sha256': 'a7935bc4f9efc90e75fa2327e5dd9c8f2c1bf6b9536f20e41ef2c0308cd5ad4d'},
 'historical-registry/registry-editor-crosswalk.csv': {'bytes': 74069,
                                                       'sha256': '589ed857886a37acf42a2a6eaef421e13c597ea849809af3bc39192e93e59f64'},
 'HISTORICAL-FACTION-REGISTRY.csv': {'bytes': 166589,
                                     'sha256': 'bdd2a8a8dd00e1f4c96535bf6dfd3b0cc8ff9a045c5eb97932ccfe36d728e23a'},
 'data/descr_sm_factions.txt': {'bytes': 83063,
                                'sha256': '90c7e3ed2b1c8c927b55818e5294477a2c9e8707d6ca729117d51c5587b5fa91'},
 'runtime-overlay/files/data/descr_sm_factions.txt': {'bytes': 82235,
                                                      'sha256': '0ea6d53a43ee37603c6f2e332cf4ad40ddf10bbc4039179d7493f900a14d6253'},
 'data/world/maps/campaign/Ascendance_Editing/descr_strat.txt': {'bytes': 81722,
                                                                 'sha256': '1f2ffbe942bae3ddfd6f33d92ff0d1a4eff730bac18a61cc318123bbe8fd4bd3'},
 'runtime-overlay/files/data/world/maps/campaign/imperial_campaign/descr_strat.txt': {'bytes': 377599,
                                                                                      'sha256': '5b1da5af9f007fcafea600bbc9125789194902c3b28e3c9f9fe9518e0550ac85'},
 'Ascendance_AI/personalities.json': {'bytes': 181866,
                                      'sha256': 'c9903882aa7c08040be591f6f5c3d4d39c1a7f0613d1165364d94df23693a789'},
 'Ascendance_AI/canonical_mapping.json': {'bytes': 2477,
                                          'sha256': '12e444ae80d81db967ff2eb7fac62caf4aa6c7af0c7cab4541ee6138c380a411'},
 'config/campaign-bookmarks.json': {'bytes': 6893,
                                    'sha256': '820d5fe11a06eb70e14c1fb8521c3822c603db394316f04ed262acc55180204c'},
 'campaigns/scenarios/campaign_1066.json': {'bytes': 634,
                                            'sha256': 'f61f87ec66749bd7fd98f48c13904a919d7a47cf9ee7d0a1747edd782d57dbd3'},
 'campaigns/scenarios/campaign_1096.json': {'bytes': 646,
                                            'sha256': '48a58eb151b6a424a44bd9bf9f94097246728baa3b4b3b452b8ad3b9d7dea461'},
 'campaigns/scenarios/campaign_1185.json': {'bytes': 684,
                                            'sha256': 'fea421d9d83c1a09b5657fd242ba747ec73bb61bc85366aac5a3890af621c4eb'},
 'campaigns/scenarios/campaign_1220.json': {'bytes': 628,
                                            'sha256': '3fbbf29ce130d311ec161243160a4dad21a60953c9b4da7da275619c9d901496'},
 'campaigns/scenarios/campaign_1280.json': {'bytes': 631,
                                            'sha256': 'ae62d94ce2d5f3e615d066c29f99b0f1f7510ac7354c67d878f1990dafb69261'},
 'campaigns/scenarios/campaign_1337.json': {'bytes': 817,
                                            'sha256': 'd581495603944b195885e655307c7e3a7369029f183e33e570c529eb789b126c'},
 'campaigns/scenarios/campaign_1378.json': {'bytes': 674,
                                            'sha256': '8b5635eb669c4674be61207c5ab22f9331bbf92c7b596c55cb2997faea0ddcb6'},
 'campaigns/scenarios/campaign_1415.json': {'bytes': 761,
                                            'sha256': '9e31866c26492b1a79c361c321eaa282f4f705c7a9cbf4ef81e6acdd088e3db6'},
 'campaigns/scenarios/campaign_1444.json': {'bytes': 744,
                                            'sha256': '099ae8a52ae50c4d790e8887d4da5d9828ef49703e38662d2ec4554da8261206'}}

REVIEWED_TITLES = {'england': ('Kingdom of England', 'DLVA-0021'),
 'france': ('Kingdom of France', 'DLVA-0039'),
 'spain': ('Kingdom of Castile', 'DLVA-0003'),
 'venice': ('Republic of Venice', 'DLVA-0076'),
 'sicily': ('Kingdom of Sicily', 'DLVA-0073'),
 'scotland': ('Kingdom of Scotland', 'DLVA-0022'),
 'denmark': ('Kingdom of Denmark', 'DLVA-0094'),
 'portugal': ('Kingdom of Portugal', 'DLVA-0009'),
 'hungary': ('Kingdom of Hungary', 'DLVA-0108'),
 'timurids': ('Kingdom of Georgia', 'DLVA-0205'),
 'flanders': ('County of Flanders', 'DLVA-0047'),
 'elo': ('Kingdom of Jerusalem', 'DLVA-0165'),
 'norway': ('Kingdom of Norway', 'DLVA-0095'),
 'antioch': ('Principality of Antioch', 'DLVA-0166'),
 'kingdom_of_leon': ('Kingdom of León', 'DLVA-0002'),
 'kingdom_of_navarre': ('Kingdom of Navarre', 'DLVA-0001'),
 'sweden': ('Kingdom of Sweden', 'DLVA-0096'),
 'bohemia': ('Duchy of Bohemia', 'DLVA-0060'),
 'serbia': ('Grand Principality of Serbia', 'DLVA-0122'),
 'bosnia': ('Banate of Bosnia', 'DLVA-0127'),
 'brittany': ('Duchy of Brittany', 'DLVA-0042'),
 'toulouse': ('County of Toulouse', 'DLVA-0043'),
 'genoa': ('Republic of Genoa', 'DLVA-0077'),
 'florence': ('Commune of Florence', 'DLVA-0079'),
 'pisa': ('Republic of Pisa', 'DLVA-0078'),
 'siena': ('Commune of Siena', 'DLVA-0082'),
 'iceland': ('Icelandic Commonwealth', 'DLVA-0097'),
 'tripoli': ('County of Tripoli', 'DLVA-0168')}


REVIEWED_BASIC_NAMES = {'england': 'England',
 'france': 'France',
 'hre': 'Holy Roman Empire',
 'spain': 'Castile',
 'venice': 'Venice',
 'sicily': 'Sicily',
 'milan': 'Lombard League',
 'scotland': 'Scotland',
 'byzantium': 'Byzantine Empire',
 'russia': 'Novgorod',
 'moors': 'Almohad Caliphate',
 'turks': 'Rum',
 'egypt': 'Ayyubids',
 'denmark': 'Denmark',
 'portugal': 'Portugal',
 'poland': 'Poland',
 'hungary': 'Hungary',
 'papal_states': 'Patrimonium Sancti Petri',
 'aztecs': 'Mexica',
 'mongols': 'Mongols',
 'timurids': 'Georgia',
 'slave': 'Independent Sovereignties',
 'flanders': 'Flanders',
 'kiev': 'Kiev',
 'ireland': 'Ireland',
 'lit': 'Lithuania',
 'teutons': 'Teutonic Order',
 'elo': 'Jerusalem',
 'armenia': 'Cilicia',
 'hedjaz': 'Hejaz',
 'norway': 'Norway',
 'antioch': 'Antioch',
 'apachean': 'Apachean',
 'aragon': 'Aragon',
 'barons_alliance': 'Barons’ Alliance',
 'berbers': 'Berbers',
 'bulgaria': 'Bulgaria',
 'chichimeca': 'Chichimeca',
 'cumans': 'Cumans',
 'kalmar_union': 'Kalmar Union',
 'karaman': 'Karaman',
 'kwarezm': 'Khwarezm',
 'makuria': 'Makuria',
 'mayans': 'Mayans',
 'miskito': 'Miskito',
 'moscow': 'Moscow',
 'persians': 'Persians',
 'tarascans': 'Tarascans',
 'tlaxcalans': 'Tlaxcalans',
 'utes': 'Utes',
 'vladimir': 'Vladimir',
 'wales': 'Wales',
 'dlva_spain_formed': 'Spain',
 'kingdom_of_leon': 'León',
 'kingdom_of_navarre': 'Navarre',
 'dlva_timurid_empire': 'Timurids',
 'dlva_russia_formed': 'Russia',
 'dlva_cahokia': 'Cahokia',
 'dlva_caddo': 'Caddo Communities',
 'dlva_wichita': 'Ancestral Wichita Communities',
 'dlva_pawnee': 'Ancestral Pawnee Communities',
 'dlva_pueblo': 'Ancestral Pueblo Communities',
 'dlva_haudenosaunee': 'Iroquoian Communities',
 'dlva_mikmaq': "Mi'kmaq Communities",
 'dlva_abenaki': 'Abenaki Communities',
 'dlva_taino': 'Taino Chiefdoms',
 'dlva_timucua': 'Timucua Communities',
 'sweden': 'Sweden',
 'dlva_cree': 'Cree Communities',
 'dlva_ojibwe': 'Ancestral Anishinaabe Communities',
 'dlva_algonquin': 'Ottawa Valley Communities',
 'dlva_innu': 'Ancestral Innu Communities',
 'dlva_blackfoot': 'Northern Plains Communities',
 'dlva_dakota': 'Upper Mississippi Communities',
 'muisca': 'Cundiboyacense Communities',
 'tairona': 'Sierra Nevada Communities',
 'zenu': 'Sinu–San Jorge Chiefdoms',
 'marajoara': 'Marajoara Chiefdoms',
 'dlva_ilkhanate': 'Ilkhanate',
 'bohemia': 'Bohemia',
 'serbia': 'Serbia',
 'bosnia': 'Bosnia',
 'brittany': 'Brittany',
 'toulouse': 'Toulouse',
 'genoa': 'Genoa',
 'florence': 'Florence',
 'pisa': 'Pisa',
 'siena': 'Siena',
 'iceland': 'Iceland',
 'abbasids': 'Abbasid Caliphate (Baghdad)',
 'zengids_aleppo': 'Zengids of Aleppo',
 'zengids_mosul': 'Zengids of Mosul',
 'tripoli': 'Tripoli'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    report = verify(args.root)
    print(json.dumps(report, indent=2))
    raise SystemExit(report['status'] != 'PASS')
