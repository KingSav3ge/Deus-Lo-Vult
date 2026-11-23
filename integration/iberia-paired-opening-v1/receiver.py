"""Stage the paired Almería and Málaga Imperial opening on the exact Granada opt-in."""

import argparse
import json
from pathlib import Path
import runpy
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import current_authoring
from export_current_authoring_source import TARGET_MAP, build, render_opening_delta
import opening_sovereign


SCENARIO = "imperial-summer-1180"
REFERENCE = "1180-06-14"
GRANADA = "integration/granada778-opening-transfer-v1/stage.py"
GRANADA_PIN = (7745, "5fc595ffbc17f896e8fbb7cd846a462e88b702c1acb6b2880001f929334f0349")
NAMES = "authoring/current-source36/data/descr_names.txt"
NAMES_PIN = (336945, "aaa206f0b33063e330add9310e57f66097238ea8ba2dbf42f35ec64301852c0e")
CAMPAIGNS = (
    (536290, "1240ee39c84bcca434f0d73af4569e6394e04e261456192c282f4cd68a85a56c"),
    (536248, "418f8f622f78d91882d94dae26e2727e273385348d185a38d7d5e046ff774fa2"),
)
IMPERIAL = (
    (536298, "539afa0e31c6c5bbccca78b482096e038817f44527ed28d03bf264937d4d35fb"),
    (536256, "9705506c70299fc191ba5ae5397202c3b50d5a1d5a12ed115f240c864e94fb4a"),
)
# Two destination insertions, then the two adjacent settlement and resident spans.
BOUNDARIES = (92383, 95779, 117444, 117634, 117823, 345117, 345245, 345373)
RECORDS = {
    3: (190, "7d6ca9c7d16f6e5676c07f94dae44e0442e216d85dedbb18e2be06950f12d9b6"),
    4: (189, "1a8583547205e2e80944ab9a6936cc62ba83987bcc02aac778c071edfc1cd978"),
    6: (128, "03125f9868d5aef538835ed7a0c0bc6c32e3cd836f512c01aeac69e8089a558f"),
    7: (128, "1d233580dca3851b6b497c15896f1627d0d924d9d47d1dea4de3e1b689beb53c"),
}
DESTINATION_RESIDENTS = {
    6: (108, "0a65ea785040cfc38827188f0f5f3acc0391708520d3f534b9ef04104ac761da"),
    7: (106, "6c97dd409a7ff605e94ce887ba92522e3dadcf47810b7e599fc49e6ade1d64a0"),
}
RESIDENT_PREFIXES = {
    6: (b"character\tsub_faction almohads, A_id,", b"character\tMiswar,"),
    7: (b"character\tsub_faction almohads, Aban,", b"character\tAban,"),
}


def verify(body, expected, label):
    if opening_sovereign.fingerprint(body) != {"bytes": expected[0], "sha256": expected[1]}:
        raise ValueError(f"Unexpected {label} size or SHA-256")


def replay(body, *, exported=False, inverse=False):
    """Move four records, dropping the two slave-only prefixes and naming Miswar."""
    before, after = IMPERIAL if exported else CAMPAIGNS
    verify(body, after if inverse else before, "paired Iberia scene preimage")
    shift = IMPERIAL[0][0] - CAMPAIGNS[0][0] if exported else 0
    bounds = (0, *(index + shift for index in BOUNDARIES), before[0])
    sizes = [end - start for start, end in zip(bounds, bounds[1:])]
    order = (0, 3, 4, 1, 6, 7, 2, 5, 8)
    if inverse:
        for index, pin in DESTINATION_RESIDENTS.items():
            sizes[index] = pin[0]
    pieces = [b""] * len(order)
    offset = 0
    for i in order if inverse else range(len(order)):
        pieces[i] = body[offset:offset + sizes[i]]
        offset += sizes[i]
    for i, pin in RECORDS.items():
        verify(pieces[i], DESTINATION_RESIDENTS.get(i, pin) if inverse else pin,
               "moved settlement or army")
        if body.count(pieces[i]) != 1:
            raise ValueError("Moved record is duplicated")
    for index, (old, new) in RESIDENT_PREFIXES.items():
        origin, replacement = (new, old) if inverse else (old, new)
        if not pieces[index].startswith(origin):
            raise ValueError("Moved resident anchor differs")
        pieces[index] = replacement + pieces[index][len(origin):]
    result = b"".join(pieces[i] for i in (range(len(order)) if inverse else order))
    verify(result, before if inverse else after, "paired Iberia scene postimage")
    return result


