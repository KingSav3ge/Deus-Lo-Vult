"""Offline receipt intake only. No transform, sound/parser execution, network or writes.

Root must independently review the contract and its typed spans. This checks byte
and receipt joins; it cannot authenticate a trace producer or infer engine grammar.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

BASE = {'commit':'72db2b1d42fb2113d8364f89bd89389d7325e8aa',
        'tree':'4a6d801637bd3961323cbef44b5e2d145d9fe51c'}
NATIVE_BINDING = '8e36d82b3a4da3d71e6ad51aafe259e51468e6246e4cae46eb71773b7af0ece5'
LOGICAL = 'data/export_descr_sounds_prebattle.txt'
RECORDED = {'bytes':397724,'sha256':'8c01bea7b3f3c7a3d265c08cc7b49f3bd5103325418ed0745a837aca5ec20f47'}
FILES = {'descriptor.txt':1048576,'closed.log':33554432,'excerpt.log':65536,
         'run.json':16384,'resolution.json':16384,'resolution.trace':4194304}
HEX64 = re.compile(r'[0-9a-f]{64}\Z')
HEX40 = re.compile(r'[0-9a-f]{40}\Z')
TOKEN = b'milan'

class Refused(ValueError):
    pass

def need(ok, reason):
    if not ok:
        raise Refused(reason)

def keys(value, expected, label):
    need(type(value) is dict and set(value) == set(expected), label+': field set')

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}

def check_pin(value):
    keys(value,('bytes','sha256'),'pin')
    need(type(value['bytes']) is int and value['bytes'] >= 0,'pin: byte count')
    need(type(value['sha256']) is str and HEX64.fullmatch(value['sha256']),'pin: hash')

def decode(raw):
    def pairs(items):
        out = {}
        for k,v in items:
            need(k not in out,'duplicate JSON key')
            out[k] = v
        return out
    def invalid(value):
        raise Refused('nonfinite JSON')
    try:
        return json.loads(raw.decode('utf-8'),object_pairs_hook=pairs,parse_constant=invalid)
    except (UnicodeError,json.JSONDecodeError) as error:
        raise Refused('invalid UTF-8 JSON') from error

def run_identity(value):
    keys(value,('id','source_commit','source_tree','runtime_binding','engine_sha256'),'run')
    need(type(value['id']) is str and re.fullmatch(r'[A-Za-z0-9_-]{1,100}',value['id']),'run: id')
    for n in ('source_commit','source_tree'):
        need(type(value[n]) is str and HEX40.fullmatch(value[n]),'run: source identity')
    for n in ('runtime_binding','engine_sha256'):
        need(type(value[n]) is str and HEX64.fullmatch(value[n]),'run: runtime/engine identity')

def span(raw, value, label):
    keys(value,('start','end'),'span')
    a,b = value['start'],value['end']
    need(type(a) is type(b) is int and 0 <= a < b <= len(raw),label+': range')
    return raw[a:b]

def contract_context(contract_raw, trusted_contract_sha256):
    """Check scope and expected pins before any evidence bodies are opened by CLI."""
    need(type(trusted_contract_sha256) is str and HEX64.fullmatch(trusted_contract_sha256),'contract: trusted hash required')
    need(len(contract_raw) <= 65536 and pin(contract_raw)['sha256'] == trusted_contract_sha256,'contract: hash/size mismatch')
    c = decode(contract_raw)
    keys(c,('schema','review_base','native_binding','evidence_kind','run','logical_path','files','selector','excerpt','trace_span'),'contract')
    need(c['schema'] == 'dlva.prebattle.intake-contract/1','contract schema')
    need(c['review_base'] == BASE and c['native_binding'] == NATIVE_BINDING,'stale/mixed review base')
    need(c['evidence_kind'] in ('SYNTHETIC_CONTROL','CLOSED_RUN'),'evidence kind')
    run_identity(c['run'])
    need(c['logical_path'] == LOGICAL,'wrong descriptor')
    keys(c['files'],FILES,'contract files')
    for value in c['files'].values():
        check_pin(value)
    if c['evidence_kind'] == 'CLOSED_RUN':
        need(c['files']['descriptor.txt'] == RECORDED,'unreviewed descriptor provider identity')
    return c

def intake(bundle, contract_raw, trusted_contract_sha256):
    """Pure bytes API. A passing join is neither trusted-origin proof nor admission."""
    c = contract_context(contract_raw,trusted_contract_sha256)
    need(type(bundle) is dict and set(bundle) == set(FILES),'bundle membership')
    for n,limit in FILES.items():
        check_pin(c['files'][n])
        need(type(bundle[n]) is bytes and 0 < len(bundle[n]) <= limit,'body type/size: '+n)
        need(pin(bundle[n]) == c['files'][n],'body pin mismatch: '+n)
        need(not bundle[n].startswith(b'version https://git-lfs.github.com/spec/v1'),'LFS pointer: '+n)
    keys(c['selector'],('role','review_basis','span'),'selector')
    need(c['selector']['role'] == 'faction_selector' and c['selector']['review_basis'] == 'ROOT_REVIEWED_ACTUAL_GRAMMAR','unreviewed selector role')
    descriptor = bundle['descriptor.txt']
    need(span(descriptor,c['selector']['span'],'selector') == TOKEN,'selector token')
    a,b = c['selector']['span']['start'],c['selector']['span']['end']
    token_chars = b'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_'
    need((a == 0 or descriptor[a-1] not in token_chars) and (b == len(descriptor) or descriptor[b] not in token_chars),'partial selector token')
    # Grammar meaning is external Root review; this byte guard refuses obvious comments.
    line = descriptor[descriptor.rfind(b'\n',0,a)+1:a].lstrip()
    need(not line.startswith((b';',b'#',b'//')) and b';' not in line,'comment selector')
    keys(c['excerpt'],('full_log_offset','first_line','fault_token_span'),'excerpt')
    full,excerpt = bundle['closed.log'],bundle['excerpt.log']
    offset,first_line = c['excerpt']['full_log_offset'],c['excerpt']['first_line']
    need(type(offset) is int and 0 <= offset <= len(full)-len(excerpt),'excerpt offset')
    need(full[offset:offset+len(excerpt)] == excerpt,'excerpt not exact full-log range')
    need(offset == 0 or full[offset-1:offset] == b'\n','excerpt line boundary')
    need(excerpt.endswith(b'\n'),'incomplete excerpt line')
    need(type(first_line) is int and first_line == full[:offset].count(b'\n')+1,'excerpt line number')
    need(span(excerpt,c['excerpt']['fault_token_span'],'fault token') == TOKEN,'fault token mismatch')
    need(b'export_descr_sounds_prebattle.txt' in excerpt,'faulting descriptor not named')
    run = decode(bundle['run.json'])
    keys(run,('schema','run','closed','full_log','resolution','trace'),'closed run receipt')
    need(run['schema'] == 'dlva.prebattle.closed-run/1' and run['closed'] is True,'run is not closed')
    need(run['run'] == c['run'],'mixed run receipt')
    for field,name in [('full_log','closed.log'),('resolution','resolution.json'),('trace','resolution.trace')]:
        need(run[field] == c['files'][name],'run receipt pin: '+field)
    resolution = decode(bundle['resolution.json'])
    keys(resolution,('schema','run','logical_path','provider','effective_read','evidence_mode','trace_span'),'resolution')
    need(resolution['schema'] == 'dlva.prebattle.resolution/1','resolution schema')
    need(resolution['run'] == c['run'],'mixed resolution run/build/engine')
    need(resolution['logical_path'] == LOGICAL and resolution['effective_read'] is True,'unselected/unobserved resolution')
    need(resolution['evidence_mode'] == 'ROOT_REVIEWED_READ_TRACE','declaration is not read evidence')
    keys(resolution['provider'],('kind','locator','member','body_pin'),'provider')
    p = resolution['provider']
    need(p['kind'] in ('loose','packed_member'),'provider kind')
    need(type(p['locator']) is str and 0 < len(p['locator']) <= 4096 and '\x00' not in p['locator'],'provider locator')
    # Locator is evidence text only; it is never opened, followed or inferred from a path pattern.
    if p['kind'] == 'loose':
        need(p['member'] is None,'loose provider has packed member')
    else:
        need(p['member'] == LOGICAL,'packed member identity')
    need(p['body_pin'] == c['files']['descriptor.txt'],'resolved body pin differs')
    need(resolution['trace_span'] == c['trace_span'],'resolution trace range differs')
    observed = span(bundle['resolution.trace'],c['trace_span'],'trace')
    need(p['locator'].encode('utf-8') in observed,'locator not present in reviewed trace span')
    if p['kind'] == 'packed_member':
        need(p['member'].encode('utf-8') in observed,'packed member absent from trace span')
    synthetic = c['evidence_kind'] == 'SYNTHETIC_CONTROL'
    current = (c['run']['source_commit'],c['run']['source_tree']) == (BASE['commit'],BASE['tree'])
    return {'schema':'dlva.prebattle.intake-result/1',
            'status':'SYNTHETIC_CONTROL_PASS_NOT_ATTRIBUTION' if synthetic else 'PINNED_RECEIPT_JOIN_PASS_NOT_RUNTIME_OR_PATCH_ADMISSION',
            'review_base':BASE,'evidence_kind':c['evidence_kind'],'contract_sha256':trusted_contract_sha256,
            'run_source_scope':'SYNTHETIC_ONLY' if synthetic else 'SAME_AS_REVIEW_BASE' if current else 'HISTORICAL_RUN_NOT_CURRENT_PROVIDER',
            'logical_path':LOGICAL,'provider_kind':p['kind'],'files_joined':6,
            'runtime_consumption_independently_verified':False,'producer_trust_established_by_fixture':False,
            'engine_grammar_validated_by_fixture':False,'replacement_selected':False,'native_qualified':False}

def read_small(path, limit):
    need(not path.is_symlink() and path.is_file(),'missing/linked evidence file')
    need(path.stat().st_size <= limit,'evidence file too large')
    raw = path.read_bytes()
    need(len(raw) <= limit,'evidence changed size')
    return raw

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--evidence',required=True)
    parser.add_argument('--contract',required=True)
    parser.add_argument('--contract-sha256',required=True)
    args = parser.parse_args(argv)
    try:
        root = Path(args.evidence)
        need(not root.is_symlink() and root.is_dir(),'evidence root missing/linked')
        need(all(not x.is_symlink() for x in [root,*root.parents]),'linked evidence ancestry')
        need({p.name for p in root.iterdir()} == set(FILES),'extra/missing evidence files')
        contract = Path(args.contract)
        need(all(not x.is_symlink() for x in [contract,*contract.parents]),'linked contract ancestry')
        raw = read_small(contract,65536)
        contract_context(raw,args.contract_sha256)
        bundle = {name:read_small(root/name,limit) for name,limit in FILES.items()}
        print(json.dumps(intake(bundle,raw,args.contract_sha256),sort_keys=True))
        return 0
    except (Refused,OSError,TypeError,KeyError,UnicodeError) as error:
        print(json.dumps({'status':'REFUSED','reason':str(error),'native_qualified':False,'replacement_selected':False},sort_keys=True))
        return 2

if __name__ == '__main__':
    sys.exit(main())
