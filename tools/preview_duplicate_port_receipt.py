"""Strict synthetic-only preview of a future same-run duplicate-port receipt.

Compares metadata with a separate supplied approval fixture; does not authenticate
approval, inspect evidence bodies, instrument an engine or qualify native work.
"""
from pathlib import Path
import argparse
import hashlib
import json
import re

BASE = '72db2b1d42fb2113d8364f89bd89389d7325e8aa'
TREE = '4a6d801637bd3961323cbef44b5e2d145d9fe51c'
ROUTES_DIGEST = '49aa448bf12a3a14fe781b51d9411d5f99800c60d643cd8c68c6421cf97613d7'
FRAME = 'USER_CROP_3400x1540_GAME_BOTTOM_LEFT'
ASSERTION = 'we already have a port position in this region'

class Refusal(ValueError): pass

def need(ok, why):
    if not ok: raise Refusal(why)

def fields(value, names, where):
    need(type(value) is dict and set(value) == set(names.split()), 'FIELDS: '+where)

def integer(value, minimum, maximum, where):
    need(type(value) is int and minimum <= value <= maximum, 'INTEGER: '+where)

def label(value, where):
    need(type(value) is str and 0 < len(value) <= 200 and value == value.strip(), 'LABEL: '+where)

def hexid(value, length, where):
    need(type(value) is str and re.fullmatch('[0-9a-f]{'+str(length)+'}', value) is not None, 'HEX_ID: '+where)

def body_pin(value, where, aggregate=False):
    fields(value, 'bytes sha256 files' if aggregate else 'bytes sha256', where)
    integer(value['bytes'], 1, 2**63-1, where+'.bytes')
    hexid(value['sha256'], 64, where+'.sha256')
    if aggregate: integer(value['files'], 1, 2**31-1, where+'.files')

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def digest(value): return hashlib.sha256(canonical(value)).hexdigest()

def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        need(key not in result, 'DUPLICATE_JSON_KEY: '+key)
        result[key] = value
    return result

def parse_json(text):
    def invalid_constant(value): raise Refusal('NONFINITE_JSON: '+value)
    try:
        return json.loads(text, object_pairs_hook=no_duplicate_keys, parse_constant=invalid_constant)
    except (json.JSONDecodeError, UnicodeError) as error:
        raise Refusal('INVALID_JSON') from error

def route_contract(value):
    need(digest(value) == ROUTES_DIGEST, 'ROUTE_CONTRACT_PIN_MISMATCH')
    need(value['review_base_commit'] == BASE and value['review_base_tree'] == TREE, 'ROUTE_EPOCH_MISMATCH')
    need(value['native_epoch'] == 'Alpha 0.6' and value['coordinate_frame'] == FRAME, 'ROUTE_FRAME_OR_NATIVE_EPOCH')
    need(len(value['routes']) == 13, 'ROUTE_COUNT')
    return value['routes']

def xy(value, where):
    need(type(value) is list and len(value) == 2, 'XY: '+where)
    integer(value[0], 0, 3399, where+'.x'); integer(value[1], 0, 1539, where+'.y')
    return tuple(value)

def unique_join(routes, host, existing, attempted):
    need(existing != attempted, 'SAME_EXISTING_AND_ATTEMPTED_COORDINATE')
    pair = {tuple(existing), tuple(attempted)}
    hits = [row for row in routes if row['foreign_region'] == host and
            {tuple(row['ambiguous_port_game_xy']), tuple(row['foreign_port_game_xy'])} == pair]
    need(len(hits) == 1, 'NONUNIQUE_ROUTE_MATCH' if len(hits) > 1 else 'UNMODELED_ROUTE_NO_MATCH')
    return hits[0]

