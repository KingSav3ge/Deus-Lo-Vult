"""Build a read-only rehearsal body from a verified per-location receipt."""
from hashlib import sha256
import json
from pathlib import Path
import re

STOCK = "b5b31dc3ba109f476ea2ecfa43601c6d1f2ed1e1ed0361f2499595c32d0c4535"
STOCK_BYTES = 3428
RECORD = re.compile(
    rb"(?m)^custom_location[ \t]+(?P<label>[^\r\n]+?)\r?\n\{\r?\n"
    rb"[ \t]+location[ \t]+(?P<coords>-?\d+[ \t]+-?\d+)"
)
SAFE_LABEL = re.compile(r"[A-Za-z ]+")
SAFE_TOKEN = re.compile(r"[a-z_]+")
SAFE_IMAGE = re.compile(r"data/menu/battlefield_pics/[a-z_]+\.tga")


def coordinate(catalog, result, label):
    row = result["rows"][label]
    if row["status"] != "PASS_SOURCE_SCREEN":
        raise ValueError(f"held location: {label}")
    for name, expected in catalog["inputs"].items():
        if result["pins"][name]["sha256"] != expected:
            raise ValueError(f"terrain source pin differs: {name}")
    placement = row["placement"]
    x, y = placement["coord"]
    width, height = catalog["samples_world_size"]
    if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
        raise ValueError(f"invalid coordinate: {label}")
    spec = next(row["review"] for row in catalog["locations"] if row["label"] == label)
    r = placement["dry_radius_fine"]
    if (r < spec["radius_fine"] or placement["sample_count"] != (2*r+1)**2
            or placement["region"]["key"] not in spec["regions"]
            or placement["min_height"] <= 0 or placement["max_neighbor_delta"] > spec["max_neighbor_delta"]
            or placement["town_or_port_in_window"]):
        raise ValueError(f"invalid dry approach receipt: {label}")
    return x, y


def render_authored(catalog, result):
    """Compose the full original source only after all 20 rows qualify."""
    locations = catalog["locations"]
    if len(locations) != 20 or len({r["label"] for r in locations}) != 20:
        raise ValueError("expected 20 distinct labels")
    pieces = ["; DLVA custom battle locations\r\n"]
    placements = set()
    for row in locations:
        label = row["label"]
        x, y = coordinate(catalog,result,label)
        if (x,y) in placements:
            raise ValueError("duplicate coordinate across labels")
        placements.add((x,y))
        image, climate, locked, summer = (row[k] for k in ("image","climate","sett_locked","summer"))
        if (not SAFE_LABEL.fullmatch(label) or not SAFE_IMAGE.fullmatch(image)
                or not SAFE_TOKEN.fullmatch(climate) or not {locked,summer} <= {"yes","no"}):
            raise ValueError(f"invalid catalog fields: {label}")
        pieces.append(
            f"custom_location {label}\r\n{{\r\n    location {x} {y}\r\n"
            f"    image {image}\r\n    sett_locked {locked}\r\n"
            f"    climate {climate}\r\n    summer {summer}\r\n}}\r\n"
        )
    return "\r\n".join(pieces).encode("ascii")


def cohort(stock, catalog, result, labels):
    """Rehearse selected qualified coordinates on the exact legacy body in memory."""
    if len(stock) != STOCK_BYTES or sha256(stock).hexdigest() != STOCK:
        raise ValueError("stock provider bytes differ")
    if not labels or len(labels) != len(set(labels)):
        raise ValueError("expected a nonempty set of distinct labels")
    records = {r["label"].decode("ascii"):r.span("coords") for r in RECORD.finditer(stock)}
    if len(records) != 20:
        raise ValueError("stock menu record inventory differs")
    edits = []
    coords = set()
    for label in labels:
        x,y = coordinate(catalog,result,label)
        if (x,y) in coords:
            raise ValueError("duplicate requested coordinate")
        coords.add((x,y))
        a,b = records[label]
        edits.append((a,b,f"{x}\t{y}".encode("ascii")))
    output = stock
    for a,b,value in sorted(edits,reverse=True):
        output = output[:a]+value+output[b:]
    return output


def inverse(body, reviewed_post, stock):
    """Prove exact rehearsal restoration in memory. Physical inverse is vacancy."""
    if len(stock) != STOCK_BYTES or sha256(stock).hexdigest() != STOCK:
        raise ValueError("stock provider bytes differ")
    if body != reviewed_post:
        raise ValueError("refusing inverse of changed rehearsal body")
    return stock
