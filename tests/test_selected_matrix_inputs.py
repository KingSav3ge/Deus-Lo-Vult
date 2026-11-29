"""Selected-source matrix preflight controls on the exact authoring readset."""

import json
import re
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import verify_selected_matrix_inputs as gate


class SelectedMatrixInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contract, cls.inputs = gate.load_readset(ROOT)

    def changed_json(self, name, edit):
        data = json.loads(self.inputs[name])
        edit(data)
        return {**self.inputs, name: json.dumps(data).encode()}

    def test_exact_selected_source_and_split_identity_joins(self):
        result = gate.verify(ROOT)
        self.assertEqual(result['status'], 'PASS_SELECTED_MATRIX_INPUTS_ONLY')
        self.assertEqual(result['counts'], {
            'crosswalk_rows': 1879, 'settlements': 1613, 'named_owner_settlements': 461,
            'independent_settlements': 1152, 'native_actors': 93, 'profile_joins': 92,
        })
        actors = result['actors']
        for actor, family in {
            'castile': 'spain', 'spain': 'dlva_spain_formed',
            'novgorod': 'russia', 'russia': 'dlva_russia_formed',
            'georgia': 'timurids', 'timurids': 'dlva_timurid_empire',
        }.items():
            with self.subTest(actor=actor):
                self.assertEqual(actors[actor]['legacy_slot'], family)
                self.assertEqual(actors[actor]['profile_family'], family)
                self.assertEqual(actors[actor]['scene_ai_label'], 'asc_' + family)
        self.assertEqual(result['reserved_actor'], 'independents')
        self.assertEqual(actors['independents']['scene_ai_label'], 'slave_faction')
        self.assertIsNone(actors['independents']['profile_key'])
        self.assertIn('Shropshire_Province', actors['england']['settlement_regions'])
        self.assertNotIn('Shropshire_Province', actors['wales']['settlement_regions'])
        self.assertFalse(result['workbook_verified'])
        self.assertFalse(result['native_qualified'])

    def test_authoring_manifest_cannot_substitute_another_cohort(self):
        root, metadata, manifest = gate.source.load(ROOT)
        manifest['files'][gate.CW]['sha256'] = '0' * 64
        with patch.object(gate.source, 'load', return_value=(root, metadata, manifest)):
            with self.assertRaisesRegex(ValueError, 'Matrix readset authority differs: RUNTIME-REGION-CROSSWALK'):
                gate.verify(ROOT)

    def test_legacy_alias_cannot_select_formed_actor(self):
        def edit(aliases):
            row = next(row for row in aliases['factions'] if row['native_slot_key'] == 'spain')
            row['project_id'] = 'spain'

        with self.assertRaisesRegex(ValueError, 'Declared legacy slot aliases differ'):
            gate.inspect_readset(self.contract, self.changed_json(gate.ALIASES, edit))

    def test_mapping_cannot_borrow_same_spelling_legacy_family(self):
        for actor, profile in [('spain', 'spain'), ('russia', 'russia'), ('timurids', 'timurids')]:
            with self.subTest(actor=actor):
                changed = self.changed_json(gate.MAPPING, lambda mapping: mapping.update({actor: profile}))
                with self.assertRaisesRegex(ValueError, 'Profile family differs from declared legacy slot: ' + actor):
                    gate.inspect_readset(self.contract, changed)

    def test_reserved_descriptor_and_xml_label_are_required(self):
        desc = self.inputs[gate.DESCRIPTOR]
        changed, count = re.subn(rb'(special_faction_type[ \t]+)slave_faction', rb'\g<1>default', desc)
        self.assertEqual(count, 1)
        with self.assertRaisesRegex(ValueError, 'Reserved slave_faction descriptor differs'):
            gate.inspect_readset(self.contract, {**self.inputs, gate.DESCRIPTOR: changed})
        xml = self.inputs[gate.AI_XML]
        target = b'<faction_ai_label name="slave_faction"'
        self.assertEqual(xml.count(target), 1)
        with self.assertRaisesRegex(ValueError, 'Scene, roster and AI XML label differ: independents'):
            gate.inspect_readset(self.contract, {
                **self.inputs, gate.AI_XML: xml.replace(target, b'<faction_ai_label name="unused_rebel"'),
            })

    def test_wrong_legacy_owner_for_shropshire_is_rejected(self):
        def edit(rows):
            row = next(row for row in rows if row['region'] == 'Shropshire_Province')
            row['owner'] = 'wales'

        with self.assertRaisesRegex(ValueError, 'Selected scene/crosswalk owner differs: Shropshire_Province'):
            gate.inspect_readset(self.contract, self.changed_json(gate.CW, edit))

    def test_duplicate_crosswalk_region_is_rejected(self):
        changed = self.changed_json(gate.CW, lambda rows: rows.append(dict(rows[0])))
        with self.assertRaisesRegex(ValueError, 'Duplicate crosswalk region or index'):
            gate.inspect_readset(self.contract, changed)


if __name__ == '__main__':
    unittest.main()
