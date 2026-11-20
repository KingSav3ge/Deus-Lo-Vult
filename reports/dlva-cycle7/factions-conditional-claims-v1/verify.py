"""Replay synthetic claims for evidence review. No runtime adapters or writes."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path


BASE = {
    'ref': 'codex/alpha16-source-sync-20261120',
    'commit': 'de45ca94d7b2b15ad77f666c119bdca0afd01485',
    'tree': '04100170c940475b0d85a3493ee30259d67ccbca',
}
SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
INPUTS = {
    'CURRENT-SOURCE-BASELINE.json': '88b7515b8c3d589a8d3f2e10f7957158c8246196',
    'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json': 'c15396c0bde1de2beca6301948fccb854860f5f0',
    'reports/dlva-cycle6/factions-france-opening-v1/AUDIT.json': 'fc9fd68ba47b0fb998ec79aacdb3f2b9a97bf479',
    'reports/dlva-cycle6/campaigns-france-succession-v1/FIXTURE.json': '529a973de9f991dde770dbcb5814998ca5ebab78',
    'authoring/current-source36/'+SCENE: '112d93a4e9d010575aa5fb8ea86380fcedf7b1cc',
}
REVERSIONS = ('isabelle_dies_without_heir_of_body', 'her_issue_dies_without_heir_of_body')
EXCEPTIONS = ('disputed_auvergne_right', 'chateau_raoul_fief', 'small_divided_berry_fiefs_on_encroachment')
EFFECTS = ('transfer', 'region_map', 'faction_binding', 'vassalage', 'alliance')
NULL_EFFECTS = dict.fromkeys(EFFECTS) | {'activation': False}
COMMON = {'claim', 'request', 'proof'}


def need(condition, reason):
    if not condition:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def verify_base(inputs):
    for path, oid in INPUTS.items():
        raw = inputs[path]
        actual = hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
        need(actual == oid, 'Source input mismatch: '+path)
    manifest, routes, factions, campaigns, scene = inputs.values()
    active = json.loads(manifest)['active_authoring_data']
    targets = json.loads(routes)['targets']
    selected = [t for t in targets if t['runtime_target_path'] == SCENE]
    need(len(active) == 414 and len(targets) == 40 and len(selected) == 1
         and selected[0]['after'] == active[SCENE] == pin(scene), 'Scene or selected inventory drift')
    need(b'\nstart_date 1180 summer\n' in scene and b'\ntimescale 0.50\n' in scene, 'Native epoch drift')
    actor_rows = json.loads(factions)['bindings']
    need(all(r['source_binding'] is None and r['runtime_actor_id'] is None for r in actor_rows),
         'Pinned France role boundary drifts')
    preceding = json.loads(campaigns)
    need(preceding['opening']['date'] == '1180-04-14'
         and preceding['native']['actor_or_leader_binding'] is None
         and preceding['native']['ownership'] is None and preceding['native']['writes'] == [],
         'Pinned Campaigns boundary drifts')


def terms(fixture):
    claims = fixture['claims']
    need(set(claims) == {'artois', 'gisors'} and fixture['base'] == BASE, 'Scope or base differs')
    need(isinstance(fixture['native']['activation'], bool) and fixture['native'] == NULL_EFFECTS,
         'Native effects must remain held')
    artois, gisors = claims['artois'], claims['gisors']
    need(tuple(artois['reversion_cases']) == REVERSIONS
         and artois['effective_after'] == 'death_of_philip_of_alsace_count_of_flanders',
         'Claim must retain its count-death and reversion conditions')
    need(tuple(gisors['exceptions']) == EXCEPTIONS and gisors['award'] is None,
         'Arbitration scope differs or contains an award')


def decision(request):
    claim = request.get('claim')
    detail = {'artois': {'count_dead','reversion'},
              'gisors': {'subject','kings_agreed','encroachment'}}
    need(claim in detail and set(request) == COMMON | detail[claim], 'Request contains unsupported fields')
    action, proof = request['request'], request['proof']
    need(action in (*EFFECTS,'review','award'), 'Request is outside the offline review')
    if action in EFFECTS:
        return 'refuse_native_effect'
    if action == 'award':
        return 'refuse_award'
    if claim == 'artois':
        count_dead, reversion = request['count_dead'], request['reversion']
        need(count_dead is None or type(count_dead) is bool, 'Invalid count-death evidence type')
        need(reversion in (*REVERSIONS,'unconfirmed'), 'Invalid reversion evidence')
        if proof == 'peronne':
            return 'refuse_later_settlement'
        if proof != 'gislebert':
            return 'refuse_instrument'
        if count_dead is not True:
            return 'hold_count_death'
        if reversion in REVERSIONS:
            return 'review_reversion_only'
        return 'review_contingent_claim_only'

    subject, agreed, encroachment = (request[k] for k in ('subject','kings_agreed','encroachment'))
    need(all(v is None or type(v) is bool for v in (agreed,encroachment)), 'Invalid treaty evidence type')
    if proof != 'gisors':
        return 'refuse_instrument'
    if subject not in EXCEPTIONS:
        return 'refuse_unlisted_subject'
    if subject == EXCEPTIONS[2] and encroachment is not True:
        return 'hold_berry_condition'
    if agreed is None:
        return 'hold_agreement_status'
    if agreed:
        return 'review_agreement_context_only'
    return 'review_arbitration_procedure_only'


def run_cases(fixture):
    cases = fixture['cases']
    need(len(cases) == len({c['id'] for c in cases}) == 23, 'Case IDs are missing or duplicated')
    for case in cases:
        request = {k:v for k,v in case.items() if k not in {'id','expect'}}
        need(decision(request) == case['expect'], 'Unexpected disposition: '+case['id'])


def negative_checks(fixture, inputs):
    def refuses(function, message):
        try:
            function()
        except ValueError as error:
            need(message in str(error), 'Wrong refusal: '+str(error))
        else:
            raise ValueError('Missing refusal: '+message)

    for path, raw in inputs.items():
        revised = bytes([raw[0]^1])+raw[1:]
        refuses(lambda:verify_base(inputs | {path:revised}), 'Source input mismatch:')
    alterations = (
        ('native','transfer',{'owner':'france'},'Native effects must remain held'),
        ('native','alliance',{'participants':['england','france']},'Native effects must remain held'),
        ('native','activation',0,'Native effects must remain held'),
        ('artois','effective_after','marriage','Claim must retain its count-death'),
        ('artois','reversion_cases',list(REVERSIONS[:1]),'Claim must retain its count-death'),
        ('gisors','award','henry_ii','Arbitration scope differs'),
        ('gisors','exceptions',list(EXCEPTIONS[:2])+['berry_province'],'Arbitration scope differs'),
    )
    for group, field, value, message in alterations:
        changed = deepcopy(fixture)
        part = changed['native'] if group == 'native' else changed['claims'][group]
        part[field] = value
        refuses(lambda:terms(changed), message)

    baseline_case = {k:v for k,v in fixture['cases'][0].items() if k not in {'id','expect'}}
    refuses(lambda:decision(baseline_case | {'count_dead':1}), 'Invalid count-death evidence type')
    refuses(lambda:decision(baseline_case | {'faction':'france'}), 'Request contains unsupported fields')
    return len(inputs)+len(alterations)+2


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path.cwd())
    parser.add_argument('--references', type=Path, help='Check the exact consulted local source captures')
    args = parser.parse_args()
    try:
        raw = {path:(args.root/path).read_bytes() for path in INPUTS}
        verify_base(raw)
        fixture = json.loads(Path(__file__).with_name('FIXTURE.json').read_bytes())
        terms(fixture)
        run_cases(fixture)
        negatives = negative_checks(fixture, raw)
        documentary = 0
        if args.references:
            for source in fixture['authority'].values():
                capture = (args.references/source['file']).read_bytes()
                need(pin(capture) == {k:source[k] for k in ('bytes','sha256')}, 'Capture mismatch: '+source['file'])
                documentary += 1
        print(json.dumps({
            'base':BASE,'source_blobs':len(raw),'documentary_captures_checked':documentary,
            'synthetic_cases':len(fixture['cases']),'negative_controls':negatives,
            'native_effects':NULL_EFFECTS,
        },indent=2))
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1,str(exc)+'\n')


if __name__ == '__main__':
    main()
