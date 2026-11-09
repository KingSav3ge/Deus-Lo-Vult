"""Offline selection/text guards; synthetic classes are never faction decisions."""
import copy
from contextlib import redirect_stdout
import importlib.util
import json
import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import review_1180_campaign_content as content

BASELINE = '4775755c619785198c7e727b5dd943c3b48de4da'
SMALL = (b'; retained comment\r\ncampaign imperial_campaign\r\nplayable\r\n'
         b'\talpha ; actor comment\r\n\tbeta\r\nend\r\nunlockable\r\n\tgamma\r\nend\r\n'
         b'nonplayable\r\n\tslave\r\nend\r\nstart_date 1180 summer\r\ntimescale 0.50\r\n'
         b'faction alpha, balanced smith\r\ndenari 10000\r\n'
         b'faction beta, balanced smith\r\nsettlement\r\n{\r\nregion Town\r\n}\r\n'
         b'faction gamma, balanced smith\r\nfaction slave, balanced smith\r\n')


def owner(classes):
    return {'schema_version': 1, 'campaign_id': 'campaign_1180', 'source_commit': BASELINE,
            'owner': 'Factions & Personalities', 'classes': classes}


def faulty_writes(predicate, action, opened=None):
    """Exercise real exclusive files while injecting a fault in selected writes."""
    real_open = Path.open

    class Writer:
        def __init__(self, stream):
            self.stream = stream

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return self.stream.__exit__(*args)

        def write(self, raw):
            return action(self.stream, raw)

        def flush(self):
            return self.stream.flush()

    def open_file(path, mode='r', *args, **kwargs):
        stream = real_open(path, mode, *args, **kwargs)
        if mode == 'xb':
            if opened is not None:
                opened.append(path)
            if predicate(path):
                return Writer(stream)
        return stream

    return mock.patch.object(Path, 'open', new=open_file)


