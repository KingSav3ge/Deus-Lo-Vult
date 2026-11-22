"""Replay the installed original card in a disposable, pinned Git source slice."""

import argparse
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory


BASE = {
    "commit": "5026cd5424a5c890302f115946e439075a40159d",
    "tree": "c68b81f336f0c3b5230fa925f5ed95c7ab201c1b",
}
PROFILE = "authoring/current-source36/"
SELECTOR = ("northern_european", "moot_and_bailey")
OLD_CARD = "data/ui/southern_european/cities/graeco-roman_village.tga"
NEW_CARD = "data/ui/northern_european/cities/dlva_northern_european_motte_and_bailey.tga"
DESCRIPTOR = {
    "path": PROFILE + "data/descr_cultures.txt",
    "selector": list(SELECTOR),
    "line": 99,
    "unchanged_normal_context": (
        "\tnormal\t\t\t\tdata/models_strat/residences/northern_european_wooden_castle.CAS,"
        "\t\tsettlement_eastern_level_1\r\n"
    ),
    "before_row": f"\tcard\t\t\t\t{OLD_CARD}\r\n",
    "after_row": f"\tcard\t\t\t\t{NEW_CARD}\r\n",
    "before": {"bytes": 21842, "sha256": "63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84"},
    "after": {"bytes": 21861, "sha256": "f7aeece9f41d5fb8ac3f310fd8c3b8cd9265134ad6285ec17c33e5a37d40222e"},
}
CARD_PIN = {"bytes": 12067, "sha256": "14b850b128c02c8accbd38ac6af298cad65cded81664ac0c480225a3710f83c2"}
HEADER = bytes.fromhex("00000a0000000000000000004c004c002008")
VALIDATOR = "validation/assets-settlement-card-routes-v1/verify_cards.py"


def pin(body):
    return {"bytes": len(body), "sha256": sha256(body).hexdigest()}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def splice(descriptor, *, inverse=False):
    source, target = (("after", "before") if inverse else ("before", "after"))
    require(pin(descriptor) == DESCRIPTOR[source], f"Descriptor {source} hash mismatch")
    rows = descriptor.splitlines(keepends=True)
    index = DESCRIPTOR["line"] - 1
    require(rows[index - 1] == DESCRIPTOR["unchanged_normal_context"].encode("ascii")
            and rows[index] == DESCRIPTOR[f"{source}_row"].encode("ascii"),
            "Descriptor tier row or CAS context mismatch")
    rows[index] = DESCRIPTOR[f"{target}_row"].encode("ascii")
    result = b"".join(rows)
    require(pin(result) == DESCRIPTOR[target], f"Descriptor {target} hash mismatch after splice")
    return result


def checked_artwork(packet):
    require(packet["base"] == BASE, "Packet base mismatch")
    require(packet["descriptor"] == DESCRIPTOR, "Packet descriptor scope or pins mismatch")
    card = packet["card"]
    require(card["source_path"] == PROFILE + NEW_CARD and card["runtime_path"] == NEW_CARD,
            "Unexpected artwork destination")
    body = b64decode("".join(card["base64_lines"]), validate=True)
    require(pin(body) == card["pin"] == CARD_PIN and body[:18] == HEADER
            and card["header_hex"] == HEADER.hex(), "Original TGA pin or header mismatch")
    return body


def replay(repo, packet):
    def git(*args):
        return subprocess.check_output(["git", "-C", str(repo), *args])

    def show(path):
        return git("show", f"{BASE['commit']}:{path}")

    artwork = checked_artwork(packet)
    require(git("rev-parse", f"{BASE['commit']}^{{tree}}").decode().strip() == BASE["tree"],
            "Base tree mismatch")
    tracked = git("ls-tree", "-rz", "--name-only", BASE["commit"], PROFILE + "data/ui").decode().split("\0")
    destination = PROFILE + NEW_CARD
    require(destination.casefold() not in {path.casefold() for path in tracked},
            "Artwork destination already occupied on the pinned base")
    old_cards = [path for path in tracked if "/cities/" in path and path.endswith(".tga")]
    require(len(old_cards) == 9, "Unexpected baseline card set")
    descriptor = DESCRIPTOR["path"]
    original = {path: show(path) for path in [descriptor, VALIDATOR, *old_cards]}
    postimage = splice(original[descriptor])

    with TemporaryDirectory(prefix="dlva-northern-motte-opt-in-") as temporary:
        root = Path(temporary)
        for path, body in original.items():
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(body)

        checks = runpy.run_path(str(root / VALIDATOR))
        before = checks["verify"](root)
        require((before["verified_selectors"], before["verified_cards"]) == (31, 9),
                "Unexpected baseline validator coverage")
        parse = checks["parse_card_routes"]
        expected_routes = parse(original[descriptor])
        require(expected_routes.get(SELECTOR) == OLD_CARD, "Original motte-and-bailey route mismatch")
        expected_routes[SELECTOR] = NEW_CARD

        descriptor_path = root / descriptor
        descriptor_path.write_bytes(postimage)
        card_path = root / destination
        with card_path.open("xb") as stream:
            stream.write(artwork)
        require(parse(descriptor_path.read_bytes()) == expected_routes, "Another selector changed")
        actual_card = checks["exact_file"](root / PROFILE, NEW_CARD).read_bytes()
        require(pin(actual_card) == CARD_PIN, "Staged artwork readback mismatch")
        require(all((root / path).read_bytes() == original[path] for path in [VALIDATOR, *old_cards]),
                "Existing cards or validator changed")

        descriptor_path.write_bytes(splice(descriptor_path.read_bytes(), inverse=True))
        require(pin(card_path.read_bytes()) == CARD_PIN, "Artwork changed before inverse")
        card_path.unlink()
        remaining = {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}
        require(remaining == set(original) and all((root / path).read_bytes() == body
                                                  for path, body in original.items()),
                "Inverse did not restore the exact source slice")
    return {
        "base": BASE,
        "baseline_verified_selectors": 31,
        "baseline_cards": 9,
        "postimage_descriptor_selectors_compared": len(expected_routes),
        "replayed_card_files": 10,
        "changed_selector": list(SELECTOR),
        "descriptor_after": DESCRIPTOR["after"],
        "new_card": CARD_PIN,
        "inverse": "BYTE_EXACT",
        "native_and_installed_checks": "NOT_RUN",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--packet", required=True, type=Path)
    args = parser.parse_args()
    print(json.dumps(replay(args.repo.resolve(), json.loads(args.packet.read_bytes())), indent=2))
