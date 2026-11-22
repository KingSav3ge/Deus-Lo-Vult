"""Replay a reviewed settlement-card packet in a disposable Git source slice."""

import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


BASE = "574bb82235a4d7530088dac36e373f5694c9d03f"
TREE = "cef5ea1b699631c2dede73453739e33c8dd668ed"
PROFILE = "authoring/current-source36/"
DESCRIPTOR = PROFILE + "data/descr_cultures.txt"
BEFORE = {"bytes": 21842, "sha256": "63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84"}
AFTER = {"bytes": 21826, "sha256": "b7767b6ed8f1dd10f181f08e2aa4569e1aeb1ab76632487723c1b2ebf3fd7ae9"}
VALIDATION = "validation/assets-settlement-card-routes-v1/"
CARDS = {
    PROFILE + "data/ui/mesoamerican/cities/dlva_mesoamerican_large_town.tga":
        (16815, "209b4d5bf39fe257dc5c6804164dd5a6868ee0b6e7dbb5f0b7bb7cd2c03884ab"),
    PROFILE + "data/ui/middle_eastern/cities/dlva_middle_eastern_castle.tga":
        (14199, "29a76e60dfe5e0b697d809aa072703a2c4ad055aab1fb893d68d31c4f37bda30"),
}
HEADER = bytes.fromhex("00000a0000000000000000004c004c002008")


def pin(body):
    return {"bytes": len(body), "sha256": sha256(body).hexdigest()}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def patch_bytes(entry):
    body = "".join(entry["utf8_lines"]).encode("utf-8")
    require(pin(body) == {key: entry[key] for key in ("bytes", "sha256")}, "Patch pin mismatch")
    return body


def replay(repo, packet):
    def git(*argv):
        return subprocess.check_output(["git", "-C", str(repo), *argv])

    def show(path):
        return git("show", f"{BASE}:{path}")

    require(packet["base"] == {"commit": BASE, "tree": TREE}, "Packet base mismatch")
    require(git("rev-parse", f"{BASE}^{{tree}}").decode().strip() == TREE, "Base tree mismatch")
    tracked = git("ls-tree", "-r", "--name-only", BASE).decode().splitlines()
    require(not {path.casefold() for path in CARDS}.intersection(path.casefold() for path in tracked),
            "Authored destination already occupied")
    old_cards = [path for path in tracked if path.startswith(PROFILE + "data/ui/")
                 and "/cities/" in path and path.endswith(".tga")]
    require(len(old_cards) == 9, "Unexpected existing settlement-card set")
    validator_paths = {VALIDATION + "verify_cards.py", VALIDATION + "test_cards.py"}
    record = packet["descriptor"]
    require(record["path"] == DESCRIPTOR and record["changed_lines"] == [184, 404]
            and record["preserved_nativeindian_line"] == 469, "Descriptor route scope drift")
    require(record["before"] == BEFORE and record["after"] == AFTER, "Descriptor pin declaration drift")
    rules = packet["regression"]
    require(set(rules["files"]) == validator_paths, "Unexpected regression targets")
    original = {path: show(path) for path in [DESCRIPTOR, *sorted(validator_paths), *old_cards]}
    require(pin(original[DESCRIPTOR]) == record["before"], "Descriptor preimage mismatch")
    for path in validator_paths:
        require(pin(original[path]) == rules["files"][path]["before"], "Regression preimage drift")
    cards = {item["source_path"]: item for item in packet["cards"]}
    require(set(cards) == CARDS.keys() and len(packet["cards"]) == 2, "Authored target set mismatch")
    bodies = {}
    for path, (length, digest) in CARDS.items():
        item = cards[path]
        body = b64decode("".join(item["base64_chunks"]), validate=True)
        require(pin(body) == {"bytes": length, "sha256": digest}
                == {key: item[key] for key in ("bytes", "sha256")} and body[:18] == HEADER,
                f"Authored TGA mismatch: {path}")
        bodies[path] = body

    with TemporaryDirectory(prefix="dlva-growth-card-opt-in-") as tmp:
        root = Path(tmp)
        for path, body in original.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)

        def run_tests(expected_selectors, expected_cards):
            result = json.loads(subprocess.check_output(
                [sys.executable, "-B", str(root / VALIDATION / "verify_cards.py"),
                 "--source-root", str(root)]))
            require((result["verified_selectors"], result["verified_cards"], result["native_rendering"])
                    == (expected_selectors, expected_cards, "NOT_RUN"), "Unexpected route check result")
            subprocess.run([sys.executable, "-B", "-m", "unittest", "discover",
                            "-s", str(root / VALIDATION), "-p", "test_cards.py"],
                           cwd=root, check=True)
            return result

        def apply(entry, expected_paths):
            body = patch_bytes(entry)
            changed = {line[6:].decode("ascii").strip() for line in body.splitlines()
                       if line.startswith(b"+++ b/")}
            require(changed == expected_paths, "Unexpected patch targets")
            prefix = ["git", "apply", "--whitespace=nowarn"]
            subprocess.run([*prefix, "--check", "-"], cwd=root, input=body, check=True)
            subprocess.run([*prefix, "-"], cwd=root, input=body, check=True)

        before_result = run_tests(31, 9)
        apply(record["forward"], {DESCRIPTOR})
        current = (root / DESCRIPTOR).read_bytes()
        require(pin(current) == record["after"], "Descriptor postimage mismatch")
        lines = original[DESCRIPTOR].splitlines(keepends=True)
        result = current.splitlines(keepends=True)
        require([i for i, (left, right) in enumerate(zip(lines, result, strict=True), 1)
                 if left != right] == [184, 404] and lines[468] == result[468],
                "Descriptor changed outside the two keyed card rows")
        apply(rules["forward"], validator_paths)
        for path in validator_paths:
            require(pin((root / path).read_bytes()) == rules["files"][path]["after"],
                    "Regression postimage drift")
        for path, body in bodies.items():
            with (root / path).open("xb") as fd:
                fd.write(body)
        after_result = run_tests(33, 11)
        apply(rules["inverse"], validator_paths)
        apply(record["inverse"], {DESCRIPTOR})
        for path, body in bodies.items():
            target = root / path
            require(target.read_bytes() == body, f"Authored card changed before inverse: {path}")
            target.unlink()
        remaining = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
        require(remaining == set(original) and all((root / p).read_bytes() == b for p, b in original.items()),
                "Inverse failed to restore exact source slice")
    return {"before": before_result, "after": after_result, "inverse": "BYTE_EXACT",
            "selected_source_manifests_modified": False, "native_and_installed_checks": "NOT_RUN"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--packet", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.repo, json.loads(args.packet.read_bytes())), indent=2))
