"""Opt in to the original Ayyubid FE48 family on a completed scratch export."""

import argparse
from hashlib import file_digest, sha256
import json
from pathlib import Path
import re
import stat

import crest

HERE = Path(__file__).resolve().parent
DECLARATION_SHA = "257ea1e3481a09c34cb8c75cd299ca0c9bb23040085c8305109ad6a4e96fb861"
SOURCE_RECEIPT = "SOURCE-EXPORT-RECEIPT.json"
OVERLAY_RECEIPT = "AYYUBIDS-FE48-RECEIPT.json"
CHECKPOINT = "dlva-authoring-source36-sync-20261113"
DELTA_DIRECTORY = Path("runtime-delta") / crest.FE48
FOLDERS = tuple(p for p in reversed(DELTA_DIRECTORY.parents) if p != Path(".")) + (DELTA_DIRECTORY,)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")


def pin(body):
    return {"bytes": len(body), "sha256": sha256(body).hexdigest()}


def fields(pairs):
    out = dict(pairs)
    require(len(out) == len(pairs), "Duplicate receipt keys")
    return out


def read_json(body):
    return json.loads(body, object_pairs_hook=fields)


def declaration():
    raw = (HERE / "RELEASE.json").read_bytes()
    require(sha256(raw).hexdigest() == DECLARATION_SHA, "Release declaration pin differs")
    spec = read_json(raw)
    require(sha256((HERE / "crest.py").read_bytes()).hexdigest() == spec["renderer"]["sha256"],
            "Approved B11 renderer source changed")
    return spec


def ordinary(path, directory):
    info = path.lstat()
    mode = stat.S_ISDIR if directory else stat.S_ISREG
    require(mode(info.st_mode) and not getattr(info, "st_file_attributes", 0) & 0x400,
            f"Unexpected link, reparse or file type: {path}")
    require(directory or info.st_nlink == 1, f"Additional hard links: {path}")
    return info


def locate(root, relative, directory=False):
    ordinary(root, directory=True)
    parts = Path(relative).parts
    for i, part in enumerate(parts):
        matches = [p for p in root.iterdir() if p.name.casefold() == part.casefold()]
        if not matches:
            return None
        require(len(matches) == 1 and matches[0].name == part, f"Ambiguous or alternate-case path: {part}")
        root = matches[0]
        ordinary(root, directory or i < len(parts) - 1)
    return root


def snapshot(root, excluded=()):
    ordinary(root, directory=True)
    files = {}
    dirs = []
    for path in root.rglob("*"):
        logical = path.relative_to(root).as_posix()
        directory = path.is_dir()
        info = ordinary(path, directory)
        if logical in excluded:
            continue
        if directory:
            dirs.append(logical)
        else:
            with path.open("rb") as f:
                files[logical] = {"bytes": info.st_size, "sha256": file_digest(f, "sha256").hexdigest()}
    return {"files": files, "dirs": sorted(dirs)}


def check_export_root(root):
    require(root.is_absolute(), "Use the absolute scratch export root")
    ordinary(root, directory=True)
    names = {p.name.casefold() for p in root.iterdir()}
    require(not names.intersection({"data", "saves", ".git"}) and
            not any(name.endswith((".exe", ".dll", ".com", ".scr", ".sav", ".save")) for name in names),
            "Refusing a checkout or runtime tree")


def verify_base(root, state, spec):
    p = locate(root, SOURCE_RECEIPT)
    require(p is not None, "Completed normal authoring export receipt is required")
    raw = p.read_bytes()
    receipt = read_json(raw)
    require(isinstance(receipt, dict), "Expected a sparse exporter receipt object")
    require(receipt["schema"] == "dlva-current-authoring-source-export/1" and
            receipt["checkpoint_id"] == CHECKPOINT and
            receipt["source_verification"] == "PASS_SELECTED_AUTHORING_SOURCE_ONLY" and
            receipt["full_mod_or_runtime"] is False and receipt["native_qualified"] is False,
            "Wrong or broadened source-only export receipt")
    contract = spec["export_contract"]
    inputs = receipt["files"]
    require(isinstance(inputs, dict), "Expected a receipt-listed source inventory")
    config = contract["dlva_cfg"]
    require(inputs.get("dlva.cfg") == config and state["files"].get("dlva.cfg") == config,
            "dlva.cfg is unlisted, altered or has the wrong spelling")
    require(len(inputs) == contract["source_entries"], "Wrong sparse export inventory size")
    head = receipt["source_git_head"]
    require(head is None or (isinstance(head, str) and re.fullmatch(r"[0-9a-f]{40}", head)),
            "Malformed informational source Git head")
    bound = {key: value for key, value in receipt.items() if key != "source_git_head"}
    require(sha256(canonical(bound)).hexdigest() == contract["receipt_sha256_without_git_head"],
            "Sparse exporter receipt differs from the reviewed content inventory")
    for name, expected in spec["selected_authoring"].items():
        require(inputs.get(name) == expected, f"Selected authoring witness changed: {name}")
    route = receipt["terrain_delta"]
    path = "runtime-delta/data/world/maps/base/map_ground_types.tga"
    require(route["staged_provider"] == path and path not in inputs, "Unexpected default terrain output")
    require(SOURCE_RECEIPT not in inputs and state["files"] == {
        **inputs, path: route["built_postimage"], SOURCE_RECEIPT: pin(raw)
    }, "Default export inventory or unrelated package bytes differ")
    return pin(raw)