def approval_context(approval, contract):
    fields(approval, 'schema synthetic preview_only approval_id run_id review_base source engine cache method', 'approval')
    need(approval['schema'] == 'dlva-port-receipt-approval-preview/1', 'APPROVAL_SCHEMA')
    need(approval['synthetic'] is True and approval['preview_only'] is True, 'ACTUAL_APPROVAL_DISABLED_IN_PREVIEW')
    label(approval['approval_id'], 'approval_id'); label(approval['run_id'], 'run_id')
    need(approval['review_base'] == {'commit':BASE, 'tree':TREE}, 'APPROVAL_REVIEW_BASE')
    source = approval['source']
    fields(source, 'commit tree native_epoch input_pins assembly', 'source identity')
    hexid(source['commit'], 40, 'source.commit'); hexid(source['tree'], 40, 'source.tree')
    need(source['native_epoch'] == contract['native_epoch'], 'NATIVE_EPOCH_MISMATCH')
    need(canonical(source['input_pins']) == canonical(contract['input_pins']), 'SOURCE_INPUT_PIN_MISMATCH')
    body_pin(source['assembly'], 'source.assembly', True)
    engine = approval['engine']
    fields(engine, 'executable version build architecture dependencies', 'engine identity')
    body_pin(engine['executable'], 'engine.executable'); body_pin(engine['dependencies'], 'engine.dependencies', True)
    label(engine['version'], 'engine.version'); label(engine['build'], 'engine.build')
    need(engine['architecture'] == 'x64', 'ENGINE_ARCHITECTURE')
    cache = approval['cache']
    fields(cache, 'branch before generated', 'cache identity')
    need(cache['branch'] == 'COLD_REBUILD', 'COLD_BRANCH_REQUIRED')
    need(cache['before'] == {'state':'ABSENT', 'identity':None}, 'COLD_PREIMAGE_REQUIRED')
    body_pin(cache['generated'], 'cache.generated')
    method = approval['method']
    fields(method, 'method_id documentation', 'method identity')
    label(method['method_id'], 'method_id'); body_pin(method['documentation'], 'method.documentation')

