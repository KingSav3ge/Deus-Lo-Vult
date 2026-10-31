#!/usr/bin/env python3
"""Trace literal Squirrel require references without executing donor code."""
import argparse
import collections
import json
from pathlib import Path, PurePosixPath
import re

from absorb_campaign_features import PortError, decode, digest, read_bundle, write_json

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
    parsed = list(tokens(text))
    found, dynamic = [], []
    for i, (kind, value, line) in enumerate(parsed):
        if kind != "identifier" or value != "require" or i + 1 >= len(parsed) or parsed[i+1][1] != "(":
            continue
        if i + 3 < len(parsed) and parsed[i+2][0] == "string" and parsed[i+3][1] == ")":
            found.append({"name": parsed[i+2][1], "line": line})
        else:
            dynamic.append({"line": line, "status": "dynamic_or_nonliteral_require_needs_review"})
    return found, dynamic


def graph(files, source_metadata, entry, baseline_commit, bundle_sha256):
    scripts = {source_metadata[sid]["source_relative_path"]: (sid, data)
               for sid, data in files.items() if source_metadata[sid]["source_relative_path"].endswith(".nut")}
    if len(scripts) != sum(meta["source_relative_path"].endswith(".nut") for meta in source_metadata.values()):
        raise PortError("Repeated Squirrel source path")
    if entry not in scripts:
        raise PortError("Entrypoint is absent from source bundle")
    queue, seen, modules = collections.deque([entry]), set(), []
    missing, ambiguous, dynamic = [], [], []
    while queue:
        path = queue.popleft()
        if path in seen:
            continue
        seen.add(path)
        sid, data = scripts[path]
        text, encoding = decode(data)
        imports, unresolved_dynamic = literal_imports(text)
        record = {"source_id": sid, "path": path, "sha256": digest(data), "encoding": encoding, "imports": []}
        dynamic.extend({"path": path, **item} for item in unresolved_dynamic)
        for item in imports:
            name = item["name"].replace("\\", "/")
            suffix = name if name.endswith(".nut") else name + ".nut"
            local = str(PurePosixPath(path).parent / suffix)
            exact = [local] if local in scripts else []
            candidates = exact or sorted(p for p in scripts if p == suffix or p.endswith("/" + suffix))
            reference = {**item, "candidate_paths": candidates,
                         "status": "unique_source_candidate" if len(candidates) == 1 else "missing" if not candidates else "ambiguous"}
            record["imports"].append(reference)
            if len(candidates) == 1:
                queue.append(candidates[0])
            elif candidates:
                ambiguous.append({"path": path, **reference})
            else:
                missing.append({"path": path, **reference})
        modules.append(record)
    return {"schema_version": 1, "baseline_commit": baseline_commit, "bundle_sha256": bundle_sha256,
            "entry": entry, "available_scripts": len(scripts), "reachable_source_candidates": len(seen),
            "modules": modules, "missing_literal_imports": missing, "ambiguous_literal_imports": ambiguous,
            "dynamic_requires": dynamic, "unreached_script_paths": sorted(set(scripts) - seen),
            "qualification": "static_literal_import_graph_only", "donor_code_executed": False,
            "limits": ["Conditional imports are potential dependencies, not observed activation.",
                       "Commented require calls and require text inside strings are excluded.",
                       "A unique bundled source candidate does not establish M2EX module search-path behavior.",
                       "Missing imports may be separate donor packages; no substitute is invented.",
                       "Event hooks, APIs, effects, data IDs and persistence require separate review before activation."]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--entry", required=True)
    parser.add_argument("--baseline-commit", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.exit(2, "Output must be a new file\n")
    bundle = json.loads(args.bundle.read_text(encoding="utf-8-sig"))
    result = graph(read_bundle(args.bundle), bundle["files"], args.entry, args.baseline_commit, digest(args.bundle.read_bytes()))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    write_json(args.output, result)
    print(json.dumps({key: result[key] if key not in ("missing_literal_imports", "ambiguous_literal_imports", "dynamic_requires") else len(result[key])
                      for key in ("available_scripts", "reachable_source_candidates", "missing_literal_imports", "ambiguous_literal_imports", "dynamic_requires", "donor_code_executed")}))
