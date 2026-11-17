"""Pinned offline chronology review. No source writes or native event delivery."""
import hashlib
import importlib.util
import json
from pathlib import Path

BASE = 'e96e82b0108e099df3657edbe6884262c062cf0a'
TREE = 'a49255f28b92663b9fbf606d27cf36aa2b9becbb'
FIXTURE_SHA256 = '048f7bcb2df0a6f56a57906fa9a03cf8931ab2e32befb2e3a1f85bb7bd20bd98'
CALENDAR_PATH = 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py'


def validate(fixture, source_root):
    fixture_bytes = Path(__file__).with_name('fixture.json').read_bytes()
    if hashlib.sha256(fixture_bytes).hexdigest() != FIXTURE_SHA256:
        raise ValueError('Versioned fixture body changed')
    reference = json.loads(fixture_bytes)
    # This is a versioned review fixture, not an arbitrary event authoring API.
    if fixture != reference:
        raise ValueError('Unreviewed fixture mutation; issue a separately reviewed version')
    if fixture['base_commit'] != BASE or fixture['base_tree'] != TREE:
        raise ValueError('Wrong receiving epoch')
    for path, pin in fixture['inputs'].items():
        body = (Path(source_root) / path).read_bytes()
        if len(body) != pin['bytes'] or hashlib.sha256(body).hexdigest() != pin['sha256']:
            raise ValueError('Input preimage mismatch: ' + path)
    spec = importlib.util.spec_from_file_location('reviewed_fixed_quarters', Path(source_root) / CALENDAR_PATH)
    calendar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(calendar)
    if calendar.OPENING != fixture['opening'] or calendar.CALENDAR != fixture['calendar']:
        raise ValueError('Calendar contract mismatch')
    rows = []
    for event in fixture['events']:
        index = calendar.index_containing_date(event['historical_date'])
        if index != event['interval_index'] or index + 1 != event['played_turn']:
            raise ValueError('Historical day and played interval disagree')
        rows.append(dict(event, window=calendar.window_for_index(index),
                         earliest_boundary_review=calendar.date_for_index(index + 1)))
    if not rows[0]['historical_date'] < rows[1]['historical_date']:
        raise ValueError('Chronology reversed')
    return {'schema': 'dlva-novgorod-chronology-result/1', 'status': 'OFFLINE_FIXTURE_PASS',
            'events': rows, 'civic_turnover': fixture['civic_turnover'],
            'facsimile_collation': 'HELD_REQUESTED_PDF_UNREAD', 'native_binding': None,
            'execute': False,
            'boundary_note': 'Boundary review is a preview observation point, not an event date or native trigger.'}


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--source-root', required=True)
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(Path(__file__).with_name('fixture.json').read_text()), args.source_root), indent=2))
