"""Explicit source epoch boundary; source bindings do not grant native admission."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re

SCHEMA = 'dlva-native-authoring-binding/1'
CATALOGUE = {'repository_path': 'config/faction-native-standard-v2.json', 'bytes': 109243,
             'sha256': '20266ba0b8e97a9864c4020db0fa783cb3490bac76a46bc40b97ee215eea438e'}
DESCRIPTOR = {'repository_path': 'data/descr_sm_factions.txt', 'bytes': 82477,
              'sha256': 'ec79fabea38afd9f8c1856bb2e128a6f1c8bd237033354c1ba461d31703b1ec5'}
ALIAS_PIN = {'bytes': 976536, 'sha256': '4f2bf52bc3efcb5b49881dd7cfbcc079cee3c6f308f5af63547ddd421ecec964'}
BEFORE, AFTER = 'donor_1180_v1', 'standard_1180_v2'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_json(raw):
    def pairs(rows):
        out = {}
        for key, value in rows:
            require(key not in out, 'Duplicate authoring catalogue JSON key')
            out[key] = value
        return out
    return json.loads(raw.decode('utf-8-sig'), object_pairs_hook=pairs)


def pin(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def read_pin(repo, contract):
    root = Path(repo).resolve()
    path = root / contract['repository_path']
    require(path.resolve().is_relative_to(root) and not path.is_symlink(), 'Authoring pin path escapes receiver')
    raw = path.read_bytes()
    require(pin(raw) == {k: contract[k] for k in ('bytes', 'sha256')},
            'Explicit native epoch receiver/catalogue pin differs: ' + contract['repository_path'])
    return raw


def id_api():
    spec = importlib.util.spec_from_file_location('dlva_validated_native_ids', Path(__file__).with_name('faction_ids_v2.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def require_legacy_receiver(repo):
    """Legacy authoring is valid only while native descriptor identities stay old."""
    root = Path(repo)
    descriptor = root / DESCRIPTOR['repository_path']
    if not descriptor.exists():
        return  # Existing bounded legacy fixtures do not assert native parity.
    alias_path = root / 'config/faction-id-aliases-v1.json'
    if alias_path.exists():
        raw = alias_path.read_bytes()
        require(pin(raw) == ALIAS_PIN, 'Legacy alias source pin differs')
        expected = [r['native_slot_key'] for r in unique_json(raw)['factions']]
    else:
        catalogue = unique_json(read_pin(root, CATALOGUE))
        id_api().validate_catalogue(catalogue)
        expected = [r['legacy_native_id'] for r in catalogue['factions']]
    actual = [v.decode() for v in re.findall(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)', descriptor.read_bytes())]
    require(actual == expected, 'Legacy authoring cannot read a migrated or mixed native receiver; explicit v3 binding required')


def binding(input_epoch):
    require(input_epoch in (BEFORE, AFTER), 'Explicit input epoch required')
    return {'schema': SCHEMA, 'input_epoch': input_epoch, 'output_epoch': AFTER,
            'catalogue': dict(CATALOGUE), 'receiver': {'epoch': AFTER, 'descriptor': dict(DESCRIPTOR)}}


def bind(value, repo, *, descriptor_root=None):
    require(type(value) is dict and set(value) == {'schema', 'input_epoch', 'output_epoch', 'catalogue', 'receiver'},
            'Exact native authoring binding fields required')
    require(type(value['input_epoch']) is str and value['input_epoch'] in (BEFORE, AFTER) and
            value['schema'] == SCHEMA and value['output_epoch'] == AFTER, 'Explicit known identity epochs required')
    require(value['catalogue'] == CATALOGUE and type(value['catalogue'].get('bytes')) is int,
            'Native authoring catalogue authority differs')
    expected_receiver = {'epoch': AFTER, 'descriptor': DESCRIPTOR}
    require(value['receiver'] == expected_receiver and type(value['receiver']['descriptor'].get('bytes')) is int,
            'Native authoring receiver authority differs')
    catalogue = unique_json(read_pin(repo, CATALOGUE))
    api = id_api()
    api.validate_catalogue(catalogue)
    descriptor = read_pin(repo if descriptor_root is None else descriptor_root, DESCRIPTOR)
    keys = [v.decode() for v in re.findall(rb'(?m)^faction[ \t]+([a-z][a-z0-9_]*)', descriptor)]
    require(keys == [r['native_id'] for r in catalogue['factions']], 'Receiver slot order/epoch differs')
    return catalogue


def native_authoring_ids(values, value, repo, *, descriptor_root=None):
    catalogue = bind(value, repo, descriptor_root=descriptor_root)
    require(type(values) is list and values and all(type(v) is str for v in values), 'Nonempty exact native identity list required')
    require(len(values) == len(set(values)), 'Duplicate authoring faction ID')
    api = id_api()
    result = [api.native_id(v, catalogue, input_epoch=value['input_epoch']) for v in values]
    require(len(result) == len(set(result)), 'Duplicate resolved native identity')
    return result
