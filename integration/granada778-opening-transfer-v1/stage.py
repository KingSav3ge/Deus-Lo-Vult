"""Stage the opt-in Imperial Summer 1180 Granada #778 opening transfer."""

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))
import current_authoring
from export_current_authoring_source import TARGET_MAP, build, render_opening_delta
import opening_sovereign


SCENARIO = "imperial-summer-1180"
OPENING_REFERENCE = "1180-06-14"
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
EDITING = "authoring/current-source36/data/world/maps/campaign/Ascendance_Editing/descr_strat.txt"
EDU = "authoring/current-source36/data/export_descr_unit.txt"
SCRIPT = "authoring/current-source36/data/world/maps/campaign/imperial_campaign/campaign_script.txt"
PROTECTED = {
    CROSSWALK: (1096498, "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283"),
    EDITING: (72091, "0de1582081d44153ef80f0810cfb8c85d402b32ec18a52b7cd0d7cbaea539fa8"),
    EDU: (649744, "b25671361fb1ce4e47ab93911b29a0ea512747f135a1a64585f23ecccf188c16"),
    SCRIPT: (4127, "6c2515b212645b4da0fd91393033b3100d84a9b634a69f7fec6aa31cdbee0955"),
}
SETTLEMENT = (190, "7322eb1d263585be3a991ac63d68e12c37519df42f7034429d9f0d11a99f1201")
JALAF_ARMY = (129, "0c9d3dfce4b1be41c97eb1f40395f34dab5db9825ffa25a04dd689d5628b9249")
INSTALLED_SCENE_SHA256 = "84600c7aa8f29bf5e36e34980ead516850256d3088b09c477c107ff13bd54920"


def verify(body, expected, label):
    if opening_sovereign.fingerprint(body) != dict(zip(("bytes", "sha256"), expected)):
        raise ValueError(f"Unexpected {label} size or SHA-256")


@dataclass(frozen=True)
class Move:
    before: tuple
    after: tuple
    boundaries: tuple

    def replay(self, body, *, inverse=False):
        """Permute the two complete records and preserve every other byte in order."""
        verify(body, self.after if inverse else self.before, "Granada scene preimage")
        bounds = (0, *self.boundaries, self.before[0])
        sizes = [end - start for start, end in zip(bounds, bounds[1:])]
        # Source chunks 3 and 5 are the complete Granada and Jalaf records.
        order = (0, 3, 1, 5, 2, 4, 6)
        pieces = [b""] * len(order)
        offset = 0
        for index in order if inverse else range(len(pieces)):
            pieces[index] = body[offset:offset + sizes[index]]
            offset += sizes[index]
        verify(pieces[3], SETTLEMENT, "Granada settlement record")
        verify(pieces[5], JALAF_ARMY, "complete Jalaf army record")
        if body.count(pieces[3]) != 1 or body.count(pieces[5]) != 1:
            raise ValueError("Granada or Jalaf record is duplicated")
        result = b"".join(pieces[index] for index in (range(len(pieces)) if inverse else order))
        verify(result, self.before if inverse else self.after, "Granada scene postimage")
        return result


# Boundaries, in order: Almohad settlement insertion, Almohad army insertion,
# slave settlement start/end, slave actor and army start/end.
SOURCE = Move(
    (536290, "afd192ccb19fcbd810ff0eaf3513cb812f8f6995b484611030cb7a4406643a22"),
    (536290, "1240ee39c84bcca434f0d73af4569e6394e04e261456192c282f4cd68a85a56c"),
    (86425, 92193, 183590, 183780, 390787, 390916),
)
EXPORTED = Move(
    (536298, "05923d70db2c455d5b973ba5fc5a87b7862d032773112f26aacfaeb6f1287f22"),
    (536298, "539afa0e31c6c5bbccca78b482096e038817f44527ed28d03bf264937d4d35fb"),
    (86433, 92201, 183598, 183788, 390795, 390924),
)


def require_scenario(scenario):
    if scenario != SCENARIO:
        raise ValueError(f"Granada #778 requires the {SCENARIO} scenario")


def stage(root, *, scenario, restore_from=None):
    """Return only the opt-in Campaigns input scene and its source-export proof."""
    require_scenario(scenario)
    root = root.resolve(strict=True)
    for relative, expected in PROTECTED.items():
        verify(current_authoring.path(root, relative).read_bytes(), expected, relative)
    bodies = {
        relative: current_authoring.path(root, relative).read_bytes()
        for relative in (TARGET_MAP, opening_sovereign.PROVIDER, opening_sovereign.COMPONENT)
    }
    baseline = bodies[opening_sovereign.PROVIDER]
    forward = SOURCE.replay(baseline)
    restore = SOURCE.replay(forward if restore_from is None else restore_from, inverse=True)
    if restore != baseline:
        raise ValueError("Granada source inverse differs from the selected scene")
    target, default_scene, _ = render_opening_delta(bodies)
    candidate, exported, route = render_opening_delta(
        bodies, campaigns_scene=forward, campaigns_pin=opening_sovereign.fingerprint(forward),
        opening_reference=OPENING_REFERENCE,
    )
    if (candidate != target or route["runtime_target"] != opening_sovereign.TARGET
            or exported != EXPORTED.replay(default_scene)
            or EXPORTED.replay(exported, inverse=True) != default_scene):
        raise ValueError("Granada export and reversible scene-only control disagree")
    proof = {"campaigns_opening_reference": OPENING_REFERENCE,
             "exported_scene_pin": opening_sovereign.fingerprint(exported),
             "runtime_target": route["runtime_target"]}
    if restore_from is None:
        proof["campaigns_scene_pin"] = opening_sovereign.fingerprint(forward)
    return (forward if restore_from is None else restore), proof


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--scenario", required=True)
    outputs = parser.add_mutually_exclusive_group()
    outputs.add_argument("--output-new", type=Path, help="Absent scratch file outside the source tree")
    outputs.add_argument("--export-new", type=Path, help="Run the stock exporter into a fresh scratch directory")
    parser.add_argument("--restore-from", type=Path, help="Exact staged Campaigns input scene")
    args = parser.parse_args()
    if args.export_new is not None and args.restore_from is not None:
        parser.error("--export-new requires a forward Granada replay")
    mode = "forward"
    try:
        require_scenario(args.scenario)
        root = args.root.resolve(strict=True)
        if args.output_new is not None and args.output_new.resolve().is_relative_to(root):
            raise ValueError("Output must be outside the source tree")
        restore = args.restore_from.read_bytes() if args.restore_from is not None else None
        result, proof = stage(root, scenario=args.scenario, restore_from=restore)
        if restore is not None:
            mode = "inverse"
        if args.export_new is not None:
            receipt = build(root, args.export_new, campaigns_scene=result,
                            campaigns_pin=proof["campaigns_scene_pin"],
                            opening_reference=OPENING_REFERENCE)
            binding = receipt["runtime_delta"]
            if (binding["runtime_target"] != proof["runtime_target"]
                    or binding["built_postimage"] != proof["exported_scene_pin"]):
                raise ValueError("Receiver export does not match the reviewed Granada scene")
            proof["staged_provider"] = binding["staged_provider"]
            mode = "export"
        if args.output_new is not None:
            with args.output_new.open("xb") as stream:
                stream.write(result)
    except (OSError, ValueError, TypeError, KeyError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    print(json.dumps({"status": "PASS_GRANADA_SOURCE_REPLAY", "scenario": args.scenario,
                      "mode": mode,
                      "output": opening_sovereign.fingerprint(result),
                      "native_qualified": False, **proof}))


if __name__ == "__main__":
    main()
