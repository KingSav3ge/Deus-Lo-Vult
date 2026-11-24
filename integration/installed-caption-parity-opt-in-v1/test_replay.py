from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import replay


def encode(text):
    return text.encode(replay.ENCODING)


def fixture():
    # Deliberately invented tables with unequal locale offsets, a BOM,
    # multibyte characters, mixed newline styles and unchanged padding.
    texts = {
        "generic": "\ufeff; Invented 🐚\r\n{Site}\tBlue Hall  \r\n{Seat}Old_Court\n{Other}One\r\n",
        "english": "\ufeff; Another invented English 🐚\r\n{Site}\tBlue Hall  \r\n{Seat}Old_Court\n{Other}Two\r\n",
    }
    steps = []
    current = texts.copy()
    settings = (
        ("first", (("Site", "Blue Hall", "Blue Hall Plaza", "", " Plaza", 9, 2),
                   ("Seat", "Old_Court", "Court", "Old_", "", 0, 3))),
        ("second", (("Site", "Blue Hall Plaza", "Red Hall Plaza", "Blue", "Red", 0, 2),)),
    )
    for identifier, edits in settings:
        record = {"id": identifier, "rows": [list(edit[:3]) for edit in edits]}
        for locale in replay.LOCALES:
            old = current[locale]
            new = old
            spans = []
            for key, old_caption, new_caption, before, after, position, line in edits:
                old_index = old.index(old_caption, old.index("{"+key+"}")) + position
                new = new.replace(old_caption, new_caption, 1)
                new_index = new.index(new_caption, new.index("{"+key+"}")) + position
                spans.append([line, len(encode(old[:old_index])), len(encode(new[:new_index])), before, after])
            current[locale] = new
            record[locale] = {"pre": list(replay.pin(encode(old))), "post": list(replay.pin(encode(new))),
                              "spans": spans}
        steps.append(record)
    initial, terminal = ({locale: encode(text) for locale, text in state.items()}
                         for state in (texts, current))
    data = {"schema": replay.SCHEMA, "locale_paths": replay.PATHS,
            "earliest": {key: list(replay.pin(value)) for key, value in initial.items()},
            "terminal": {key: list(replay.pin(value)) for key, value in terminal.items()},
            "step_count": 2, "rows_per_locale": 3, "steps": steps}
    return data, initial, terminal


