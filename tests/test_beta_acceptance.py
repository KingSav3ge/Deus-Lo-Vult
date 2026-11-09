"""Evidence-protocol regressions. All candidate/native records here are fixtures."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
SPEC = importlib.util.spec_from_file_location("beta_acceptance", Path(__file__).resolve().parents[1] / "tools/beta_acceptance.py")
beta = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(beta)

def fp(path):
    raw = path.read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

class AcceptanceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="dlva-beta-protocol-fixture-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.assembled = self.root / "assembled"
        self.evidence = self.root / "evidence"
        self.protected = self.root / "protected-AB"
        for p in (self.assembled, self.evidence, self.protected):
            p.mkdir()
        self.receipt = self.assembled / "BUILD-RECEIPT.json"
        self.receipt.write_text(json.dumps({"schema": "dlva-beta-source-build-receipt/1",
            "source_execution": {"head": "7" * 40, "status_porcelain": ""},
            "source_repository_commit": "6" * 40,
            "final_manifest": {"dlva.cfg": {"bytes": 1, "sha256": "5" * 64}},
            "engine": {"sha256": "4" * 64}}), encoding="utf-8")
        self.attachment = self.evidence / "observed.txt"
        self.attachment.write_text("SYNTHETIC test attachment; never real native evidence\n", encoding="utf-8")
        self.log = self.evidence / "fresh-log.txt"
        self.log.write_text("[info] CampaignStart\n[info] Thorn: errors=0 failures=0\n", encoding="utf-8")
        self.ledger = {"protected_roots": [str(self.protected)], "evidence_roots": [str(self.evidence)],
            "candidate": {"root": str(self.assembled), "source_commit": "7" * 40,
                "immutable": True, "sealed_by": "SYNTHETIC integrator", "expected_managed_files": 1,
                "receipt": fp(self.receipt), "beta_roster": ["england", "ireland"],
                "calendar": {"mode": "half_year", "turns_per_year": 2, "release_scope_ref": "SYNTHETIC release scope"}}, "gates": {}}
        self.envelopes = {}
        for gate, (kind, facts) in beta.GATES.items():
            assertions = {name: True for name in facts}
            if gate == "source_regressions":
                assertions.update(tests_run=60, failures=0, errors=0, skipped=0, required_tests_run=60, required_skips=0)
            if gate in ("faction_starting_troops", "recruitment_source", "native_recruitment"):
                assertions["covered_factions"] = ["england", "ireland"]
            if gate == "mechanics_composition":
                assertions.update(groups_applied=list(beta.CORE_GROUPS), core_has_player_toggles=False)
            if gate == "native_mechanics":
                assertions["groups_exercised"] = list(beta.CORE_GROUPS)
            if gate in ("mechanics_composition", "native_mechanics"):
                assertions["mandatory_behavior_coverage"] = {"review_complete": True,
                    "held_behavior_paths": 0, "required_behavior_complete": True, "limitations": []}
            if gate in ("calendar_contract", "native_calendar"):
                assertions["calendar_mode"] = "half_year"
            if gate in ("native_multiturn", "native_calendar"):
                assertions.update(completed_turns=4, turn_sequence=[0, 1, 2, 3, 4])
            if gate == "native_save_restart":
                assertions.update(save_process_id=100, reload_process_id=101)
            env = {"schema": "dlva-beta-evidence/1", "gate": gate, "kind": kind, "status": "PASS",
                "candidate_receipt_sha256": self.ledger["candidate"]["receipt"]["sha256"], "source_commit": "7" * 40,
                "performed_by": "SYNTHETIC test", "recorded_at": "2026-01-01T00:00:00Z", "run_complete": True,
                "snapshot_sealed": True, "is_fixture": kind == "fixture_regression", "observed": True, "run_id": "SYNTHETIC-run",
                "native_context": {"engine_sha256": "4" * 64, "cfg_sha256": "5" * 64, "mod_root": str(self.assembled)},
                "assertions": assertions, "attachments": [{**fp(self.log if gate == "native_diagnostics" else self.attachment),
                    "type": "native_log_segment" if gate == "native_diagnostics" else "observation"}]}
            self.envelopes[gate] = env
            self.save(gate)

    def save(self, gate):
        path = self.evidence / (gate + ".json")
        path.write_text(json.dumps(self.envelopes[gate]), encoding="utf-8")
        self.ledger["gates"][gate] = {"status": "PASS", "evidence": fp(path)}

    def result(self):
        return beta.evaluate(self.ledger)

    def set_receipt_identity(self, receipt):
        self.receipt.write_text(json.dumps(receipt), encoding="utf-8")
        pin = fp(self.receipt)
        self.ledger["candidate"]["receipt"] = pin
        for gate, env in self.envelopes.items():
            env["candidate_receipt_sha256"] = pin["sha256"]
            self.save(gate)

    def test_beta_execution_head_matches_even_with_different_historical_provenance(self):
        receipt = json.loads(self.receipt.read_bytes())
        receipt.update(schema="dlva-beta-source-build-receipt/1",
                       source_execution={"head": "7" * 40, "status_porcelain": ""})
        self.assertNotEqual(receipt["source_repository_commit"], "7" * 40)
        self.set_receipt_identity(receipt)
        result = self.result()
        self.assertTrue(result["beta_ready"], result)

    def test_beta_execution_mismatch_cannot_fall_back_to_matching_historical_provenance(self):
        receipt = json.loads(self.receipt.read_bytes())
        receipt.update(schema="dlva-beta-source-build-receipt/1", source_repository_commit="7" * 40,
                       source_execution={"head": "8" * 40, "status_porcelain": ""})
        self.set_receipt_identity(receipt)
        result = self.reject("candidate_identity")
        self.assertFalse(result["complete_mandatory_mechanics_qualified"])
        self.assertEqual(result["gates"]["native_new_campaign"]["status"], "HELD")

    def test_beta_execution_identity_must_be_present_typed_lowercase_full_commit(self):
        receipt = json.loads(self.receipt.read_bytes())
        receipt["schema"] = "dlva-beta-source-build-receipt/1"
        for execution in (None, [], "7" * 40, {}, {"head": None}, {"head": False},
                          {"head": []}, {"head": "A" * 40}, {"head": "7" * 39}):
            with self.subTest(execution=execution):
                receipt["source_execution"] = execution
                self.set_receipt_identity(receipt)
                self.reject("candidate_identity")
        receipt.pop("source_execution")
        self.set_receipt_identity(receipt)
        self.reject("candidate_identity")

    def test_beta_execution_clean_status_must_be_exact_empty_string(self):
        receipt = json.loads(self.receipt.read_bytes())
        receipt["schema"] = "dlva-beta-source-build-receipt/1"
        for status in (" M tools/beta_acceptance.py", "?? new.txt", " ", "\n", None, False, [], 0):
            with self.subTest(status=status):
                receipt["source_execution"] = {"head": "7" * 40, "status_porcelain": status}
                self.set_receipt_identity(receipt)
                self.reject("candidate_identity")
        receipt["source_execution"] = {"head": "7" * 40}
        self.set_receipt_identity(receipt)
        self.reject("candidate_identity")

    def test_missing_or_non_beta_receipt_schema_cannot_qualify_beta(self):
        receipt = json.loads(self.receipt.read_bytes())
        for schema in (None, "dlva-current-1180-build-receipt/1", "unreviewed-schema/1"):
            with self.subTest(schema=schema):
                if schema is None:
                    receipt.pop("schema", None)
                else:
                    receipt["schema"] = schema
                self.set_receipt_identity(receipt)
                result = self.reject("candidate_identity")
                self.assertEqual(result["gates"]["native_new_campaign"]["status"], "HELD")

    def reject(self, gate):
        result = self.result()
        self.assertFalse(result["beta_ready"])
        self.assertEqual(result["gates"][gate]["status"], "FAILED", result)
        return result

    def test_complete_same_candidate_protocol_can_pass_without_executing_anything(self):
        result = self.result()
        self.assertTrue(result["beta_ready"], result)
        self.assertFalse(result["native_actions_performed_by_checker"])
        self.assertFalse(result["candidate_changes_performed"])

    def test_candidate_internal_envelope_is_rejected_before_payload_read(self):
        gate = "native_new_campaign"
        inside = self.assembled / "internal-evidence.json"
        inside.write_text(json.dumps(self.envelopes[gate]), encoding="utf-8")
        self.ledger["evidence_roots"].append(str(self.root))
        self.ledger["gates"][gate]["evidence"] = fp(inside)
        original = Path.read_bytes
        def guarded(path):
            if path == inside:
                raise AssertionError("Candidate-internal evidence payload must not be opened")
            return original(path)
        with patch.object(Path, "read_bytes", guarded):
            result = self.reject(gate)
        self.assertEqual(result["gates"]["candidate_identity"]["status"], "PASS")
        self.assertIn("designated candidate root", result["gates"][gate]["reason"])
        self.assertNotIn(str(inside), result["readset"])

    def test_candidate_internal_attachment_is_rejected_before_payload_read(self):
        gate = "native_new_campaign"
        inside = self.assembled / "internal-observation.txt"
        inside.write_text("SYNTHETIC internal observation", encoding="utf-8")
        self.ledger["evidence_roots"].append(str(self.root))
        self.envelopes[gate]["attachments"] = [{**fp(inside), "type": "observation"}]
        self.save(gate)
        original = Path.read_bytes
        def guarded(path):
            if path == inside:
                raise AssertionError("Candidate-internal attachment payload must not be opened")
            return original(path)
        with patch.object(Path, "read_bytes", guarded):
            result = self.reject(gate)
        self.assertEqual(result["gates"]["candidate_identity"]["status"], "PASS")
        self.assertIn("designated candidate root", result["gates"][gate]["reason"])
        self.assertNotIn(str(inside), result["readset"])

    def test_identity_receipt_remains_readable_with_external_evidence(self):
        self.ledger["evidence_roots"].append(str(self.root))
        result = self.result()
        self.assertTrue(result["beta_ready"], result)
        self.assertEqual(result["gates"]["candidate_identity"]["status"], "PASS")
        self.assertIn(str(self.receipt), result["readset"])
        self.assertEqual([path for path in result["readset"]
                          if Path(path).is_relative_to(self.assembled)], [str(self.receipt)])

    def test_absent_single_candidate_does_not_read_active_files(self):
        self.ledger["candidate"] = None
        with patch.object(beta, "read_pin", side_effect=AssertionError("No input access")):
            result = self.result()
        self.assertFalse(result["beta_ready"])
        self.assertEqual(result["gates"]["candidate_identity"]["status"], "HELD")
        self.assertEqual(result["readset"], {})

    def test_failed_unrun_and_held_remain_distinct(self):
        for gate, status in zip(list(beta.GATES)[:3], ["FAILED", "UNRUN", "HELD"]):
            self.ledger["gates"][gate] = {"status": status, "reason": "SYNTHETIC declared state"}
        result = self.result()
        self.assertEqual([result["gates"][g]["status"] for g in list(beta.GATES)[:3]], ["FAILED", "UNRUN", "HELD"])

    def test_missing_gate_does_not_default_to_pass(self):
        self.ledger["gates"].pop("native_custom_battle")
        self.assertEqual(self.result()["gates"]["native_custom_battle"]["status"], "UNRUN")

    def test_malformed_gate_is_failed_not_ignored(self):
        self.ledger["gates"]["native_custom_battle"] = None
        self.reject("native_custom_battle")

    def test_scalar_ledger_is_invalid(self):
        with self.assertRaises(beta.Invalid):
            beta.evaluate([])

    def test_boolean_managed_file_count_does_not_equal_one(self):
        self.ledger["candidate"]["expected_managed_files"] = True
        self.reject("candidate_identity")

    def test_malformed_receipt_entries_fail_closed(self):
        receipt = json.loads(self.receipt.read_bytes())
        receipt["engine"] = None
        self.receipt.write_text(json.dumps(receipt), encoding="utf-8")
        self.ledger["candidate"]["receipt"] = fp(self.receipt)
        self.reject("candidate_identity")

    def test_duplicate_json_keys_are_not_accepted(self):
        with self.assertRaises(beta.Invalid):
            beta.parse(b'{"status":"PASS","status":"FAILED"}')

    def test_unknown_gate_not_silently_ignored(self):
        self.ledger["gates"]["all_good"] = {"status": "PASS"}
        with self.assertRaises(beta.Invalid):
            self.result()

    def test_old_installed_receipt_can_be_explicitly_forbidden(self):
        self.ledger["forbidden_receipt_sha256"] = [self.ledger["candidate"]["receipt"]["sha256"]]
        self.reject("candidate_identity")

    def test_historical_receipt_pass_cannot_transfer_to_new_candidate(self):
        self.envelopes["native_new_campaign"]["candidate_receipt_sha256"] = "0" * 64
        self.save("native_new_campaign")
        self.reject("native_new_campaign")

    def test_fixture_cannot_pass_native_gate(self):
        self.envelopes["native_new_campaign"]["is_fixture"] = True
        self.save("native_new_campaign")
        self.reject("native_new_campaign")

    def test_wrong_evidence_kind_cannot_pass_actual_gate(self):
        self.envelopes["source_integrity"]["kind"] = "fixture_regression"
        self.save("source_integrity")
        self.reject("source_integrity")

    def test_source_commit_difference_blocks_qualification_transfer(self):
        self.envelopes["native_new_campaign"]["source_commit"] = "6" * 40
        self.save("native_new_campaign")
        self.reject("native_new_campaign")

    def test_changed_config_engine_or_root_blocks_native_pass(self):
        original = copy.deepcopy(self.envelopes["native_new_campaign"])
        for key, value in (("cfg_sha256", "0" * 64), ("engine_sha256", "0" * 64), ("mod_root", str(self.root))):
            self.envelopes["native_new_campaign"] = copy.deepcopy(original)
            self.envelopes["native_new_campaign"]["native_context"][key] = value
            self.save("native_new_campaign")
            self.reject("native_new_campaign")

    def test_same_process_reload_is_not_restart_test(self):
        self.envelopes["native_save_restart"]["assertions"]["reload_process_id"] = 100
        self.save("native_save_restart")
        self.reject("native_save_restart")

    def test_partial_custom_combat_does_not_pass_full_battle(self):
        self.envelopes["native_custom_battle"]["assertions"]["results_screen"] = False
        self.save("native_custom_battle")
        self.reject("native_custom_battle")

    def test_one_turn_is_not_multiturn_qualification(self):
        self.envelopes["native_multiturn"]["assertions"].update(completed_turns=1, turn_sequence=[0, 1])
        self.save("native_multiturn")
        self.reject("native_multiturn")

    def test_discontinuous_turn_sequence_is_rejected(self):
        self.envelopes["native_multiturn"]["assertions"]["turn_sequence"] = [0, 1, 3, 4, 5]
        self.save("native_multiturn")
        self.reject("native_multiturn")

    def test_declared_calendar_must_match_native_evidence(self):
        self.envelopes["native_calendar"]["assertions"]["calendar_mode"] = "quarterly"
        self.save("native_calendar")
        self.reject("native_calendar")

    def test_missing_calendar_release_scope_is_not_inferred(self):
        self.ledger["candidate"]["calendar"].pop("release_scope_ref")
        self.reject("calendar_contract")

    def test_required_mechanics_not_silently_disabled(self):
        self.envelopes["mechanics_composition"]["assertions"]["groups_applied"] = []
        self.save("mechanics_composition")
        self.reject("mechanics_composition")

    def test_native_mechanics_must_exercise_all_seven_groups(self):
        self.envelopes["native_mechanics"]["assertions"]["groups_exercised"] = [beta.CORE_GROUPS[0]]
        self.save("native_mechanics")
        self.reject("native_mechanics")

    def test_group_names_and_clean_logs_are_not_complete_behavior_review(self):
        self.envelopes["mechanics_composition"]["assertions"].pop("mandatory_behavior_coverage")
        self.save("mechanics_composition")
        result = self.reject("mechanics_composition")
        self.assertEqual(result["gates"]["native_diagnostics"]["status"], "PASS")
        self.assertFalse(result["complete_mandatory_mechanics_qualified"])

    def test_349_or_narrower_348_hold_cannot_pass_with_clean_logs(self):
        for count in (349, 348):
            for gate in ("mechanics_composition", "native_mechanics"):
                with self.subTest(count=count, gate=gate):
                    a = self.envelopes[gate]["assertions"]["mandatory_behavior_coverage"]
                    a.update(held_behavior_paths=count, required_behavior_complete=False,
                        limitations=["Hanse founding retains 15/35 combinations per supported faction"])
                    self.save(gate)
                    result = self.result()
                    self.assertEqual(result["gates"][gate]["status"], "HELD")
                    self.assertEqual(result["gates"]["native_diagnostics"]["status"], "PASS")
                    self.assertFalse(result["beta_ready"])
                    self.assertFalse(result["complete_mandatory_mechanics_qualified"])

    def test_zero_held_paths_but_unqualified_behavior_remains_held(self):
        self.envelopes["mechanics_composition"]["assertions"]["mandatory_behavior_coverage"]["required_behavior_complete"] = False
        self.save("mechanics_composition")
        self.assertEqual(self.result()["gates"]["mechanics_composition"]["status"], "HELD")

    def test_preserved_education_or_trait_programs_do_not_clear_hanse_hold(self):
        a = self.envelopes["mechanics_composition"]["assertions"]["mandatory_behavior_coverage"]
        a.update(held_behavior_paths=340, required_behavior_complete=True,
                 education_programs_retained=15, required_trait_programs_retained=48)
        self.save("mechanics_composition")
        self.assertEqual(self.result()["gates"]["mechanics_composition"]["status"], "HELD")

    def test_boolean_held_count_is_not_zero_review(self):
        self.envelopes["mechanics_composition"]["assertions"]["mandatory_behavior_coverage"]["held_behavior_paths"] = False
        self.save("mechanics_composition")
        self.reject("mechanics_composition")

    def test_explicit_limitation_is_retained_and_blocks_even_claimed_zero(self):
        limit = {"id": "thorn-hold", "state": "UNRESOLVED", "description": "Required Hanse/title behavior reduced"}
        self.ledger["mechanics_limitations"] = [limit]
        result = self.result()
        self.assertEqual(result["mechanics_limitations"], [limit])
        for gate in ("mechanics_composition", "native_mechanics"):
            self.assertEqual(result["gates"][gate]["status"], "HELD")
        self.assertEqual(result["gates"]["native_diagnostics"]["status"], "PASS")

    def test_limitation_stays_visible_before_candidate_without_reads(self):
        self.ledger.update(candidate=None, mechanics_limitations=[{"id": "thorn-hold", "state": "UNRESOLVED", "description": "Limited mechanics"}])
        with patch.object(beta, "read_pin", side_effect=AssertionError("No candidate/evidence read")):
            result = self.result()
        self.assertEqual(result["mechanics_limitations"], self.ledger["mechanics_limitations"])
        self.assertFalse(result["complete_mandatory_mechanics_qualified"])

    def test_resolved_label_alone_cannot_replace_complete_native_evidence(self):
        self.ledger["mechanics_limitations"] = [{"id": "thorn-hold", "state": "RESOLVED", "description": "Claim only"}]
        self.envelopes["native_mechanics"]["assertions"].pop("mandatory_behavior_coverage")
        self.save("native_mechanics")
        self.reject("native_mechanics")

    def test_malformed_limitation_state_is_not_ignored(self):
        self.ledger["mechanics_limitations"] = [{"id": "thorn-hold", "state": "WAIVED", "description": "Claim only"}]
        with self.assertRaises(beta.Invalid):
            self.result()

    def test_any_declared_behavior_limitation_blocks_clean_complete_pass(self):
        self.envelopes["native_mechanics"]["assertions"]["mandatory_behavior_coverage"]["limitations"] = ["Unresolved acquisition route"]
        self.save("native_mechanics")
        self.assertEqual(self.result()["gates"]["native_mechanics"]["status"], "HELD")

    def test_actual_full_protocol_reports_complete_mechanics_only_with_both_gates(self):
        self.assertTrue(self.result()["complete_mandatory_mechanics_qualified"])
        self.ledger["gates"]["native_mechanics"] = {"status": "UNRUN"}
        self.assertFalse(self.result()["complete_mandatory_mechanics_qualified"])

    def test_core_player_toggle_is_not_accepted(self):
        self.envelopes["mechanics_composition"]["assertions"]["core_has_player_toggles"] = True
        self.save("mechanics_composition")
        self.reject("mechanics_composition")

    def test_uncovered_beta_faction_blocks_recruitment(self):
        self.envelopes["recruitment_source"]["assertions"]["covered_factions"] = ["england"]
        self.save("recruitment_source")
        self.reject("recruitment_source")

    def test_two_faction_component_does_not_cover_larger_declared_roster(self):
        self.ledger["candidate"]["beta_roster"] = ["aragon", "sweden", "uncovered_beta_actor"]
        for gate in ("faction_starting_troops", "recruitment_source"):
            self.envelopes[gate]["assertions"]["covered_factions"] = ["aragon", "sweden"]
            self.save(gate)
            self.reject(gate)

    def test_faction_limitation_and_declared_roster_stay_visible(self):
        self.ledger["release_limitations"] = [{"id": "ordinary-troop-coverage", "description": "Reference component leaves 39 selectable factions without ordinary troops"}]
        result = self.result()
        self.assertEqual(result["release_limitations"], self.ledger["release_limitations"])
        self.assertEqual(result["candidate"]["beta_roster"], self.ledger["candidate"]["beta_roster"])

    def test_no_whole_roster_can_be_inferred_from_empty_list(self):
        self.ledger["candidate"]["beta_roster"] = []
        self.reject("faction_starting_troops")

    def test_native_recruitment_cases_must_belong_to_beta_roster(self):
        self.ledger["candidate"]["native_recruitment_cases"] = ["unlisted"]
        self.envelopes["native_recruitment"]["assertions"]["covered_factions"] = ["unlisted"]
        self.save("native_recruitment")
        self.reject("native_recruitment")

    def test_required_skipped_source_checks_do_not_count_as_passes(self):
        self.envelopes["source_regressions"]["assertions"]["required_skips"] = 1
        self.save("source_regressions")
        self.reject("source_regressions")

    def test_optional_skips_are_visible_but_not_blanket_failures(self):
        self.envelopes["source_regressions"]["assertions"].update(tests_run=63, skipped=3, required_tests_run=60)
        self.save("source_regressions")
        self.assertTrue(self.result()["beta_ready"])

    def test_unfinished_or_future_observation_is_rejected(self):
        for key, value in (("run_complete", False), ("snapshot_sealed", False), ("recorded_at", "2999-01-01T00:00:00Z")):
            original = copy.deepcopy(self.envelopes["native_new_campaign"])
            self.envelopes["native_new_campaign"][key] = value
            self.save("native_new_campaign")
            self.reject("native_new_campaign")
            self.envelopes["native_new_campaign"] = original

    def test_missing_attachment_or_observation_cannot_be_pass(self):
        self.envelopes["native_ui"]["attachments"] = []
        self.save("native_ui")
        self.reject("native_ui")

    def test_corrupt_pinned_envelope_is_rejected(self):
        p = Path(self.ledger["gates"]["native_ui"]["evidence"]["path"])
        p.write_bytes(b"corrupt")
        self.reject("native_ui")

    def test_unavailable_evidence_is_held_not_invented_native_failure(self):
        Path(self.ledger["gates"]["native_ui"]["evidence"]["path"]).unlink()
        self.assertEqual(self.result()["gates"]["native_ui"]["status"], "HELD")

    def test_protected_AB_root_is_not_opened(self):
        p = self.protected / "BUILD-RECEIPT.json"
        self.ledger["candidate"].update(root=str(self.protected), receipt={"path": str(p), "bytes": 1, "sha256": "0" * 64})
        with patch.object(Path, "read_bytes", side_effect=AssertionError("Protected path must not be read")):
            result = self.result()
        self.assertEqual(result["gates"]["candidate_identity"]["status"], "FAILED")

    def test_diagnostics_catches_assertions_and_Thorn_failures(self):
        for text in ("[error] WORLD::town invalid", "Assertion failed world.cpp:1", "Thorn: undefined function Foo", "ScriptError: bad opcode", "Unhandled exception 0xC0000005"):
            self.log.write_text(text, encoding="utf-8")
            self.envelopes["native_diagnostics"]["attachments"][0].update(fp(self.log))
            self.save("native_diagnostics")
            self.reject("native_diagnostics")

    def test_log_zero_counters_and_normal_Thorn_startup_are_not_failures(self):
        self.assertEqual(beta.audit_log(b"[info] Thorn scripts registered\nThorn: errors=0 failures=0\nassertions: 0\n"), [])

    def test_mutation_after_evidence_read_invalidates_final_assessment(self):
        original = beta.read_pin
        def read(*args, **kwargs):
            value = original(*args, **kwargs)
            if args[0]["path"].endswith("safe_restoration.json"):
                self.receipt.write_bytes(self.receipt.read_bytes() + b" ")
            return value
        with patch.object(beta, "read_pin", side_effect=read):
            result = self.result()
        self.assertFalse(result["beta_ready"])
        self.assertIn(str(self.receipt), result["readset_drift"])
        self.assertFalse(result["complete_mandatory_mechanics_qualified"])

    def test_restoration_missing_user_preservation_blocks_beta(self):
        self.envelopes["safe_restoration"]["assertions"]["user_work_preserved"] = False
        self.save("safe_restoration")
        self.reject("safe_restoration")

    def test_new_report_never_overwrites_prior_result(self):
        p = self.root / "report.json"
        p.write_bytes(b"preserve")
        with self.assertRaises(beta.Invalid):
            beta.publish_new(p, {"status": "new"})
        self.assertEqual(p.read_bytes(), b"preserve")

    def test_bad_report_readback_never_publishes_completed_file(self):
        p = self.root / "report.json"
        original = Path.read_bytes
        def read(path):
            return b"corrupt" if ".pending-" in path.name else original(path)
        with patch.object(Path, "read_bytes", read), self.assertRaises(beta.Invalid):
            beta.publish_new(p, {"status": "new"})
        self.assertFalse(p.exists())

    def test_valid_report_readback_is_exact(self):
        p = self.root / "report.json"
        result = beta.publish_new(p, {"status": "SYNTHETIC"})
        self.assertEqual(result["sha256"], hashlib.sha256(p.read_bytes()).hexdigest())

    def test_cli_pending_candidate_returns_two_and_reads_no_candidate(self):
        self.ledger["candidate"] = None
        ledger = self.root / "ledger.json"
        output = self.root / "pending-report.json"
        ledger.write_text(json.dumps(self.ledger), encoding="utf-8")
        with patch.object(beta, "read_pin", side_effect=AssertionError("No candidate/evidence reads")):
            self.assertEqual(beta.main(["--ledger", str(ledger), "--report-new", str(output)]), 2)
        self.assertEqual(json.loads(output.read_bytes())["status"], "NOT_BETA_READY")

if __name__ == "__main__":
    unittest.main()
