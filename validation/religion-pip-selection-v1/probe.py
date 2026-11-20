"""Audit the prospective Catholic pip provider using source and synthetic metadata."""
import argparse
import configparser
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys

BASE = "49ab5592fd28680e5391c82275154d2b5c074fe4"
TREE = "441414e451b66f2dcba57894aff4399f6db7893c"
COVERAGE = "validation/religion-pip-coverage-v1/COVERAGE.json"
COVERAGE_SHA = "e9780c335a014dade419e60d2f67d470b7bccba955121dd758fcb1db1b1be802"
CONTEXT = {
    "m2ex_sha256": "891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0",
    "config_sha256": "d961bb9e63abb4f41fb57714614a2ce5d53a2aee6710aaf24a2c620656a7cc71",
    "five_member_receiver_output_sha256": "1edabb703368607f45f4e99d37e49439100f1eee68543883c4c5d7a6259d0365",
    "five_member_receiver_status": "SUPPLIED_METADATA_JOIN_ONLY",
}
TARGET = "data/ui/pips/pip_catholic.tga"
LIMIT = 8192


class Refused(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise Refused(message)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def fields(doc, names):
    require(type(doc) is dict and set(doc) == set(names.split()), "unexpected fixture fields")


def json_doc(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, f"duplicate JSON key: {key}")
            result[key] = value
        return result

    return json.loads(raw, object_pairs_hook=unique)


def candidate(row, path):
    fields(row, "state layer path body")
    require(row["layer"] == "mod_loose" and row["path"] == path,
            "wrong mod-loose layer or exact path")
    state = row["state"]
    require(state in ("absent", "present", "unobserved"), "unsupported mod-loose observation")
    body = row["body"]
    if state == "present":
        fields(body, "bytes sha256")
        require(type(body["bytes"]) is int and body["bytes"] > 0
                and isinstance(body["sha256"], str)
                and re.fullmatch(r"[0-9a-f]{64}", body["sha256"]), "invalid mod-loose body pin")
    else:
        require(body is None, "absent or unobserved mod-loose case contains a body")
    return state, body


def compare(case, packed_body):
    fields(case, "name game_loose_state mod_loose")
    require(case["game_loose_state"] in ("absent", "unobserved"),
            "game-loose candidate is outside the targeted pack-versus-mod fixture")
    state, body = candidate(case["mod_loose"], TARGET)
    if case["game_loose_state"] == "unobserved" or state == "unobserved":
        disposition = "INSUFFICIENT_LOOSE_READBACK"
        prospective = None
    elif state == "absent":
        disposition = "PACKED_CANDIDATE_WITH_LOOSE_PATHS_ABSENT"
        prospective = "game_pack"
    elif body == packed_body:
        disposition = "SAME_PATH_IDENTICAL_BODIES_LOOKUP_NEEDED"
        prospective = None
    else:
        disposition = "SAME_PATH_DISTINCT_MOD_LOOSE_OVERRIDE_CANDIDATE"
        prospective = "mod_loose"
    return {
        "case": case["name"], "disposition": disposition, "prospective_provider": prospective,
        "game_loose_state": case["game_loose_state"], "mod_loose": case["mod_loose"],
        "effective_provider": "UNOBSERVED",
    }


def evaluate(coverage_raw, config_raw, fixture_raw):
    require(sha(coverage_raw) == COVERAGE_SHA, "wrong 12-icon coverage matrix pin")
    require(sha(config_raw) == CONTEXT["config_sha256"], "wrong selected configuration pin")
    parsed_cfg = configparser.ConfigParser()
    parsed_cfg.read_string(config_raw.decode("ascii"))
    require(parsed_cfg.getboolean("io", "file_first"), "fixture requires the pinned file_first setting")
    matrix = json_doc(coverage_raw)
    rows = matrix["rows"]
    require(len({row["lookup_path"].casefold() for row in rows}) == len(rows) == 12
            and matrix["coverage"] == {"descriptor_paths": 12, "game_pack": 5, "authored_mod_loose": 7},
            "wrong matrix coverage")
    catholic, = [row for row in rows if row["religion"] == "catholic" and row["lookup_path"] == TARGET]
    packed = catholic["provider"]
    require(packed["layer"] == "game_pack" and packed["pack_path"] == matrix["inherited_game_pack"]["path"],
            "wrong Catholic packed provider")

    require(len(fixture_raw) <= LIMIT, "targeted fixture exceeds size limit")
    fixture = json_doc(fixture_raw)
    fields(fixture, "schema evidence context lookup_path cases")
    require(fixture["schema"] == "dlva.assets.pip-prospective-fixture/1"
            and fixture["evidence"] == "synthetic_prospective", "expected a synthetic prospective fixture")
    require(fixture["context"] == CONTEXT, "wrong static MSI candidate or metadata receiver pin")
    require(fixture["lookup_path"] == TARGET, "wrong exact Catholic lookup path")
    cases = fixture["cases"]
    require(type(cases) is list and len(cases) == 2, "expected two targeted fixture cases")
    results = [compare(case, packed["body"]) for case in cases]
    require({row["case"] for row in results} == {"packed_baseline", "mod_loose_comparator"},
            "missing or duplicate targeted case name")
    require({row["case"]: row["prospective_provider"] for row in results}
            == {"packed_baseline": "game_pack", "mod_loose_comparator": "mod_loose"},
            "fixture does not distinguish pack-only from a distinct same-path loose candidate")
    return {
        "status": "OFFLINE_PROSPECTIVE_COMPARISON_ONLY",
        "authoring_parent": {"commit": BASE, "tree": TREE},
        "coverage_sha256": COVERAGE_SHA,
        "fixture_sha256": sha(fixture_raw),
        "static_candidate": CONTEXT,
        "static_pin_scope": "MSI reported staged/live match. Cloud rehashed Git config only.",
        "receiver_result_scope": "Producer-reported output pin and status. Output bytes were unavailable in cloud.",
        "declared_coverage": matrix["coverage"],
        "file_first_configured": True,
        "lookup_path": TARGET,
        "packed_candidate": packed,
        "game_pack": matrix["inherited_game_pack"],
        "cases": results,
        "engine_lookup": "NOT_RUN",
        "rendering": "UNOBSERVED",
        "activation": "HELD",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path("."))
    parser.add_argument("--fixture", type=Path, default=Path(__file__).with_name("FIXTURE.json"))
    args = parser.parse_args()

    def git(*arguments):
        return subprocess.check_output(["git", "-C", str(args.repo), *arguments])

    try:
        require(git("rev-parse", BASE + "^{tree}").strip().decode() == TREE, "wrong source tree")
        coverage = git("show", f"{BASE}:{COVERAGE}")
        config = git("show", f"{BASE}:dlva.cfg")
        with args.fixture.open("rb") as handle:
            result = evaluate(coverage, config, handle.read(LIMIT + 1))
    except (ValueError, TypeError, KeyError, OSError, configparser.Error, subprocess.CalledProcessError) as error:
        print(f"Refused: {error}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
