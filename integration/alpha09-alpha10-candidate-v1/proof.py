"""Read-only offline Wasteland byte/expected-map proof; no deployment API."""
import argparse
import hashlib
import json
from pathlib import Path

CONTRACT_SHA = 'f16993aded707146b0bf4ad7992e4d5c1c4f38ec0af0d54e3a024761c9cdc3db'
ATOM = '{Wasteland}Wasteland\n'.encode('utf-16-le')
TARGETS = {
    'data/text/imperial_campaign_regions_and_settlement_names.txt': (
        (488708, '73acc459a574a790c1495e9a11230dedbad598c76b9c20bcb6efc6ba1aa018bd'),
        (488750, '041722ba2f5180ff623d2aa45241bfaddc43f3073bfc8f414d0990356dfbae37')),
    'data/text/english/imperial_campaign_regions_and_settlement_names.txt': (
        (488120, 'f4129d4b8a0b01ab1cac2ee5b4e3be327e794ac3241e5e99b9bac33cb6faec0e'),
        (488162, '337ee8d41b944c7f2d7d692107545eb3c22705db0ce3f74a467415f98e253080')),
}
MAPS = {
    'derived': ((19070, 6031240694, '4b57ca481ec45d143a3f7904b96541f621c60ce1acb4ff1863ddbb54e6603aaa'),
                (19070, 6031240778, 'cf81d72ae698a8366137dbac8aae9b3481eb37490f2c16b0d2b02a80e2f6f6a9')),
    'full': ((19074, 6031275882, '01e2b1f50a9a25ae4342364af06f4818b95738094bd68dc57681352b04d84fe3'),
             (19074, 6031275966, '0095efbfb96f57ba7540403ae7117775009fb3be811a1a85e827eed58f3ab64d')),
}


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def body_pin(pair):
    return dict(zip(('bytes', 'sha256'), pair))


def binding(rows):
    need(type(rows) is dict and all(type(n) is str and type(p) is dict and
         set(p) == {'bytes', 'sha256'} and type(p['bytes']) is int and p['bytes'] >= 0 and
         type(p['sha256']) is str and len(p['sha256']) == 64 and
         all(c in '0123456789abcdef' for c in p['sha256']) for n, p in rows.items()), 'Complete file-map rows required')
    raw = json.dumps(rows, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()
    return len(rows), sum(p['bytes'] for p in rows.values()), hashlib.sha256(raw).hexdigest()


def transform_pair(bodies, inverse=False):
    need(type(inverse) is bool and type(bodies) is dict and set(bodies) == set(TARGETS), 'Exact two paths and direction required')
    out = {}
    for name, pair in TARGETS.items():
        raw = bodies[name]
        need(type(raw) is bytes and pin(raw) == body_pin(pair[int(inverse)]), 'Wrong exact preimage: ' + name)
        if inverse:
            need(raw.endswith(ATOM), 'Exact suffix absent')
            raw = raw[:-len(ATOM)]
        else:
            raw += ATOM
        need(pin(raw) == body_pin(pair[1-int(inverse)]), 'Postimage mismatch')
        out[name] = raw
    return out


def project_manifest(rows, kind, inverse=False):
    need(kind in MAPS and type(inverse) is bool, 'Exact manifest class and direction required')
    need(binding(rows) == MAPS[kind][int(inverse)], 'Expected complete manifest binding differs')
    out = {n: p.copy() for n, p in rows.items()}
    for name, pair in TARGETS.items():
        need(rows.get(name) == body_pin(pair[int(inverse)]), 'Manifest target preimage differs')
        out[name] = body_pin(pair[1-int(inverse)])
    need(binding(out) == MAPS[kind][1-int(inverse)], 'Expected manifest postimage differs')
    return out


def contract(raw):
    need(hashlib.sha256(raw).hexdigest() == CONTRACT_SHA, 'Unreviewed contract; do not repin')
    return json.loads(raw)


def verify_source(root):
    """Reads pinned repository source only; never opens a game/installed root."""
    root = Path(root)
    c = contract(Path(__file__).with_name('CONTRACT.json').read_bytes())
    controls = {}
    for name, expected in c['controls'].items():
        raw = (root / name).read_bytes()
        need(pin(raw) == expected, 'Source control drift: ' + name)
        if name.endswith('.json'):
            controls[name] = json.loads(raw)
    metadata = json.loads((root / 'CURRENT-SOURCE-BASELINE.json').read_bytes())
    native = json.dumps(metadata['active_authoring_data'], sort_keys=True, separators=(',', ':')).encode()
    need(hashlib.sha256(native).hexdigest() == c['native_metadata_binding'], 'Native epoch changed')
    component = controls['references/alpha06/WASTELAND-DISTINCT-PROVIDERS-V2.json']
    need([r['runtime_target'] for r in component['targets']] == list(TARGETS), 'Two-provider association differs')
    after = {name: (root / 'authoring/current-source36' / name).read_bytes() for name in TARGETS}
    before = transform_pair(after, True)
    need(transform_pair(before) == after, 'Byte roundtrip differs')
    for row in component['targets']:
        name = row['runtime_target']
        need((root / row['source_witness_only']).read_bytes() == before[name], 'Original source witness differs')
    return {'schema': 'dlva-alpha09-alpha10-offline-source-proof/1',
            'status': 'PASS_EXACT_TWO_FILE_PATCH_AND_INVERSE_ONLY', 'review_base': c['review_base'],
            'control_pins_checked': len(c['controls']), 'targets': 2, 'net_bytes': 84,
            'before': {n: pin(b) for n, b in before.items()}, 'after': {n: pin(b) for n, b in after.items()},
            'physical_installed_readback': 'NOT_RUN', 'deployment_method_qualified': False,
            'native_stages': 'ALL_NOT_RUN', 'execution_authorized': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-root', type=Path, required=True)
    args = parser.parse_args()
    try:
        result = verify_source(args.source_root)
    except (ValueError, OSError, KeyError, TypeError) as error:
        print(json.dumps({'status': 'REFUSED_OFFLINE_PROOF', 'reason': str(error), 'execution_authorized': False}))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
