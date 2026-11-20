"""Validate the held Falaise evidence matrix. No game actions are available."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path


BASE = {
    'ref': 'codex/alpha17-source-sync-20261120',
    'commit': '4845aff358e05e7d456397c6a21cee333c931885',
    'tree': 'd49938667b24734c3162c7c99826a349f1d3ea23',
}
MANIFEST = 'CURRENT-SOURCE-BASELINE.json'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
AUTHORING_SCENE = 'authoring/current-source36/'+SCENE
RUNTIME_GATE = 'integration/cycle7-height-runtime-evidence-v1/CONTRACT.json'
PRIOR = 'development/research-scotland-1180-20261109/DECISIONS.json'
BLOBS = {
    MANIFEST:'88b7515b8c3d589a8d3f2e10f7957158c8246196',
    PROVIDERS:'c15396c0bde1de2beca6301948fccb854860f5f0',
    AUTHORING_SCENE:'112d93a4e9d010575aa5fb8ea86380fcedf7b1cc',
    RUNTIME_GATE:'9e61f588709b834c1b39ea9d93577bb30e2953d0',
    PRIOR:'933dff6b46becb6cc53db1f468abfcc006ea39e3',
}
EXPECTED_ROWS = {
    'roxburgh':('Rokesburc','corroborated_english_castle_custody','review_corroborated_castle_custody'),
    'berwick':('Berewic','corroborated_english_castle_custody','review_corroborated_castle_custody'),
    'jedburgh':('Jeddewurde','disputed_hold','hold_disputed_custody'),
    'edinburgh':('Puellarum','account_attested_english_castle_custody','review_account_attested_castle_custody'),
    'stirling':('Striveline','no_affirmative_occupation_evidence_in_readset','hold_no_affirmative_evidence'),
}
ACCOUNT_NULLS = ('payer_given_name','half_year_start','half_year_end','exact_april_presence',
                 'garrison_strength','native_actor_id')
NATIVE_FIELDS = ('actor_id','garrison_units','burgh_owner','region_owner','region_transfer',
                 'faction_slot','asset_binding','notice')
NATIVE_REQUESTS = ('bind_actor','set_garrison_units','assign_burgh_owner','assign_region_owner',
                   'transfer_region','assign_faction_slot','bind_assets','schedule_notice')


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def verify_source(inputs):
    for path, expected in BLOBS.items():
        raw = inputs[path]
        actual = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        need(actual == expected, 'Base input differs: '+path)
    providers = json.loads(inputs[PROVIDERS])['targets']
    manifest = json.loads(inputs[MANIFEST])['active_authoring_data']
    scene = inputs[AUTHORING_SCENE]
    scene_routes = [r for r in providers if r['runtime_target_path'] == SCENE]
    need(len(manifest) == 414 and len(providers) == 40 and len(scene_routes) == 1
         and scene_routes[0]['after'] == manifest[SCENE] == pin(scene), 'Selected source mismatch')
    need(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene, 'Native scene epoch differs')
    need(json.loads(inputs[RUNTIME_GATE])['native'] == 'NOT_RUN', 'Runtime contract is outside the held gate')


def verify_matrix(matrix):
    need(matrix['base'] == BASE and matrix['runtime_gate'] == 'held'
         and matrix['native']['activation'] is False
         and matrix['native'] == dict.fromkeys(NATIVE_FIELDS) | {'activation':False},
         'Source-only gate or scope differs')
    need(matrix['opening']['opening_day_rosters_verified'] is False, 'No opening-day roster is qualified')
    rows = matrix['castle_rows']
    need(len(rows) == 5 and {r['id'] for r in rows} == set(EXPECTED_ROWS), 'Castle list differs')
    for row in rows:
        latin, status, _ = EXPECTED_ROWS[row['id']]
        need(row['treaty_pledge'] is True and row['treaty_name'] == latin and row['custody'] == status,
             'Castle pledge and occupation evidence differ')
        need(all(row[k] is None for k in ('burgh_sovereignty','region_sovereignty','exact_opening_day_garrison')),
             'Castle custody was promoted to sovereignty or exact garrison')
        need(row['evidence_refs'] and set(row['evidence_refs']) <= set(matrix['sources']),
             'Castle evidence has an unresolved source')
    account = matrix['edinburgh_account']
    need(all(account[k] is None for k in ACCOUNT_NULLS), 'Unproved personal name, dates, strength or actor')
    need(account['recipient'] == 'Alan the Constable' and type(account['amount_marks']) is int
         and account['amount_marks'] == 50 and account['duration'] == 'half a year'
         and account['writ'] == 'Ranulf de Glanvill'
         and account['account_heading_as_printed'] == 'Roger de Stuteville',
         'The 1180 account has drifted')


def disposition(site, request):
    need(site in EXPECTED_ROWS, 'Castle is outside Falaise scope')
    if request in NATIVE_REQUESTS:
        return 'refuse_native_effect'
    if request == 'assess_custody':
        return EXPECTED_ROWS[site][2]
    if request == 'review_treaty_clause':
        return 'review_pledge_only'
    if request == 'review_account':
        return 'review_account_only' if site == 'edinburgh' else 'hold_no_site_specific_account'
    if request in ('assign_payer_given_name','set_castle_holder_title'):
        return 'refuse_unproved_identity'
    if request in ('set_april_dates','infer_strength_from_marks'):
        return 'refuse_exact_opening_state'
    raise ValueError('Unsupported claim request')


def verify_cases(matrix):
    cases = matrix['cases']
    need(len(cases) == len({row['id'] for row in cases}) == 24,'Incomplete or duplicated cases')
    for row in cases:
        need(set(row) == {'id','site','request','expect'}, 'Claim includes out-of-scope fields')
        need(disposition(row['site'],row['request']) == row['expect'], 'Disposition differs: '+row['id'])


def negative_checks(matrix, inputs):
    def rejects(call, reason):
        try:
            call()
        except ValueError as error:
            need(reason in str(error), 'Unexpected refusal: '+str(error))
        else:
            raise ValueError('Accepted stale or unsupported evidence')
    for path, raw in inputs.items():
        shifted = bytes([raw[0]^1])+raw[1:]
        rejects(lambda:verify_source(inputs | {path:shifted}), 'Base input differs')
    cases = (
        ('edinburgh_account','payer_given_name','Roger','Unproved personal'),
        ('edinburgh_account','payer_given_name','Robert','Unproved personal'),
        ('edinburgh_account','exact_april_presence',True,'Unproved personal'),
        ('edinburgh_account','garrison_strength',50,'Unproved personal'),
        ('edinburgh_account','amount_marks',100,'account has drifted'),
        ('native','actor_id','alan_constable','Source-only gate'),
        ('native','region_owner','england','Source-only gate'),
        ('native','activation',True,'Source-only gate'),
        ('jedburgh','custody','corroborated_english_castle_custody','pledge and occupation'),
        ('stirling','custody','proved_scottish_custody','pledge and occupation'),
        ('berwick','burgh_sovereignty','england','promoted to sovereignty'),
    )
    for section, key, value, reason in cases:
        changed = deepcopy(matrix)
        target = changed.get(section)
        if target is None:
            target = next(row for row in changed['castle_rows'] if row['id'] == section)
        target[key] = value
        rejects(lambda:verify_matrix(changed),reason)
    rejects(lambda:disposition('st_andrews','assess_custody'),'outside Falaise')
    return len(inputs)+len(cases)+1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--references',type=Path,help='Verify the five retained full reference captures')
    args = parser.parse_args()
    try:
        matrix = json.loads(Path(__file__).with_name('MATRIX.json').read_bytes())
        inputs = {path:(args.root/path).read_bytes() for path in BLOBS}
        verify_source(inputs)
        verify_matrix(matrix)
        verify_cases(matrix)
        refs = 0
        if args.references:
            for entry in matrix['sources'].values():
                if 'file' in entry:
                    raw = (args.references/entry['file']).read_bytes()
                    need(pin(raw) == {k:entry[k] for k in ('bytes','sha256')}, 'Reference differs: '+entry['file'])
                    refs += 1
        print(json.dumps({'base':BASE,'source_blobs':len(inputs),'document_captures':refs,
                          'castle_rows':len(matrix['castle_rows']),'cases':len(matrix['cases']),
                          'negative_controls':negative_checks(matrix,inputs),'runtime_gate':'held'},indent=2))
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, str(error)+'\n')


if __name__ == '__main__':
    main()
