"""Read-only native/editor byte preflight; no editor or game is executed."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

from capture_runtime_identity import (bytes_equal, file_identity, hash_tree,
                                     metadata_map, plain_path, unique_object)
from verify_unified_source import tga_header, hgt_header

REQUIRED = ('descr_sm_factions.txt',
            'world/maps/campaign/Ascendance_Editing/descr_strat.txt',
            'world/maps/base/descr_regions.txt',
            'world/maps/base/map_regions.tga',
            'world/maps/base/map_heights.tga',
            'world/maps/base/map_heights.hgt')
DIMENSIONS = {'map_regions.tga': (4080, 2040),
              'map_features.tga': (4080, 2040),
              'map_heights.tga': (8161, 4081),
              'map_climates.tga': (8161, 4081),
              'map_ground_types.tga': (8161, 4081),
              'map_fog.tga': (8161, 4081),
              'map_roughness.tga': (8160, 4080),
              'map_trade_routes.tga': (4080, 2040)}


def verify(root, expected_commit=None):
    root = plain_path(root)
    checks, details = {}, {}
    try:
        declaration = root / 'CURRENT-BUILD.json'
        declaration_before = file_identity(declaration, reject_pointer=True)
        build = json.loads(declaration.read_text(encoding='utf-8'),
                           object_pairs_hook=unique_object)
        native = metadata_map(build['native_data'], 'native_data')
        if len(native) != 391 or not set(REQUIRED).issubset(native):
            raise ValueError('Expected 391 native entries and all required editor files')
        checks['required_editor_manifest'] = True
        actual = hash_tree(root / 'data', reject_pointer=True)
        if set(actual) != set(native):
            raise ValueError('Native file set differs from the 391-entry manifest')
        for name, record in native.items():
            if not bytes_equal(actual[name], record):
                raise ValueError('Native hash/size mismatch: data/' + name)
        checks['all_391_native_hashes_and_sizes'] = True
        checks['native_assets_hydrated'] = True
        headers = {}
        for name in native:
            p = root / 'data' / name
            if p.suffix.lower() == '.tga':
                with p.open('rb') as f:
                    headers[name] = tga_header(f.read(18), native[name]['bytes'],
                                              DIMENSIONS.get(p.name))
            elif p.name == 'map_heights.hgt':
                with p.open('rb') as f:
                    headers[name] = hgt_header(f.read(8), native[name]['bytes'], (8161, 4081))
        checks['native_image_headers_and_height_length'] = True
        details['headers'] = headers
        if not bytes_equal(file_identity(declaration, reject_pointer=True), declaration_before):
            raise ValueError('Source declaration changed during preflight')
        checks['declaration_unchanged'] = True
        # Optional source-checkout gate; a loose editor copy is not Git parity.
        if expected_commit:
            if not re.fullmatch('[0-9a-f]{40}', expected_commit):
                raise ValueError('Expected a full 40-character source commit')
            def git(*args):
                return subprocess.check_output(['git', '--no-optional-locks', '-C',
                    str(root), *args], text=True, stderr=subprocess.PIPE).strip()
            if Path(git('rev-parse', '--show-toplevel')).resolve() != root:
                raise ValueError('Source root is not the Git root')
            head = git('rev-parse', 'HEAD')
            if head != expected_commit or git('status', '--porcelain=v1'):
                raise ValueError('Git pin mismatch or source checkout has local changes')
            checks['expected_clean_git_source'] = True
            details['source_commit'] = head
            details['source_branch'] = git('branch', '--show-current')
        else:
            details['Git_parity'] = 'NOT_CHECKED; supply --expected-commit for source checkout identity'
        details.update(edition=build.get('edition'), native_files=len(actual),
                       data_folder=str(root / 'data'), campaign='Ascendance_Editing')
        return dict(status='PASS', checks=checks, details=details,
                    editor_render_observed=False, native_runtime_tested=False)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        return dict(status='FAIL', checks=checks, error=str(exc),
                    editor_render_observed=False, native_runtime_tested=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True, help='Mod/source root containing data')
    parser.add_argument('--expected-commit', help='Require exact clean Git root and full source SHA')
    parser.add_argument('--output', type=Path, help='Optional NEW report outside the source tree')
    args = parser.parse_args()
    root = plain_path(args.root)
    if args.output:
        output = plain_path(args.output)
        if output.is_relative_to(root):
            parser.error('--output must be outside the source tree')
        if output.exists():
            parser.error('--output already exists; preserve earlier evidence')
    result = verify(root, args.expected_commit)
    raw = json.dumps(result, indent=2, ensure_ascii=True) + '\n'
    if args.output:
        with output.open('x', encoding='utf-8', newline='\n') as f:
            f.write(raw)
    sys.stdout.write(raw)
    return 0 if result['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
