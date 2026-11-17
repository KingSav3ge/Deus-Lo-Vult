"""Read-only, exact-readset Factions admission for the two-table Wasteland delta."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
OLD_MAP = "references/alpha06/ALPHA05-PROVIDER-TARGETS.json"
NEW_MAP = "reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"
COMPONENT = "references/alpha06/WASTELAND-DISTINCT-PROVIDERS-V2.json"
OWNER = "config/1180-reserved-native-current-owner-v2.json"
ASSEMBLY = "integration/alpha09-alpha10-candidate-v1/CONTRACT.json"
SELECTOR = "validation/selectable-factions-source70-v1/contract.json"
SCENE = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
DESCRIPTOR = "data/descr_sm_factions.txt"
ATOM = bytes.fromhex("7b00570061007300740065006c0061006e0064007d00570061007300740065006c0061006e0064000a00")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def checked(raw, expected, role):
    require(pin(raw) == expected, "PIN: " + role)
    return raw


def indexed(rows):
    result = {}
    for row in rows:
        path = row["runtime_target_path"]
        require(path not in result, "DUPLICATE_PROVIDER: " + path)
        result[path] = row
    return result


def provider_scope(old, new, component, expected):
    a, b = indexed(old["targets"]), indexed(new["targets"])
    wanted = {r["runtime_target"]: r for r in expected}
    require(len(a) == 38 and len(b) == 40, "PROVIDER_COUNTS")
    require(set(b) == set(a) | set(wanted) and not set(a) & set(wanted), "WIDENED_SCOPE")
    require(all(b[k] == v for k, v in a.items()), "RETAINED_PROVIDER_CHANGED")
    require(component["targets"] == expected, "COMPONENT_TARGETS")
    require(component["append"] == {"bytes": 42, "sha256": pin(ATOM)["sha256"], "hex": ATOM.hex()}, "APPEND_ATOM")
    for key, row in wanted.items():
        require(b[key]["after"] == row["after"] and b[key]["before_minimum"] == row["before"], "TEXT_PROVIDER_PIN")
        require(b[key]["canonical_authoring_path"] == "authoring/current-source36/" + key, "TEXT_PROVIDER_ROLE")
    return b


def append_pair(before, after, row):
    checked(before, row["before"], row["runtime_target"] + ":before")
    checked(after, row["after"], row["runtime_target"] + ":after")
    require(after == before + ATOM, "EXACT_OWN_PREFIX_APPEND")
    require(after[:-len(ATOM)] == before and after[-len(ATOM):] == ATOM, "EXACT_INVERSE")


def england(scene, expected):
    sections = list(re.finditer(rb"^faction[ \t]+([a-z][a-z0-9_]*)[, \t]", scene, re.M))
    indices = [i for i, m in enumerate(sections) if m[1] == b"england"]
    require(len(indices) == 1, "ENGLAND_SECTION")
    i = indices[0]
    body = scene[sections[i].start():sections[i + 1].start() if i + 1 < len(sections) else len(scene)]
    checked(body, expected["section"], "England complete section")
    headers = re.findall(rb"^character[ \t]+[^\r\n]+", body, re.M)
    leaders = [h.decode("ascii") for h in headers if "leader" in [p.strip() for p in h.decode("ascii").split(",")]]
    counts = {"actors": len(headers), "unit_records": len(re.findall(rb"^unit[ \t]", body, re.M)),
              "explicit_heirs": sum("heir" in [p.strip() for p in h.decode("ascii").split(",")] for h in headers),
              "offmap_family_records": len(re.findall(rb"^character_record[ \t]", body, re.M)),
              "relative_records": len(re.findall(rb"^relative[ \t]", body, re.M))}
    require(all(counts[k] == expected[k] for k in counts), "ENGLAND_RECORD_COUNTS")
    require(leaders == [expected["leader_header"]], "ENGLAND_LEADER")
    return counts


def reserved(owner, selector, expected):
    rows = owner["ordered_public_to_engine"]
    require(len(rows) == 93 and len({r["public"] for r in rows}) == 93 and len({r["engine"] for r in rows}) == 93, "IDENTITY_BIJECTION")
    require([r for r in rows if r["public"] != r["engine"]] == [{"engine": expected["engine"], "public": expected["public"]}], "RESERVED_MAPPING")
    require([r["engine"] for r in rows] == selector["expected_native_declarations"], "DECLARATION_MAP_ORDER")
    require(owner["source_epoch"] == selector["source_epoch"] and owner["public_faction_epoch"] == selector["public_faction_epoch"], "IDENTITY_EPOCH")


def captions(raw, caption):
    text = raw.decode("utf-16")
    for key in ("SLAVE", "ST_SLAVE"):
        matches = re.findall(r"^\{" + key + r"\}([^\r\n]*)", text, re.M)
        require([v.strip() for v in matches] == [caption], "PUBLIC_CAPTION: " + key)


def audit(source_root, before_root, contract_path=HERE / "contract.json"):
    """Read exact selected source and the two independently pinned preimages only."""
    c = json.loads(Path(contract_path).read_bytes())
    require(c["schema"] == "dlva-alpha10-factions-wasteland-scope/1", "CONTRACT_SCHEMA")
    require(bytes.fromhex(c["append_hex"]) == ATOM, "CONTRACT_ATOM")
    source_root, before_root = Path(source_root), Path(before_root)
    readset = {}

    def read(path, expected, root=source_root):
        raw = checked((root / path).read_bytes(), expected, path)
        readset[str(root / path)] = pin(raw)
        return raw

    raw = {p: read(p, v) for p, v in c["metadata"].items()}
    meta = {p: json.loads(v) for p, v in raw.items() if p.endswith(".json")}
    require(meta[ASSEMBLY]["runtime_scope"] == c["runtime_scope"] and meta[ASSEMBLY]["selected_native_epoch"] == c["selected_native_epoch"], "RUNTIME_SCOPE")
    routes = provider_scope(meta[OLD_MAP], meta[NEW_MAP], meta[COMPONENT], c["allowed_runtime_delta"])
    protected = {p: read(routes[p]["canonical_authoring_path"], v) for p, v in c["protected"].items()}
    for row in c["allowed_runtime_delta"]:
        p = row["runtime_target"]
        before = read(p, row["before"], before_root)
        after = read(routes[p]["canonical_authoring_path"], row["after"])
        append_pair(before, after, row)
    spec = importlib.util.spec_from_file_location("retained_alpha06_selector", source_root / "tools/verify_selectable_factions.py")
    api = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(api)
    selected = api.validate(protected[DESCRIPTOR], protected[SCENE], raw[SELECTOR])
    reserved(meta[OWNER], meta[SELECTOR], c["reserved"])
    england_counts = england(protected[SCENE], c["england"])
    for path in ("data/text/expanded.txt", "data/text/english/expanded.txt"):
        captions(protected[path], c["reserved"]["caption"])
    require(all(pin(Path(p).read_bytes()) == v for p, v in readset.items()), "INPUT_CHANGED_DURING_AUDIT")
    return {"status": "FACTIONS_SCOPE_UNCHANGED_SOURCE_ONLY", "review_base": c["review_base"],
            "selected_native_epoch": c["selected_native_epoch"], "selector_result": selected,
            "england": england_counts, "retained_provider_rows": 38, "changed_text_targets": 2,
            "net_bytes": 84, "reserved": c["reserved"], "source_caption_checked": True,
            "native_stages": "ALL_NOT_RUN", "physical_runtime_readback": "NOT_RUN",
            "receiving_git_head_checked": False, "whole_root_admission": False,
            "inputs": readset, "limits": c["limits"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--before-root", required=True, type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(args.source_root, args.before_root), indent=2))
    except (ValueError, KeyError, OSError, UnicodeError) as exc:
        parser.exit(2, str(exc) + "\n")


if __name__ == "__main__":
    main()