def verify_family(root, spec, applied, prefix=""):
    relative = f"{prefix}{crest.FE48}"
    parent = locate(root, relative, directory=True)
    require(parent is not None or not applied, f"Missing FE48 directory: {relative}")
    entries = list(parent.iterdir()) if parent else []
    for name, row in spec["paths"].items():
        target = Path(name).name
        stem = target.removesuffix(".tga")
        formats = {stem + suffix for suffix in (".tga", ".dds", ".tga.dds")}
        candidates = [p for p in entries if p.name.casefold() in formats]
        if applied:
            require(len(candidates) == 1 and candidates[0].name == target, f"Missing or competing FE48 state: {target}")
            ordinary(candidates[0], directory=False)
            require(pin(candidates[0].read_bytes()) == payload_pin(row), f"Wrong FE48 bytes: {target}")
        else:
            require(not candidates, f"Occupied or competing FE48 state: {target}")


def payload_pin(row):
    return {key: row[key] for key in ("bytes", "sha256")}


def build_payload(spec):
    bodies = {crest.target(state): crest.render(state) for state in crest.STATES}
    require(bodies.keys() == spec["paths"].keys(), "Unexpected four-state path set")
    for name, body in bodies.items():
        row = spec["paths"][name]
        require(row["before"] == "absent" and row["staged_provider"] == f"runtime-delta/{name}" and
                pin(body) == payload_pin(row) and body.startswith(crest.HEADER) and body.endswith(crest.FOOTER),
                f"B11 generated output pin differs: {name}")
    return {spec["paths"][name]["staged_provider"]: body for name, body in bodies.items()}


def attachment_receipt(source_pin, baseline, created, spec):
    return canonical({
        "schema": "dlva-ayyubids-fe48-package-attachment/1",
        "source_receipt": source_pin,
        "base_inventory_sha256": sha256(canonical(baseline)).hexdigest(),
        "created_directories": created,
        "paths": spec["paths"],
        "native_evidence": spec["native_evidence"],
    })


def stage(root, spec):
    check_export_root(root)
    require(locate(root, OVERLAY_RECEIPT) is None, "Ayyubid package receipt already exists")
    verify_family(root, spec, applied=False, prefix="runtime-delta/")
    baseline = snapshot(root)
    source_pin = verify_base(root, baseline, spec)
    bodies = build_payload(spec)
    created = [p.as_posix() for p in FOLDERS if locate(root, p, directory=True) is None]
    for name in created:
        (root / name).mkdir()
    for name, body in bodies.items():
        with (root / name).open("xb") as stream:
            stream.write(body)
    with (root / OVERLAY_RECEIPT).open("xb") as stream:
        stream.write(attachment_receipt(source_pin, baseline, created, spec))
    verify_package(root, spec)


def verify_package(root, spec):
    check_export_root(root)
    p = locate(root, OVERLAY_RECEIPT)
    require(p is not None, "Missing Ayyubid attachment receipt")
    raw = p.read_bytes()
    receipt = read_json(raw)
    created = receipt["created_directories"]
    known = [p.as_posix() for p in FOLDERS]
    require(isinstance(created, list) and (not created or created == known[-len(created):]),
            "Unexpected inverse directory scope")
    verify_family(root, spec, applied=True, prefix="runtime-delta/")
    baseline = snapshot(root, {OVERLAY_RECEIPT, *created, *(row["staged_provider"] for row in spec["paths"].values())})
    source_pin = verify_base(root, baseline, spec)
    require(raw == attachment_receipt(source_pin, baseline, created, spec),
            "Source export, attachment scope or unrelated directory layout changed")
    return created, baseline


def inverse(root, spec):
    created, baseline = verify_package(root, spec)
    for row in spec["paths"].values():
        (root / row["staged_provider"]).unlink()
    (root / OVERLAY_RECEIPT).unlink()
    for name in reversed(created):
        (root / name).rmdir()
    require(snapshot(root) == baseline, "Inverse did not restore the exact original package")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    for mode in ("stage", "verify-package", "inverse"):
        sub.add_parser(mode).add_argument("--package-root", type=Path, required=True)
    runtime = sub.add_parser("verify-runtime")
    runtime.add_argument("--root", type=Path, required=True)
    runtime.add_argument("--expect", choices=("absent", "present"), required=True)
    args = parser.parse_args()
    try:
        spec = declaration()
        if args.mode == "verify-runtime":
            verify_family(args.root, spec, applied=args.expect == "present")
        else:
            {"stage": stage, "verify-package": verify_package, "inverse": inverse}[args.mode](args.package_root, spec)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Held: {exc}\n")
    print(f"{args.mode}: verified exact Ayyubid FE48 scope")


if __name__ == "__main__":
    main()
