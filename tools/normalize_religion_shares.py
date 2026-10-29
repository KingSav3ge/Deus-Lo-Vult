"""Apply the user-approved arithmetic repair to inherited incomplete shares."""
import argparse
import json
import re
from pathlib import Path
from integrate_reconciliation import decode, inventory


def normalize(shares):
    if not shares or any(type(v) is not int or v < 0 for v in shares.values()) or sum(shares.values()) <= 0:
        raise ValueError('Religion weights must be nonnegative integers with a positive total')
    total = sum(shares.values())
    result = {key: value * 100 // total for key, value in shares.items()}
    missing = 100 - sum(result.values())
    order = {key: i for i, key in enumerate(shares)}
    winners = sorted(shares, key=lambda key: (-(shares[key] * 100 % total), order[key]))
    for key in winners[:missing]:
        result[key] += 1
    return result


def apply(candidate):
    manifest_path = candidate / 'INTEGRATION-MANIFEST.json'
    manifest = json.loads(manifest_path.read_text())
    if inventory(candidate / 'data') != manifest['active_data_sha256']:
        raise ValueError('Candidate differs from recorded data')
    religion = manifest['religion_module']
    if religion.get('normalization'):
        raise ValueError('Shares already normalized')
    files = {}
    updates = {}
    for rel in religion['region_transforms']:
        value, encoding = decode((candidate / 'data' / rel).read_bytes())
        ordinal = 0
        changes = []
        def replace(match):
            nonlocal ordinal
            index = ordinal
            ordinal += 1
            pairs = match[2].split()
            shares = {pairs[i]: int(pairs[i + 1]) for i in range(0, len(pairs), 2)}
            if sum(shares.values()) == 100:
                return match[0]
            corrected = normalize(shares)
            line = match[1] + ' ' + ' '.join(key + ' ' + str(value) for key, value in corrected.items()) + ' ' + match[3]
            changes.append({'religion_line_ordinal': index, 'original_line': match[0], 'normalized_line': line,
                            'before': shares, 'after': corrected, 'before_total': sum(shares.values()), 'after_total': 100})
            return line
        value = re.sub(r'(?m)^([ \t]*religions[ \t]*\{)([^}\r\n]*)(\})', replace, value)
        files[rel] = changes
        updates[rel] = value.encode(encoding)
    count = sum(len(rows) for rows in files.values())
    if count != 42:
        raise ValueError('Unexpected number of inherited incomplete distributions: ' + str(count))
    for rel, raw in updates.items():
        (candidate / 'data' / rel).write_bytes(raw)
    religion['normalization'] = {'approved_by_user': True, 'method': 'Largest remainder to integer percentages totalling 100; source order breaks equal remainders.',
        'historical_claim': False, 'changed_region_distributions': count, 'files': files}
    manifest['active_data_sha256'] = inventory(candidate / 'data')
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
    (candidate / 'reports/religion-integration.json').write_text(json.dumps(religion, indent=2) + '\n')
    (candidate / 'reports/religion-share-normalization.json').write_text(json.dumps(religion['normalization'], indent=2) + '\n')
    status_path = candidate / 'reports/integration-status.json'
    status = json.loads(status_path.read_text())
    status['modules']['religion_registration']['existing_factions_and_population_shares_preserved'] = False
    status['modules']['religion_registration']['existing_faction_religions_preserved'] = True
    status['modules']['religion_registration']['population_share_changes'] = '42 user-approved arithmetic normalizations; all other existing values retained.'
    status_path.write_text(json.dumps(status, indent=2) + '\n')
    with (candidate / 'OPEN-IN-EDITOR.txt').open('a') as stream:
        stream.write('\n42 inherited 95% religion distributions were normalized to 100% with user approval.\nBefore/after values are in reports/religion-share-normalization.json.\n')
    return count


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('candidate', type=Path)
    args = parser.parse_args()
    print('Normalized', apply(args.candidate), 'inherited distributions.')
