"""Read-only source-data sanity; never evaluate or accept a human native run."""
import argparse
import hashlib
import json
from pathlib import Path


STAGES = ("menu", "fresh_england", "save_S0", "end_turn", "save_S1", "reload_S1", "closure")


def check(value, source_root=None):
    def need(condition, message):
        if not condition:
            raise ValueError(message)

    need(value["schema"] == "dlva-alpha10-human-milestone-worksheet/1", "schema")
    need(value["document_kind"] == "BLANK_TEMPLATE_NOT_NATIVE_EVIDENCE", "blank artifact only")
    need(value["authored_cycle"] == "Alpha 0.9" and value["intended_milestone"] == "Alpha 1.0", "cycle")
    need(value["source_reference"]["commit"] == "e96e82b0108e099df3657edbe6884262c062cf0a", "base")
    need(value["source_reference"]["tree"] == "a49255f28b92663b9fbf606d27cf36aa2b9becbb", "base tree")
    need(value["overall_status"] == "NOT_RUN" and value["final_review"]["status"] == "NOT_RUN", "no native result")
    need(tuple(x["id"] for x in value["stages"]) == STAGES, "stage order")
    for stage in value["stages"]:
        need(stage["outcome"] == "NOT_RUN", "blank stage: " + stage["id"])
        need(all(stage[k] is None for k in ("observed_by", "at_utc", "same_build_ref", "observation")), "unfilled observation")
        need(stage["evidence_refs"] == [], "unfilled evidence")
    need(all(v is None for v in value["candidate"].values()), "candidate must await nomination")
    need(value["run_id"] is None and value["evidence_index"] == [], "blank run")
    for block in ("run_authority", "save_safety"):
        need(all(v is None for v in value[block].values()), "blank " + block)
    need(all(v is None for k, v in value["final_review"].items() if k != "status"), "blank final review")
    need(value["errors_and_warnings"] == [] and value["stop_or_missing_evidence"] == [], "blank findings")
    for name in ("S0", "S1"):
        need(all(v is None for v in value["saves"][name].values()), "blank save " + name)
    for state in value["states"].values():
        need(all(v is None for v in state.values()), "blank state")
    need(value["reload_target"] == "S1" and value["end_turn_requests"] == 1, "post-turn save sequence")
    need(value["clock_expectation"]["native_start"] == "1180 summer" and value["clock_expectation"]["timescale"] == "0.50", "current clock")
    need(value["clock_expectation"]["april_preview_selected"] is False, "inactive April preview")
    need(value["prior_alpha05"]["classification"] == "OWNER_REPORTED_PRIOR_PASS_NOT_CURRENT_RESULT", "attribution")
    need(value["source_checks_grant_native_acceptance"] is False, "no automatic qualification")
    if source_root is not None:
        root = Path(source_root).resolve()
        for relative, pin in value["reference_inputs"].items():
            path = Path(relative)
            need(not path.is_absolute() and ".." not in path.parts, "reference path")
            body = (root / path).read_bytes()
            need({"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()} == pin, "reference differs: " + relative)
    return {"status": "PASS_BLANK_WORKSHEET_DATA_ONLY", "stages": len(STAGES),
            "reference_inputs_checked": len(value["reference_inputs"]) if source_root is not None else 0,
            "native_tests": "NOT_RUN", "filled_receipt_evaluated": False,
            "source_or_save_files_written": False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--template", type=Path, default=Path(__file__).with_name("EVIDENCE-TEMPLATE.json"))
    parser.add_argument("--source-root", type=Path, help="Optional existing source reference for static pin readback")
    args = parser.parse_args()
    try:
        result = check(json.loads(args.template.read_bytes()), args.source_root)
    except (ValueError, KeyError, TypeError, OSError) as error:
        print(json.dumps({"status": "REFUSED_BLANK_WORKSHEET_DATA", "reason": str(error), "native_tests": "NOT_RUN"}))
        return 1
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
