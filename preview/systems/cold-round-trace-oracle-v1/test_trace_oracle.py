"""Oracle for one synthetic log trace protocol. No game or native inputs."""

from copy import deepcopy
import json
from pathlib import Path
import re
import unittest


DATA = Path(__file__).with_name("TRACES.json")
MATCH = "SYNTHETIC_TRACE_MATCH"
GAP = "INCONCLUSIVE_TRACE_GAP"
EARLY = "FALSIFIED_RAW_CALLBACK_CREDIT"
MASKED = "INCONCLUSIVE_RESTORE_MASKED"
REPEATED = "FALSIFIED_DUPLICATE_EFFECT"
PREFIX = "dlva_c5_round"
EPOCH = "synthetic_epoch_a"
SCRIPT = f"{PREFIX}_s"
EVENT = f"{PREFIX}_e"


def oracle(fixture, lines):
    if fixture["schema"] != "dlva-cold-round-trace-oracle/1" or fixture["native"] != "NOT_RUN":
        raise ValueError("Expected synthetic fixture metadata")
    if (not isinstance(lines, list) or len(lines) > 64
            or not all(isinstance(line, str) and re.fullmatch(
                rf"{PREFIX} P[12] [A-Z_]+(?: [A-Za-z0-9_.-]+)*", line) for line in lines)):
        return GAP
    records = [tuple(line.split()[1:]) for line in lines]
    p1, p2 = ([record[1:] for record in records if record[0] == process]
              for process in ("P1", "P2"))
    if (records != [("P1", *row) for row in p1] + [("P2", *row) for row in p2]
            or p1[-1:] != [("CAPTURE_COMPLETE",)] or p2[-1:] != [("CAPTURE_COMPLETE",)]
            or any(row[1] == "OVERFLOW" for row in records)):
        return GAP

    cold, resumed = fixture["processes"]
    if (cold["build"] != resumed["build"] or cold["stage"] != resumed["stage"]
            or cold["started"] >= fixture["cold_exit"] or fixture["cold_exit"] >= resumed["started"]):
        return GAP
    if (p1[:1] != [("COLD_LAUNCH", str(cold["pid"]), str(cold["started"]))]
            or p2[:1] != [("FRESH_RELAUNCH", str(resumed["pid"]), str(resumed["started"]))]
            or p1[-2:-1] != [("NORMAL_EXIT", str(fixture["cold_exit"]))]):
        return GAP

    # Each credited round needs an earlier request and independent control
    # observation in the same process. Startup callback exports no raw turn.
    for process in (p1, p2):
        for index, row in enumerate(process):
            if row[0] == "ROUND_ACCEPTED" and (
                len(row) != 2 or process[max(0, index - 4):index] != [
                    ("TURN_REQUEST",), ("WORLD_CALLBACK",), ("RAW_TURN", row[1]),
                    ("LOCAL_CONTROL",),
                ]
            ):
                return EARLY

    save = fixture["checkpoint"]
    if p2[1:2] != [("CHECKPOINT_MATCH", save["name"], save["sha256"])]:
        return GAP
    typed_reads = set()
    for row in p2:
        if row[0] in {"RESTORE_SCRIPT", "RESTORE_EVENT"}:
            typed_reads.add(row[0])
        if row[0] in {"INIT_ENTER", "SCRIPT_WRITE", "EVENT_WRITE"} and len(typed_reads) < 2:
            return MASKED
    opening = [row[1] for row in p1 if len(row) == 2 and row[0] == "OPEN_RAW"]
    if len(opening) != 1 or not re.fullmatch(r"0|[1-9][0-9]{0,8}", opening[0]):
        return GAP
    anchor = int(opening[0])
    first, second = str(anchor + 1), str(anchor + 2)
    # Optional reload notification adds no saved-state evidence.
    if p2[2:3] == [("RELOAD_CALLBACK",)]:
        p2 = p2[:2] + p2[3:]
    expected_first = [
        p1[0], ("INIT_ENTER",), ("WORLD_CALLBACK",), ("OPEN_RAW", opening[0]),
        ("OPEN_CONTROL",), ("TURN_REQUEST",), ("WORLD_CALLBACK",), ("RAW_TURN", first),
        ("LOCAL_CONTROL",), ("ROUND_ACCEPTED", first), ("SCRIPT_WRITE", SCRIPT, "1"),
        ("EVENT_WRITE", EVENT, "2"), ("EFFECT_ONCE", first),
        ("CHECKPOINT_SEALED", save["name"], save["sha256"]), *p1[-2:],
    ]
    restore_prefix = [
        p2[0], ("CHECKPOINT_MATCH", save["name"], save["sha256"]),
        ("RESTORE_EPOCH", EPOCH), ("RESTORE_RAW", first), ("RESTORE_SCRIPT", SCRIPT, "1"),
        ("RESTORE_EVENT", EVENT, "2"), ("RESTORE_CONTROL",),
    ]
    if p2[:len(restore_prefix)] != restore_prefix:
        return GAP
    if sum(row[1] == "EFFECT_ONCE" for row in records) > 1:
        return REPEATED
    expected_second = [
        *restore_prefix, ("WORLD_CALLBACK",), ("RAW_TURN", first),
        ("DUPLICATE_SUPPRESSED", first), ("TURN_REQUEST",), ("WORLD_CALLBACK",),
        ("RAW_TURN", second), ("LOCAL_CONTROL",), ("ROUND_ACCEPTED", second),
        ("CAPTURE_COMPLETE",),
    ]
    return MATCH if p1 == expected_first and p2 == expected_second else GAP


class TraceOracleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture = json.loads(DATA.read_text(encoding="utf-8"))

    def test_complete_trace_and_falsification_cases(self):
        baseline = self.fixture["trace"]
        self.assertEqual(oracle(self.fixture, baseline), MATCH)
        for case in self.fixture["controls"]:
            with self.subTest(case=case["name"]):
                trace = baseline.copy()
                slot = trace.index(case["at"])
                if case["edit"] == "insert_before":
                    trace.insert(slot, case["line"])
                else:
                    self.assertEqual(case["edit"], "remove")
                    del trace[slot]
                self.assertEqual(oracle(self.fixture, trace), case["expected"])

    def test_missing_reload_notification_does_not_erase_valid_restoration(self):
        trace = self.fixture["trace"].copy()
        trace.remove(f"{PREFIX} P2 RELOAD_CALLBACK")
        self.assertEqual(oracle(self.fixture, trace), MATCH)

    def test_fresh_process_needs_same_build_and_ordered_exit(self):
        for field, wrong in (("build", "different_build"), ("started", self.fixture["cold_exit"])):
            with self.subTest(field=field):
                fixture = deepcopy(self.fixture)
                fixture["processes"][1][field] = wrong
                self.assertEqual(oracle(fixture, fixture["trace"]), GAP)


if __name__ == "__main__":
    unittest.main()
