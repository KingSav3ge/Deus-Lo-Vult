"""Copy-only, fingerprinted castle-classification edits for the Nov. 9 1180 beta.

This changes settlement class and its matching core building. It never writes a
source tree, installed mod, save, map layer, or an existing output directory.
"""
from pathlib import Path
import argparse
import base64
import hashlib
import json
import re

SCENE = 'data/world/maps/campaign/imperial_campaign/descr_strat.txt'
ALLOWED = {3: 'Moray_Province', 10: 'Cumberland_Province', 904: 'Karak_Province'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def pin(raw):
    return {'bytes': len(raw), 'sha256': digest(raw)}


def require_pin(raw, expected, label):
    if pin(raw) != expected:
        raise ValueError(f'{label}: fingerprint mismatch')


def settlements(raw):
    result = {}
    for match in re.finditer(rb'(?m)^settlement(?:[ \t]+castle)?[ \t]*\r?\n[ \t]*\{', raw):
        opening = raw.index(b'{', match.start())
        depth = 0
        for end in range(opening, len(raw)):
            depth += (raw[end] == 123) - (raw[end] == 125)
            if depth == 0:
                break
        else:
            raise ValueError('Unclosed settlement')
        block = raw[match.start():end + 1]
        regions = re.findall(rb'(?m)^\s*region[ \t]+(\S+)', block)
        if len(regions) != 1 or regions[0].decode() in result:
            raise ValueError('Missing or duplicate settlement region')
        owners = list(re.finditer(rb'(?m)^faction[ \t]+([a-z_]+)', raw[:match.start()]))
        if not owners:
            raise ValueError('Settlement outside faction')
        result[regions[0].decode()] = {
            'start': match.start(), 'end': end + 1, 'raw': block,
            'owner': owners[-1][1].decode(),
        }
    if len(result) != len(re.findall(rb'(?m)^settlement\b', raw)):
        raise ValueError('Unsupported settlement syntax')
    return result


def convert(block):
    if not re.match(rb'^settlement\s*\r?\n', block):
        raise ValueError('Expected a city settlement')
    if re.findall(rb'(?m)^\s*level[ \t]+(\S+)', block) != [b'village']:
        raise ValueError('Only the current village scaffold is admitted')
    if re.findall(rb'(?m)^\s*type[ \t]+(\S+)[ \t]+(\S+)', block) != [
        (b'core_building', b'wooden_pallisade')
    ]:
        raise ValueError('Unexpected settlement buildings: re-review required')
    out = block.replace(b'settlement', b'settlement castle', 1)
    return out.replace(b'core_building wooden_pallisade',
                       b'core_castle_building motte_and_bailey', 1)


def apply_profile(contract_raw, expected_sha256, scene, guards, profile_name,
                  reverse=False):
    if digest(contract_raw) != expected_sha256:
        raise ValueError('Contract fingerprint mismatch')
    contract = json.loads(contract_raw)
    if contract['schema'] != 'dlva-castle-classification/1':
        raise ValueError('Unsupported contract schema')
    if set(guards) != set(contract['guards']):
        raise ValueError('Incomplete or unexpected guard set')
    for name, expected in contract['guards'].items():
        require_pin(guards[name], expected, name)
    profile = contract['profiles'][profile_name]
    ids = profile['ids']
    if not ids or len(ids) != len(set(ids)) or not set(ids) <= set(ALLOWED):
        raise ValueError('Unsupported or repeated stable ID')
    require_pin(scene, profile['after' if reverse else 'before'], 'Scene')
    found = settlements(scene)
    changes = []
    for stable_id in ids:
        entry = contract['entries'][str(stable_id)]
        region = ALLOWED[stable_id]
        if entry['region'] != region or region not in found:
            raise ValueError('Stable identity mismatch')
        item = found[region]
        before = base64.b64decode(entry['before_base64'], validate=True)
        after = base64.b64decode(entry['after_base64'], validate=True)
        if convert(before) != after:
            raise ValueError('Unapproved field change')
        require_pin(before, entry['before'], f'{region} before')
        require_pin(after, entry['after'], f'{region} after')
        if item['owner'] != entry['owner_observed']:
            raise ValueError('Faction container changed')
        if item['raw'] != (after if reverse else before):
            raise ValueError(f'{region}: stale settlement preimage')
        changes.append((item['start'], item['end'], before if reverse else after))
    out = scene
    for start, end, replacement in sorted(changes, reverse=True):
        out = out[:start] + replacement + out[end:]
    require_pin(out, profile['before' if reverse else 'after'], 'Result')
    return out


def new_workspace_output(path):
    workspace = Path(__file__).resolve().parent
    candidate = Path(path).resolve()
    if not candidate.is_relative_to(workspace) or candidate == workspace:
        raise ValueError('Output must be a new child of this isolated workspace')
    if candidate.exists():
        raise ValueError('Output already exists')
    parent = candidate.parent
    while parent != workspace:
        if parent.is_symlink():
            raise ValueError('Output has a symbolic-link parent')
        parent = parent.parent
    return candidate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--contract', type=Path, required=True)
    parser.add_argument('--expected-contract-sha256', required=True)
    parser.add_argument('--base-payload', type=Path, required=True)
    parser.add_argument('--scene', type=Path, required=True)
    parser.add_argument('--profile', required=True)
    parser.add_argument('--reverse', action='store_true')
    parser.add_argument('--output-new', type=Path)
    args = parser.parse_args()
    raw = args.contract.read_bytes()
    if digest(raw) != args.expected_contract_sha256:
        raise ValueError('Contract fingerprint mismatch')
    contract = json.loads(raw)
    guards = {}
    for name in contract['guards']:
        rel = Path(name)
        if rel.is_absolute() or '..' in rel.parts or ':' in name:
            raise ValueError('Unsafe guard path')
        guards[name] = (args.base_payload / rel).read_bytes()
    original = args.scene.read_bytes()
    result = apply_profile(raw, args.expected_contract_sha256, original, guards,
                           args.profile, reverse=args.reverse)
    receipt = {'schema': 'dlva-castle-classification-copy/1',
               'contract_sha256': digest(raw), 'profile': args.profile,
               'reverse': args.reverse, 'before': pin(original), 'after': pin(result),
               'native_tests': 'UNRUN', 'canonical_or_runtime_writes': 0}
    if args.output_new:
        output = new_workspace_output(args.output_new)
        target = output / SCENE
        target.parent.mkdir(parents=True, exist_ok=False)
        target.write_bytes(result)
        (output / 'COPY-RECEIPT.json').write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(receipt, indent=2))


if __name__ == '__main__':
    main()
