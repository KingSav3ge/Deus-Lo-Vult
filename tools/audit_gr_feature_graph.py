#!/usr/bin/env python3
"""Trace literal Squirrel require references without executing donor code."""
import argparse
import collections
import json
from pathlib import Path, PurePosixPath
import re

from absorb_campaign_features import PortError, decode, digest, read_bundle, write_json
from gr_dependency_requirements import annotate_imports, combine
from gr_mechanics_metadata import audit_metadata

IDENTIFIER = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")

def tokens(text):
    i, line = 0, 1
    while i < len(text):
        char = text[i]
        if char.isspace():
            line += char == "\n"
            i += 1
            continue
        if text.startswith("//", i):
            end = text.find("\n", i + 2)
            i = len(text) if end < 0 else end
            continue
        if text.startswith("/*", i):
            end = text.find("*/", i + 2)
            if end < 0:
                raise PortError(f"Unclosed Squirrel comment at line {line}")
            line += text[i:end+2].count("\n")
            i = end + 2
            continue
        start_line = line
        verbatim = text.startswith('@"', i)
        if verbatim or char in ('"', "'"):
            quote = '"' if verbatim else char
            i += 2 if verbatim else 1
            content = []
            while i < len(text):
                if verbatim and text.startswith('""', i):
                    content.append('"')
                    i += 2
                elif text[i] == quote:
                    i += 1
                    break
                elif not verbatim and text[i] == "\\":
                    if i + 1 >= len(text):
                        raise PortError("Unclosed Squirrel escape")
                    content.append(text[i+1])
                    line += text[i+1] == "\n"
                    i += 2
                else:
                    content.append(text[i])
                    line += text[i] == "\n"
                    i += 1
            else:
                raise PortError(f"Unclosed Squirrel string at line {start_line}")
            yield ("string", "".join(content), start_line)
            continue
        match = IDENTIFIER.match(text, i)
        if match:
            value = match[0]
            yield ("identifier", value, line)
            i += len(value)
        else:
            yield ("symbol", char, line)
            i += 1


def literal_imports(text):
    return annotate_imports(list(tokens(text)))


def assess(result):
    """A static pass covers known required imports, never runtime qualification."""
    imports = result.get("imports", [])
    result["missing_literal_imports"] = [edge for edge in imports if edge["status"] == "missing"]
    result["ambiguous_literal_imports"] = [edge for edge in imports if edge["status"] == "ambiguous"]
    result["required_dependency_failures"] = [edge for edge in imports
        if "required" in edge["effective_requirements"] and edge["status"] in ("missing", "ambiguous")]
    result["external_runtime_imports"] = [edge for edge in imports if edge["status"] == "external_runtime_untested"]
    result["unknown_requirement_imports"] = [edge for edge in imports if "unknown" in edge["effective_requirements"]]
    result["requirement_counts"] = dict(sorted(collections.Counter(edge["requirement"] for edge in imports).items()))
    result["static_validation"] = "failed_required_dependencies" if result["required_dependency_failures"] else "passed_known_required_dependencies"
    result["runtime_api_compatibility"] = "untested"
    result["runtime_tested"] = False
    result["dependency_closure_verified"] = False
    result["analysis_limits"] = {
        "grammar": "bounded_lexical_walk_not_a_full_compiler",
        "alias_and_binding_resolution": "not_performed",
        "member_loader_resolution": "not_performed",
        "constant_folding": "not_performed",
        "function_invocation_analysis": "not_performed",
    }
    return result