def stage(root, *, scenario, restore_from=None):
    if scenario != SCENARIO:
        raise ValueError(f"Paired Iberia requires {SCENARIO}")
    root = root.resolve(strict=True)
    dependency = current_authoring.path(root, GRANADA)
    verify(dependency.read_bytes(), GRANADA_PIN, "Granada opt-in")
    granada = runpy.run_path(str(dependency))
    base, parent_proof = granada["stage"](root, scenario=scenario)
    verify(current_authoring.path(root, NAMES).read_bytes(), NAMES_PIN, "Miswar name provider")
    forward = replay(base)
    restored = replay(forward if restore_from is None else restore_from, inverse=True)
    if restored != base:
        raise ValueError("Campaigns inverse differs from Granada baseline")
    bodies = {p: current_authoring.path(root, p).read_bytes() for p in
              (TARGET_MAP, opening_sovereign.PROVIDER, opening_sovereign.COMPONENT)}
    render_args = {"opening_reference": REFERENCE}
    target, parent, _ = render_opening_delta(
        bodies, campaigns_scene=base, campaigns_pin=parent_proof["campaigns_scene_pin"], **render_args)
    pin = opening_sovereign.fingerprint(forward)
    candidate_target, output, route = render_opening_delta(
        bodies, campaigns_scene=forward, campaigns_pin=pin, **render_args)
    if (target != candidate_target or route["runtime_target"] != opening_sovereign.TARGET
            or output != replay(parent, exported=True)
            or replay(output, exported=True, inverse=True) != parent):
        raise ValueError("Paired scene and stock export do not commute")
    return (forward if restore_from is None else restored), {
        "campaigns_scene_pin": pin, "exported_scene_pin": opening_sovereign.fingerprint(output),
        "runtime_target": route["runtime_target"]
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scenario", required=True, choices=[SCENARIO])
    output = parser.add_mutually_exclusive_group()
    output.add_argument("--output-new", type=Path)
    output.add_argument("--export-new", type=Path)
    parser.add_argument("--restore-from", type=Path)
    args = parser.parse_args()
    if args.export_new is not None and args.restore_from is not None:
        parser.error("--export-new requires a forward paired replay")
    try:
        root = args.root.resolve(strict=True)
        if args.output_new is not None and args.output_new.resolve().is_relative_to(root):
            raise ValueError("Output must be outside the source tree")
        inverse = args.restore_from.read_bytes() if args.restore_from is not None else None
        scene, proof = stage(root, scenario=args.scenario, restore_from=inverse)
        if args.output_new is not None:
            with args.output_new.open("xb") as stream:
                stream.write(scene)
        if args.export_new is not None:
            result = build(root, args.export_new, campaigns_scene=scene,
                           campaigns_pin=proof["campaigns_scene_pin"], opening_reference=REFERENCE)
            route = result["runtime_delta"]
            if (route["runtime_target"] != proof["runtime_target"]
                    or route["built_postimage"] != proof["exported_scene_pin"]):
                raise ValueError("Receiver export differs from the reviewed paired scene")
            proof["staged_provider"] = route["staged_provider"]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps({"status": "PASS_PAIRED_IBERIA_SOURCE_ONLY",
                      "output": opening_sovereign.fingerprint(scene), "native_qualified": False, **proof}))


if __name__ == "__main__":
    main()
