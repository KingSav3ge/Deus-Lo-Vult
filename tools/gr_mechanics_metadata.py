"""Read an integrity-checked mechanics metadata handoff, never donor payloads."""
import json
from pathlib import PurePosixPath
import re

from absorb_campaign_features import PortError, digest


def read_metadata(directory):
    directory = directory.resolve()
    manifest = json.loads((directory / "FILE-MANIFEST.json").read_text(encoding="utf-8-sig"))
    if not isinstance(manifest, dict) or manifest.get("schema") != "dlva-portable-file-manifest/1" or manifest.get("donorPayloadsIncluded") is not False:
        raise PortError("Expected a metadata-only mechanics manifest; this is not a source bundle")
    members, hashes = {}, {}
    for entry in manifest["files"]:
        name = entry["path"]
        relative = PurePosixPath(name)
        path = (directory / name).resolve()
        if relative.is_absolute() or ".." in relative.parts or "\\" in name or not path.is_relative_to(directory):
            raise PortError("Unsafe metadata member path")
        if name in members or name == "FILE-MANIFEST.json":
            raise PortError("Duplicate/self-referencing metadata member")
        data = path.read_bytes()
        if len(data) != entry["bytes"] or digest(data) != entry["sha256"]:
            raise PortError(f"Metadata integrity mismatch: {name}")
        members[name] = data
        hashes[name] = digest(data)
    actual = {p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file()}
    if actual != set(members) | {"FILE-MANIFEST.json"}:
        raise PortError("Metadata directory has unlisted or missing files")
    required = {"sources.json", "feature-entrypoints.json", "gr-dependencies.json"}
    if not required <= members.keys():
        raise PortError("Incomplete mechanics metadata handoff")
    documents = {name: json.loads(members[name].decode("utf-8-sig")) for name in required}
    sources = documents["sources.json"]
    if not isinstance(sources, list) or not all(isinstance(source, dict) for source in sources):
        raise PortError("Expected a source metadata list")
    source_map = {}
    for source in sources:
        sid, sha = source["id"], source["sha256"]
        if sid in source_map or not isinstance(sha, str) or not re.fullmatch(r"[0-9a-f]{64}", sha):
            raise PortError("Duplicate source ID or malformed source SHA256")
        if "payload" in source:
            raise PortError("Source payload is not mechanics metadata")
        source_map[sid] = source
    entrypoints = documents["feature-entrypoints.json"]
    if not isinstance(entrypoints, dict) or entrypoints.get("schema") != "dlva-mechanics-feature-entrypoints/1":
        raise PortError("Unsupported feature-entrypoint metadata")
    for entry in entrypoints["entries"]:
        if entry["sourceId"] not in source_map or entry["sourceSha256"] != source_map[entry["sourceId"]]["sha256"]:
            raise PortError("Entrypoint/source identity mismatch")
    dependencies = documents["gr-dependencies.json"]
    if not isinstance(dependencies, dict) or dependencies.get("schema") != "dlva-gr-portable-dependencies/1" or dependencies["mainSourceId"] not in source_map:
        raise PortError("Unsupported GR metadata or unknown main source")
    return dependencies, source_map, {"manifest_sha256": digest((directory / "FILE-MANIFEST.json").read_bytes()),
                                     "member_sha256": hashes, "verified_metadata_members": len(members),
                                     "indexed_sources": len(sources), "feature_entrypoints": len(entrypoints["entries"]),
                                     "donor_payloads_included": False, "source_bytes_verified_here": False}


