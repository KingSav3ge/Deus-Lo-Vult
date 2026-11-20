"""Exact read-only England description dry run against the admitted Alpha 1.2 Git base."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import runpy
import subprocess

BASE = '3db56112a1b73793b1227be3d54a77dff6c9a70d'
TREE = '2c992f72a8ad748f32cfd91737cb082cb290bd42'
KEY = 'IMPERIAL_CAMPAIGN_ENGLAND_DESCR'
TARGETS = ('data/text/campaign_descriptions.txt', 'data/text/english/campaign_descriptions.txt')
AUTHORING = 'authoring/current-source36/'
BEFORE = {'bytes': 170626, 'sha256': 'fe5b3075b65378f7fde376e917390f9b09e30a1548a315743bf8d0046d166719'}
AFTER = {'bytes': 170600, 'sha256': '05449f384b250d734ecf6aeb2eb3323e1bc9052f972e459af7dd0b306e49048a'}
OLD = 'The crown must keep its crossings secure and its resources available for the frontier that matters most.'
NEW = 'Keep your crossings secure and your resources available for the frontier that matters most.'
DRAFT = 'campaigns/writing/1180-first-batch.json'
DRAFT_SHA = '0fa8718d42de802c334c618b6a5ee42f8dd874feffaf63d51303a59a2bf46af6'
PROVIDERS = 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'
PROVIDERS_SHA = '7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'
SOURCE70_MAP_SHA = 'a9935323a0d97396ac4bc80b52e79c79a6a8ff057af5035ad8a9e4d0cc5a60fb'
ALPHA10_MAP = (19074, 6031275966, '0095efbfb96f57ba7540403ae7117775009fb3be811a1a85e827eed58f3ab64d')
PREVIEW_MAP = (19074, 6031275914, 'c779162c0bec7ca50e681ea6e335da30b60feee8ccdd2aaf88e1406721f4d97e')
WASTELAND_PROOF = 'integration/alpha09-alpha10-candidate-v1/proof.py'
WASTELAND_PROOF_SHA = '101f698139d0e14527027d1cb0e6e02fa1c50d2c5c740c716221fa6b42e628b9'
RECORD = re.compile(r'^\{'+KEY+r'\}([^\r\n]*)', re.M)


def need(valid, reason):
    if not valid:
        raise ValueError(reason)


def pin(body):
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


def sentence_span(raw, sentence):
    need(raw.startswith(b'\xff\xfe'), 'UTF-16LE BOM required')
    text = raw[2:].decode('utf-16-le')
    records = list(RECORD.finditer(text))
    need(len(records) == 1, 'Expected one England description key')
    record = records[0]
    value = record[1]
    need(value.startswith('In the summer of 1180, Henry II'), 'Opening witness differs')
    need(value.count(sentence) == 1, 'Expected exactly one sentence in the England row')
    start = record.start(1) + value.index(sentence)
    return 2 + len(text[:start].encode('utf-16-le'))


def transform(mirrors, inverse=False):
    need(type(inverse) is bool and set(mirrors) == set(TARGETS), 'Exact pair and direction required')
    initial, final = (AFTER, BEFORE) if inverse else (BEFORE, AFTER)
    old, new = (NEW, OLD) if inverse else (OLD, NEW)
    old_bytes, new_bytes = (item.encode('utf-16-le') for item in (old, new))
    need(all(pin(body) == initial for body in mirrors.values()), 'Pair preimage drift or mixed state')
    result = {}
    for path in TARGETS:
        raw = mirrors[path]
        start = sentence_span(raw, old)
        stop = start + len(old_bytes)
        need(start == 7776 and raw[start:stop] == old_bytes, 'Changed exact sentence span')
        changed = raw[:start] + new_bytes + raw[stop:]
        need(pin(changed) == final and sentence_span(changed, new) == start, 'Unexpected postimage')
        result[path] = changed
    return result


def git(root, *args):
    return subprocess.check_output(['git', '-C', str(root), *args])


def source_bytes(root, path):
    return git(root, 'cat-file', 'blob', f'{BASE}:{path}')


def prove_source(root):
    need(git(root, 'rev-parse', BASE+'^{tree}').decode().strip() == TREE, 'Wrong base tree')
    prose_raw = source_bytes(root, DRAFT)
    need(pin(prose_raw)['sha256'] == DRAFT_SHA, 'Writing packet pin differs')
    rows = [row for row in json.loads(prose_raw)['descriptions']
            if row['localization_key'] == KEY and row['actor_id'] == 'england']
    need(len(rows) == 1 and rows[0]['body'].count(NEW) == 1, 'Exact staged sentence absent')
    provider_raw = source_bytes(root, PROVIDERS)
    need(pin(provider_raw)['sha256'] == PROVIDERS_SHA, 'Provider map pin differs')
    routes = {row['runtime_target_path']: row for row in json.loads(provider_raw)['targets']}
    need(len(routes) == 40, 'Provider count differs')
    for path in TARGETS:
        row = routes[path]
        need(row['canonical_authoring_path'] == AUTHORING+path and row['after'] == BEFORE
             and row['operation'] == 'replace', 'Selected description provider differs')
    before = {path: source_bytes(root, AUTHORING+path) for path in TARGETS}
    after = transform(before)
    need(transform(after, inverse=True) == before, 'Exact inverse failed')
    return {'status': 'PASS_HELD_DRY_RUN_ONLY', 'base': BASE, 'tree': TREE, 'key': KEY,
            'targets': {path: {'before': pin(before[path]), 'after': pin(after[path])} for path in TARGETS},
            'sentence_offset_bytes': 7776, 'byte_exact_inverse': True,
            'physical_target_rows': 'NOT_REMEASURED', 'native': 'NOT_RUN', 'execution_authorized': False}


def verify_projection(root, source70_raw):
    need(pin(source70_raw)['sha256'] == SOURCE70_MAP_SHA, 'Wrong historical expected map')
    proof_raw = source_bytes(root, WASTELAND_PROOF)
    need(pin(proof_raw)['sha256'] == WASTELAND_PROOF_SHA, 'Alpha 1.0 projection proof pin differs')
    proof_path = Path(root)/WASTELAND_PROOF
    need(proof_path.read_bytes() == proof_raw, 'Physical projection proof differs')
    proof = runpy.run_path(str(proof_path))
    historical = json.loads(source70_raw)
    need(historical['physical_image_verified'] is False, 'Unexpected historical manifest role')
    base_map = proof['project_manifest'](historical['files'], 'full')
    need(proof['binding'](base_map) == ALPHA10_MAP, 'Alpha 1.0 projection differs')
    need(all(base_map[path] == BEFORE for path in TARGETS), 'Expected description preimage differs')
    candidate = base_map | {path: AFTER for path in TARGETS}
    need(proof['binding'](candidate) == PREVIEW_MAP, 'Preview projection differs')
    need(candidate | {path: BEFORE for path in TARGETS} == base_map, 'Projection inverse differs')
    return {'role': 'authored_expected_maps', 'alpha10': ALPHA10_MAP,
            'preview': PREVIEW_MAP, 'byte_exact_inverse': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    parser.add_argument('--expected-map', type=Path, help='Exact retained Source70 projection JSON')
    args = parser.parse_args()
    try:
        result = prove_source(args.source_root)
        if args.expected_map:
            with args.expected_map.open('rb') as stream:
                raw = stream.read(3475941)
            result['projection'] = verify_projection(args.source_root, raw)
    except (ValueError, OSError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(2, 'HOLD: '+str(error)+'\n')
    print(json.dumps(result, sort_keys=True))


if __name__ == '__main__':
    main()
