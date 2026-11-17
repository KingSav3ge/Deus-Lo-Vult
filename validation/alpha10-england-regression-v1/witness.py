"""Read-only England witness for the exact two-table Alpha 1.0 proposal."""
import argparse
import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

CONTRACT_SHA = 'fdbd1387b092aad3db5703502190b6ada4d2e063f39f1279231371a7c8db8b73'
ENGLAND = 'validation/alpha06-england-opening-v1/'
PROOF = 'integration/alpha09-alpha10-candidate-v1/'


def need(ok, reason):
    if not ok: raise ValueError(reason)


def pin(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def load_contract(raw):
    need(hashlib.sha256(raw).hexdigest() == CONTRACT_SHA, 'Unreviewed witness contract')
    return json.loads(raw)


def module(root, path, name):
    spec = importlib.util.spec_from_file_location(name, root / path)
    loaded = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(loaded)
    return loaded


def comparable_before(authored, runtime_preimages):
    need(len(authored) == 412 and len(runtime_preimages) == 2 and
         not set(authored).intersection(runtime_preimages), 'Baseline provenance/cardinality differs')
    return dict(authored, **runtime_preimages)


def changed_native(before, after, targets):
    need(set(before) == set(after) and len(after) == 414, 'Native membership/cardinality changed')
    changed = sorted(k for k in before if before[k] != after[k])
    need(set(changed) == set(targets) and len(changed) == 2, 'Non-Wasteland native selection')
    return changed


def successor_metadata(raw, historical, expected, base, tree):
    """Exact reviewed successor envelope; never repin the historical input."""
    need(pin(historical) == expected, 'Historical metadata body pin differs')
    before = json.loads(historical)
    wanted = dict(before)
    wanted['review_iteration'] = {
        'schema': 'dlva-source-review-iteration/4', 'label': 'Alpha 1.0 candidate',
        'base': base, 'base_tree': tree, 'index': 'CURRENT-REVIEW-ITERATION.json',
        'source_only': True, 'selected_native_epoch': 'Alpha 0.6'}
    need(raw == (json.dumps(wanted, sort_keys=True, indent=2)+'\n').encode(),
         'Only the exact Alpha10 review dispatch may differ')


def input_matches(root, name, expected, contract):
    raw = (root/name).read_bytes()
    if pin(raw) == expected:
        return
    need(name == 'CURRENT-SOURCE-BASELINE.json', 'Selected input drift: '+name)
    env = __import__('os').environ.copy()
    env.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
    def git(*args):
        r = subprocess.run(['git','--no-optional-locks','-C',str(root),*args],
                           env=env,capture_output=True)
        need(r.returncode == 0, 'Exact historical metadata object unavailable')
        return r.stdout
    base, tree = contract['base_commit'], contract['base_tree']
    need(git('rev-parse',base+'^{tree}').decode().strip() == tree,
         'Exact historical metadata tree differs')
    successor_metadata(raw,git('show',base+':'+name),expected,base,tree)


def verify(root):
    root = Path(root)
    c = load_contract(Path(__file__).with_name('CONTRACT.json').read_bytes())
    for name, expected in c['inputs'].items():
        input_matches(root, name, expected, c)
    proof = module(root, PROOF+'proof.py', 'reviewed_wasteland_proof')
    delta = proof.verify_source(root)
    before = json.loads((root/'references/alpha06/ALPHA05-NATIVE-PINS.json').read_bytes())['files']
    after = json.loads((root/'CURRENT-SOURCE-BASELINE.json').read_bytes())['active_authoring_data']
    authored_before_count = len(before)
    before = comparable_before(before, delta['before'])
    changed = changed_native(before, after, proof.TARGETS)
    for target in changed:
        need(before[target] == delta['before'][target] and after[target] == delta['after'][target], 'Native delta pin differs')
    fixture = module(root, ENGLAND+'england_fixture.py', 'reviewed_england_fixture')
    england = fixture.run(root)
    need(england['status'] == 'PASS_OFFLINE_FIXTURE_ONLY', 'England fixture not passed')
    roster = json.loads((root/ENGLAND/'ENGLAND-SOURCE70-FIXTURE.json').read_bytes())
    need(roster['native_calendar'] == {'start_date':'1180 summer','timescale':'0.50'}, 'Opening epoch differs')
    need(len(roster['holdings']) == 21 and len(roster['actors']) == 21 and roster['totals']['companies'] == 29, 'Roster count differs')
    # The complete England fixture comparison checks ordering, headers, units,
    # coordinates, ownership joins, treasury, wages and per-record body pins.
    routes = json.loads((root/'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json').read_bytes())['targets']
    need(len(routes) == 40 and len({r['runtime_target_path'] for r in routes}) == 40, 'Provider route cardinality')
    need(not any(r['canonical_authoring_path'].startswith(('preview/','validation/')) for r in routes), 'Preview selected as runtime provider')
    london = next(a for a in roster['actors'] if a['holding_id'] == 25)
    return {'schema':'dlva-alpha10-england-witness-result/1','status':'PASS_OFFLINE_EXPECTATION_ONLY',
            'source_base':{'commit':c['base_commit'],'tree':c['base_tree']},
            'input_bodies_verified':len(c['inputs']),'native_metadata_rows_compared':414,
            'authored_baseline_rows':authored_before_count,'runtime_preimage_rows_added_for_comparison':2,
            'runtime_new_files':0,
            'native_bodies_exhaustively_read':False,'only_native_delta':changed,'net_bytes':84,
            'provider_routes_checked':40,'expected_start':c['expected_start'],
            'england_section_pin':roster['england_section_pin'],'treasury':roster['treasury'],
            'holdings':21,'actors':21,'company_counts':roster['company_counts'],'totals':roster['totals'],
            'london_source_witness':{'holding_id':25,'region':london['region'],'xy':london['xy'],
                'actor_header':london['header'],'units':london['units']},
            'unselected':['April14 calendar','April Jerusalem prose','junior Henry household','Novgorod events'],
            'native_stages':'ALL_NOT_RUN','execute':False,
            'limitations':'Source expectations only; no installed/provider precedence/display/turn/size multiplier/save qualification.'}


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True)
    try: print(json.dumps(verify(p.parse_args().source_root),sort_keys=True,indent=2))
    except (ValueError,OSError,KeyError,TypeError) as e: p.exit(2,'REFUSED_OFFLINE_WITNESS: '+str(e)+'\n')
