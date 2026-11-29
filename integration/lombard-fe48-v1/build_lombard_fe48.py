"""Derive a scratch-only Lombard League FE48 overlay from the pinned DLVA emblem."""

import argparse
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import re

from PIL import Image, ImageEnhance, ImageOps

ASSET_ROOT = Path("data/menu/symbols/fe_buttons_48")
DESCRIPTOR = Path("data/descr_sm_factions.txt")
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
DONOR_PATH = Path("data/loading_screen/symbols/symbol128_milan.tga")
DONOR_SHA256 = "55d40de4f90f2aa7601401cc7ff019d1501038153dbdd5f1b01cd9be4dd6a9fb"
DONOR_LENGTH = 53207
PREFIX = "symbol48_lombard_league"
SUFFIXES = ("", "_grey", "_roll", "_select")
NAMES = tuple(f"{PREFIX}{suffix}.tga" for suffix in SUFFIXES)
EXPECTED_SHA256 = (
    "b8513cce764c9e293bdad8c64cf1e0110847a55fbcb765efa3a5b4c1301878c8",
    "51b4d6a42f4cca0f5a57df89104f9f3ba003841520dd99c6ba5a0247525adf86",
    "4dfe6a1c16d905666e8dcf9fb7e91c2f3a13d9a8f978b19bd976f3c4d15adf62",
    "814a31b4cc43b0ba52036c47a63d3a584294e6882fc2ee92056bb6b405b8bb42",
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
    lombard = [block for block in records[1:]
               if re.match(rb"lombard_league(?=[\s,]|$)", block)]
    if len(lombard) != 1 or not re.search(
        rb"(?m)^[ \t]*loading_logo[ \t]+loading_screen/symbols/symbol128_milan\.tga[ \t]*\r?$",
        lombard[0],
    ):
        raise ValueError("Lombard League declaration or same-owner emblem link differs")
    playable = re.findall(rb"(?ms)^playable[ \t]*\r?\n(.*?)^end[ \t]*(?:\r?$)", scene)
    if (len(playable) != 1 or playable[0].split().count(b"lombard_league") != 1
            or len(re.findall(rb"(?m)^faction[ \t]+lombard_league[ \t]*,", scene)) != 1):
        raise ValueError("expected one declared playable Lombard League in the Imperial scene")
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
        raise ValueError("unexpected Milan emblem length")
    with Image.open(BytesIO(body)) as source:
        if (source.format, source.mode, source.size) != ("TGA", "RGBA", (128, 128)):
            raise ValueError("unexpected Milan emblem format")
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
