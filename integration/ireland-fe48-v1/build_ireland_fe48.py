"""Derive a scratch-only Ireland FE48 overlay from the pinned DLVA emblem."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, ImageEnhance, ImageOps

ASSET_ROOT = Path("data/menu/symbols/fe_buttons_48")
DESCRIPTOR = Path("data/descr_sm_factions.txt")
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
DONOR_PATH = Path("data/loading_screen/symbols/symbol128_ireland.tga")
DONOR_SHA256 = "92ce95f0188cd3704646d231f64555b427640265ef5272175adba928b1535940"
DONOR_LENGTH = 52709
PREFIX = "symbol48_ireland"
SUFFIXES = ("", "_grey", "_roll", "_select")
NAMES = tuple(f"{PREFIX}{suffix}.tga" for suffix in SUFFIXES)
EXPECTED_SHA256 = (
    "a0ee33b50769415424c3f81308106760df97dd5d13e8a3fd5da4a9a517ed43c4",
    "dbced01d6b6b8b8ab99a24636b2345e29621a34b92b07d1cdf42ffaf9c376ea3",
    "ae1470c7bd7e9ca5eee3b00352a7611e982e04fb889a66b4bf3b1030accb03bf",
    "1bd6ffae0d1a92c7053aeab79c500b759a245d580e83ffa73f5d2760e8aed939",
)
HEADER = bytes.fromhex("0000020000000000000000003b003b002008")
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\x00"


def pinned_read(path, digest):
    body = path.read_bytes()
    if sha256(body).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {path}")
    return body


def check_receiver(root, descriptor_sha256, scene_sha256):
    """Check the exact readbacks and vacancy through the receiver's loose menu path."""
    descriptor = pinned_read(root / DESCRIPTOR, descriptor_sha256)
    scene = pinned_read(root / SCENE, scene_sha256)
    records = re.split(rb"(?m)^[ \t]*faction[ \t]+", descriptor)
    ireland = [block for block in records[1:]
               if re.match(rb"ireland(?=[\s,]|$)", block)]
    if len(ireland) != 1 or not re.search(
        rb"(?m)^[ \t]*loading_logo[ \t]+loading_screen/symbols/symbol128_ireland\.tga[ \t]*\r?$",
        ireland[0],
    ):
        raise ValueError("Ireland declaration or same-owner emblem link differs")
    playable = re.findall(rb"(?ms)^playable[ \t]*\r?\n(.*?)^end[ \t]*(?:\r?$)", scene)
    if (len(playable) != 1 or playable[0].split().count(b"ireland") != 1
            or len(re.findall(rb"(?m)^faction[ \t]+ireland[ \t]*,", scene)) != 1):
        raise ValueError("expected one declared playable Ireland in the Imperial scene")
    directory = root
    for component in ASSET_ROOT.parts:
        matches = [p for p in directory.iterdir() if p.name.casefold() == component.casefold()]
        if not matches:
            return
        if len(matches) != 1 or matches[0].is_symlink() or not matches[0].is_dir():
            raise ValueError(f"unsafe or ambiguous receiver directory: {component}")
        directory = matches[0]
    stems = {Path(name).stem for name in NAMES}
    conflicts = sorted(p.name for p in directory.iterdir() if p.stem.casefold() in stems)
    if conflicts:
        raise ValueError(f"destination selector states already present: {', '.join(conflicts)}")


def build(donor):
    body = pinned_read(donor, DONOR_SHA256)
    if len(body) != DONOR_LENGTH:
        raise ValueError("unexpected Ireland emblem length")
    with Image.open(BytesIO(body)) as source:
        if (source.format, source.mode, source.size) != ("TGA", "RGBA", (128, 128)):
            raise ValueError("unexpected Ireland emblem format")
        base = Image.new("RGBA", (59, 59))
        base.paste(source.resize((51, 51), Image.Resampling.LANCZOS), (4, 4))
    alpha = base.getchannel("A")
    rgb = base.convert("RGB")
    states = (
        rgb,
        ImageOps.grayscale(rgb).convert("RGB").point(lambda value: value * 68 // 100),
        ImageEnhance.Brightness(rgb).enhance(1.15),
        ImageEnhance.Color(ImageEnhance.Brightness(rgb).enhance(1.28)).enhance(1.12),
    )
    images = {}
    for name, state in zip(NAMES, states, strict=True):
        state.putalpha(alpha)
        # Bottom-left row order and straight BGRA, as in the verified Flanders overlay.
        pixels = state.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
        images[ASSET_ROOT / name] = HEADER + pixels + FOOTER
    if tuple(sha256(image).hexdigest() for image in images.values()) != EXPECTED_SHA256:
        raise ValueError("rendered images differ from the reviewed output pins")
    return images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--donor", required=True, type=Path)
    parser.add_argument("--output-new", required=True, type=Path)
    parser.add_argument("--receiver", required=True, type=Path)
    parser.add_argument("--descriptor-sha256", required=True)
    parser.add_argument("--scene-sha256", required=True)
    args = parser.parse_args()
    try:
        if args.output_new.resolve().is_relative_to(args.receiver.resolve()):
            raise ValueError("output must be outside the read-only receiver")
        check_receiver(args.receiver, args.descriptor_sha256, args.scene_sha256)
        images = build(args.donor)
        args.output_new.mkdir()
        (args.output_new / ASSET_ROOT).mkdir(parents=True)
        for path, body in images.items():
            with (args.output_new / path).open("xb") as file:
                file.write(body)
            print(f"{sha256(body).hexdigest()} {len(body)} {path.as_posix()}")
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Refused: {exc}\n")


if __name__ == "__main__":
    main()
