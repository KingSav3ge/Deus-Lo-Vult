"""Check the synced DLVA settlement-card routes without starting the game."""

import argparse
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
import re


BASE_COMMIT = "4a09d73d0552e8aa9d9a30ae890748247baa4d33"
BASE_DESCRIPTOR_SHA = "63a4e3a1538b1a39d907a0952be3b0eb72ef383cc0690c840ea59f8cef922d84"
PROFILE = Path("authoring/current-source36")
DESCRIPTOR = "data/descr_cultures.txt"
TGA_HEADER = bytes.fromhex("00000a0000000000000000004c004c002008")
EUROPEAN = ("southern_european", "northern_european", "eastern_european", "greek")
LOWER_TIERS = {
    "village": ("village", "moot_and_bailey"),
    "town": ("town", "wooden_castle"),
    "large_town": ("large_town", "castle"),
}
IDENTIFIER = re.compile(r"[a-z][a-z_0-9]*")
CARD_PATH = re.compile(r"data/ui/[a-z0-9_]+/cities/[A-Za-z0-9_-]+\.tga")
EXPECTED_ROUTES = {
    (culture, tier): f"data/ui/southern_european/cities/graeco-roman_{art}.tga"
    for culture in EUROPEAN for art, tiers in LOWER_TIERS.items() for tier in tiers
}
EXPECTED_ROUTES.update({
    ("mesoamerican", "village"): "data/ui/mesoamerican/cities/dlva_maya_village.tga",
    ("middle_eastern", "village"): "data/ui/middle_eastern/cities/dlva_nile_village.tga",
    ("middle_eastern", "moot_and_bailey"): "data/ui/middle_eastern/cities/dlva_nile_village.tga",
    ("middle_eastern", "town"): "data/ui/middle_eastern/cities/dlva_middle_eastern_town.tga",
    ("middle_eastern", "large_town"): "data/ui/middle_eastern/cities/dlva_middle_eastern_large_town.tga",
    ("northern_european", "city"): "data/ui/northern_european/cities/dlva_northern_european_city.tga",
    ("southern_european", "city"): "data/ui/southern_european/cities/dlva_southern_european_city.tga",
})
AUTHORED_PATHS = frozenset(EXPECTED_ROUTES.values())


def parse_card_routes(raw):
    """Bind card declarations to their exact outer culture and inner tier."""
    blocks = set()
    routes = {}
    culture = tier = None
    depth = 0
    for number, line in enumerate(raw.decode("latin-1").splitlines(), 1):
        row = line.partition(";")[0].strip()
        if not row:
            continue
        fields = row.split()

        def invalid(detail):
            raise ValueError(f"descriptor line {number}: {detail}")

        if fields[0] == "culture":
            if depth or (culture is not None and culture not in blocks):
                invalid("previous culture block is incomplete")
            if len(fields) != 2 or not IDENTIFIER.fullmatch(fields[1]) or fields[1] in blocks:
                invalid("invalid or duplicate culture")
            culture = fields[1]
        elif row == "{":
            if depth == 0 and culture and culture not in blocks:
                blocks.add(culture)
            elif depth != 1 or tier is None:
                invalid("unexpected opening brace")
            depth += 1
        elif row == "}":
            if depth == 2 and (culture, tier) in routes:
                tier = None
            elif depth != 1 or tier is not None:
                invalid("unexpected closing brace or missing tier card")
            depth -= 1
        elif fields[0] == "card":
            selector = (culture, tier)
            if depth != 2 or len(fields) != 2 or not CARD_PATH.fullmatch(fields[1]) or selector in routes:
                invalid("invalid, out-of-block, or duplicate card")
            routes[selector] = fields[1]
        elif depth == 1:
            if len(fields) != 1 or tier is not None or not IDENTIFIER.fullmatch(fields[0]):
                invalid("expected a single tier selector and its opening brace")
            tier = fields[0]
            if (culture, tier) in routes:
                invalid("duplicate tier")
    if depth or tier is not None or (culture is not None and culture not in blocks):
        raise ValueError("incomplete descriptor block at EOF")
    return routes


def exact_file(root, relative):
    """Check path spelling component by component, also on case-insensitive filesystems."""
    current = root
    for part in PurePosixPath(relative).parts:
        try:
            current = next(entry for entry in current.iterdir() if entry.name == part)
        except (OSError, StopIteration) as error:
            raise ValueError(f"missing exact source path: {relative}") from error
        if current.is_symlink():
            raise ValueError(f"symlink in source path: {relative}")
    if not current.is_file():
        raise ValueError(f"not a source file: {relative}")
    return current


def verify(source_root):
    profile = source_root / PROFILE
    descriptor = exact_file(profile, DESCRIPTOR).read_bytes()
    routes = parse_card_routes(descriptor)
    for (culture, tier), expected in EXPECTED_ROUTES.items():
        actual = routes.get((culture, tier))
        if actual != expected:
            raise ValueError(f"{culture}/{tier}: expected {expected}; found {actual or 'no card'}")
    authored_lower = {path.casefold() for path in AUTHORED_PATHS}
    for (culture, tier), path in routes.items():
        if (culture, tier) not in EXPECTED_ROUTES and path.casefold() in authored_lower:
            raise ValueError(f"unreviewed consumer {culture}/{tier} claims authored card {path}")
    for path in sorted(AUTHORED_PATHS):
        with exact_file(profile, path).open("rb") as card:
            if card.read(18) != TGA_HEADER or not card.read(1):
                raise ValueError(f"{path}: expected a 76x76 32-bit type-10 bottom-left TGA with 8 alpha bits")
    descriptor_sha = sha256(descriptor).hexdigest()
    return {
        "baseline_commit": BASE_COMMIT,
        "descriptor_sha256": descriptor_sha,
        "matches_baseline_descriptor": descriptor_sha == BASE_DESCRIPTOR_SHA,
        "verified_selectors": len(EXPECTED_ROUTES),
        "verified_cards": len(AUTHORED_PATHS),
        "native_rendering": "NOT_RUN",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True, help="DLVA authoring checkout root")
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.source_root), indent=2))
    except (OSError, ValueError) as error:
        parser.exit(1, f"settlement-card regression: {error}\n")


if __name__ == "__main__":
    main()
