"""Actual pinned source composition and rejection tests; no native game access."""
from contextlib import contextmanager
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('london_identity_builder', ROOT / 'tools/build_1180_london_identity_source.py')
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)
PROFILE = json.loads((ROOT / builder.PROFILE / 'SOURCE-PROFILE.json').read_bytes())


def pins(path):
    return {p.relative_to(path).as_posix(): builder.fingerprint(p.read_bytes())
            for p in path.rglob('*') if p.is_file()}


@contextmanager
def copied_source():
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory) / 'source'
        for relative in (builder.PROFILE, builder.PARENT):
            shutil.copytree(ROOT / relative, root / relative)
        for relative in ('tools/merge_1180_beta_components.py', 'tools/build_1180_london_identity_source.py',
                         PROFILE['commander_requirement_authority']['repository_path'],
                         PROFILE['actor_name_consumer_review']['repository_path']):
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / relative, target)
        yield root, Path(directory) / 'new-output'


def original_scene():
    return (ROOT / builder.PARENT / 'payload' / builder.TARGET).read_bytes()


def reconstruct_before(after, target):
    """Independent inverse of parent spans, in the declared after coordinates."""
    delta, operations = 0, []
    for row in target['spans']:
        old, new = bytes.fromhex(row['old_hex']), bytes.fromhex(row['new_hex'])
        operations.append((row['offset'] + delta, new, old))
        delta += len(new) - len(old)
    restored = bytearray(after)
    for offset, old, new in reversed(operations):
        if bytes(restored[offset:offset + len(old)]) != old:
            raise AssertionError('Independent parent inverse preimage differs')
        restored[offset:offset + len(old)] = new
    return bytes(restored)


