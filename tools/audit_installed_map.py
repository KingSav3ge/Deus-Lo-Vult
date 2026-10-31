"""Compare a reported runtime-identity inventory with verified map receipts (no writes)."""
import argparse
import json
from pathlib import Path

from capture_runtime_identity import inventory_digest
from verify_runtime_map import verify

ROOT = Path(__file__).resolve().parents[1]
PREFIX = 'data/world/maps/base/'


def compare(capture, build, runtime, refinement):
    if capture.get('schema_version') != 1:
        raise ValueError('Unsupported runtime identity schema')
    installed = capture['installed']['inventory']
    if inventory_digest(installed) != capture['installed']['inventory_sha256']:
        raise ValueError('Capture inventory digest differs; evidence is inconsistent')
    expected = {f'data/{name}': row for name, row in build['native_data'].items()
                if name.startswith('world/maps/base/')}
    differences = {}
    for name, row in expected.items():
        actual = installed.get(name)
        if actual is None:
            differences[name] = {'status': 'missing', 'expected': row}
        elif any(actual.get(k) != row[k] for k in ('bytes', 'sha256')):
            differences[name] = {'status': 'different', 'expected': row, 'reported': actual}
    pair = {name: installed.get(PREFIX + name, {}).get('sha256')
            for name in ('map_regions.tga', 'map_features.tga')}
    current = {name: build['native_data']['world/maps/base/' + name]['sha256'] for name in pair}
    predecessor = {name: row['current_sha256'] for name, row in runtime['maps'].items()}
    sealed = {name: row['baseline_sha256'] for name, row in runtime['maps'].items()}
    if refinement['maps']['map_features.tga']['predecessor_sha256'] != predecessor['map_features.tga']:
        raise ValueError('Map receipts do not chain')
    identity = next((label for label, hashes in [('current_successor', current),
                    ('runtime_predecessor', predecessor), ('sealed_v3', sealed)]
                    if pair == hashes), 'missing_mixed_or_unknown')
    return {'status': 'MATCH' if not differences else 'DIFFERENCES',
            'reported_raster_pair': identity, 'checked_files': len(expected),
            'differences': differences, 'native_tested': False,
            'notice': 'Compares reported inventory only; does not authenticate capture origin, '
                      'establish cache freshness or loaded files, or prove runtime behavior.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--capture', type=Path, required=True)
    parser.add_argument('--root', type=Path, default=ROOT)
    args = parser.parse_args()
    root = args.root.resolve()
    proof = verify(root)
    if proof['status'] != 'PASS':
        raise ValueError('Selected source failed chained map verification')
    def read(path):
        return json.loads(path.read_text(encoding='utf-8'))
    result = compare(read(args.capture), read(root / 'CURRENT-BUILD.json'),
                     read(root / 'validation/runtime-map-compatibility/changes.json'),
                     read(root / 'validation/map-refinement-v1/changes.json'))
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'MATCH' else 2


if __name__ == '__main__':
    raise SystemExit(main())
