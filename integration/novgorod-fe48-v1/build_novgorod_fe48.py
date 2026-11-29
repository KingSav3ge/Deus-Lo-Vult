"""Verify the pinned DLVA Novgorod receiver and render four images to new scratch."""
import argparse
import hashlib
import re
import stat
import struct
from io import BytesIO
from pathlib import Path

import PIL
from PIL import Image, ImageEnhance, ImageOps

MOD = Path("mods/Deus_Lo_Vult_Ascendance_Beta_1180")
FE = Path("data/menu/symbols/fe_buttons_48")
ART = Path("data/loading_screen/symbols/symbol128_russia.tga")
BANNER = Path("data/models_strat/textures/#banner_symbol_russia.tga")
DESCRIPTOR = Path("data/descr_sm_factions.txt")
SCENE = Path("data/world/maps/campaign/imperial_campaign/descr_strat.txt")
CFG = Path("dlva.cfg")
ART_PIN = (51648, "a16298e4d2a185bbd3efddd40dfeb3d4d36ac8d726711b0cd9d78d129549588f")
DESCRIPTOR_PIN = (82470, "438c9523b3b3d6d3cb3a5a9eb27188bdb85db8bafdd8b6d815ccb69f5c3c1fa4")
SCENE_PIN = (536923, "43f6dc4cf0c5208ab979e20c8cfed722f3ad9b8cb5a6f0c4d6a8080e5cf6b6eb")
CFG_PIN = (288, "d961bb9e63abb4f41fb57714614a2ce5d53a2aee6710aaf24a2c620656a7cc71")
EXE_PIN = (49138776, "891b2436bd3b593c4f46fbb1eaa73b4f8d2130a198c550cb31172232dfc615c0")
HEADER = bytes.fromhex("0000020000000000000000003b003b002008")
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\x00"
STATES = ("", "_grey", "_roll", "_select")
OUTPUTS = dict(zip((FE / f"symbol48_novgorod{s}.tga" for s in STATES), (
    "c9687e362329eeb31909a482d6ea328b8a0212e7f30f26f4c59d84189397daf4",
    "e46fd3f63a2bf0f70dc94b7568037c9094b978039a7e166acd1eb2391dbd3e69",
    "cca6c26231f2ebb9a19af28453e0b451a9635f7bfb6ab8ab92572914ed27543d",
    "477b8f987e53681e9df46d386da1c077c6d4a016a08ba4908524f6db1028b670",
), strict=True))
CONTROL_PINS = {
    "byzantine_empire": (
        "837c1d58b30cd70fa626266f1f2f9d5a73eaeb1657f11134cd28f89eec6b2cbd",
        "f4054596b0130231cd66ad3ee3c5db03d7f8d3bfa0688b881a69f4be4ba85bea",
        "b2dca1d842372f981c74547801f0302aec0357e9da87dc3ea7c829b9eda0c7d0",
        "a57d5a1a71b18fab7d37d0cd4598a620194266693aebbcee3b5b5c46081cdd0b",
    ),
    "almohads": (
        "24cb29477d6bd35e552f9fe3ba81616e8cf317123d02675a15dc8661c2b45513",
        "1e732aceb8f3dfb37aec2e9d83b45242f66baf989b56d6d293efb0dd9e27ec07",
        "631b08a5a1ad299d3471b6d33d3bc089c51a6a1e9eb2b4df33e30a8c472143de",
        "3484c23bfb7df84ffe610010dfaab822aef47cb38d4b89bba044414a653703f3",
    ),
}
PACKS = {
    "data_0.pack": (1013426292, 958984, "dc82603578b82ccaa99ce0d42f48489ce3fef2421b8f87016f2959b49979215d"),
    "data_1.pack": (726802234, 390140, "23b66104cbd5d5ea26a4b2a2d93d440f4a3f085ee22be0c868db4d9172a6d9fb"),
    "data_2.pack": (908785574, 980852, "77cdb2839545507b09741725e1394000a7fdc8b3209b78c4bb6b9098f3cc89b9"),
    "data_3.pack": (886662535, 983136, "c74a92ee33ddc3e6eb16dca82909e3dd35f4bf3235d18607c042962eb7c17941"),
    "data_4.pack": (350412881, 554020, "32e1ac70fa79859961fcd05eda585fff596c419b1465301d8f1c3711bc247a80"),
    "localized.pack": (2193545, 3508, "d707dc178f6c6d7b857cda311c8699a46b3c11aaa3aadb8780b4d0027d304580"),
    "voices.pack": (29877310, 110432, "52ba067c548eeab153a31948212e12b6f12373cacff3a2ad8e83712ef3c952a7"),
}