class LondonIdentitySourceTests(unittest.TestCase):
    def test_actual_component_has_new_unique_identity_and_single_span(self):
        component = json.loads((ROOT / builder.PROFILE / 'COMPONENT.json').read_bytes())
        self.assertEqual(component['id'], builder.IDENTITY)
        self.assertNotEqual(component['id'], json.loads((ROOT / builder.PARENT / 'COMPONENT.json').read_bytes())['id'])
        self.assertEqual(len(component['targets']), 1)
        self.assertEqual(len(component['targets'][0]['spans']), 1)
        self.assertEqual(component['targets'][0]['path'], builder.TARGET)

    def test_actual_composer_output_matches_published_proposal_hash(self):
        _, _, payload, proof, _ = builder.prepare(ROOT)
        self.assertEqual(builder.fingerprint(payload[builder.TARGET]),
                         {'bytes': 532529, 'sha256': 'a9d5f612466c03a04115053b576dee80645b1c6cd8c1230c2603fa4e19dd35a4'})
        self.assertTrue(proof['targets'][builder.TARGET]['inverse_restores_baseline'])

    def test_exact_inverse_restores_all_parent_scene_bytes(self):
        merger, _, payload, proof, _ = builder.prepare(ROOT)
        target = proof['targets'][builder.TARGET]
        inverse = [(merger.span(row), 'inverse') for row in target['inverse_spans']]
        restored, _, _ = merger.merge_spans(payload[builder.TARGET], inverse)
        self.assertEqual(restored, original_scene())

    def test_all_1624_unit_lines_and_1615_other_headers_are_exact(self):
        _, _, payload, _, _ = builder.prepare(ROOT)
        old, new = original_scene(), payload[builder.TARGET]
        self.assertEqual(re.findall(rb'^unit[ \t]+[^\n]*', old, re.M), re.findall(rb'^unit[ \t]+[^\n]*', new, re.M))
        headers = lambda raw: re.findall(rb'^character[ \t]+[^\n]*', raw, re.M)
        before, after = headers(old), headers(new)
        self.assertEqual(len(before), 1616)
        self.assertEqual(len(after), 1616)
        self.assertEqual(sum(a != b for a, b in zip(before, after)), 1)
        self.assertEqual(len(re.findall(rb'^unit[ \t]+', new, re.M)), 1624)

    def test_family_heir_and_every_non_header_byte_are_preserved(self):
        _, _, payload, _, _ = builder.prepare(ROOT)
        new = payload[builder.TARGET]
        self.assertEqual(new.replace(builder.NEW, builder.OLD, 1), original_scene())
        for pattern in (rb'^(?:relative|character_record)[ \t]+[^\n]*', rb'^character[^\n]*\bheir\b[^\n]*'):
            self.assertEqual(re.findall(pattern, new, re.M), re.findall(pattern, original_scene(), re.M))

    def test_policy_metadata_preserves_village_exception_and_two_town_gaps(self):
        scope = PROFILE['source_commander_scope']
        self.assertEqual(scope['civil_villages_exempt'], 1610)
        self.assertEqual(scope['non_village_sites'], 3)
        self.assertEqual(scope['persistent_role_gaps'], ['Normandy_Province', 'Yorkshire_Province'])
        self.assertIn('Historical evidence', scope['old_parent_1551_blanket_hold_count'])

    def test_current_actor_name_review_is_exact_and_native_holds_remain(self):
        self.assertEqual(PROFILE['actor_name_consumer_review']['sha256'],
                         '8a79eb54db2770fe8fc6e4407920dabf97420885d20c99c52b59b9dfe3186c3c')
        self.assertEqual(PROFILE['holds']['native_tests'], 'UNRUN')
        self.assertFalse(PROFILE['holds']['beta_ready'])
        self.assertIn('>35 versus <=35', PROFILE['age_effect'])

    def test_builder_writes_only_scene_and_source_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'new'
            receipt = builder.build(ROOT, out)
            self.assertEqual(set(pins(out)), {'payload/' + builder.TARGET, builder.RECEIPT})
            self.assertEqual(set(receipt['payload_files']), {builder.TARGET})
            self.assertEqual(len(receipt['inherited_native_targets']), 5)
            self.assertEqual(receipt['inherited_asset_manifest']['records'], 222)
            self.assertFalse(receipt['external_provider_or_engine_bodies_read_by_builder'])
            self.assertFalse(receipt['full_build_or_install_receipt'])

    def test_actual_cli_reproduces_overlay_and_inverse(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'new'
            result = subprocess.run([sys.executable, '-I', '-B', str(ROOT / 'tools/build_1180_london_identity_source.py'),
                                     '--root', str(ROOT), '--output-new', str(out)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)['native_tests'], 'UNRUN')
            self.assertEqual((out / 'payload' / builder.TARGET).read_bytes(),
                             (ROOT / builder.PROFILE / 'payload' / builder.TARGET).read_bytes())

    def test_parent_ten_file_snapshot_and_old_plan_identity_remain_exact(self):
        before = pins(ROOT / builder.PARENT)
        with tempfile.TemporaryDirectory() as directory:
            builder.build(ROOT, Path(directory) / 'new')
        self.assertEqual(before, pins(ROOT / builder.PARENT))
        self.assertEqual(before, PROFILE['parent_source_files'])
        self.assertEqual(before['COMPONENT.json']['sha256'], '29a6f898969ec61e25579da0722ec6465564dfcc183f932ac11e3e866a0b3156')

    def test_repeated_build_outputs_are_deterministic(self):
        with tempfile.TemporaryDirectory() as directory:
            a, b = Path(directory) / 'a', Path(directory) / 'b'
            builder.build(ROOT, a)
            builder.build(ROOT, b)
            self.assertEqual(pins(a), pins(b))

    def test_parent_scene_drift_is_rejected_before_output(self):
        with copied_source() as (root, out):
            path = root / builder.PARENT / 'payload' / builder.TARGET
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                builder.build(root, out)
            self.assertFalse(out.exists())

    def test_unchanged_parent_roster_drift_is_not_ignored(self):
        with copied_source() as (root, out):
            path = root / builder.PARENT / 'payload/data/export_descr_unit.txt'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                builder.build(root, out)
            self.assertFalse(out.exists())

    def test_changed_profile_cannot_self_admit_other_inputs(self):
        with copied_source() as (root, out):
            path = root / builder.PROFILE / 'SOURCE-PROFILE.json'
            data = json.loads(path.read_bytes()); data['id'] = 'different-identity'
            path.write_text(json.dumps(data))
            with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                builder.build(root, out)
            self.assertFalse(out.exists())

    def test_wrong_target_or_extra_actor_component_is_rejected(self):
        for mutate in ('target', 'span'):
            with self.subTest(mutate=mutate), copied_source() as (root, out):
                path = root / builder.PROFILE / 'COMPONENT.json'
                data = json.loads(path.read_bytes())
                if mutate == 'target': data['targets'][0]['path'] = 'data/other.txt'
                else: data['targets'][0]['spans'].append(dict(data['targets'][0]['spans'][0]))
                path.write_text(json.dumps(data))
                with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                    builder.build(root, out)
                self.assertFalse(out.exists())

    def test_changed_consumer_review_or_policy_is_rejected(self):
        for field in ('actor_name_consumer_review', 'commander_requirement_authority'):
            with self.subTest(field=field), copied_source() as (root, out):
                path = root / PROFILE[field]['repository_path']
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                    builder.build(root, out)
                self.assertFalse(out.exists())

    def test_changed_merger_cannot_execute(self):
        with copied_source() as (root, out):
            (root / 'tools/merge_1180_beta_components.py').write_text('raise RuntimeError("must never execute")')
            with self.assertRaisesRegex(ValueError, 'Pinned source differs'):
                builder.build(root, out)
            self.assertFalse(out.exists())

    def test_existing_output_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / 'existing'; out.mkdir()
            marker = out / 'marker'; marker.write_bytes(b'preserve')
            with self.assertRaisesRegex(ValueError, 'Output must be nonexistent'):
                builder.build(ROOT, out)
            self.assertEqual(pins(out), {'marker': builder.fingerprint(b'preserve')})

    def test_output_overlap_with_source_is_rejected(self):
        out = ROOT / 'not-created-london-source-test'
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(ValueError, 'overlaps an input'):
            builder.build(ROOT, out)
        self.assertFalse(out.exists())

    def test_named_game_ancestor_is_rejected_using_owned_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            game = Path(directory) / 'game'; game.mkdir()
            marker = game / 'M2EX.exe'; marker.write_bytes(b'owned test marker, not an executable')
            out = game / 'not-created'
            with self.assertRaisesRegex(ValueError, 'named game installation'):
                builder.build(ROOT, out)
            self.assertFalse(out.exists())

    def test_old_base_and_same_baseline_parent_stack_are_rejected(self):
        merger, _, _, _, _ = builder.prepare(ROOT)
        parent = json.loads((ROOT / builder.PARENT / 'COMPONENT.json').read_bytes())
        identity = json.loads((ROOT / builder.PROFILE / 'COMPONENT.json').read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory) / 'base'; base.mkdir()
            for target in parent['targets']:
                after = (ROOT / builder.PARENT / 'payload' / target['path']).read_bytes()
                raw = reconstruct_before(after, target)
                self.assertEqual(builder.fingerprint(raw), target['before'])
                path = base / target['path']; path.parent.mkdir(parents=True, exist_ok=True); path.write_bytes(raw)
            with self.assertRaisesRegex(ValueError, 'Baseline size/hash differs'):
                merger.compose(base, [(identity, {'id': identity['id']})])
            # IDs are sorted by the unchanged merger; the identity may be
            # encountered before the parent, so either precise preimage guard
            # rejects this invalid same-stage selection before any write.
            with self.assertRaisesRegex(ValueError, 'Baseline size/hash differs|share one baseline'):
                merger.compose(base, [(parent, {'id': parent['id']}), (identity, {'id': identity['id']})])

    def test_lfs_pointer_and_link_source_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'pointer'; path.write_bytes(b'version https://git-lfs.github.com/spec/v1\noid sha256:00\n')
            with self.assertRaisesRegex(ValueError, 'LFS pointer'):
                builder.plain_read(path)
            with mock.patch.object(builder.stat, 'S_ISLNK', return_value=True):
                with self.assertRaisesRegex(ValueError, 'Symlink/reparse'):
                    builder.plain_read(path)


if __name__ == '__main__':
    unittest.main()