def graph(files, source_metadata, entry, baseline_commit, bundle_sha256):
    scripts = {source_metadata[sid]["source_relative_path"]: (sid, data)
               for sid, data in files.items() if source_metadata[sid]["source_relative_path"].endswith(".nut")}
    if len(scripts) != sum(meta["source_relative_path"].endswith(".nut") for meta in source_metadata.values()):
        raise PortError("Repeated Squirrel source path")
    if entry not in scripts:
        raise PortError("Entrypoint is absent from source bundle")
    queue, visited, modules = collections.deque([(entry, "required")]), set(), {}
    dynamic = []
    while queue:
        path, inherited = queue.popleft()
        if (path, inherited) in visited:
            continue
        visited.add((path, inherited))
        if path not in modules:
            sid, data = scripts[path]
            text, encoding = decode(data)
            imports, unresolved_dynamic = literal_imports(text)
            record = {"source_id": sid, "path": path, "sha256": digest(data), "encoding": encoding,
                      "activation_states": [], "imports": []}
            dynamic.extend({"path": path, **item} for item in unresolved_dynamic)
            for item in imports:
                name = item["name"].replace("\\", "/")
                suffix = name if name.endswith(".nut") else name + ".nut"
                local = str(PurePosixPath(path).parent / suffix)
                exact = [local] if local in scripts else []
                candidates = exact or sorted(p for p in scripts if p == suffix or p.endswith("/" + suffix))
                external = not candidates and name.startswith("game.")
                reference = {**item, "path": path, "source_id": sid, "source_sha256": digest(data),
                             "candidate_paths": candidates, "effective_requirements": [],
                             "status": "external_runtime_untested" if external else "unique_source_candidate" if len(candidates) == 1 else "missing" if not candidates else "ambiguous"}
                record["imports"].append(reference)
            modules[path] = record
        record = modules[path]
        record["activation_states"] = sorted(set(record["activation_states"]) | {inherited})
        for reference in record["imports"]:
            effective = combine(inherited, reference["requirement"])
            reference["effective_requirements"] = sorted(set(reference["effective_requirements"]) | {effective})
            candidates = reference["candidate_paths"]
            if len(candidates) == 1 and effective != "disabled":
                queue.append((candidates[0], effective))
    result = {"schema_version": 2, "baseline_commit": baseline_commit, "bundle_sha256": bundle_sha256,
            "input_kind": "verified_source_bundle", "source_bytes_verified_here": True,
            "entry": entry, "available_scripts": len(scripts), "reachable_source_candidates": len(modules),
            "modules": list(modules.values()), "imports": [edge for record in modules.values() for edge in record["imports"]],
            "dynamic_requires": dynamic, "unreached_script_paths": sorted(set(scripts) - set(modules)),
            "qualification": "static_literal_import_graph_only", "donor_code_executed": False,
            "limits": ["Only top-level uncaught calls and literal true/false guards establish required/disabled states.",
                       "Flags, function bodies and unmodelled control flow retain conditional/unknown states.",
                       "A catch without a lexical throw preserves optional fallback; handler behavior is untested.",
                       "Conditional imports are potential dependencies, not observed activation.",
                       "Commented require calls and require text inside strings are excluded.",
                       "A unique bundled source candidate does not establish M2EX module search-path behavior.",
                       "Missing imports may be separate donor packages; no substitute is invented.",
                       "Event hooks, APIs, effects, data IDs and persistence require separate review before activation."]}
    return assess(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--bundle", type=Path, help="Exact dlva-feature-source-bundle/1 JSON with compressed source bytes")
    inputs.add_argument("--mechanics-index", type=Path, help="Extracted metadata-only handoff directory with FILE-MANIFEST.json")
    parser.add_argument("--entry", help="Required source path for --bundle; metadata mode uses its pinned mainSourceId")
    parser.add_argument("--baseline-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.exit(2, "Output must be a new file\n")
    try:
        if args.bundle:
            if not args.entry:
                raise PortError("--bundle requires --entry")
            files = read_bundle(args.bundle)
            bundle = json.loads(args.bundle.read_text(encoding="utf-8-sig"))
            result = graph(files, bundle["files"], args.entry, args.baseline_commit, digest(args.bundle.read_bytes()))
        else:
            if args.entry:
                raise PortError("--entry applies only to source-bundle mode")
            result = assess(audit_metadata(args.mechanics_index, args.baseline_commit))
    except (PortError, OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Dependency audit rejected: {exc}\n")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, result)
    print(json.dumps({"input_kind": result["input_kind"], "static_validation": result["static_validation"],
                      "required_dependency_failures": len(result["required_dependency_failures"]),
                      "requirement_counts": result["requirement_counts"],
                      "runtime_api_compatibility": result["runtime_api_compatibility"], "donor_code_executed": False}))
    return 1 if result["required_dependency_failures"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
