"""Check static synthetic observations. No native bridge or fixture writer."""

from copy import deepcopy
import json
from pathlib import Path
import re
import unittest


CASES = Path(__file__).with_name("CASES.json")
SCRIPT_LATCH = "dlva_c4_cold_round_s"
EVENT_LATCH = "dlva_c4_cold_round_e"
GLOBAL = ["callback", "NewTurnStart", None]
RELOADED = ["callback", "GameReloaded", None]
CONTROL = ["free_control", "operator", True]
REQUEST = ["end_turn_request", "operator", None]
MARKER = ["marker", "fixture", "dlva_c4_cold_round_once"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def records_equal(actual, expected):
    # JSON comparison deliberately distinguishes integer 1 from boolean true.
    return json.dumps(actual, sort_keys=True) == json.dumps(expected, sort_keys=True)


def validate(trace):
    require(trace.keys() == {"scope", "native", "fresh", "resumed", "opening",
                            "before_save", "save", "exit", "restore", "after_load"},
            "TRACE_SCOPE")
    require(trace["scope"] == "SYNTHETIC_ONLY" and trace["native"] == "NOT_RUN",
            "TRACE_SCOPE")
    fresh, resumed = trace["fresh"], trace["resumed"]
    for process in (fresh, resumed):
        require(process.keys() == {"pid", "started", "build", "context"}
                and type(process["pid"]) is int and process["pid"] > 0
                and type(process["started"]) is int and process["started"] > 0
                and process["build"] == "synthetic-alpha13"
                and process["context"] == "synthetic-disposable-stage", "PROCESS_IDENTITY")
    exit_record = trace["exit"]
    require(exit_record.keys() == {"status", "observed_at"}
            and exit_record["status"] == "NORMAL_EXIT_OBSERVED"
            and type(exit_record["observed_at"]) is int
            and fresh["started"] < exit_record["observed_at"] < resumed["started"],
            "PROCESS_IDENTITY")

    opening = trace["opening"]
    require(opening.keys() == {"raw_turn", "epoch", "observations"}, "OPENING_ORIGIN")
    raw = opening["raw_turn"]
    epoch = opening["epoch"]
    require(type(raw) is int and raw >= 0 and epoch == "synthetic-campaign-a", "OPENING_ORIGIN")
    require(records_equal(opening["observations"], [CONTROL])
            or records_equal(opening["observations"], [GLOBAL, CONTROL]), "OPENING_CONTROL")

    def round_prefix(turn):
        return [REQUEST, GLOBAL, ["raw_turn", "get_counter:turn", turn], CONTROL]

    before_save = trace["before_save"]
    writes = [["script_write", "set_counter", [SCRIPT_LATCH, 1]],
              ["event_write", "set_event_counter", [EVENT_LATCH, 2]]]
    require(records_equal(before_save[:4], round_prefix(raw + 1)), "FIRST_ROUND_WITNESS")
    require(records_equal(before_save[4:], writes + [MARKER]), "FIRST_LATCH_OR_MARKER")

    save = trace["save"]
    require(save.keys() == {"name", "sha256", "epoch", "raw_turn"}
            and isinstance(save["name"], str)
            and re.fullmatch(r"dlva_c4_cold_round_[a-z0-9_]+\.sav", save["name"])
            and isinstance(save["sha256"], str)
            and re.fullmatch(r"[0-9a-f]{64}", save["sha256"]), "CHECKPOINT_IDENTITY")
    require(save["epoch"] == epoch and type(save["raw_turn"]) is int
            and save["raw_turn"] == raw + 1, "CHECKPOINT_STATE")

    restore = trace["restore"]
    require(restore.keys() == {"selected_save", "pre_writer_observations"}, "PRE_WRITER_RESTORE")
    require(records_equal(restore["selected_save"], save), "CHECKPOINT_IDENTITY")
    restored = restore["pre_writer_observations"]
    if restored and records_equal(restored[0], RELOADED):
        restored = restored[1:]
    require(records_equal(restored, [
        ["epoch", "fixture", epoch],
        ["raw_turn", "get_counter:turn", raw + 1],
        ["script_read", "I_CompareCounter", [SCRIPT_LATCH, 1]],
        ["event_read", "I_EventCounter", [EVENT_LATCH, 2]],
        CONTROL,
    ]), "PRE_WRITER_RESTORE")

    require(records_equal(trace["after_load"], round_prefix(raw + 2)),
            "SECOND_ROUND_OR_DUPLICATE_MARKER")
    return {"completed_rounds": 2, "markers": 1, "native": "NOT_RUN"}


def negative_variant(positive, mutation):
    trace = deepcopy(positive)
    target = trace
    for key in mutation["path"][:-1]:
        target = target[key]
    key = mutation["path"][-1]
    if mutation["op"] == "remove":
        del target[key]
    elif mutation["op"] == "insert":
        target.insert(key, mutation["value"])
    else:
        require(mutation["op"] == "replace", "BAD_FIXTURE")
        target[key] = mutation["value"]
    return trace


class StaticFixtureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = json.loads(CASES.read_text(encoding="utf-8"))

    def test_positive_cold_round_save_reload_and_next_round(self):
        self.assertEqual("dlva-cold-round-reload-static/1", self.cases["schema"])
        self.assertEqual({"completed_rounds": 2, "markers": 1, "native": "NOT_RUN"},
                         validate(self.cases["positive"]))

    def test_opening_and_reload_callbacks_are_not_counted_as_rounds(self):
        trace = deepcopy(self.cases["positive"])
        trace["opening"]["observations"].pop(0)
        trace["restore"]["pre_writer_observations"].pop(0)
        self.assertEqual(validate(self.cases["positive"]), validate(trace))

    def test_negative_cases_refuse_at_the_expected_gate(self):
        cases = self.cases["negative"]
        self.assertEqual(len(cases), len({row["name"] for row in cases}))
        for case in cases:
            with self.subTest(case=case["name"]), self.assertRaisesRegex(
                    ValueError, "^" + case["refusal"] + "$"):
                validate(negative_variant(self.cases["positive"], case))


if __name__ == "__main__":
    unittest.main()
