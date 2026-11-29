"""Reproduce the four Rum picker textures from the exact local DLVA emblem."""
import argparse
import hashlib
from io import BytesIO
from pathlib import Path

import PIL
from PIL import Image, ImageEnhance, ImageOps

FE = Path("data/menu/symbols/fe_buttons_48")
ART = Path("data/loading_screen/symbols/symbol128_turks.tga")
ART_PIN = (52370, "57a7beda882d3fa7c09337086881aead4010fb79ef96646218c4482a49ac2a87")
HEADER = bytes.fromhex("0000020000000000000000003b003b002008")
FOOTER = bytes(8) + b"TRUEVISION-XFILE.\x00"
STATES = ("", "_grey", "_roll", "_select")
OUTPUTS = dict(zip((FE / f"symbol48_rum{s}.tga" for s in STATES), (
    "d306872ee5fd2c7f812a30267450d865b48921c7dc5ac8ac8745a2b4c8cc1491",
    "8a6c7f539a0f4cd86287a65e3628bc829cee1cf2f2a0b3e25c086a0666ace98d",
    "904e3255cff7e5a7771a552e50126e49effd8cd3c12fc9894b31c44052cfeb9e",
    "fd6d0d256a012516de7d415ef1281be241aa3cb5691362b8e4a7730923d473b2",
), strict=True))
def pin(body, expected, label):
    if (len(body), hashlib.sha256(body).hexdigest()) != expected:
        raise ValueError(f"byte pin disagrees: {label}")
    return body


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



def stage(mod_root, output):
    mod_root = mod_root.resolve(strict=True)
    output = output.resolve()
    if output.is_relative_to(mod_root):
        raise ValueError("output must be outside the input mod tree")
    if output.exists():
        raise ValueError("output already exists")
    donor = (mod_root / ART).resolve(strict=True)
    if not donor.is_relative_to(mod_root):
        raise ValueError("local emblem resolves outside the input mod tree")
    images = create_images(donor.read_bytes())
    output.mkdir()
    (output / FE).mkdir(parents=True)
    for path, body in images.items():
        with (output / path).open("xb") as stream:
            stream.write(body)
        print(f"{len(body)} {OUTPUTS[path]} {path.as_posix()}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mod-root", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True)
    args = parser.parse_args()
    try:
        stage(args.mod_root, args.output_new)
    except (OSError, ValueError) as exc:
        parser.exit(2, f"Refused: {exc}\n")


if __name__ == "__main__":
    main()