def metadata_requirement(edge, main):
    """Retain unknowns when the handoff's label is unsupported or contradictory."""
    label = edge["requirement"]
    guards = edge.get("guards", [])
    false_guard = any(g.get("literalValue") is False for g in guards)
    caught = edge.get("sameLineTryCatch") is True
    if label == "disabled_optional_in_this_snapshot" and false_guard and edge.get("guardState") == "literal_false_guard":
        return "disabled"
    if false_guard:
        return "unknown"
    if label == "optional_error_handled" and caught:
        return "optional"
    if caught:
        return "unknown"
    if label == "required_by_main_loader" and edge["sourceId"] == main and not guards and edge.get("guardState") == "unconditional_lexical":
        return "required"
    if label == "required_by_enabled_main_flag" and edge["sourceId"] == main and guards and all(g.get("literalValue") is True for g in guards) and edge.get("guardState") == "literal_true_guards":
        return "required"
    if label in ("conditional_call_path_dependency", "dependency_of_main_reachable_source", "profile_or_addon_dependent"):
        return "conditional"
    return "unknown"


def audit_metadata(directory, baseline_commit):
    dependencies, sources, receipt = read_metadata(directory)
    edges = []
    for edge in dependencies["requires"]:
        sid = edge["sourceId"]
        targets = edge["targetSourceIds"]
        if sid not in sources or any(target not in sources for target in targets):
            raise PortError("Require/source identity mismatch")
        if type(edge["line"]) is not int or edge["line"] < 1:
            raise PortError("Invalid require source line")
        name = edge["module"]
        external = (name.startswith("game.") and edge.get("externalRuntimeSupplied") is True
                    and edge["resolution"] == "external_m2ex_runtime_module")
        state = metadata_requirement(edge, dependencies["mainSourceId"])
        edges.append({"source_id": sid, "source_sha256": sources[sid]["sha256"], "line": edge["line"], "name": name,
                      "requirement": state, "effective_requirements": [state],
                      "status": "external_runtime_untested" if external else "unique_source_metadata" if len(targets) == 1 else "ambiguous" if targets else "missing",
                      "candidate_source_ids": targets, "candidate_sha256": {target: sources[target]["sha256"] for target in targets},
                      "evidence": {"kind": "metadata_assertion_not_source_reparsed", "original_requirement": edge["requirement"],
                                   "reason": edge["reason"], "guards": edge["guards"], "guard_state": edge["guardState"],
                                   "same_line_try_catch": edge["sameLineTryCatch"], "original_resolution": edge["resolution"]}})
    directives = []
    for directive in dependencies["overlayDirectives"]:
        sid = directive["sourceId"]
        if sid not in sources:
            raise PortError("Launcher/source identity mismatch")
        original = directive["originalSourceId"]
        if original is not None and (original not in sources or sources[original]["sha256"] != directive["originalSourceSha256"]):
            raise PortError("Launcher target/source hash mismatch")
        # A manifest copy directive does not prove a loader requirement or a fatality.
        directives.append({"source_id": sid, "source_sha256": sources[sid]["sha256"], "line": directive["line"],
                           "source": directive["source"], "target": directive["target"],
                           "requirement": "unknown", "fatality": "unknown",
                           "status": "source_reported_present" if directive["physicalSourceExists"] else "source_reported_absent",
                           "original_source_id": original, "original_source_sha256": directive["originalSourceSha256"],
                           "evidence": {"kind": "launcher_metadata_only", "original_requirement": directive["requirement"],
                                        "assessment": directive["fatalityAssessment"]}})
    return {"schema_version": 2, "baseline_commit": baseline_commit, "input_kind": "mechanics_metadata_only",
            "input_receipt": receipt, "entry_source_id": dependencies["mainSourceId"], "imports": edges,
            "launcher_directives": directives, "qualification": "static_metadata_dependency_review_only",
            "loader_baseline_comment": dependencies["loaderBaselineComment"],
            "launcher_profile_requirement": dependencies["launcherProfileRequirement"],
            "source_qualification": dependencies["baselineQualification"], "donor_code_executed": False,
            "limits": ["Classification evidence is the pinned metadata; original donor code is not present or reparsed.",
                       "Source hashes identify originals; only metadata member bytes were rehashed here.",
                       "Launcher source presence does not establish loading, fatality or runtime compatibility."]}
