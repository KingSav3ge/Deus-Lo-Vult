"""Explicit alias adoption at source authoring boundaries; no native installation."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import import_registry as registry
import review_1180_campaign_content as campaign
from faction_ids import FactionIds

BASE = 'fd8265efb6c470f3bb40b5c726ec745ebc43dc29'
CATALOGUE = json.loads((ROOT / registry.FACTION_CATALOGUE).read_bytes())
IDS = FactionIds(CATALOGUE)


def binding(namespace='project'):
    return {'namespace': namespace, 'context': registry.FACTION_CONTEXT,
            'catalogue': {'repository_path': registry.FACTION_CATALOGUE,
                          **registry.FACTION_CATALOGUE_PIN}}


def owner(classes, namespace='project'):
    return {'schema_version': 2, 'campaign_id': 'campaign_1180', 'source_commit': BASE,
            'owner': 'Factions & Personalities', 'classes': classes,
            'faction_ids': binding(namespace)}


def link(actors):
    return {'entity_id': 'DLVA-0001', 'editor_faction_ids': actors, 'source_ids': ['S001'],
            'identity_relation': 'reviewed_reference', 'integration_role': 'research_only',
            'mapping_basis': 'explicit source association', 'note': 'Not ownership approval.',
            'automatic_ownership_assignment': False, 'summer_1180_identity_certified': False}


def envelope(actors, namespace='project'):
    return {'schema': 'dlva-editor-reference-links/2', 'faction_ids': binding(namespace),
            'links': [link(actors)]}


def research():
    return {'Master registry': [{'id': 'DLVA-0001', 'canonical_name': 'Research entity'}],
            'Sources': [{'source_id': 'S001'}]}


def copy_admitted_source(root):
    for relative in [registry.FACTION_CATALOGUE] + [p['repository_path'] for p in CATALOGUE['baseline_file_pins']]:
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    # This distinct successor fixture explicitly carries the reviewed7b readset.
    marker = ROOT / 'config/faction-id-receiving-source-7b.json'
    if marker.exists():
        shutil.copyfile(marker, root / 'config/faction-id-receiving-source-7b.json')


def copy_receiving_source(root):
    """Small exact source fixture, not an installed/runtime tree."""
    spec = importlib.util.spec_from_file_location('alias_root_fixture', ROOT/'tools/review_1180_faction_acceptance.py')
    gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
    copy_admitted_source(root)
    relatives = set(gate.PATHS) | {
        campaign.SCENARIO, 'campaigns/writing/1180-first-batch.json',
        'campaigns/scenarios/campaign_1180.json', 'campaigns/events/catalogue.json',
        'campaigns/events/sources.json', 'data/text/campaign_descriptions.txt',
        'config/campaign-bookmarks.json', 'tools/review_1180_campaign_content.py',
        'tools/review_1180_faction_acceptance.py', 'tools/campaign_calendar.py',
        'tools/import_registry.py', 'tools/faction_ids.py',
    }
    for relative in sorted(relatives):
        target = root/relative; target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT/relative, target)


class BoundConsumerTests(unittest.TestCase):
    def test_project_collision_tokens_have_explicit_formed_meaning(self):
        self.assertEqual(registry.native_authoring_ids(['spain', 'russia', 'timurids'], binding(), ROOT),
                         ['dlva_spain_formed', 'dlva_russia_formed', 'dlva_timurid_empire'])

    def test_native_collision_tokens_keep_declared_slot_meaning(self):
        self.assertEqual(registry.native_authoring_ids(['spain', 'russia', 'timurids'], binding('native'), ROOT),
                         ['spain', 'russia', 'timurids'])

    def test_standardized_polities_serialize_to_original_native_keys(self):
        self.assertEqual(registry.native_authoring_ids(['castile', 'novgorod', 'georgia'], binding(), ROOT),
                         ['spain', 'russia', 'timurids'])

    def test_all_93_project_ids_round_trip_in_declared_order(self):
        self.assertEqual(registry.native_authoring_ids(list(IDS.project), binding(), ROOT),
                         list(IDS.project.values()))

    def test_missing_context_is_not_guessed(self):
        value = binding(); del value['context']
        with self.assertRaises(ValueError): registry.native_authoring_ids(['spain'], value, ROOT)

    def test_wrong_context_is_rejected(self):
        value = binding(); value['context'] = 'other_donor'
        with self.assertRaises(ValueError): registry.native_authoring_ids(['spain'], value, ROOT)

    def test_missing_and_pool_namespaces_are_rejected(self):
        for namespace in (None, 'pool', 'pool_legacy', 'auto'):
            with self.subTest(namespace=namespace):
                value = binding(); value['namespace'] = namespace
                with self.assertRaises(ValueError): registry.native_authoring_ids(['spain'], value, ROOT)

    def test_unknown_and_duplicate_ids_are_rejected(self):
        for values in (['Castile'], ['unknown'], ['castile', 'castile']):
            with self.subTest(values=values):
                with self.assertRaises(ValueError): registry.native_authoring_ids(values, binding(), ROOT)

    def test_research_entity_ids_are_not_faction_aliases(self):
        with self.assertRaises(ValueError): registry.native_authoring_ids(['DLVA-0001'], binding(), ROOT)

    def test_changed_binding_cannot_self_admit_catalogue(self):
        value = binding(); value['catalogue']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'catalogue binding'):
            registry.native_authoring_ids(['castile'], value, ROOT)

    def test_catalogue_size_has_strict_integer_type(self):
        value = binding(); value['catalogue']['bytes'] = float(value['catalogue']['bytes'])
        with self.assertRaisesRegex(ValueError, 'catalogue binding'):
            registry.native_authoring_ids(['castile'], value, ROOT)

    def test_catalogue_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); copy_admitted_source(root)
            with (root / registry.FACTION_CATALOGUE).open('ab') as stream: stream.write(b'\n')
            with self.assertRaisesRegex(ValueError, 'catalogue bytes'):
                registry.native_authoring_ids(['castile'], binding(), root)

    def test_receiving_source_drift_is_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); copy_admitted_source(root)
            with (root / 'README.md').open('ab') as stream: stream.write(b'\n')
            with self.assertRaisesRegex(ValueError, 'Receiving source differs'):
                registry.native_authoring_ids(['castile'], binding(), root)


class ClassificationConsumerTests(unittest.TestCase):
    def test_legacy_classification_retains_exact_native_json(self):
        values = {'spain': 'major', 'russia': 'minor', 'timurids': None}
        document = owner(values, 'native'); document.pop('faction_ids'); document['schema_version'] = 1
        before = json.dumps(values, separators=(',', ':')).encode()
        self.assertEqual(json.dumps(campaign.classes_from_owner(document, values, BASE),
                                    separators=(',', ':')).encode(), before)

    def test_explicit_project_and_native_versions_have_same_native_output(self):
        values = {'spain': 'major', 'russia': 'minor', 'timurids': None}
        project = {IDS.native[k]: v for k, v in values.items()}
        self.assertEqual(campaign.classes_from_owner(owner(project), values, BASE), values)
        self.assertEqual(campaign.classes_from_owner(owner(values, 'native'), values, BASE), values)

    def test_namespace_collision_cannot_satisfy_wrong_native_coverage(self):
        with self.assertRaisesRegex(ValueError, 'exactly the selected native'):
            campaign.classes_from_owner(owner({'spain': 'major'}), {'spain'}, BASE)

    def test_version_two_requires_binding_and_exact_fields(self):
        for change in ('missing', 'extra', 'bool_version'):
            with self.subTest(change=change):
                document = owner({'castile': 'major'})
                if change == 'missing': document.pop('faction_ids')
                elif change == 'extra': document['guess_context'] = True
                else: document['schema_version'] = True
                with self.assertRaises(ValueError): campaign.classes_from_owner(document, {'spain'}, BASE)

    def test_original_owner_source_and_classification_guards_remain(self):
        for field, value in [('owner', 'other'), ('source_commit', '0'*40), ('classes', {'castile': True})]:
            with self.subTest(field=field):
                document = owner({'castile': 'major'}); document[field] = value
                with self.assertRaises(ValueError): campaign.classes_from_owner(document, {'spain'}, BASE)

    def test_duplicate_json_keys_remain_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON key'):
            campaign.unique_json(b'{"classes":{"castile":"major","castile":"minor"}}')

    def test_native_selection_bytes_and_actor_body_remain_exact(self):
        raw = (b'campaign imperial_campaign\r\nplayable\r\n\tspain\r\n\trussia\r\nend\r\n'
               b'unlockable\r\n\ttimurids\r\nend\r\nnonplayable\r\n\tslave\r\nend\r\n'
               b'start_date 1180 summer\r\nfaction spain, balanced smith\r\ndenari 1234\r\n'
               b'faction russia, balanced smith\r\nfaction timurids, balanced smith\r\nfaction slave, balanced smith\r\n')
        native = {'spain': 'major', 'russia': 'minor', 'timurids': 'major', 'slave': None}
        project = {IDS.native[k]: v for k, v in native.items()}
        resolved = campaign.classes_from_owner(owner(project), native, BASE)
        actual = campaign.exclude_minors(raw, resolved)
        self.assertEqual(actual, campaign.exclude_minors(raw, native))
        self.assertEqual(campaign.selector(actual)['body'], campaign.selector(raw)['body'])

    def test_dependent_faction_acceptance_consumes_version_two(self):
        spec = importlib.util.spec_from_file_location('alias_dependent_acceptance', ROOT/'tools/review_1180_faction_acceptance.py')
        gate = importlib.util.module_from_spec(spec); spec.loader.exec_module(gate)
        raw, api = gate.load(ROOT)
        default = gate.review(raw, api, BASE)
        legacy = default['classification_template']
        legacy['classes'] = {k: ('major' if k != 'slave' else None) for k in legacy['classes']}
        document = owner({IDS.native[k]: v for k, v in legacy['classes'].items()})
        self.assertEqual(gate.review(raw, api, BASE, document), gate.review(raw, api, BASE, legacy))


class RegistryLinkConsumerTests(unittest.TestCase):
    def read_links(self, value, root=ROOT):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'links.json'; path.write_text(json.dumps(value))
            return registry.reviewed_links(path, research(), set(IDS.native), root)

    def test_legacy_list_preserves_all_link_fields(self):
        row = link(['spain', 'russia', 'timurids'])
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            copy_admitted_source(root)
            target = root / 'data/descr_sm_factions.txt'
            target.parent.mkdir()
            shutil.copyfile(ROOT / 'data/descr_sm_factions.txt', target)
            self.assertEqual(self.read_links([row], root), {'DLVA-0001': row})

    def test_project_links_preserve_research_id_and_non_id_data(self):
        source = envelope(['castile', 'novgorod', 'georgia']); original = copy.deepcopy(source)
        self.assertEqual(self.read_links(source), {'DLVA-0001': link(['spain', 'russia', 'timurids'])})
        self.assertEqual(source, original)

    def test_native_links_and_project_links_emit_identical_crosswalk_rows(self):
        self.assertEqual(self.read_links(envelope(['castile', 'novgorod', 'georgia'])),
                         self.read_links(envelope(['spain', 'russia', 'timurids'], 'native')))

    def test_empty_links_still_validate_source_binding(self):
        value = envelope([]); value['links'] = []; value['faction_ids']['context'] = 'other'
        with self.assertRaises(ValueError): self.read_links(value)

    def test_reference_and_identity_approval_guards_remain(self):
        for field, value in [('source_ids', []), ('summer_1180_identity_certified', True),
                             ('automatic_ownership_assignment', True), ('entity_id', 'DLVA-9999')]:
            with self.subTest(field=field):
                document = envelope(['castile']); document['links'][0][field] = value
                with self.assertRaises(ValueError): self.read_links(document)

    def test_duplicate_link_actors_are_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Duplicate authoring'):
            self.read_links(envelope(['castile', 'castile']))

    def test_unknown_envelope_keys_and_versions_are_rejected(self):
        for change in ('extra', 'version'):
            value = envelope(['castile'])
            if change == 'extra': value['default_namespace'] = 'native'
            else: value['schema'] = 'dlva-editor-reference-links/3'
            with self.assertRaises(ValueError): self.read_links(value)

    def test_duplicate_envelope_json_keys_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'links.json'
            path.write_text('{"schema":"dlva-editor-reference-links/2","schema":"other"}')
            with self.assertRaisesRegex(ValueError, 'Duplicate reference-link JSON key'):
                registry.reviewed_links(path, research(), set(IDS.native), ROOT)

    def test_import_cache_cannot_reuse_same_tokens_in_another_namespace(self):
        class ReachedAfterCache(Exception): pass
        class Snapshot:
            def __iter__(self): raise ReachedAfterCache()
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); copy_admitted_source(root)
            (root/'data').mkdir(); (root/'Ascendance_AI').mkdir()
            (root/'Ascendance_AI/personalities.json').write_text('{}')
            (root/'CURRENT-BUILD.json').write_text('{"native_data":{}}')
            workbook = root/'book.xlsx'; workbook.write_bytes(b'authoring test fixture')
            links = root/'links.json'; links.write_text(json.dumps(envelope(['spain'], 'native')))
            prior = {'workbook_sha256': registry.sha(workbook), 'registry_version': 'fixture',
                     'editor_reference_links_sha256': registry.sha(links), 'cache_marker': 'accepted prior'}
            (root/'historical-registry/import-receipt.json').write_text(json.dumps(prior))
            data = research(); data['1180-01-01'] = Snapshot()
            def csv_input(path):
                if path.name == 'HISTORICAL-FACTION-REGISTRY.csv': return [{'id':'DLVA-0001','canonical_name':'Research entity'}]
                if path.name == 'registry-editor-crosswalk.csv': return []
                if path.name == 'FACTION-ROSTER.csv':
                    return [{'canonical_id':k,'owned_regions':'0'} for k in ('spain','dlva_spain_formed')]
                raise AssertionError(path)
            with mock.patch.object(registry, 'load_book', return_value=('fixture', data, 0, [])), \
                 mock.patch.object(registry, 'validate'), mock.patch.object(registry, 'csv_read', side_effect=csv_input):
                self.assertEqual(registry.import_book(workbook, root, links), prior)
                links.write_text(json.dumps(envelope(['spain'], 'project')))
                with self.assertRaises(ReachedAfterCache): registry.import_book(workbook, root, links)
                # A now-stale source must fail even if the cache's input hash matches.
                links.write_text(json.dumps(envelope(['spain'], 'native')))
                with (root/'README.md').open('ab') as stream: stream.write(b'\n')
                with self.assertRaisesRegex(ValueError, 'Receiving source differs'):
                    registry.import_book(workbook, root, links)


class CommandLineConsumerTests(unittest.TestCase):
    def documents(self):
        native = {key: ('minor' if key in {'spain', 'russia', 'timurids'} else
                        None if key == 'slave' else 'major') for key in IDS.native}
        legacy = owner(native, 'native'); legacy.pop('faction_ids'); legacy['schema_version'] = 1
        project = owner({IDS.native[key]: value for key, value in native.items()})
        return legacy, project

    def run_cli(self, folder, root, document, label, tool='review_1180_campaign_content.py', selector=True):
        path = folder/(label+'-owner.json'); raw = (json.dumps(document)+'\n').encode(); path.write_bytes(raw)
        report, selected = folder/(label+'-report.json'), folder/(label+'-selector.txt')
        argv = [sys.executable, '-I', '-B', str(ROOT/'tools'/tool), '--root', str(root),
                '--baseline-commit', BASE, '--classifications', str(path),
                '--classifications-sha256', hashlib.sha256(raw).hexdigest(), '--report-new', str(report)]
        if selector: argv += ['--selector-new', str(selected)]
        process = subprocess.run(argv, capture_output=True, timeout=30)
        return process, report, selected

    def test_real_cli_project_selector_matches_legacy_native_bytes(self):
        legacy, project = self.documents()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            old, old_report, old_selector = self.run_cli(folder, ROOT, legacy, 'v1')
            new, new_report, new_selector = self.run_cli(folder, ROOT, project, 'v2')
            self.assertIn(old.returncode, (0, 2), old.stderr.decode())
            self.assertEqual(new.returncode, old.returncode, new.stderr.decode())
            self.assertEqual(new_selector.read_bytes(), old_selector.read_bytes())
            parsed = campaign.selector(new_selector.read_bytes())
            self.assertEqual(parsed['body'], campaign.selector((ROOT/campaign.SCENARIO).read_bytes())['body'])
            self.assertTrue({'spain', 'russia', 'timurids'} <= set(parsed['lists']['nonplayable']))
            self.assertEqual(json.loads(new_report.read_bytes())['classification_request'],
                             json.loads(old_report.read_bytes())['classification_request'])

    def test_review_checks_actual_receiving_root_not_clean_tool_checkout(self):
        _, document = self.documents()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); copy_receiving_source(root)
            result = campaign.review(root, BASE, document)
            self.assertEqual(result['classification_request']['classes'], self.documents()[0]['classes'])
            with (root/'README.md').open('ab') as stream: stream.write(b'\n')
            with self.assertRaisesRegex(ValueError, 'Receiving source differs: README.md'):
                campaign.review(root, BASE, document)

    def test_real_campaign_cli_rejects_alternate_root_drift_before_outputs(self):
        _, document = self.documents()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory); root = folder/'receiver'; root.mkdir(); copy_receiving_source(root)
            with (root/'README.md').open('ab') as stream: stream.write(b'\n')
            process, report, selected = self.run_cli(folder, root, document, 'drift')
            self.assertEqual(process.returncode, 1)
            self.assertIn(b'Receiving source differs: README.md', process.stderr)
            self.assertFalse(report.exists()); self.assertFalse(selected.exists())

    def test_dependent_faction_cli_checks_selected_receiving_root(self):
        _, document = self.documents()
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory); root = folder/'receiver'; root.mkdir(); copy_receiving_source(root)
            process, report, _ = self.run_cli(folder, root, document, 'accepted',
                tool='review_1180_faction_acceptance.py', selector=False)
            self.assertEqual(process.returncode, 2, process.stderr.decode())
            self.assertTrue(report.is_file())
            with (root/'README.md').open('ab') as stream: stream.write(b'\n')
            process, report, _ = self.run_cli(folder, root, document, 'rejected',
                tool='review_1180_faction_acceptance.py', selector=False)
            self.assertEqual(process.returncode, 1)
            self.assertIn(b'Receiving source differs: README.md', process.stderr)
            self.assertFalse(report.exists())


if __name__ == '__main__':
    unittest.main()
