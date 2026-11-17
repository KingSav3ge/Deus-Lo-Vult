"""Synthetic transport/refusal cases, not project source or native validation."""
import copy
import hashlib
import importlib.util
import json
import lzma
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('handoff_original', Path(__file__).with_name('handoff_v1.py'))
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.patch = b'diff --git a/docs/new.md b/docs/new.md\nnew file mode 100644\n--- /dev/null\n+++ b/docs/new.md\n@@ -0,0 +1 @@\n+original synthetic text\n'
        self.commit = ('tree ' + '1' * 40 + '\nparent ' + api.BASE +
                       '\nauthor Synthetic <fixture@example.invalid> 1 +0000\n'
                       'committer Synthetic <fixture@example.invalid> 1 +0000\n\nSynthetic\n').encode()
        self.stats = {'inputs': 1, 'bytes': 1, 'binding': '2' * 64, 'native_files': 1, 'provider_routes': 1}
        self.context, self.stream = api.make_context(self.patch, self.commit, ['docs/new.md'], self.stats)

    def valid(self):
        return api.validate(self.context, self.stream, self.commit)

    def refuse(self, code):
        with self.assertRaisesRegex(api.Refused, code):
            self.valid()

    def test_exact_roundtrip(self):
        result, raw = self.valid()
        self.assertEqual(raw, self.patch)
        self.assertEqual(result['status'], 'MATCH_EXACT_TRANSPORT_NOT_SOURCE_ADMISSION')
        self.assertFalse(result['publication_authorized'])

    def test_deterministic_stream_and_context(self):
        self.assertEqual(api.make_context(self.patch, self.commit, ['docs/new.md'], self.stats),
                         (self.context, self.stream))

    def test_wrong_base(self):
        self.context['base'] = '0' * 40
        self.refuse('WRONG_VERSION_OR_BASE')

    def test_wrong_base_tree(self):
        self.context['base_tree'] = '0' * 40
        self.refuse('WRONG_VERSION_OR_BASE')

    def test_extra_descriptor_field(self):
        self.context['approve'] = True
        self.refuse('HANDOFF_FIELD_MEMBERSHIP')

    def test_modified_stream(self):
        self.stream += b'extra'
        self.refuse('STREAM_PIN_DIFFERS')

    def test_trailing_stream_even_if_repinned(self):
        self.stream += b'extra'
        self.context['stream'].update(api.pin(self.stream))
        self.refuse('PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')

    def test_concatenated_stream_even_if_repinned(self):
        self.stream += self.stream
        self.context['stream'].update(api.pin(self.stream))
        self.refuse('PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')

    def test_truncated_stream_even_if_repinned(self):
        self.stream = self.stream[:-10]
        self.context['stream'].update(api.pin(self.stream))
        self.refuse('PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')

    def test_smaller_output_limit(self):
        self.context['patch']['bytes'] -= 1
        self.refuse('PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')

    def test_bad_patch_hash(self):
        self.context['patch']['sha256'] = '0' * 64
        self.refuse('PATCH_TRUNCATED_EXTRA_OR_PIN_DIFFERS')

    def test_raw_commit_mutation(self):
        self.commit += b'\n'
        self.refuse('RAW_COMMIT_PIN_DIFFERS')

    def test_wrong_reviewed_tree(self):
        self.context['tree'] = '0' * 40
        self.refuse('RAW_COMMIT_CONTEXT_DIFFERS')

    def test_merge_commit_refused(self):
        raw = self.commit.replace(b'\nauthor ', b'\nparent ' + b'3' * 40 + b'\nauthor ')
        with self.assertRaisesRegex(api.Refused, 'COMMIT_TREE_OR_PARENT'):
            api.commit_identity(raw)

    def test_missing_final_newline(self):
        with self.assertRaisesRegex(api.Refused, 'COMMIT_FRAMING'):
            api.commit_identity(self.commit.rstrip(b'\n'))

    def test_allowlist_extra(self):
        self.context['paths'].append('other.md')
        self.refuse('PATCH_ALLOWLIST_DIFFERS')

    def test_allowlist_missing(self):
        self.context['paths'] = []
        self.refuse('PATCH_ALLOWLIST_DIFFERS')

    def test_case_alias(self):
        self.context['paths'].append('docs/NEW.md')
        self.context['paths'].sort()
        self.refuse('PATCH_ALLOWLIST_DIFFERS')

    def test_duplicate_patch(self):
        with self.assertRaisesRegex(api.Refused, 'EMPTY_DUPLICATE_OR_CASE_ALIASED_PATCH'):
            api.patch_paths(self.patch + self.patch)

    def test_unsafe_names(self):
        for name in ('../escape', '/absolute', 'C:relative', 'a\\b', 'a//b', 'a/./b'):
            with self.subTest(name=name), self.assertRaises(api.Refused):
                api.relative(name)

    def test_rename_refused(self):
        with self.assertRaisesRegex(api.Refused, 'PATCH_HEADER_OR_RENAME'):
            api.patch_paths(self.patch.replace(b'b/docs/new.md\nnew', b'b/docs/renamed.md\nnew'))

    def test_unified_target_cannot_escape_allowlist(self):
        with self.assertRaisesRegex(api.Refused, 'UNIFIED_PATH_DIFFERS'):
            api.patch_paths(self.patch.replace(b'+++ b/docs/new.md', b'+++ b/outside.py'))

    def test_missing_unified_header_refused(self):
        with self.assertRaisesRegex(api.Refused, 'MISSING_UNIFIED_HEADERS_OR_HUNK'):
            api.patch_paths(self.patch.replace(b'+++ b/docs/new.md\n', b''))

    def test_header_like_deleted_content_is_still_hunk_content(self):
        patch = self.patch.replace(b'+original synthetic text', b'--- synthetic deleted content\n+replacement')
        self.assertEqual(api.patch_paths(patch), ['docs/new.md'])

    def test_executable_added_mode_refused(self):
        with self.assertRaisesRegex(api.Refused, 'NONREGULAR_ADDED_MODE'):
            api.patch_paths(self.patch.replace(b'100644', b'100755'))

    def test_binary_patch_outside_module_scope(self):
        with self.assertRaisesRegex(api.Refused, 'OUTSIDE_CODE_METADATA_PATCH_FORM'):
            api.patch_paths(self.patch + b'GIT binary patch\n')

    def test_duplicate_json(self):
        with self.assertRaisesRegex(api.Refused, 'DUPLICATE_JSON_KEY'):
            api.unique(b'{"base":1,"base":2}')

    def test_source_stats_not_an_approval(self):
        self.context['source']['approved'] = True
        self.refuse('SOURCE_EXPECTATION_FIELDS')

    def test_invalid_pin_types(self):
        self.context['patch']['bytes'] = True
        self.refuse('INVALID_BODY_PIN')

    def test_cli_exact_and_no_output_mutation(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            raw = (json.dumps(self.context, sort_keys=True, indent=2) + '\n').encode()
            (root / 'context.json').write_bytes(raw)
            (root / 'patch.xz').write_bytes(self.stream)
            (root / 'commit.txt').write_bytes(self.commit)
            argv = [sys.executable, '-I', '-S', '-B', str(Path(__file__).with_name('handoff_v1.py')),
                    '--context', str(root / 'context.json'), '--context-bytes', str(len(raw)),
                    '--context-sha256', hashlib.sha256(raw).hexdigest(), '--stream', str(root / 'patch.xz'),
                    '--commit', str(root / 'commit.txt')]
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            run = subprocess.run(argv, capture_output=True, text=True)
            self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
            self.assertEqual(json.loads(run.stdout)['source_tests'], 'NOT_RUN')
            self.assertEqual(before, {p.name: p.read_bytes() for p in root.iterdir()})

    def test_linked_input_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / 'file').write_bytes(b'synthetic')
            (root / 'link').symlink_to(root / 'file')
            with self.assertRaisesRegex(api.Refused, 'HANDOFF_ALIAS_OR_REPARSE'):
                api.read_regular(root / 'link')


if __name__ == '__main__':
    unittest.main()