def parse(data):
    return replay.parse_evidence(json.dumps(data).encode(), expected_steps=2, expected_rows=3)


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.data, self.initial, self.terminal = fixture()
        self.plans = parse(self.data)

    def test_authentic_42_step_metadata_validates_without_game_tables(self):
        sparse = replay.EVIDENCE.read_bytes()
        self.assertEqual(replay.pin(sparse), replay.EVIDENCE_PIN)
        plans = replay.parse_evidence(sparse, expected_steps=42, expected_rows=66)
        self.assertEqual([len(plans[locale]) for locale in replay.LOCALES], [42, 42])
        self.assertEqual([sum(len(s.edits) for s in plans[locale]) for locale in replay.LOCALES], [66, 66])
        self.assertNotEqual(plans["generic"][0].pins[0], plans["english"][0].pins[0])
        self.assertNotEqual(plans["generic"][-1].pins[1], plans["english"][-1].pins[1])

    def test_pair_forward_then_reverse_preserves_full_synthetic_bytes(self):
        self.assertEqual(replay.replay_pair(self.initial, self.plans, inverse=False), self.terminal)
        self.assertEqual(replay.replay_pair(self.terminal, self.plans, inverse=True), self.initial)
        self.assertNotEqual(self.plans["generic"][0].edits[0].offsets,
                            self.plans["english"][0].edits[0].offsets)
        self.assertIn(encode("}\tRed Hall Plaza  \r\n"), self.terminal["generic"])

    def test_refuses_collapsed_locales_and_broken_intermediate_chain(self):
        collapsed = deepcopy(self.data)
        collapsed["earliest"]["english"] = collapsed["earliest"]["generic"]
        with self.assertRaisesRegex(ValueError, "distinct generic and English"):
            parse(collapsed)
        broken = deepcopy(self.data)
        broken["steps"][1]["english"]["pre"][1] = "a"*64
        with self.assertRaisesRegex(ValueError, "Broken english pin chain"):
            parse(broken)

    def test_refuses_offset_shift_and_span_that_does_not_match_caption(self):
        shifted = deepcopy(self.data)
        shifted["steps"][0]["generic"]["spans"][1][2] += 2
        with self.assertRaisesRegex(ValueError, "unordered or overlapping spans"):
            parse(shifted)
        wrong = deepcopy(self.data)
        wrong["steps"][0]["generic"]["spans"][0][4] = " Something"
        with self.assertRaisesRegex(ValueError, "does not pinpoint"):
            parse(wrong)

    def test_exact_table_pins_prevent_swap_and_wrong_intermediate_result(self):
        swapped = {"generic": self.initial["english"], "english": self.initial["generic"]}
        with self.assertRaisesRegex(ValueError, "generic first: Whole-table preimage"):
            replay.replay_pair(swapped, self.plans, inverse=False)
        tampered = deepcopy(self.data)
        tampered["steps"][0]["english"]["post"][1] = "a"*64
        tampered["steps"][1]["english"]["pre"][1] = "a"*64
        with self.assertRaisesRegex(ValueError, "english first: Whole-table postimage"):
            replay.replay_pair(self.initial, parse(tampered), inverse=False)

    def test_anchor_refuses_duplicate_wrong_line_and_caption(self):
        old = self.initial["generic"]
        edits = self.plans["generic"][0].edits
        for body, expected in (
            (old + encode("{Site}Blue Hall\n"), "misplaced unique key"),
            (old.replace(encode("{Site}"), encode("{Else}")), "key is absent"),
            (old.replace(encode("Blue Hall"), encode("Pink Hall")), "Full caption preimage"),
        ):
            with self.subTest(expected=expected), self.assertRaisesRegex(ValueError, expected):
                replay.verify_anchors(body, edits, 0)
        edit = edits[0]
        bad = replace(edit, offsets=(edit.offsets[0]-2, edit.offsets[1]-2))
        with self.assertRaisesRegex(ValueError, "outside claimed caption"):
            replay.verify_anchors(old, (bad,), 0)

    def test_default_dry_run_and_explicit_output_are_separate(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            inputs = {key: root/f"{key}-input.txt" for key in replay.LOCALES}
            for locale, body in self.initial.items():
                inputs[locale].write_bytes(body)
            dry = replay.run(inputs, self.plans, inverse=False)
            self.assertFalse(dry["wrote_scratch_outputs"])
            self.assertEqual(set(root.iterdir()), set(inputs.values()))
            output = root/"candidate"
            replay.run(inputs, self.plans, inverse=False, output=output)
            with self.assertRaises(FileExistsError):
                replay.run(inputs, self.plans, inverse=False, output=output)
            candidate = {locale: output/f"{locale}.txt" for locale in replay.LOCALES}
            self.assertEqual({key: path.read_bytes() for key, path in candidate.items()}, self.terminal)
            restored = root/"restored"
            replay.run(candidate, self.plans, inverse=True, output=restored)
            self.assertEqual({key: (restored/f"{key}.txt").read_bytes() for key in replay.LOCALES}, self.initial)
            for key, path in inputs.items():
                self.assertEqual(path.read_bytes(), self.initial[key])

    def test_one_bad_locale_leaves_no_output(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            inputs = {key: root/f"{key}.txt" for key in replay.LOCALES}
            inputs["generic"].write_bytes(self.initial["generic"])
            inputs["english"].write_bytes(self.initial["english"].replace(encode("Two"), encode("Six")))
            output = root/"candidate"
            with self.assertRaisesRegex(ValueError, "Wrong locale or input SHA-256: english"):
                replay.run(inputs, self.plans, inverse=False, output=output)
            self.assertFalse(output.exists())
            with self.assertRaisesRegex(ValueError, "same file"):
                replay.run(dict.fromkeys(replay.LOCALES, inputs["generic"]), self.plans, inverse=False)
            self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