class SelectorTests(unittest.TestCase):
    def test_three_lists_and_world_bodies_are_distinct(self):
        parsed = content.selector(SMALL)
        self.assertEqual(parsed['lists'], {'playable': ['alpha', 'beta'],
                                         'unlockable': ['gamma'], 'nonplayable': ['slave']})
        self.assertEqual(parsed['body_actors'], ['alpha', 'beta', 'gamma', 'slave'])

    def test_minor_demotion_in_both_lists_preserves_complete_body_and_comments(self):
        result = content.exclude_minors(SMALL, {'alpha': 'minor', 'beta': 'major',
                                               'gamma': 'minor', 'slave': None})
        parsed = content.selector(result)
        self.assertEqual(parsed['lists'], {'playable': ['beta'], 'unlockable': [],
                                         'nonplayable': ['slave', 'alpha', 'gamma']})
        self.assertEqual(parsed['body'], content.selector(SMALL)['body'])
        self.assertEqual(result.count(b'\talpha ; actor comment\r\n'), 1)
        self.assertIn(b'; retained comment\r\n', result)

    def test_all_major_is_exact_noop(self):
        self.assertEqual(content.exclude_minors(SMALL, dict.fromkeys(['alpha', 'beta', 'gamma', 'slave'], 'major')), SMALL)

    def test_existing_nonplayable_major_is_never_promoted(self):
        result = content.exclude_minors(SMALL, {'alpha': 'major', 'beta': 'minor',
                                               'gamma': 'major', 'slave': 'major'})
        self.assertIn('slave', content.selector(result)['lists']['nonplayable'])

    def test_unknown_selectable_blocks_output(self):
        with self.assertRaisesRegex(ValueError, 'unclassified'):
            content.exclude_minors(SMALL, dict.fromkeys(['alpha', 'beta', 'gamma', 'slave']))

    def test_null_does_not_mean_minor(self):
        parsed = content.selector(SMALL)
        review = content.selection_review(parsed, {'alpha': None, 'beta': 'minor', 'gamma': 'major'})
        self.assertEqual(review['minor_selectable'], ['beta'])
        self.assertEqual(review['unknown_selectable'], ['alpha'])

    def test_missing_extra_and_wrong_class_rejected(self):
        cases = [dict.fromkeys(['alpha', 'beta', 'gamma'], 'major'),
                 dict.fromkeys(['alpha', 'beta', 'gamma', 'slave', 'extra'], 'major'),
                 {'alpha': 'Kingdom', 'beta': 'major', 'gamma': 'major', 'slave': None}]
        for value in cases:
            with self.subTest(value=value), self.assertRaises(ValueError):
                content.exclude_minors(SMALL, value)

    def test_duplicate_or_cross_list_actor_rejected(self):
        for before, after in [(b'\tbeta\r\n', b'\talpha\r\n'), (b'\tgamma\r\n', b'\talpha\r\n')]:
            with self.subTest(before=before), self.assertRaises(ValueError):
                content.selector(SMALL.replace(before, after))

    def test_missing_nested_and_unterminated_lists_rejected(self):
        for value in [SMALL.replace(b'unlockable\r\n', b'\r\n'),
                      SMALL.replace(b'\tbeta\r\n', b'nonplayable\r\n'),
                      SMALL.replace(b'\tslave\r\nend\r\n', b'\tslave\r\n')]:
            with self.subTest(value=value), self.assertRaises(ValueError):
                content.selector(value)

    def test_technical_rebel_selection_rejected(self):
        with self.assertRaisesRegex(ValueError, 'technical'):
            content.selector(SMALL.replace(b'\tbeta\r\n', b'\tbeta\r\n\tslave\r\n')
                             .replace(b'nonplayable\r\n\tslave\r\n', b'nonplayable\r\n'))

    def test_native_body_without_selector_rejected(self):
        with self.assertRaisesRegex(ValueError, 'absent'):
            content.selector(SMALL + b'faction omitted, balanced smith\r\n')

    def test_classification_provenance_version_and_exact_coverage_required(self):
        classes = dict.fromkeys(content.selector(SMALL)['entries'])
        good = owner(classes)
        self.assertEqual(content.classes_from_owner(good, classes, BASELINE), classes)
        for key, value in [('schema_version', True), ('source_commit', '0' * 40),
                           ('owner', 'inferred'), ('campaign_id', 'campaign_1060'),
                           ('classes', {'alpha': 'major'})]:
            bad = copy.deepcopy(good)
            bad[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                content.classes_from_owner(bad, classes, BASELINE)

    def test_duplicate_json_keys_rejected(self):
        with self.assertRaisesRegex(ValueError, 'duplicate JSON'):
            content.unique_json(b'{"classes":{"alpha":"major","alpha":"minor"}}')

    def test_non_scalar_classification_rejected(self):
        classes = dict.fromkeys(content.selector(SMALL)['entries'], 'major')
        classes['alpha'] = []
        with self.assertRaisesRegex(ValueError, 'classification must'):
            content.classes_from_owner(owner(classes), classes, BASELINE)


class PackageTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='dlva-content-review-')
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        paths = [content.SCENARIO, 'campaigns/writing/1180-first-batch.json',
                 'campaigns/scenarios/campaign_1180.json', 'campaigns/events/catalogue.json',
                 'campaigns/events/sources.json', 'data/text/campaign_descriptions.txt',
                 'config/campaign-bookmarks.json']
        for path in paths:
            output = self.root / path
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, output)

    def update(self, path, change):
        target = self.root / path
        data = content.unique_json(target.read_bytes())
        change(data)
        target.write_text(json.dumps(data), encoding='utf-8')

    def report(self, classes=None, start=None):
        return content.review(self.root, BASELINE, classes, start)

    def all_major(self):
        actors = content.selector((self.root / content.SCENARIO).read_bytes())['entries']
        return owner(dict.fromkeys(actors, 'major'))  # Synthetic only, never a real classification.

    def selector_request(self):
        document = self.all_major()
        document['classes']['england'] = 'minor'  # Synthetic emitter probe only.
        classifications = self.root / 'synthetic-output-classes.json'
        classifications.write_text(json.dumps(document), encoding='utf-8')
        report, output = self.root / 'completed-report.json', self.root / 'new-selector.txt'
        original = (self.root / content.SCENARIO).read_bytes()
        expected = content.exclude_minors(original, document['classes'])
        args = ['--root', str(self.root), '--baseline-commit', BASELINE, '--report-new', str(report),
                '--selector-new', str(output), '--classifications', str(classifications),
                '--classifications-sha256', content.digest(classifications.read_bytes())['sha256']]
        return args, report, output, expected

    def assert_failed_without_report(self, args, report):
        stdout = io.StringIO()
        with redirect_stdout(stdout):
            self.assertEqual(content.main(args), 1)
        self.assertFalse(report.exists())
        self.assertEqual(stdout.getvalue(), '')

    def prepared_native(self):
        path = ROOT / 'tools/render_campaign_description_bodies.py'
        spec = importlib.util.spec_from_file_location('content_review_renderer', path)
        renderer = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(renderer)
        old = self.root / 'data/text/campaign_descriptions.txt'
        output = self.root / 'prepared.txt'
        renderer.render(old, self.root / 'campaigns/writing/1180-first-batch.json', output)
        old.write_bytes(output.read_bytes())

    def test_actual_source_reports_unknown_classes_stale_text_and_fixture_calendar(self):
        before = {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        report = self.report()
        self.assertEqual(report['selection']['counts'], {'playable': 65, 'unlockable': 0, 'nonplayable': 28})
        self.assertEqual(len(report['selection']['unknown_selectable']), 65)
        self.assertEqual(report['writing']['stale_native_description_count'], 12)
        self.assertEqual(report['writing']['executable_events'], 0)
        self.assertEqual(report['calendar']['native_fixture_timescale'], '0.50')
        self.assertFalse(report['content_bindings_satisfied'])
        self.assertTrue(all(w['status'] == 'start_unresolved' for w in report['writing']['chronicle_windows']))
        self.assertEqual(before, {p: p.read_bytes() for p in self.root.rglob('*') if p.is_file()})

    def test_all_compatible_inputs_remove_source_holds_without_native_success_claim(self):
        self.prepared_native()
        path = self.root / content.SCENARIO
        path.write_bytes(path.read_bytes().replace(b'timescale 0.50', b'timescale 0.250'))
        report = self.report(self.all_major(), '1180-07-01')
        self.assertEqual(report['holds'], [])
        self.assertTrue(report['content_bindings_satisfied'])
        self.assertFalse(report['native_activated'])
        self.assertEqual(report['native_runtime'], 'UNRUN')
        self.assertEqual(report['writing']['stale_native_description_count'], 0)

    def test_review_date_does_not_retime_events_or_choose_official_date(self):
        report = self.report(start='1180-07-01')
        events = {e['event_id']: e for e in report['writing']['chronicle_windows']}
        self.assertEqual(events['CE-1180-GELNHAUSEN']['status'], 'pre_start_context_only')
        self.assertEqual(events['CE-1180-FRENCH-CROWN']['source_precision'], 'month')
        self.assertEqual(events['CE-1180-FRENCH-CROWN']['source_earliest'], '1180-09-01')
        self.assertEqual(events['CE-1180-FRENCH-CROWN']['source_latest'], '1180-09-30')
        self.assertTrue(all(e['execute'] is False for e in events.values()))
        self.assertFalse(report['calendar']['review_start_is_official_date'])

    def test_packet_scenario_drift_rejected(self):
        self.update('campaigns/scenarios/campaign_1180.json', lambda d: d['opening_message'].update(body='different'))
        with self.assertRaisesRegex(ValueError, 'text differ'):
            self.report()

    def test_unsupported_event_activation_rejected(self):
        self.update('campaigns/events/catalogue.json', lambda d: d[-1]['execution'].update(adapter='guessed_api'))
        with self.assertRaisesRegex(ValueError, 'unsupported adapter'):
            self.report()

    def test_unsupported_draft_effect_rejected(self):
        for path, key in [('campaigns/writing/1180-first-batch.json', 'event_proposals'),
                          ('campaigns/scenarios/campaign_1180.json', 'campaign_event_proposals')]:
            self.update(path, lambda d, key=key: d[key][0].update(effects=['money']))
        with self.assertRaisesRegex(ValueError, 'unsupported adapter'):
            self.report()

    def test_world_state_news_substitution_rejected(self):
        self.update('campaigns/events/catalogue.json', lambda d: d[-1]['player_text'].update(presentation='news'))
        with self.assertRaisesRegex(ValueError, 'world-state news'):
            self.report()

    def test_unknown_event_actor_rejected(self):
        self.update('campaigns/events/catalogue.json', lambda d: d[-1].update(actor_ids=['merged_away_actor']))
        with self.assertRaisesRegex(ValueError, 'actor absent'):
            self.report()

    def test_selection_policy_drift_rejected_even_when_packet_and_scenario_agree(self):
        for path, key in [('campaigns/writing/1180-first-batch.json', 'selection_policy'),
                          ('campaigns/scenarios/campaign_1180.json', 'campaign_selection_policy')]:
            self.update(path, lambda d, key=key: d[key].update(minor_factions_unlockable=True))
        with self.assertRaisesRegex(ValueError, 'minor selection policy'):
            self.report()

    def test_title_key_cannot_replace_description_binding(self):
        self.update('campaigns/writing/1180-first-batch.json',
                    lambda d: d['descriptions'][0].update(localization_key='IMPERIAL_CAMPAIGN_ENGLAND_TITLE'))
        with self.assertRaisesRegex(ValueError, 'description key'):
            self.report()

    def test_missing_source_rejected(self):
        self.update('campaigns/events/sources.json', lambda d: d.pop())
        with self.assertRaisesRegex(ValueError, 'source'):
            self.report()

    def test_duplicate_description_rejected(self):
        self.update('campaigns/writing/1180-first-batch.json', lambda d: d['descriptions'].append(d['descriptions'][0]))
        with self.assertRaisesRegex(ValueError, 'duplicate description'):
            self.report()

    def test_wrong_selected_schedule_rejected(self):
        self.update('config/campaign-bookmarks.json', lambda d: d['selected_bookmarks'][0].update(year=1066))
        with self.assertRaisesRegex(ValueError, 'selected schedule'):
            self.report()

    def test_invalid_or_other_year_review_date_rejected(self):
        for start in ['1180-02-30', '1181-01-01']:
            with self.subTest(start=start), self.assertRaises(ValueError):
                self.report(start=start)

    def test_cli_held_report_exit_two_and_existing_output_preserved(self):
        output = self.root / 'report.json'
        args = ['--root', str(self.root), '--baseline-commit', BASELINE, '--report-new', str(output)]
        self.assertEqual(content.main(args), 2)
        before = output.read_bytes()
        self.assertEqual(content.main(args), 1)
        self.assertEqual(output.read_bytes(), before)

    def test_isolated_cli_process_resolves_pinned_sibling_calendar_module(self):
        output = self.root / 'isolated-cli.json'
        args = [sys.executable, '-I', '-B', ROOT / 'tools/review_1180_campaign_content.py',
                '--root', self.root, '--baseline-commit', BASELINE, '--report-new', output]
        run = subprocess.run(args, capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(run.returncode, 2, run.stderr)
        report = content.unique_json(output.read_bytes())
        self.assertEqual(report['baseline_commit'], BASELINE)
        expected = content.digest((ROOT / 'tools/campaign_calendar.py').read_bytes())
        self.assertEqual(report['implementation']['calendar_module'], expected)

    def test_cli_compatible_review_exit_zero_still_reports_unrun_native(self):
        self.prepared_native()
        path = self.root / content.SCENARIO
        path.write_bytes(path.read_bytes().replace(b'timescale 0.50', b'timescale 0.25'))
        classifications = self.root / 'synthetic-classes.json'
        classifications.write_text(json.dumps(self.all_major()), encoding='utf-8')
        output = self.root / 'report.json'
        result = content.main(['--root', str(self.root), '--baseline-commit', BASELINE,
                               '--report-new', str(output), '--classifications', str(classifications),
                               '--classifications-sha256', content.digest(classifications.read_bytes())['sha256']])
        self.assertEqual(result, 0)
        report = content.unique_json(output.read_bytes())
        self.assertEqual(report['holds'], [])
        self.assertEqual(report['native_runtime'], 'UNRUN')
        self.assertFalse(report['native_activated'])

    def test_cli_no_classification_prevents_native_output_and_partial_report(self):
        output, native = self.root / 'report.json', self.root / 'new-strat.txt'
        result = content.main(['--root', str(self.root), '--baseline-commit', BASELINE,
                               '--report-new', str(output), '--selector-new', str(native)])
        self.assertEqual(result, 1)
        self.assertFalse(output.exists())
        self.assertFalse(native.exists())

    def test_cli_pinned_synthetic_minor_classes_render_only_new_selector(self):
        document = self.all_major()
        document['classes']['england'] = 'minor'  # Synthetic policy probe, not a historical decision.
        path = self.root / 'synthetic-classes.json'
        path.write_text(json.dumps(document), encoding='utf-8')
        report, output = self.root / 'report.json', self.root / 'new-strat.txt'
        original = (self.root / content.SCENARIO).read_bytes()
        args = ['--root', str(self.root), '--baseline-commit', BASELINE, '--report-new', str(report),
                '--selector-new', str(output), '--classifications', str(path),
                '--classifications-sha256', content.digest(path.read_bytes())['sha256']]
        self.assertEqual(content.main(args), 2)  # Other real text/calendar holds remain.
        self.assertNotIn('england', content.selector(output.read_bytes())['lists']['playable'])
        self.assertIn('england', content.selector(output.read_bytes())['lists']['nonplayable'])
        self.assertEqual((self.root / content.SCENARIO).read_bytes(), original)
        self.assertEqual(content.selector(original)['body'], content.selector(output.read_bytes())['body'])
        receipt = content.unique_json(report.read_bytes())
        self.assertTrue(receipt['staged_selector']['bytes_verified'])
        self.assertEqual({key: receipt['staged_selector'][key] for key in ('bytes', 'sha256')},
                         content.digest(output.read_bytes()))
        pending = list(self.root.glob('.' + report.name + '.*.pending'))
        if content.os.name == 'nt':
            self.assertEqual(pending, [])  # Successful rename consumed staging.
        else:
            self.assertEqual(len(pending), 1)
            self.assertEqual(pending[0].read_bytes(), report.read_bytes())
            self.assertTrue(pending[0].samefile(report))

    def test_short_selector_write_preserves_partial_without_completed_report(self):
        args, report, output, expected = self.selector_request()
        with faulty_writes(lambda path: path == output, lambda stream, raw: stream.write(raw[:-1])):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected[:-1])
        self.assertEqual(list(self.root.glob('.' + report.name + '.*.pending')), [])

    def test_selector_readback_detects_truncation_even_with_full_write_count(self):
        args, report, output, expected = self.selector_request()

        def truncate_but_claim_full(stream, raw):
            stream.write(raw[:-1])
            return len(raw)

        with faulty_writes(lambda path: path == output, truncate_but_claim_full):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected[:-1])
        self.assertEqual(list(self.root.glob('.' + report.name + '.*.pending')), [])

    def test_second_write_failure_keeps_verified_selector_and_partial_report_stage(self):
        args, report, output, expected = self.selector_request()
        opened = []

        def partial_then_fail(stream, raw):
            stream.write(raw[:7])
            raise OSError('injected second-write failure')

        with faulty_writes(lambda path: path.name.endswith('.pending'), partial_then_fail, opened):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected)
        self.assertEqual(len(opened), 2)
        self.assertEqual(opened[0], output)
        pending = list(self.root.glob('.' + report.name + '.*.pending'))
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].stat().st_size, 7)

    def test_short_report_stage_is_never_published(self):
        args, report, output, expected = self.selector_request()
        with faulty_writes(lambda path: path.name.endswith('.pending'),
                           lambda stream, raw: stream.write(raw[:7])):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected)
        pending = list(self.root.glob('.' + report.name + '.*.pending'))
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].stat().st_size, 7)

    def test_report_readback_rejects_truncation_despite_full_write_count(self):
        args, report, output, expected = self.selector_request()

        def truncate_but_claim_full(stream, raw):
            stream.write(raw[:7])
            return len(raw)

        with faulty_writes(lambda path: path.name.endswith('.pending'), truncate_but_claim_full):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected)
        pending = list(self.root.glob('.' + report.name + '.*.pending'))
        self.assertEqual(len(pending), 1)
        self.assertEqual(pending[0].stat().st_size, 7)

    def test_report_created_during_publication_is_never_overwritten(self):
        args, report, output, expected = self.selector_request()
        real_commit = content.commit_report_stage

        def concurrent_report(pending, target):
            target.write_bytes(b'preserve unrelated concurrent report')
            real_commit(pending, target)

        stdout = io.StringIO()
        with mock.patch.object(content, 'commit_report_stage', side_effect=concurrent_report), redirect_stdout(stdout):
            self.assertEqual(content.main(args), 1)
        self.assertEqual(stdout.getvalue(), '')
        self.assertEqual(report.read_bytes(), b'preserve unrelated concurrent report')
        self.assertEqual(output.read_bytes(), expected)
        self.assertEqual(len(list(self.root.glob('.' + report.name + '.*.pending'))), 1)

    def test_publication_failure_preserves_verified_stage_without_completed_report(self):
        args, report, output, expected = self.selector_request()
        with mock.patch.object(content, 'commit_report_stage', side_effect=OSError('injected publication failure')):
            self.assert_failed_without_report(args, report)
        self.assertEqual(output.read_bytes(), expected)
        pending = list(self.root.glob('.' + report.name + '.*.pending'))
        self.assertEqual(len(pending), 1)
        receipt = content.unique_json(pending[0].read_bytes())
        self.assertTrue(receipt['staged_selector']['bytes_verified'])
        self.assertEqual(receipt['staged_selector']['sha256'], content.digest(expected)['sha256'])

    def test_cli_changed_owner_hash_rejected_before_output(self):
        path = self.root / 'classes.json'
        path.write_text(json.dumps(self.all_major()), encoding='utf-8')
        output = self.root / 'report.json'
        self.assertEqual(content.main(['--root', str(self.root), '--baseline-commit', BASELINE,
                                      '--report-new', str(output), '--classifications', str(path),
                                      '--classifications-sha256', '0' * 64]), 1)
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