def preview(receipt, approval, contract):
    routes = route_contract(contract)
    approval_context(approval, contract)
    fields(receipt, 'schema synthetic preview_only approval_id approval_sha256 run_id source engine cache method log bindings event', 'receipt')
    need(receipt['schema'] == 'dlva-duplicate-port-receipt-preview/1', 'RECEIPT_SCHEMA')
    need(receipt['synthetic'] is True and receipt['preview_only'] is True, 'ACTUAL_RECEIPTS_DISABLED_IN_PREVIEW')
    need(receipt['approval_id'] == approval['approval_id'] and receipt['approval_sha256'] == digest(approval), 'APPROVAL_BINDING_MISMATCH')
    run = approval['run_id']
    need(receipt['run_id'] == run, 'MIXED_RUN_RECEIPT')
    for section in ('source', 'engine', 'method'):
        fields(receipt[section], 'run_id identity', section)
        need(receipt[section]['run_id'] == run, 'MIXED_RUN_'+section)
        need(canonical(receipt[section]['identity']) == canonical(approval[section]), 'APPROVED_IDENTITY_MISMATCH_'+section)
    cache = receipt['cache']
    fields(cache, 'run_id identity rebuild_line save_line load_line', 'cache evidence')
    need(cache['run_id'] == run, 'MIXED_RUN_CACHE')
    need(canonical(cache['identity']) == canonical(approval['cache']), 'APPROVED_CACHE_IDENTITY_MISMATCH')
    log = receipt['log']
    fields(log, 'run_id artifact_id identity line_count closed closure_line', 'log')
    need(log['run_id'] == run, 'MIXED_RUN_LOG'); label(log['artifact_id'], 'log.artifact_id')
    body_pin(log['identity'], 'log.identity')
    integer(log['line_count'], 1, 2**31-1, 'log.line_count'); need(log['closed'] is True, 'CLOSED_LOG_REQUIRED')
    def line(value, where): integer(value, 1, log['line_count'], where)
    line(log['closure_line'], 'closure_line')
    for key in ('rebuild_line','save_line','load_line'): line(cache[key], key)
    event = receipt['event']
    fields(event, 'run_id assertion host existing_port attempted_port coordinate_frame', 'event')
    need(event['run_id'] == run and event['coordinate_frame'] == FRAME, 'EVENT_RUN_OR_FRAME')
    assertion = event['assertion']
    fields(assertion, 'message phase line', 'assertion')
    need(assertion['message'] == ASSERTION and assertion['phase'] == 'WORLD_MAP::create_regions', 'DIFFERENT_ASSERTION_OR_PHASE')
    line(assertion['line'], 'assertion.line')
    need(cache['rebuild_line'] < assertion['line'] <= cache['save_line'] < cache['load_line'] < log['closure_line'], 'CACHE_EVENT_ORDER')
    host = event['host']
    fields(host, 'native_region engine_region_id', 'compiled host')
    label(host['native_region'], 'host.native_region'); integer(host['engine_region_id'], 0, 2**31-1, 'host.engine_region_id')
    bindings = receipt['bindings']
    need(type(bindings) is list and len(bindings) > 0, 'EXPLICIT_SAME_RUN_BINDING_REQUIRED')
    names = set(); ids = set(); bound = []
    for binding in bindings:
        fields(binding, 'run_id native_region engine_region_id line', 'binding')
        need(binding['run_id'] == run, 'MIXED_RUN_BINDING')
        label(binding['native_region'], 'binding.native_region'); integer(binding['engine_region_id'], 0, 2**31-1, 'binding.engine_region_id')
        line(binding['line'], 'binding.line')
        need(binding['line'] <= assertion['line'], 'LATE_HOST_BINDING')
        need(binding['native_region'] not in names and binding['engine_region_id'] not in ids, 'NONUNIQUE_NAME_ID_BINDING')
        names.add(binding['native_region']); ids.add(binding['engine_region_id'])
        if binding['native_region'] == host['native_region'] and binding['engine_region_id'] == host['engine_region_id']: bound.append(binding)
    need(len(bound) == 1, 'HOST_NAME_ID_BINDING_MISSING')
    coordinates = []
    for key in ('existing_port','attempted_port'):
        port = event[key]
        fields(port, 'run_id xy engine_region_id line', key)
        need(port['run_id'] == run, 'MIXED_RUN_'+key)
        integer(port['engine_region_id'], 0, 2**31-1, key+'.engine_region_id')
        need(port['engine_region_id'] == host['engine_region_id'], 'PORTS_NOT_BOUND_TO_SAME_COMPILED_HOST')
        line(port['line'], key+'.line'); need(port['line'] <= assertion['line'], 'LATE_PORT_OBSERVATION')
        coordinates.append(xy(port['xy'], key+'.xy'))
    need(event['existing_port']['line'] <= event['attempted_port']['line'], 'PORT_EVENT_ORDER')
    hit = unique_join(routes, host['native_region'], *coordinates)
    return {
        'status':'PASS_SYNTHETIC_SCHEMA_AND_UNIQUE_ROUTE_PREVIEW',
        'schema':'dlva-port-receipt-preview-result/1',
        'review_base_commit':BASE, 'review_base_tree':TREE,
        'native_epoch':contract['native_epoch'], 'run_id':run,
        'matched_route_id':hit['route_id'], 'compiled_host_declared_in_fixture':host,
        'existing_xy':list(coordinates[0]), 'attempted_xy':list(coordinates[1]),
        'source_identity_compared':approval['source'],
        'approval_authenticated':False, 'evidence_bodies_read':0,
        'actual_engine_host_rule_established':False, 'native_qualified':False,
        'native_operations':0, 'source_change_selected':False,
        'limitation':'Synthetic metadata consistency only; no actual approval, trace, cold-build, cache-consumption or native result is proved.',
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--receipt', required=True, type=Path)
    parser.add_argument('--approval', required=True, type=Path)
    parser.add_argument('--routes', required=True, type=Path)
    args = parser.parse_args()
    try:
        need(len({p.resolve() for p in (args.receipt,args.approval,args.routes)}) == 3, 'DISTINCT_INPUT_FILES_REQUIRED')
        values = [parse_json(p.read_text(encoding='utf-8')) for p in (args.receipt,args.approval,args.routes)]
        print(json.dumps(preview(*values), indent=2))
    except (Refusal, OSError, ValueError, TypeError) as error:
        print(json.dumps({'status':'REFUSED_PREVIEW','reason':str(error),'native_qualified':False}))
        return 2
    return 0

if __name__ == '__main__': raise SystemExit(main())
