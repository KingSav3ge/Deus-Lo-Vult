"""Build the single pinned London identity source overlay; never an installation."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import stat
import sys
import types

PROFILE = 'profiles/1180-basic650-towns2-london-henry-source'
PARENT = 'profiles/1180-basic650-towns2-source'
TARGET = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
IDENTITY = '1180-basic650-towns2-london-henry-identity-v1'
PROFILE_PIN = {'bytes': 8000, 'sha256': '72999d6393693cd63566c4c9069fec2a916b269d176fc1ae4637c0de4652d2f0'}
MERGER_PIN = {'bytes': 17659, 'sha256': '8a9fcd91a55a0abcde33881f6c813a6e37d679d3cbf367e959c3245149628716'}
OLD = b'character\tAlan, named character, male, leader, age 35, x 2330, y 1127\n'
NEW = b'character\tHenry of_Normandy, named character, male, leader, age 47, x 2330, y 1127\n'
RECEIPT = 'LONDON-IDENTITY-SOURCE-RECEIPT.json'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fingerprint(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def plain_read(path):
    path = Path(path).absolute()
    for item in (path, *path.parents):
        if item.exists() or item.is_symlink():
            info = item.lstat()
            require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, 'st_file_attributes', 0) & 0x400),
                    'Symlink/reparse source is not admitted: ' + str(item))
    require(path.is_file(), 'Required source file is absent: ' + str(path))
    raw = path.read_bytes()
    require(not raw.removeprefix(b'\xef\xbb\xbf').startswith(b'version https://git-lfs.github.com/spec/v1'),
            'LFS pointer is not source payload')
    return raw


def prepare(root):
    """Read only the fixed source profile, exact parent, policy and merger."""
    root = Path(root).absolute()
    held = {}

    def read(relative, pin):
        path = root / relative
        raw = plain_read(path)
        require(fingerprint(raw) == pin, 'Pinned source differs: ' + relative)
        held[relative] = raw
        return raw

    raw = read('tools/merge_1180_beta_components.py', MERGER_PIN)
    merger = types.ModuleType('pinned_london_identity_merger')
    merger.__file__ = str(root / 'tools/merge_1180_beta_components.py')
    exec(compile(raw, merger.__file__, 'exec'), merger.__dict__)
    profile_raw = read(PROFILE + '/SOURCE-PROFILE.json', PROFILE_PIN)
    profile = merger.parse_json(profile_raw)
    require(profile['schema'] == 'dlva-london-identity-source-profile/1' and
            profile['id'] == IDENTITY and profile['parent_profile'] == PARENT and
            profile['native_target'] == TARGET, 'Profile identity differs')
    for name, pin in profile['parent_source_files'].items():
        merger.relative_path(name)
        read(PARENT + '/' + name, pin)
    for name, pin in profile['files'].items():
        merger.relative_path(name)
        read(PROFILE + '/' + name, pin)
    authority = profile['commander_requirement_authority']
    read(authority['repository_path'], {k: authority[k] for k in ('bytes', 'sha256')})
    review = profile['actor_name_consumer_review']
    read(review['repository_path'], {k: review[k] for k in ('bytes', 'sha256')})

    selection_path = root / PROFILE / 'SELECTION.json'
    _, components, manifests = merger.load_components(selection_path, profile['selection']['sha256'])
    require(len(components) == 1, 'One identity component required')
    component = components[0][0]
    require(component['id'] == IDENTITY and len(component['targets']) == 1,
            'Identity component scope differs')
    target = component['targets'][0]
    before = held[PARENT + '/payload/' + TARGET]
    require(before.count(OLD) == 1 and NEW not in before, 'London preimage or identity collision differs')
    require(target == {'path': TARGET, 'before': fingerprint(before),
                       'after': profile['after'],
                       'spans': [{'offset': before.index(OLD), 'old_hex': OLD.hex(), 'new_hex': NEW.hex()}]},
            'Component is not the single admitted header change')
    payload, report = merger.compose(root / PARENT / 'payload', components)
    after = payload[TARGET]
    require(set(payload) == {TARGET} and after == before.replace(OLD, NEW, 1),
            'Identity postimage differs')
    require(after == held[PROFILE + '/payload/' + TARGET], 'Profile payload differs from composition')
    require(after.replace(NEW, OLD, 1) == before, 'Exact reverse does not restore the parent')
    for pattern in (rb'^unit[ \t]+[^\n]*', rb'^(?:relative|character_record)[ \t]+[^\n]*'):
        require(re.findall(pattern, before, re.M) == re.findall(pattern, after, re.M),
                'Unit or family source changed')
    require(len(re.findall(rb'^character[ \t]+', after, re.M)) == 1616 and
            len(re.findall(rb'^unit[ \t]+', after, re.M)) == 1624,
            'Actor or unit coverage count differs')
    merger.verify_inputs(root / PARENT / 'payload', report, manifests)
    verify_held(root, held)
    return merger, profile, payload, report, held


def verify_held(root, held):
    for relative, raw in held.items():
        require(plain_read(Path(root) / relative) == raw, 'Source changed during build: ' + relative)


def build(root, output):
    root = Path(root).absolute()
    merger, profile, payload, proof, held = prepare(root)
    output = merger.output_guard(output, [root, Path(__file__).resolve().parent.parent])
    verify_held(root, held)
    receipt = {
        'schema': 'dlva-london-identity-source-build/1', 'status': 'SOURCE_OVERLAY_VERIFIED',
        'profile_id': IDENTITY, 'profile': PROFILE_PIN,
        'component': profile['component'], 'parent_profile': PARENT,
        'payload_files': {TARGET: fingerprint(payload[TARGET])},
        'inherited_native_targets': profile['inherited_native_targets'],
        'inherited_asset_manifest': profile['inherited_asset_manifest'],
        'required_external_name_providers': profile['name_provider_source_pins'],
        'required_external_engine_consumers': profile['inherited_engine_consumer_pins'],
        'external_provider_or_engine_bodies_read_by_builder': False,
        'source_commander_scope': profile['source_commander_scope'],
        'actor_name_consumer_review': profile['actor_name_consumer_review'],
        'inputs': {name: fingerprint(raw) for name, raw in sorted(held.items())},
        'byte_composition': proof, 'source_identity_delta': profile['identity_change'],
        'age_effect': profile['age_effect'], 'native_tests': 'UNRUN',
        'native_activation': 'HELD_NOT_RUNNABLE', 'beta_ready': False,
        'full_build_or_install_receipt': False, 'installed_or_save_access': False,
        'frozen_parent_modified': False, 'existing_save_compatibility': 'UNQUALIFIED',
    }
    output.mkdir()
    path = output / 'payload' / TARGET
    path.parent.mkdir(parents=True)
    with path.open('xb') as stream:
        require(stream.write(payload[TARGET]) == len(payload[TARGET]), 'Short payload write')
    merger.verify_written(path, payload[TARGET], 'Identity payload')
    verify_held(root, held)
    serialized = (json.dumps(receipt, indent=2, sort_keys=True) + '\n').encode()
    pending, final = output / (RECEIPT + '.pending'), output / RECEIPT
    with pending.open('xb') as stream:
        require(stream.write(serialized) == len(serialized), 'Short source receipt write')
    merger.verify_written(pending, serialized, 'Pending identity receipt')
    verify_held(root, held)
    merger.verify_written(path, payload[TARGET], 'Identity payload')
    pending.rename(final)
    try:
        merger.verify_written(final, serialized, 'Published identity receipt')
        merger.verify_written(path, payload[TARGET], 'Identity payload')
        verify_held(root, held)
    except Exception:
        final.rename(output / ('FAILED-' + RECEIPT))
        raise
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--output-new', type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        receipt = build(args.root, args.output_new)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, str(error) + '\n')
    print(json.dumps({'status': receipt['status'], 'profile_id': IDENTITY,
                      'scene': receipt['payload_files'][TARGET],
                      'native_tests': 'UNRUN', 'native_activation': 'HELD_NOT_RUNNABLE'}))


if __name__ == '__main__':
    main()
