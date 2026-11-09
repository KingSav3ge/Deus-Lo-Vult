"""Read-only beta evidence gate. Never launches, installs, repairs or changes policy.

Evidence is an attestation with verified bytes, not independent proof that a UI
observation happened. Every native gate requires a completed, non-fixture run on
the same receipt/engine/cfg. Only explicit sealed receipt/evidence paths are read.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid

STATUSES = {"PASS", "FAILED", "UNRUN", "HELD"}
CORE_GROUPS = ("dlv_royal_references", "dlv_player_ai_context", "bb_player_bonus_cleanup",
               "ku_diplomat_language_practice", "roc_fortification_loyalty", "dlv_title_ancillaries", "dlv_education")

# Kind, required true facts. Quantitative and roster rules are checked below.
GATES = {
 "source_integrity": ("offline_actual", ("all_nominated_payloads_verified", "source_pins_verified", "receipt_stable", "runtime_output_policy_reviewed")),
 "source_regressions": ("fixture_regression", ("required_checks_passed", "skip_list_reviewed")),
 "map_town_integrity": ("offline_actual", ("dimensions_correct", "stable_ids_preserved", "marker_and_scenario_refs_resolve", "known_town_port_conflicts_resolved")),
 "faction_starting_troops": ("offline_actual", ("intended_beta_roster_frozen", "starting_unit_types_resolve", "unit_ownership_resolves")),
 "recruitment_source": ("offline_actual", ("unit_and_building_refs_resolve", "requirements_reviewed", "coverage_is_not_just_text_presence")),
 "mechanics_composition": ("offline_actual", ("component_preimages_match", "composition_readback_passed", "optional_features_explicit")),
 "calendar_contract": ("offline_actual", ("release_scope_recorded", "native_config_matches_declared_mode", "authoring_not_mistaken_for_activation")),
 "terrain_resources": ("offline_actual", ("composition_order_verified", "water_markers_protected", "resource_refs_resolve", "campaign_and_terrain_edits_both_preserved")),
 "packaging": ("offline_actual", ("receipt_and_payload_readback", "provenance_recorded", "intended_distribution_only", "recovery_instructions_present")),
 "native_new_campaign": ("native_observation", ("fresh_new_campaign", "strategy_player_control", "expected_faction_and_date")),
 "native_diagnostics": ("native_observation", ("fresh_complete_log_segments", "warnings_reviewed", "no_unexplained_campaign_assertions", "no_Thorn_failures")),
 "native_movement_ports": ("native_observation", ("land_movement", "town_entry_exit", "port_and_sea_route", "known_conflict_sites_exercised")),
 "native_multiturn": ("native_observation", ("sequential_turns", "control_returned_each_turn", "AI_processing_completed")),
 "native_save_restart": ("native_observation", ("saved_this_candidate", "save_process_exited", "fresh_process_started", "same_save_reloaded", "post_reload_control", "post_reload_action_succeeded")),
 "native_custom_battle": ("native_observation", ("battle_started", "player_control", "battle_resolved", "results_screen", "returned_to_menu")),
 "native_campaign_battle": ("native_observation", ("campaign_battle_started", "battle_resolved", "results_screen", "returned_to_campaign", "army_state_persisted")),
 "native_recruitment": ("native_observation", ("recruitment_queue_accepted", "turn_completed", "recruited_unit_appeared", "unit_usable")),
 "native_calendar": ("native_observation", ("declared_calendar_trace_matches", "full_declared_cycle_tested", "events_and_age_progression_consistent")),
 "native_mechanics": ("native_observation", ("required_base_fixture_cases_exercised", "behavior_matches_release_scope", "disabled_options_remain_disabled")),
 "native_ui": ("native_observation", ("campaign_controls_readable", "battle_controls_readable", "selection_and_reports_usable", "supported_video_modes_checked")),
 "safe_restoration": ("restoration", ("normal_owned_process_exit", "protected_named_files_verified", "user_work_preserved", "preferences_restored_or_explicitly_retained", "only_declared_test_outputs_changed")),
}

class Invalid(ValueError):
    pass

class Unavailable(ValueError):
    pass

class RequiredBehaviorHeld(ValueError):
    """A documented compatibility hold is not a complete mechanics pass."""
    pass

def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise Invalid("Duplicate JSON property: " + key)
        result[key] = value
    return result

def parse(raw):
    return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def absolute(value):
    p = Path(value)
    if not p.is_absolute():
        raise Invalid("Explicit absolute path required")
    return Path(os.path.abspath(p))

def within(path, roots):
    return any(path == root or path.is_relative_to(root) for root in roots)

def read_pin(spec, allowed_roots, protected_roots, readset, excluded_roots=()):
    path = absolute(spec["path"])
    if within(path, protected_roots) or not within(path, allowed_roots):
        raise Invalid("Read outside allowed snapshot/evidence roots or inside protected A/B root: " + str(path))
    if (type(spec.get("bytes")) is not int or spec["bytes"] < 0
            or not re.fullmatch(r"[0-9a-f]{64}", spec.get("sha256", ""))):
        raise Invalid("Full size/SHA-256 pin required")
    try:
        for p in (path, *path.parents):
            s = p.lstat()
            if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
                raise Invalid("Link/reparse point refused: " + str(p))
        if within(path.resolve(strict=True), excluded_roots):
            raise Invalid("Evidence inside the designated candidate root is forbidden: " + str(path))
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
    except OSError as e:
        raise Unavailable(str(e)) from e
    identity = lambda s: (s.st_dev, s.st_ino, s.st_size, s.st_mtime_ns)
    if identity(before) != identity(after):
        raise Invalid("Input changed while reading: " + str(path))
    fp = {"bytes": len(raw), "sha256": digest(raw)}
    if fp != {k: spec[k] for k in ("bytes", "sha256")}:
        raise Invalid("Input differs from its pin: " + str(path))
    readset[str(path)] = fp
    return raw

LEVEL = re.compile(r"\[(?:error|fatal|critical)\]|\b(?:ERROR|FATAL|CRITICAL)\s*:|\bScriptError\b", re.I)
ASSERTION = re.compile(r"\b(?:assertion failed|assertion failure|assert failed|failed assertion)\b|\bASSERT(?:ION)?\s*[:(]", re.I)
CRASH = re.compile(r"\b(?:unhandled exception|access violation|stack overflow)\b|0xC0000005|0xC00000FD", re.I)
THORN = re.compile(r"\bthorn(?:vm)?\b.*\b(?:error|failed|failure|exception|undefined|unknown function|unknown symbol)\b", re.I)
ZERO_COUNTER = re.compile(r"\b(?:errors?|failures?|assertions?)\s*[:=]\s*0\b|\b0\s+(?:errors?|failures?|assertions?)\b", re.I)

def audit_log(raw):
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("cp1252")
    found = []
    for number, line in enumerate(text.splitlines(), 1):
        categories = []
        for name, rx in (("error_level", LEVEL), ("assertion", ASSERTION), ("crash", CRASH)):
            if rx.search(line):
                categories.append(name)
        if THORN.search(ZERO_COUNTER.sub("", line)):
            categories.append("Thorn_failure")
        if categories:
            found.append({"line": number, "categories": categories, "text": line[:1000]})
    return found

def require_true(assertions, keys):
    missing = [key for key in keys if assertions.get(key) is not True]
    if missing:
        raise Invalid("Required observed facts are missing/false: " + ", ".join(missing))

def gate_details(gate, assertions, candidate):
    if gate in ("mechanics_composition", "native_mechanics"):
        coverage = assertions.get("mandatory_behavior_coverage")
        if (not isinstance(coverage, dict) or coverage.get("review_complete") is not True
                or type(coverage.get("held_behavior_paths")) is not int or coverage["held_behavior_paths"] < 0
                or type(coverage.get("required_behavior_complete")) is not bool
                or not isinstance(coverage.get("limitations"), list)):
            raise Invalid("Explicit reviewed mandatory-behavior coverage is required; program/group counts and clean logs are insufficient")
        if (coverage["held_behavior_paths"] > 0 or coverage["required_behavior_complete"] is not True
                or coverage["limitations"]):
            raise RequiredBehaviorHeld("Source-safe startup only: required behavior is reduced or unqualified; "
                + str(coverage["held_behavior_paths"]) + " held paths; explicit beta limitation required")
    if gate == "source_regressions":
        fields = ("tests_run", "failures", "errors", "skipped", "required_tests_run", "required_skips")
        if (any(type(assertions.get(x)) is not int or assertions[x] < 0 for x in fields)
                or assertions["tests_run"] < 1 or assertions["failures"] != 0 or assertions["errors"] != 0
                or assertions["required_skips"] != 0 or not 1 <= assertions["required_tests_run"] <= assertions["tests_run"] - assertions["skipped"]):
            raise Invalid("Successful required regression result absent")
    if gate in ("faction_starting_troops", "recruitment_source", "native_recruitment"):
        roster = candidate.get("beta_roster", [])
        expected = candidate.get("native_recruitment_cases", roster) if gate == "native_recruitment" else roster
        covered = assertions.get("covered_factions", [])
        if (any(not isinstance(xs, list) or not xs or any(not isinstance(x, str) or not x for x in xs)
                or len(set(xs)) != len(xs) for xs in (roster, expected, covered))
                or not set(expected) <= set(roster) or not set(expected) <= set(covered)):
            raise Invalid("Declared beta roster/recruitment cases are not covered")
    if gate == "mechanics_composition":
        if not set(CORE_GROUPS) <= set(assertions.get("groups_applied", [])) or assertions.get("core_has_player_toggles") is not False:
            raise Invalid("Mandatory seven-group base composition/toggle contract is incomplete")
    if gate == "native_mechanics" and not set(CORE_GROUPS) <= set(assertions.get("groups_exercised", [])):
        raise Invalid("Native evidence must exercise all seven required base groups")
    if gate in ("calendar_contract", "native_calendar"):
        calendar = candidate.get("calendar", {})
        if (calendar.get("mode"), calendar.get("turns_per_year")) not in (("half_year", 2), ("quarterly", 4)) or not calendar.get("release_scope_ref"):
            raise Invalid("Explicit release calendar scope required; authoring default is insufficient")
        if assertions.get("calendar_mode") != calendar["mode"]:
            raise Invalid("Evidence uses a different calendar mode")
    if gate in ("native_multiturn", "native_calendar"):
        n = assertions.get("completed_turns")
        turns = assertions.get("turn_sequence", [])
        if (type(n) is not int or n < 4 or len(turns) != n + 1 or any(type(x) is not int for x in turns)
                or turns != list(range(turns[0], turns[0] + n + 1))):
            raise Invalid("At least four consecutive completed turns with returned control are required")
    if gate == "native_save_restart":
        old, new = assertions.get("save_process_id"), assertions.get("reload_process_id")
        if type(old) is not int or type(new) is not int or min(old, new) <= 0 or old == new:
            raise Invalid("Same-process reload is not full process-restart persistence")

def evaluate(ledger):
    if not isinstance(ledger, dict) or not isinstance(ledger.get("gates", {}), dict):
        raise Invalid("Ledger and gates must be named objects")
    limitations = ledger.get("mechanics_limitations", [])
    if not isinstance(limitations, list) or any(not isinstance(x, dict) or not x.get("id")
            or x.get("state") not in ("UNRESOLVED", "RESOLVED") or not x.get("description") for x in limitations):
        raise Invalid("Mechanics limitations require explicit identity, state and description")
    release_limitations = ledger.get("release_limitations", [])
    if not isinstance(release_limitations, list) or any(not isinstance(x, dict) or not x.get("id")
            or not x.get("description") for x in release_limitations):
        raise Invalid("Release limitations require explicit identity and description")
    readset, outcomes = {}, {}
    candidate = ledger.get("candidate")
    protected = [absolute(x) for x in ledger.get("protected_roots", [])]
    evidence_roots = [absolute(x) for x in ledger.get("evidence_roots", [])]
    if set(ledger.get("gates", {})) - set(GATES):
        raise Invalid("Unknown gate IDs must not be silently ignored")
    identity_ok = False
    candidate_root = None
    reason = "No single assembled beta candidate has been sealed/designated"
    identity_status = "HELD"
    if candidate:
        try:
            if not isinstance(candidate, dict):
                raise Invalid("Candidate must be a designated identity object")
            if candidate.get("immutable") is not True or not candidate.get("sealed_by"):
                raise Invalid("Integrator's immutable candidate boundary required")
            if not re.fullmatch(r"[0-9a-f]{40}", candidate.get("source_commit", "")):
                raise Invalid("Exact release source commit required")
            root = absolute(candidate["root"])
            receipt = candidate["receipt"]
            if absolute(receipt["path"]).parent != root:
                raise Invalid("Receipt does not belong to the designated assembled root")
            if receipt["sha256"] in ledger.get("forbidden_receipt_sha256", []):
                raise Invalid("Older installed/reference receipt is not this beta candidate")
            raw = read_pin(receipt, [root], protected, readset)
            m = parse(raw)
            if not isinstance(m, dict) or not isinstance(m.get("final_manifest"), dict) or not m["final_manifest"]:
                raise Invalid("Full assembled candidate manifest absent")
            if m.get("schema") != "dlva-beta-source-build-receipt/1":
                raise Invalid("Exact beta source-build receipt schema required; legacy receipts are reference only")
            execution = m.get("source_execution")
            if (not isinstance(execution, dict) or not isinstance(execution.get("head"), str)
                    or not re.fullmatch(r"[0-9a-f]{40}", execution["head"])):
                raise Invalid("Beta receipt requires an exact source_execution.head")
            if execution["head"] != candidate["source_commit"]:
                raise Invalid("Beta receipt execution head differs from the designated source commit")
            if execution.get("status_porcelain") != "":
                raise Invalid("Sealed beta receipt execution source must have empty status_porcelain")
            if type(candidate.get("expected_managed_files")) is not int or candidate["expected_managed_files"] < 1 or len(m["final_manifest"]) != candidate["expected_managed_files"]:
                raise Invalid("Assembled managed-file count differs from declared release target")
            cfg_info, engine_info = m["final_manifest"].get("dlva.cfg"), m.get("engine")
            if not isinstance(cfg_info, dict) or not isinstance(engine_info, dict):
                raise Invalid("Malformed engine/cfg receipt entries")
            cfg, engine = cfg_info.get("sha256"), engine_info.get("sha256")
            if not re.fullmatch(r"[0-9a-f]{64}", cfg or "") or not re.fullmatch(r"[0-9a-f]{64}", engine or ""):
                raise Invalid("Exact engine/cfg context missing from build receipt")
            candidate_root = root.resolve(strict=True)
            candidate = dict(candidate, _engine_sha256=engine, _cfg_sha256=cfg)
            identity_ok, identity_status, reason = True, "PASS", "Receipt bytes and designated source/context pinned; payload integrity is a separate gate"
        except Unavailable as e:
            reason = str(e)
        except (Invalid, KeyError, TypeError, ValueError) as e:
            identity_status, reason = "FAILED", str(e)
    outcomes["candidate_identity"] = {"status": identity_status, "reason": reason}
    for gate, (kind, facts) in GATES.items():
        entry = ledger.get("gates", {}).get(gate, {"status": "UNRUN", "reason": "No test recorded"})
        if not isinstance(entry, dict):
            outcomes[gate] = {"status": "FAILED", "reason": "Gate entry must be a state/evidence object", "required_kind": kind}
            continue
        status = entry.get("status")
        result = {"status": status, "reason": entry.get("reason", ""), "required_kind": kind}
        if status not in STATUSES:
            result.update(status="FAILED", reason="Invalid/missing test state; use PASS/FAILED/UNRUN/HELD")
        elif status == "PASS":
            if gate in ("mechanics_composition", "native_mechanics") and any(x["state"] == "UNRESOLVED" for x in limitations):
                result.update(status="HELD", reason="Unresolved mandatory-mechanics limitation; clean logs/startup cannot establish complete required behavior")
            elif not identity_ok:
                result.update(status="HELD", reason="No verified single-candidate identity; historical/fixture passes cannot transfer")
            else:
                try:
                    spec = entry.get("evidence")
                    if not spec:
                        raise Invalid("PASS requires a pinned evidence envelope")
                    env = parse(read_pin(spec, evidence_roots, protected, readset, [candidate_root]))
                    if (not isinstance(env, dict) or env.get("schema") != "dlva-beta-evidence/1" or env.get("gate") != gate or env.get("status") != "PASS"
                            or env.get("candidate_receipt_sha256") != candidate["receipt"]["sha256"]
                            or env.get("source_commit") != candidate["source_commit"] or env.get("kind") != kind):
                        raise Invalid("Wrong gate/kind/status/candidate/source evidence; no qualification transfer")
                    if kind != "fixture_regression" and env.get("is_fixture") is not False:
                        raise Invalid("Fixture/unspecified evidence cannot prove an actual candidate/native gate")
                    if not env.get("performed_by") or not env.get("recorded_at") or env.get("run_complete") is not True or env.get("snapshot_sealed") is not True:
                        raise Invalid("Completed sealed observation with author/time is required")
                    if not isinstance(env["recorded_at"], str):
                        raise Invalid("Observation time must be an ISO8601 string")
                    recorded = datetime.fromisoformat(env["recorded_at"].replace("Z", "+00:00"))
                    if recorded.tzinfo is None or recorded > datetime.now(timezone.utc) + timedelta(minutes=5):
                        raise Invalid("Evidence requires an actual timezone-qualified observation time, not a future plan")
                    facts_observed = env.get("assertions", {})
                    if not isinstance(facts_observed, dict):
                        raise Invalid("Observed facts must be a named assertion object")
                    require_true(facts_observed, facts)
                    gate_details(gate, facts_observed, candidate)
                    if kind in ("native_observation", "restoration"):
                        ctx = env.get("native_context", {})
                        if (not env.get("run_id") or env.get("observed") is not True
                                or ctx.get("engine_sha256") != candidate["_engine_sha256"]
                                or ctx.get("cfg_sha256") != candidate["_cfg_sha256"]
                                or absolute(ctx.get("mod_root", "")) != absolute(candidate.get("native_root", candidate["root"]))):
                            raise Invalid("Native run/context is incomplete or belongs to a different assembly/config/engine")
                    attachments = env.get("attachments", [])
                    if not attachments:
                        raise Invalid("Reviewable attached observations/logs/outputs are required")
                    diagnostics, log_count = [], 0
                    for attachment in attachments:
                        data = read_pin(attachment, evidence_roots, protected, readset, [candidate_root])
                        if attachment.get("type") == "native_log_segment":
                            log_count += 1
                            diagnostics.extend({"path": attachment["path"], **x} for x in audit_log(data))
                    if gate == "native_diagnostics" and (log_count < 1 or diagnostics):
                        result["diagnostics"] = diagnostics
                        raise Invalid("Fresh native log absent or contains error/assertion/Thorn/crash markers; review/fix before beta")
                    result.update(reason="Pinned same-candidate evidence meets this gate's recorded protocol", evidence_sha256=spec["sha256"])
                except Unavailable as e:
                    result.update(status="HELD", reason="Evidence unavailable: " + str(e))
                except RequiredBehaviorHeld as e:
                    result.update(status="HELD", reason=str(e), mandatory_behavior_coverage=facts_observed["mandatory_behavior_coverage"])
                except (Invalid, KeyError, TypeError, ValueError, AttributeError) as e:
                    result.update(status="FAILED", reason=str(e))
        outcomes[gate] = result
    drift = []
    allowed = evidence_roots + ([absolute(candidate["root"])] if identity_ok else [])
    for path, expected in readset.items():
        try:
            read_pin({"path": path, **expected}, allowed, protected, {})
        except (Invalid, Unavailable, OSError):
            drift.append(path)
    if drift:
        outcomes["candidate_identity"].update(status="FAILED", reason="Readset changed/disappeared after evaluation")
    ready = all(item["status"] == "PASS" for item in outcomes.values())
    return {"schema": "dlva-beta-assessment/1", "utc": datetime.now(timezone.utc).isoformat(),
        "status": "READY_FOR_INTEGRATOR_BETA_REVIEW" if ready else "NOT_BETA_READY", "beta_ready": ready,
        "candidate": None if not isinstance(candidate, dict) else {key: candidate.get(key) for key in ("root", "source_commit", "receipt", "sealed_by", "beta_roster", "native_recruitment_cases")},
        "gates": outcomes, "counts": {s: sum(x["status"] == s for x in outcomes.values()) for s in sorted(STATUSES)},
        "readset": readset, "readset_drift": drift, "native_actions_performed_by_checker": False,
        "mechanics_limitations": limitations,
        "release_limitations": release_limitations,
        "complete_mandatory_mechanics_qualified": all(outcomes[g]["status"] == "PASS" for g in ("candidate_identity", "source_integrity", "mechanics_composition", "native_mechanics"))
            and not any(x["state"] == "UNRESOLVED" for x in limitations),
        "candidate_changes_performed": False, "scope": "Evidence/identity gate only; no deployment, native run, full inventory, policy bypass or historical certification"}

def publish_new(path, data):
    path = absolute(path)
    if path.exists() or path.is_symlink() or not path.parent.is_dir():
        raise Invalid("Use a new output filename in an existing isolated directory")
    for parent in (path.parent, *path.parent.parents):
        s = parent.lstat()
        if stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400:
            raise Invalid("Report parent link/reparse point refused")
    raw = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    pending = path.with_name(path.name + ".pending-" + uuid.uuid4().hex)
    with pending.open("xb") as stream:
        if stream.write(raw) != len(raw):
            raise Invalid("Short report write; retained pending artifact")
    if pending.read_bytes() != raw:
        raise Invalid("Report readback differs; retained pending artifact")
    if os.name == "nt":
        os.rename(pending, path)  # Windows same-directory no-replace; no policy/helper changes.
    else:
        os.link(pending, path)  # Atomic no-replace; retained staging link is intentional.
    if path.read_bytes() != raw:
        raise Invalid("Published report differs; do not treat it as completed")
    return {"bytes": len(raw), "sha256": digest(raw)}

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ledger", type=Path, required=True)
    p.add_argument("--report-new", type=Path, required=True)
    a = p.parse_args(argv)
    try:
        ledger = parse(a.ledger.read_bytes())
        output = absolute(a.report_new)
        forbidden = [absolute(x) for x in ledger.get("protected_roots", [])]
        if ledger.get("candidate"):
            forbidden.append(absolute(ledger["candidate"]["root"]))
        if within(output, forbidden):
            raise Invalid("Report must not be written into candidate or protected A/B paths")
        result = evaluate(ledger)
        identity = publish_new(output, result)
        print(json.dumps({"status": result["status"], "counts": result["counts"], "report": str(output), "identity": identity}))
        return 0 if result["beta_ready"] else 2
    except (OSError, Invalid, KeyError, TypeError, ValueError) as e:
        p.exit(1, "ERROR: " + str(e) + "\n")

if __name__ == "__main__":
    raise SystemExit(main())
