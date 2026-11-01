"""Cold build, consume and audit an isolated native copy; never activate it."""
import argparse
import json
from pathlib import Path
import runpy
import shutil
import sys

import build_candidate
import qualify_candidate as consumer

HERE = Path(__file__).resolve().parent


def review(root, delivery, output):
    if output.exists():
        raise ValueError('Preserve existing evidence; output must be new')
    output.mkdir(parents=True)

    def save(name, value):
        (output / name).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8', newline='\n')

    frozen = consumer.qualify(root, delivery)
    save('DELIVERED-CONSUMER.json', frozen)
    build_candidate.build(root, output / 'cold')
    cold = consumer.qualify(root, output / 'cold')
    save('COLD-CONSUMER.json', cold)
    payloads = ['candidate/map_features.tga', 'changes.json', 'CANDIDATE.json']
    consumer.insist(all((output/'cold'/p).read_bytes() == (delivery/p).read_bytes() for p in payloads),
                    'Cold output bytes differ')
    binding = consumer.source_bindings(root)
    native = output / 'isolated-native'
    for path in binding['native_data']:
        target = native / 'data' / path
        target.parent.mkdir(parents=True, exist_ok=True)
        source = delivery/'candidate/map_features.tga' if path == 'world/maps/base/map_features.tga' else root/'data'/path
        shutil.copy2(source, target)
    # The physical audit uses only these additional evidence inputs.
    for name in ['validation/map-refinement-v1', 'validation/world-redraw-v3']:
        target = native / name
        target.mkdir(parents=True, exist_ok=True)
        for source in (root/name).iterdir():
            if source.is_file() and (name.endswith('map-refinement-v1') or source.name == 'physical-barrier-mask.png'):
                shutil.copy2(source, target/source.name)
    inventory = {p.relative_to(native/'data').as_posix(): consumer.ident(p)
                 for p in sorted((native/'data').rglob('*')) if p.is_file()}
    changed = [p for p, v in inventory.items() if v != binding['native_data'].get(p)]
    consumer.insist(set(inventory) == set(binding['native_data']) and changed == ['world/maps/base/map_features.tga'],
                    'Isolated391 native scope differs')
    save('NATIVE-SCOPE.json', {'baseline_commit': binding['commit'], 'files': inventory,
                             'changed_native_paths': changed, 'unchanged_native_files': 390,
                             'canonical_source_written': False})
    physical = runpy.run_path(str(root/'tools/audit_physical_refinement.py'))['audit'](native)
    save('PHYSICAL.json', physical)
    consumer.insist(physical['status'] == 'PASS', 'Isolated physical audit failed')
    sys.path.insert(0, str(root/'tools'))
    chain = runpy.run_path(str(root/'tools/verify_runtime_map.py'))['verify'](root)
    save('SOURCE-CHAIN.json', chain)
    consumer.insist(chain['status'] == 'PASS', 'Unchanged source chain failed')
    result = {'status': 'PASS_BOUNDED_SOURCE_ONLY', 'baseline_commit': binding['commit'],
              'delivered_consumer_checks': len(frozen['checks']), 'cold_consumer_checks': len(cold['checks']),
              'cold_payload_byte_identity': True, 'isolated_native_files': len(inventory),
              'unchanged_native_files': 390, 'physical_checks': len(physical['checks']),
              'source_chain_checks': len(chain['checks']), 'source_successor_checks': len(chain['successor']['checks']),
              'editor_render_tested': False, 'native_compilation_tested': False,
              'native_navigation_tested': False, 'gameplay_tested': False,
              'geography_ready_for_locations': False, 'promotable': False}
    save('SUMMARY.json', result)
    return result


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-root', required=True, type=Path)
    p.add_argument('--delivery', required=True, type=Path)
    p.add_argument('--output', required=True, type=Path)
    a = p.parse_args()
    print(json.dumps(review(a.baseline_root.resolve(), a.delivery.resolve(), a.output.resolve()), indent=2))
