"""Build or reverse the reviewed nine-file quarterly and Ayyubid source projection."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re
import runpy
import stat
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
SELECTION = "SELECTION.json"
SELECTION_SHA = "41a776cad649e4146b003a7d410700d244d3b1972b2b98b0531364804af9a59b"
MANIFEST = "RELEASE-PROJECTION.json"
QUARTERLY = "integration/quarterly-spring-cadence-v1/export.py"
AYYUBID = "integration/ayyubids-fe48-release-v2/package_fe48.py"
FLAGS = {"cadence", "end_turn", "picker_v2", "jerusalem"}
A13_COMPOSITION_HEAD = "11e81c1e1e94a0bfbe1a2f85f900a195152ee3a3"
A13_MANIFEST = {"bytes": 11157, "sha256": "7f1bdeb38bacb5e135ec284f3b37b86c9703c91dd9e0d30aa316e9cc750fe9d8"}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()


def pin(body):
    return {"bytes": len(body), "sha256": sha256(body).hexdigest()}


def fields(pairs):
    value = dict(pairs)
    require(len(value) == len(pairs), "Duplicate JSON keys")
    return value


def read_json(raw):
    return json.loads(raw, object_pairs_hook=fields)


def ordinary_file(root, name):
    path = root / name
    info = path.lstat()
    require(path.resolve(strict=True) == path and stat.S_ISREG(info.st_mode)
            and not getattr(info, "st_file_attributes", 0) & 0x400,
            f"Unexpected link or provider file type: {name}")
    return path


def logical_path(value):
    path = PurePosixPath(value)
    require(value == path.as_posix() and value.startswith("data/") and not path.is_absolute()
            and ".." not in path.parts and "\\" not in value and ":" not in value,
            f"Invalid mod-relative path: {value}")
    return path


def disjoint(parts):
    paths = {}
    for group in parts:
        for name in group:
            path = logical_path(name)
            folded = name.casefold()
            require(folded not in paths
                    and all(parent.as_posix().casefold() not in paths for parent in path.parents)
                    and not any(previous.startswith(folded + "/") for previous in paths),
                    f"Overlapping runtime target: {name}")
            paths[folded] = name
    return set(paths.values())


def load_component(root, name):
    component = root / name
    sys.path.insert(0, str(component.parent))
    try:
        return runpy.run_path(str(component))
    finally:
        sys.path.pop(0)


def git_head(root, baseline):
    result = subprocess.run(
        ["git", "-C", str(root), "merge-base", "--is-ancestor", baseline, "HEAD"],
        capture_output=True,
    )
    require(result.returncode == 0, "Source checkout does not include the pinned Main baseline")
    return subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()


def runtime_projection(root, workspace, selection, head, *, receipt_head=None):
    expected_quarterly = selection["quarterly"]
    expected_ayyubid = selection["ayyubid_paths"]
    target_set = disjoint([expected_quarterly["mod_relative_files"], expected_ayyubid])
    require(len(target_set) == 9 and len(expected_ayyubid) == 4, "Expected five plus four targets")
    for name, expected in selection["selected_producers"].items():
        require(pin(ordinary_file(root, name).read_bytes()) == expected, f"Producer changed: {name}")

    quarter = load_component(root, QUARTERLY)
    styles = load_component(root, AYYUBID)
    bodies, originals, receipt = quarter["plan"](root, FLAGS)
    require(receipt == expected_quarterly, "Quarterly provider routes or pins differ")
    bodies = {path.as_posix(): raw for path, raw in bodies.items()}
    originals = {path.as_posix(): raw for path, raw in originals.items()}
    pins = expected_quarterly["mod_relative_files"]
    require(bodies.keys() == originals.keys() == pins.keys()
            and all(pin(bodies[name]) == row["after"] and pin(originals[name]) == row["before"]
                    for name, row in pins.items()), "Quarterly bodies or inverse differ")

    # FE48 sees a plain source export and its own attachment only.
    normal = workspace / "plain"
    quarter["canonical_export"](root, normal)
    spec = styles["declaration"]()
    require(spec["paths"] == expected_ayyubid, "Ayyubid declaration differs")
    styles["check_export_root"](normal)
    baseline = styles["snapshot"](normal)
    require(len(baseline["files"]) == 1237, "Wrong plain source inventory size")
    styles["verify_base"](normal, baseline, spec)
    source_receipt = styles["read_json"]((normal / styles["SOURCE_RECEIPT"]).read_bytes())
    require(source_receipt["source_git_head"] == head, "Plain source export head differs")
    styles["stage"](normal, spec)
    styles["verify_package"](normal, spec)
    overlays = {}
    for name, row in expected_ayyubid.items():
        require(row["staged_provider"] == "runtime-delta/" + name and row["before"] == "absent",
                f"Wrong FE48 provider route or preimage: {name}")
        overlays[name] = ordinary_file(normal, row["staged_provider"]).read_bytes()
        require(pin(overlays[name]) == styles["payload_pin"](row), f"Wrong FE48 body: {name}")
    styles["inverse"](normal, spec)
    require(styles["snapshot"](normal) == baseline, "FE48 inverse changed the plain export")

    all_bodies = {**bodies, **overlays}
    require(all_bodies.keys() == target_set, "Unexpected composed path scope")
    canonical = {
        **pins,
        **{name: {"provider": row["staged_provider"], "before": "absent", "after": pin(overlays[name])}
           for name, row in expected_ayyubid.items()},
    }
    # Only the generated source receipt depends on the producing Git head.
    # Derive the archived inventory in memory after verifying the actual export.
    if receipt_head is not None and receipt_head != head:
        source_receipt["source_git_head"] = receipt_head
        baseline["files"][styles["SOURCE_RECEIPT"]] = pin(encode(source_receipt))
    baseline_pin = pin(styles["canonical"](baseline))
    return all_bodies, originals, canonical, baseline_pin


def is_file_pin(row):
    return (isinstance(row, dict) and row.keys() == {"bytes", "sha256"}
            and type(row["bytes"]) is int and row["bytes"] > 0 and isinstance(row["sha256"], str)
            and re.fullmatch(r"[0-9a-f]{64}", row["sha256"]) is not None)


def observed_a13(selection, canonical):
    observation = selection["msi_a13_observation"]
    scene = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
    rows = observation["files"]
    require(observation["source_commit"] == selection["definitive_main"]
            and observation["run"] == "A13_COLD_PRODUCTION"
            and observation["readback_before_launch"] is True
            and re.fullmatch(r"[0-9a-f]{64}", observation["native_log_sha256"]) is not None,
            "Wrong A13 production identity")
    require(len(rows) == 9 and rows.keys() == canonical.keys(), "Wrong A13 readback scope")
    for name, row in rows.items():
        if name == scene:
            require(row.keys() == {"before", "after"} and is_file_pin(row["before"]),
                    "Missing exact A13 Imperial predecessor")
        else:
            require(row.keys() == {"after"} and row["after"] == selection["msi_prior_evidence"][name]["after"],
                    f"A13 readback differs from the supplied MSI pin: {name}")
        require(is_file_pin(row["after"]), f"Invalid A13 installed postimage: {name}")
    return {
        **observation,
        "installed_postimages_differ_from_canonical": sorted(
            name for name, row in rows.items() if row["after"] != canonical[name]["after"]
        ),
    }


def supplied_installed(path, expected_sha, selection, canonical):
    if path is None:
        require(expected_sha is None, "Installed receipt path is required with its digest")
        return None
    require(expected_sha is not None, "Supply the separately authorized installed receipt SHA-256")
    path = path.absolute()
    raw = ordinary_file(path.parent, path.name).read_bytes()
    require(pin(raw)["sha256"] == expected_sha, "Installed receipt digest differs")
    value = read_json(raw)
    require(value.keys() == {"schema", "source_commit", "files"}
            and value["schema"] == "dlva-quarterly-ayyubids-installed-readback/1"
            and value["source_commit"] == selection["definitive_main"]
            and value["files"].keys() == canonical.keys(), "Wrong installed receipt scope or source")
    for name, row in value["files"].items():
        require(row.keys() == {"before", "after"} and is_file_pin(row["after"])
                and (row["before"] == "absent" if canonical[name]["before"] == "absent"
                     else is_file_pin(row["before"])), f"Invalid installed before/after pins: {name}")
    return {
        "receipt": pin(raw), "files": value["files"],
        "differs_from_canonical": sorted(name for name, row in value["files"].items()
                                        if row != {key: canonical[name][key] for key in ("before", "after")}),
        "attestation": "Caller-supplied receipt. No installed bodies read or modified.",
    }


def package_files(payload, receipt):
    return {
        **{"runtime-delta/" + name: body for name, body in payload.items()},
        MANIFEST: encode(receipt),
    }


def verify_package(root, expected):
    directories = {parent.as_posix() for name in expected for parent in PurePosixPath(name).parents
                   if parent != PurePosixPath(".")}
    actual, actual_directories = set(), set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        info = path.lstat()
        require(not getattr(info, "st_file_attributes", 0) & 0x400, f"Unexpected reparse point: {name}")
        if stat.S_ISDIR(info.st_mode):
            actual_directories.add(name)
        else:
            actual.add(name)
    require(actual == expected.keys() and actual_directories == directories, "Sparse package file set differs")
    for name, body in expected.items():
        require(ordinary_file(root, name).read_bytes() == body, f"Sparse package differs: {name}")


def write_output(output, files):
    with tempfile.TemporaryDirectory(prefix=".quarterly-ayyubids-output-", dir=output.parent) as tmp:
        pending = Path(tmp)
        for name, body in files.items():
            path = pending / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(body)
        verify_package(pending, files)
        output.mkdir()
        for child in pending.iterdir():
            child.rename(output / child.name)
        verify_package(output, files)


def build(root, output, *, scratch_parent=None, reverse=None,
          installed_receipt=None, installed_sha=None, historical_a13_receipt=False):
    root, output = root.absolute(), output.absolute()
    require(root.resolve(strict=True) == root and root.is_dir(), "Source root must be unaliased")
    scratch_parent = output.parent if scratch_parent is None else scratch_parent.absolute()
    require(scratch_parent.resolve(strict=True) == scratch_parent and scratch_parent.is_dir()
            and not scratch_parent.is_relative_to(root), "Scratch parent must be outside source")
    inputs = [root]
    if reverse is not None:
        require(reverse.is_absolute() and reverse.resolve(strict=True) == reverse and reverse.is_dir()
                and not scratch_parent.is_relative_to(reverse), "Inverse input overlaps scratch or is aliased")
        inputs.append(reverse)
    require(output.resolve() == output and not output.exists()
            and all(not output.is_relative_to(item) and not item.is_relative_to(output) for item in inputs),
            "Output must be fresh and disjoint from every input")
    raw = (HERE / SELECTION).read_bytes()
    require(pin(raw)["sha256"] == SELECTION_SHA, "Reviewed selection differs")
    selection = read_json(raw)
    head = git_head(root, selection["definitive_main"])
    receipt_head = head
    if historical_a13_receipt:
        require(git_head(root, A13_COMPOSITION_HEAD) == head, "Source head changed during composition")
        require(installed_receipt is None and installed_sha is None,
                "Historical A13 receipt cannot include a new installed readback")
        receipt_head = A13_COMPOSITION_HEAD

    with tempfile.TemporaryDirectory(prefix="quarterly-ayyubids-source-", dir=scratch_parent) as work:
        payload, originals, canonical, normal = runtime_projection(
            root, Path(work), selection, head, receipt_head=receipt_head)
        supplied = supplied_installed(installed_receipt, installed_sha, selection, canonical)
        receipt = {
            "schema": "dlva-quarterly-ayyubids-sparse-projection/1",
            "id": selection["id"], "source_commit": receipt_head,
            "definitive_main": selection["definitive_main"],
            "plain_export_authorized": {"physical_files": 1237, "inventory": normal},
            "quarterly_options": selection["quarterly"]["options"],
            "profiles": {
                "canonical_source": canonical,
                "msi": {
                    "coordinator_reports_installed_together": selection["msi_reported_installed_together"],
                    "prior_evidence": selection["msi_prior_evidence"],
                    "prior_evidence_pins": selection["msi_prior_evidence_pins"],
                    "a13_production_observation": observed_a13(selection, canonical),
                    "installed_readback": supplied,
                },
            },
            "installs_or_activates_runtime": False,
        }
        files = package_files(payload, receipt)
        if historical_a13_receipt:
            require(pin(files[MANIFEST]) == A13_MANIFEST, "Archived A13 manifest pin differs")
        if reverse is not None:
            verify_package(reverse, files)
            restore = {name: {"require_current": canonical[name]["after"], "restore": canonical[name]["before"]}
                       for name in originals}
            remove = {name: {"require_current": row["after"], "restore": "absent"}
                      for name, row in canonical.items() if row["before"] == "absent"}
            files = {
                **{"restore/" + name: body for name, body in originals.items()},
                "INVERSE.json": encode({
                    "schema": "dlva-quarterly-ayyubids-sparse-inverse/1",
                    "id": selection["id"], "forward_manifest": pin(files[MANIFEST]),
                    "profile": "canonical_source", "restore": restore, "remove": remove,
                    "applies_to_live_install": False,
                }),
            }
        write_output(output, files)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    parser.add_argument("--scratch-parent", type=Path)
    parser.add_argument("--reverse-package", type=Path)
    parser.add_argument("--installed-receipt", type=Path)
    parser.add_argument("--installed-receipt-sha256")
    parser.add_argument("--historical-a13-receipt", action="store_true",
                        help="Reproduce the archived A13 receipt after verifying the current source")
    args = parser.parse_args(argv)
    try:
        build(args.root, args.output_new, scratch_parent=args.scratch_parent,
              reverse=args.reverse_package,
              installed_receipt=args.installed_receipt, installed_sha=args.installed_receipt_sha256,
              historical_a13_receipt=args.historical_a13_receipt)
    except (OSError, ValueError, KeyError, TypeError, subprocess.CalledProcessError) as error:
        parser.exit(2, f"REFUSED: {error}\n")
    print("Exact sparse review output verified")


if __name__ == "__main__":
    main()
