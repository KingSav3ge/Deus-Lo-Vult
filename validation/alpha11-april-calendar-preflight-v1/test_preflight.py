"""One source-only control of the existing fixed-quarter preview; no native API."""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import unittest

BASE_COMMIT = '01d804f193709a27fc9eb9ed46504951448547c1'
BASE_TREE = '03b9f76f07cc7681a87153aa68b48288a5824464'
PREVIEW = 'preview/systems/fixed-quarter-calendar-v1/'
ROOT = Path(os.environ.get('DLVA_ALPHA11_SOURCE_ROOT', str(Path(__file__).resolve().parents[2])))
PINS = {'CURRENT-SOURCE-BASELINE.json': (78428, 'cfb5b44438688b9e648977725af41a1926e70f820aa070824d2101d6b21dcaf9'),
 'authoring/current-source36/data/world/maps/campaign/Ascendance_Editing/descr_strat.txt': (72091,
                                                                                            '0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8'),
 'authoring/current-source36/data/world/maps/campaign/imperial_campaign/descr_strat.txt': (536290,
                                                                                           'afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22'),
 'config/dlva-1180-opening-reference.json': (869,
                                             '2368daeb1ca7f36593e242bfbb8372b4643933d11798d83225b8e914576d5d08'),
 'preview/systems/fixed-quarter-calendar-v1/CONTRACT.json': (2597,
                                                             'b0b624411db1b6a6992d3e93f15637e69041675e95b689b4210f1bc7ef183817'),
 'preview/systems/fixed-quarter-calendar-v1/fixed_quarter_calendar.py': (4776,
                                                                         '68f5ff89f148aa505567e374817283e01fa0fd8a93865044c8fbdf5192c7930a'),
 'preview/systems/fixed-quarter-calendar-v1/test_fixed_quarter_calendar.py': (9875,
                                                                              '051596d4120d1e5e84db60fe109dc3084437aedea5a31d8fc1520343889cab05'),
 'reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json': (20526,
                                                            '7e4933e052833719f7b592e96914d3ced32e4acdfdd3f553f4abc81932baacc7'),
 'tools/campaign_calendar.py': (8035, 'ad08f51cf1cfa265e74e7e5b1dcdd9c5fb443ff14fd959afe0d1615a426ac8fb')}


class AprilPreflight(unittest.TestCase):
    def test_exact_epoch_partial_quarter_without_july14_turn(self):
        bodies = {}
        for name, expected in PINS.items():
            raw = (ROOT/name).read_bytes()
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()), expected, name)
            bodies[name] = raw
        spec = importlib.util.spec_from_file_location('reviewed_quarters', ROOT/(PREVIEW+'fixed_quarter_calendar.py'))
        calendar = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(calendar)
        self.assertEqual(calendar.CALENDAR, 'historical_Julian_label_no_conversion')
        self.assertEqual([calendar.date_for_index(i) for i in range(5)],
                         ['1180-04-14','1180-07-01','1180-10-01','1181-01-01','1181-04-01'])
        opening = calendar.window_for_index(0)
        self.assertEqual((opening['start_inclusive'],opening['end_exclusive'],opening['julian_calendar_days']),
                         ('1180-04-14','1180-07-01',78))
        # July14 is interior to played interval 2, not a third elapsed interval.
        self.assertEqual([calendar.index_containing_date(d) for d in
                          ['1180-06-30','1180-07-01','1180-07-13','1180-07-14','1180-07-15','1180-09-30','1180-10-01']],
                         [0,1,1,1,1,1,2])
        with self.assertRaises(ValueError): calendar.index_at_boundary('1180-07-14')
        self.assertEqual([calendar.window_for_index(i)['legacy_phase_reference'] for i in (0,1)], ['summer','summer'])
        # Explicit numbers exercise arithmetic only; neither is an observed native origin.
        projection = calendar.project_native_turn(74, native_turn_origin=73)
        self.assertEqual(projection['window']['start_inclusive'], '1180-07-01')
        self.assertEqual(projection['observation_provenance'],'caller_supplied_not_authenticated')
        for field in ('execute','native_clock_written','native_season_mapping_verified',
                      'native_save_persistence_verified','timer_or_age_conversion_applied'):
            self.assertIs(projection[field], False)
        contract = json.loads(bodies[PREVIEW+'CONTRACT.json'])
        self.assertEqual(contract['active_source_changes'], [])
        self.assertTrue(all(v is False for v in contract['native_effects'].values()))
        metadata = json.loads(bodies['CURRENT-SOURCE-BASELINE.json'])['active_authoring_data']
        self.assertEqual(len(metadata),414)
        for name in PINS:
            if name.endswith('descr_strat.txt'):
                scene = bodies[name].decode('utf-8')
                self.assertEqual(re.findall(r'^start_date[ \t]+([^\r\n]+)',scene,re.M), ['1180 summer'])
                self.assertEqual(re.findall(r'^timescale[ \t]+([^\r\n]+)',scene,re.M), ['0.50'])
                key = name.removeprefix('authoring/current-source36/')
                self.assertEqual(metadata[key],dict(zip(('bytes','sha256'),PINS[name])))
        routes = json.loads(bodies['reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json'])['targets']
        self.assertEqual(len(routes),40)
        self.assertEqual(len({r['runtime_target_path'] for r in routes}),40)
        self.assertFalse(any(r['canonical_authoring_path'].startswith(('preview/','validation/')) for r in routes))
        self.assertEqual(bodies,{name:(ROOT/name).read_bytes() for name in PINS})


if __name__ == '__main__': unittest.main()
