#!/usr/bin/env python3
"""Derive personalities-v2.json from personalities.json + design.json (1180 base profiles only).

The accepted personalities.json stays unchanged until Ian approves v2."""
import json
import re
from pathlib import Path
HERE = Path(__file__).resolve().parent
FIELDS = ('style', 'strength_required', 'invasion_priority', 'max_existing_enemies', 'rivals', 'partners')
design = json.loads((HERE / 'design.json').read_text(encoding='utf-8'))
path = HERE.parent / 'personalities.json'
profiles = json.loads(path.read_text(encoding='utf-8'))
changed = {}
for key, spec in design.items():
    if key.startswith('_'):
        continue
    p = profiles[key]
    if p.get('era_from', 1180) != 1180 or p['family'] != key:
        raise SystemExit('Not a 1180 base profile: ' + key)
    diff = {f: (p.get(f), spec[f]) for f in FIELDS if p.get(f) != spec[f]}
    for f in FIELDS:
        p[f] = spec[f]
    p['military_disposition'] = re.sub(r'frontline ratio [0-9.]+', 'frontline ratio ' + str(spec['strength_required']), p['military_disposition'])
    p['military_disposition'] = re.sub(r'at most \d+ existing', 'at most ' + str(spec['max_existing_enemies']) + ' existing', p['military_disposition'])
    p['native_ai_type'] = spec['native_ai']
    p['design_v2_rationale'] = spec['why']
    if diff:
        changed[key] = diff
(HERE / 'personalities-v2.json').write_text(json.dumps(profiles, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
(HERE / 'profile-changes.json').write_text(json.dumps(changed, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
print(len(changed), 'profiles changed')