def checked_path(root, relative, optional=False):
    current = root
    for part in relative.parts:
        matches = [p for p in current.iterdir() if p.name.casefold() == part.casefold()]
        if not matches and optional:
            return None
        if len(matches) != 1:
            raise ValueError(f"missing or ambiguous component: {current / part}")
        current = matches[0]
        facts = current.lstat()
        if (stat.S_ISLNK(facts.st_mode) or
                getattr(facts, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT):
            raise ValueError(f"reparse input: {current}")
    return current


def pin(body, expected, label):
    if (len(body), hashlib.sha256(body).hexdigest()) != expected:
        raise ValueError(f"byte pin disagrees: {label}")
    return body


def read(root, name, expected):
    path = checked_path(root, name)
    with path.open("rb") as stream:
        return pin(stream.read(expected[0] + 1), expected, name)


def target(name):
    return re.fullmatch(
        r"symbol48_novgorod(?:_grey|_roll|_select)?\.(?:tga|tga\.dds|dds)",
        name, re.I,
    ) is not None


def check_vacancy(root):
    directory = checked_path(root, FE, optional=True)
    if directory:
        for entry in directory.iterdir():
            if target(entry.name):
                raise ValueError(f"occupied selector provider: {entry}")


def check_binding(descriptor, scene):
    blocks = re.split(rb"(?m)^faction[ \t]+", descriptor)[1:]
    novgorod = [block for block in blocks if block.splitlines()[0].strip() == b"novgorod"]
    link = rb"(?m)^loading_logo[ \t]+loading_screen/symbols/symbol128_russia\.tga[ \t]*\r?$"
    if len(novgorod) != 1 or len(re.findall(link, novgorod[0])) != 1:
        raise ValueError("Novgorod loading emblem binding disagrees")
    playable = re.findall(rb"(?ms)^playable[ \t]*\r?\n(.*?)^end[ \t]*\r?$", scene)
    actors = re.findall(rb"(?m)^faction[ \t]+novgorod[ \t]*,", scene)
    if len(playable) != 1 or playable[0].split().count(b"novgorod") != 1 or len(actors) != 1:
        raise ValueError("expected one playable and placed Novgorod faction")


def pack_members(index):
    if index[:8] != b"PACK\x00\x00\x03\x00":
        raise ValueError("wrong pack signature")
    count, record_size, blocks = struct.unpack_from("<III", index, 8)
    if count < 1 or 20 + 4 * (count + blocks) + record_size != len(index):
        raise ValueError("wrong pack index span")
    offsets = (*struct.unpack_from(f"<{count}I", index, 20), record_size)
    if offsets[0] != 0:
        raise ValueError("wrong first pack record")
    records = index[20 + 4 * (count + blocks):]
    for begin, end in zip(offsets, offsets[1:]):
        if end - begin < 17 or begin % 4:
            raise ValueError("wrong pack record bounds")
        name, terminator, padding = records[begin + 16:end].partition(b"\x00")
        if not name or not terminator or len(padding) > 3:
            raise ValueError("wrong pack record name")
        size = struct.unpack_from("<I", records, begin + 8)[0]
        yield name.decode("latin-1").replace("\\", "/").casefold(), size


def check_members(members):
    control = {key: [] for key in (ART.as_posix(), *(
        (FE / f"symbol48_russia{suffix}.tga").as_posix() for suffix in STATES
    ))}
    for name, size in members:
        directory, _, base = name.rpartition("/")
        if directory == FE.as_posix() and target(base):
            raise ValueError(f"occupied packed selector provider: {name}")
        if name in control:
            control[name].append(size)
    if control.pop(ART.as_posix()) != [65580] or any(
        sizes != [13968] for sizes in control.values()
    ):
        raise ValueError("missing, duplicate, or changed legacy positive control")


def check_packs(game, mod):
    for relative in (Path("packs"), Path("data/packs")):
        path = checked_path(mod, relative, optional=True)
        if path and any(p.name.casefold().endswith(".pack") for p in path.iterdir()):
            raise ValueError(f"unreviewed mod packs: {path}")
    directory = checked_path(game, Path("packs"))
    if sorted(p.name for p in directory.iterdir() if p.suffix.casefold() == ".pack") != sorted(PACKS):
        raise ValueError("game pack inventory disagrees")
    members = []
    for name, (size, count, digest) in PACKS.items():
        pack = checked_path(directory, Path(name))
        if pack.stat().st_size != size:
            raise ValueError(f"pack length disagrees: {name}")
        with pack.open("rb") as stream:
            index = pin(stream.read(count), (count, digest), name)
        members.extend(pack_members(index))
    check_members(members)


def check_assets(game, mod):
    cfg = read(mod, CFG, CFG_PIN)
    if b"file_first = true" not in cfg:
        raise ValueError("expected file-first")
    exe = read(game, Path("M2EX.exe"), EXE_PIN)
    literal = b"data/menu/symbols/FE_buttons_48/symbol48_{}{}\x00"
    if exe[39756016:39756016 + len(literal)] != literal:
        raise ValueError("selector pattern differs")
    check_vacancy(game)
    check_vacancy(mod)
    check_packs(game, mod)
    for key, hashes in CONTROL_PINS.items():
        for suffix, digest in zip(STATES, hashes, strict=True):
            read(mod, FE / f"symbol48_{key}{suffix}.tga", (13968, digest))
    read(mod, BANNER, ART_PIN)
    return read(mod, ART, ART_PIN)


def check_receiver(game):
    mod = checked_path(game, MOD)
    check_binding(read(mod, DESCRIPTOR, DESCRIPTOR_PIN), read(mod, SCENE, SCENE_PIN))
    return check_assets(game, mod)


def create_images(body):
    pin(body, ART_PIN, ART)
    if PIL.__version__ != "13.0.0":
        raise ValueError("expected Pillow 13.0.0 for deterministic resizing")
    with Image.open(BytesIO(body)) as source:
        if (source.format, source.mode, source.size) != ("TGA", "RGBA", (128, 128)):
            raise ValueError("unexpected source emblem format")
        frame = Image.new("RGBA", (59, 59))
        frame.paste(source.resize((51, 51), Image.Resampling.LANCZOS), (4, 4))
    alpha = frame.getchannel("A")
    rgb = frame.convert("RGB")
    images = (rgb, ImageOps.grayscale(rgb).convert("RGB").point(lambda value: value * 68 // 100),
              ImageEnhance.Brightness(rgb).enhance(1.15),
              ImageEnhance.Color(ImageEnhance.Brightness(rgb).enhance(1.28)).enhance(1.12))
    result = {}
    for (name, digest), image in zip(OUTPUTS.items(), images, strict=True):
        image.putalpha(alpha)
        pixels = image.transpose(Image.Transpose.FLIP_TOP_BOTTOM).tobytes("raw", "BGRA")
        result[name] = pin(HEADER + pixels + FOOTER, (13968, digest), name)
    return result


def stage(game, output):
    game = game.resolve(strict=True)
    output = output.resolve()
    if output.is_relative_to(game):
        raise ValueError("output must be outside the game tree")
    if output.exists():
        raise ValueError("output already exists")
    images = create_images(check_receiver(game))
    output.mkdir()
    (output / FE).mkdir(parents=True)
    for path, body in images.items():
        with (output / path).open("xb") as stream:
            stream.write(body)
        print(f"{len(body)} {OUTPUTS[path]} {path.as_posix()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    args = parser.parse_args()
    try:
        stage(args.game_root, args.output_new)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Refused: {exc}\n")


if __name__ == "__main__":
    main()
