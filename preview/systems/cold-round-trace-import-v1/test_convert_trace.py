"""Synthetic controls for the Cycle 6 marker importer."""

from copy import deepcopy
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
SPEC = spec_from_file_location("convert_trace", HERE / "convert_trace.py")
converter = module_from_spec(SPEC)
SPEC.loader.exec_module(converter)
BASE = json.loads((converter.ORACLE_PATH.parent / "TRACES.json").read_text(encoding="utf-8"))


def encode(value):
    return json.dumps(value).encode("utf-8")


class TraceImportTests(unittest.TestCase):
    def setUp(self):
        self.lines = {"P1": [], "P2": []}
        self.receipt = {
            "schema": converter.RECEIPT_SCHEMA,
            "capture_kind": "synthetic",
            "epoch": converter._oracle.EPOCH,
            "cold_exit": BASE["cold_exit"],
            "checkpoint": deepcopy(BASE["checkpoint"]),
            "captures": {
                label: {"process": deepcopy(process), "observations": {}}
                for label, process in zip(self.lines, BASE["processes"])
            },
        }
        for line in BASE["trace"]:
            _, label, event, *_ = line.split()
            if event in converter.CONTROLS:
                self.receipt["captures"][label]["observations"][event] = len(self.lines[label])
            else:
                self.lines[label].append(line)

    def inputs(self, newline="\n"):
        logs = [(newline.join(lines) + newline).encode("ascii") for lines in self.lines.values()]
        for capture, log in zip(self.receipt["captures"].values(), logs):
            capture["sha256"] = hashlib.sha256(log).hexdigest()
        return logs[0], logs[1], encode(self.receipt)

    def test_exact_oracle_shape_and_order_even_with_windows_line_endings(self):
        fixture = converter.convert(*self.inputs("\r\n"))
        self.assertEqual(fixture, {**BASE, "controls": []})
        self.assertEqual(converter._oracle.oracle(fixture, fixture["trace"]), converter._oracle.MATCH)

    def test_reload_callback_is_optional(self):
        self.lines["P2"].remove("dlva_c5_round P2 RELOAD_CALLBACK")
        observations = self.receipt["captures"]["P2"]["observations"]
        for event in observations:
            observations[event] -= 1
        fixture = converter.convert(*self.inputs())
        self.assertNotIn("dlva_c5_round P2 RELOAD_CALLBACK", fixture["trace"])

    def test_log_cannot_supply_player_return(self):
        self.lines["P1"].insert(8, "dlva_c5_round P1 LOCAL_CONTROL")
        with self.assertRaisesRegex(converter.TraceError, "separate receipt"):
            converter.convert(*self.inputs())

    def test_control_receipt_cannot_anchor_reload_return_to_duplicate(self):
        reload = self.lines["P2"]
        duplicate = reload.index("dlva_c5_round P2 RAW_TURN 42") + 1
        self.receipt["captures"]["P2"]["observations"]["LOCAL_CONTROL"] = duplicate
        with self.assertRaisesRegex(converter.TraceError, converter._oracle.EARLY):
            converter.convert(*self.inputs())

    def test_missing_or_wrongly_anchored_observations(self):
        observations = self.receipt["captures"]["P1"]["observations"]
        observations["OPEN_CONTROL"] = True
        with self.assertRaisesRegex(converter.TraceError, "not anchored"):
            converter.convert(*self.inputs())
        del observations["OPEN_CONTROL"]
        with self.assertRaisesRegex(converter.TraceError, "missing or unexpected"):
            converter.convert(*self.inputs())

    def test_unknown_foreign_overflow_and_incomplete_markers(self):
        original = self.lines["P1"].copy()
        self.lines["P1"].insert(-1, "dlva_c5_round P1 UNKNOWN")
        with self.assertRaisesRegex(converter.TraceError, converter._oracle.GAP):
            converter.convert(*self.inputs())
        for replacement in ("dlva_c5_round P2 CAPTURE_COMPLETE",
                            "dlva_c5_round P1 OVERFLOW", "CAPTURE_COMPLETE"):
            with self.subTest(replacement=replacement):
                self.lines["P1"] = original[:-1] + [replacement]
                with self.assertRaises(converter.TraceError):
                    converter.convert(*self.inputs())

    def test_raw_callback_credit_and_masked_restore_are_refused(self):
        p1 = self.lines["P1"]
        p1[8], p1[5] = p1[5], p1[8]
        with self.assertRaisesRegex(converter.TraceError, converter._oracle.EARLY):
            converter.convert(*self.inputs())
        p1[8], p1[5] = p1[5], p1[8]
        self.lines["P2"][2] = "dlva_c5_round P2 INIT_ENTER"
        with self.assertRaisesRegex(converter.TraceError, converter._oracle.MASKED):
            converter.convert(*self.inputs())

    def test_tampered_log_and_stale_checkpoint_are_refused(self):
        cold, reload, receipt = self.inputs()
        with self.assertRaisesRegex(converter.TraceError, "log bytes do not match"):
            converter.convert(cold + b"\n", reload, receipt)
        self.receipt["checkpoint"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(converter.TraceError, converter._oracle.GAP):
            converter.convert(*self.inputs())

    def test_native_mode_refuses_unpinned_or_relabelled_synthetic_capture(self):
        cold, reload, receipt = self.inputs()
        with self.assertRaisesRegex(converter.TraceError, "do not match"):
            converter.convert(cold, reload, receipt, native_receipt_sha256="0" * 64)
        with self.assertRaisesRegex(converter.TraceError, "expected a native"):
            converter.convert(cold, reload, receipt, native_receipt_sha256=hashlib.sha256(receipt).hexdigest())
        self.receipt["capture_kind"] = "native"
        cold, reload, receipt = self.inputs()
        pin = hashlib.sha256(receipt).hexdigest()
        with self.assertRaisesRegex(converter.TraceError, "expected a synthetic"):
            converter.convert(cold, reload, receipt)
        with self.assertRaisesRegex(converter.TraceError, "native epoch"):
            converter.convert(cold, reload, receipt, native_receipt_sha256=pin)

    def test_native_projection_needs_exact_epoch_and_retains_not_run(self):
        # Simulate a trusted handoff to exercise the normalization branch.
        # These are generated data, with no claim about an observed native run.
        epoch = "a" * 64
        self.receipt.update(capture_kind="native", epoch=epoch)
        for capture in self.receipt["captures"].values():
            capture["process"].update(build="b" * 64, stage="c" * 64)
        cold, reload, receipt = self.inputs()
        with self.assertRaisesRegex(converter.TraceError, "restored epoch"):
            converter.convert(cold, reload, receipt, native_receipt_sha256=hashlib.sha256(receipt).hexdigest())
        self.lines["P2"][3] = f"dlva_c5_round P2 RESTORE_EPOCH {epoch}"
        cold, reload, receipt = self.inputs()
        fixture = converter.convert(cold, reload, receipt, native_receipt_sha256=hashlib.sha256(receipt).hexdigest())
        self.assertEqual(fixture["trace"], BASE["trace"])
        self.assertEqual(fixture["native"], "NOT_RUN")

    def test_rejects_duplicate_receipt_keys_and_oversize_input(self):
        cold, reload, receipt = self.inputs()
        with self.assertRaisesRegex(converter.TraceError, "duplicate JSON key"):
            converter.convert(cold, reload, b'{"epoch": 1, ' + receipt[1:])
        with self.assertRaisesRegex(converter.TraceError, "16 KiB"):
            converter.convert(b"a" * (converter.MAX_INPUT_BYTES + 1), reload, receipt)

    def test_cli_writes_oracle_json_only_on_success(self):
        with TemporaryDirectory() as folder:
            paths = [Path(folder, name) for name in ("cold.log", "reload.log", "receipt.json")]
            for path, body in zip(paths, self.inputs()):
                path.write_bytes(body)
            command = [sys.executable, "-I", "-S", "-B", HERE / "convert_trace.py", *paths]
            passed = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(passed.returncode, 0, passed.stderr)
            self.assertEqual(json.loads(passed.stdout)["trace"], BASE["trace"])
            paths[0].write_bytes(b"invalid")
            refused = subprocess.run(command, capture_output=True, check=False)
            self.assertEqual(refused.returncode, 2)
            self.assertEqual(refused.stdout, b"")


if __name__ == "__main__":
    unittest.main()
