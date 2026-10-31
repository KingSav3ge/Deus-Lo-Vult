#!/usr/bin/env python3
"""Audit explicit native trait/trigger references without running game code.

Only literal trait tests, Affects targets, AntiTraits, localization properties,
and SettlementBuildingExists references are covered. This is not a native parser,
an activation decision, a culture/ownership audit, or a runtime test.
"""
import argparse
import hashlib
import json
import re
from pathlib import Path
from absorb_campaign_features import active_code, decode


def blocks(text):
    result = {"Trait": {}, "Trigger": {}}
    lines = text.splitlines(keepends=True)
    starts = []
    for i, line in enumerate(lines):
        m = re.fullmatch(r"(Trait|Trigger)\s+(\S+)", active_code(line))
        if m:
            starts.append((i, m[1], m[2]))
    for n, (i, kind, name) in enumerate(starts):
        if name in result[kind]:
            raise ValueError(f"Duplicate {kind}: {name}")
        raw = "".join(lines[i:starts[n+1][0] if n+1 < len(starts) else len(lines)])
        code = "\n".join(active_code(l) for l in raw.splitlines())
        result[kind][name] = {"line": i+1, "text": raw, "code": code,
                              "sha256": hashlib.sha256(raw.encode()).hexdigest()}
    return result


def audit(traits_text, localization_text, buildings_text, selection):
    if not isinstance(selection, dict):
        raise ValueError("Selection must be an object")
    for key in ("triggers", "traits"):
        values = selection.get(key)
        if not isinstance(values, list) or not all(isinstance(x, str) and re.fullmatch(r"[\w'-]+", x) for x in values):
            raise ValueError(f"{key} must be an explicit list of identifiers")
        if len(values) != len(set(values)):
            raise ValueError(f"Repeated {key} selector")
    if not selection["triggers"]:
        raise ValueError("At least one trigger is required")
    parsed = blocks(traits_text)
    missing = {"triggers": [], "traits": [], "localization": [], "building_levels": []}
    selected = {}
    names = set(selection["traits"])
    for name in selection["triggers"]:
        if name not in parsed["Trigger"]:
            missing["triggers"].append(name)
        else:
            selected[name] = parsed["Trigger"][name]
    code = "\n".join(v["code"] for v in selected.values())
    names.update(re.findall(r"\b(?:Trait|FatherTrait|SpouseTrait|FactionLeaderTrait|FactionHeirTrait|I_Trait|Affects)\s+([\w'-]+)", code))
    # Recursively retain literal AntiTraits definitions, without inferring aliases.
    todo = list(names)
    while todo:
        name = todo.pop()
        if name not in parsed["Trait"]:
            continue
        for line in parsed["Trait"][name]["code"].splitlines():
            anti_traits = re.fullmatch(r"AntiTraits[ \t]+(.+)", line)
            if anti_traits:
                for ref in re.split(r"[\s,]+", anti_traits[1].strip()):
                    if ref and ref not in names:
                        names.add(ref); todo.append(ref)
    missing["traits"] = sorted(names - parsed["Trait"].keys())
    trait_blocks = {k: parsed["Trait"][k] for k in sorted(names) if k in parsed["Trait"]}
    trait_code = "\n".join(v["code"] for v in trait_blocks.values())
    loc = sorted(set(re.findall(r"^(?:Description|EffectsDescription|Epithet|GainMessage|LoseMessage)\s+(\S+)", trait_code, re.M)))
    keys = set(re.findall(r"\{([^}\r\n]+)\}", localization_text))
    missing["localization"] = sorted(set(loc) - keys)
    building_refs = sorted(set(re.findall(r"\bSettlementBuildingExists\s+(?:[<>=]+\s+)?([\w+'-]+)", code)))
    levels = set()
    for line in buildings_text.splitlines():
        c = active_code(line)
        declaration = re.fullmatch(r"levels\s+(.+)", c)
        if declaration:
            levels.update(declaration[1].split())
    missing["building_levels"] = sorted(set(building_refs) - levels)
    return {"qualification": "literal_source_reference_closure_only",
            "source_reference_closure_verified": not any(missing.values()),
            "native_activation_allowed": False, "runtime_tested": False,
            "missing": missing,
            "selected_triggers": {k: {"line": v["line"], "sha256": v["sha256"]} for k, v in selected.items()},
            "trait_definitions": {k: {"line": v["line"], "sha256": v["sha256"]} for k, v in trait_blocks.items()},
            "localization_keys": loc, "building_levels": building_refs,
            "analysis_limits": ["Explicit selected trigger scope; no automatic feature membership or execution reachability.",
                "Literal reference vocabulary only; unknown statements and indirect producers are not resolved.",
                "No faction/culture eligibility, event order, chance, threshold, effect support, or asset/runtime proof."]}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("traits", "localization", "buildings", "selection", "output"):
        p.add_argument("--"+name, type=Path, required=True)
    a = p.parse_args()
    try:
        if a.output.exists() or a.output.resolve() in {getattr(a, n).resolve() for n in ("traits", "localization", "buildings", "selection")}:
            raise ValueError("Output must be a new file distinct from inputs")
        paths = {n: getattr(a, n) for n in ("traits", "localization", "buildings", "selection")}
        data = {n: path.read_bytes() for n, path in paths.items()}
        result = audit(*(decode(data[n])[0] for n in ("traits", "localization", "buildings")), json.loads(data["selection"].decode("utf-8-sig")))
        result["inputs"] = {n: {"bytes": len(b), "sha256": hashlib.sha256(b).hexdigest()} for n, b in data.items()}
        a.output.parent.mkdir(parents=True, exist_ok=True)
        with a.output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2); stream.write("\n")
    except (OSError, ValueError, TypeError) as e:
        p.exit(2, f"Trait audit rejected: {e}\n")
    return 0 if result["source_reference_closure_verified"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
