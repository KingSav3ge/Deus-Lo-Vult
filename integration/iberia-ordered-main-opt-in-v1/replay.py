"""Review the exact Main Iberia ownership replay in memory."""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess


BASE = "8a2cfd60268db90beb4c51dd726c4ddcfddd0c33"
TREE = "1a41e277c12237820d31b7118f3cdf5ba18b1a9b"
SCENARIO = "imperial-summer-1180"
PROFILE = "authoring/current-source36/"
IMPERIAL = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
SCENE = PROFILE + IMPERIAL
CROSSWALK = "RUNTIME-REGION-CROSSWALK.json"
RECEIVER = "tools/receiver_prague_contract_v3.py"
NAMES = PROFILE + "data/descr_names.txt"
ROSTER = PROFILE + "data/descr_sm_factions.txt"
EDU = PROFILE + "data/export_descr_unit.txt"
AI_MAPPING = "Ascendance_AI/canonical_mapping.json"
AI_PROFILES = "Ascendance_AI/personalities.json"
AI_XML = PROFILE + "data/descr_campaign_ai_db_ex.xml"
INPUTS = {
    CROSSWALK: (1096498, "2ff14bfaf732423d78d0412df0fca894049aa1274f654e8a6745570bf5db5283"),
    RECEIVER: (27463, "59fccd062b38cec71d2ef51ef66ebcca066b2db77b17a8a80424639c8bca75ce"),
    NAMES: (336952, "0ded65370a5172bf36467500e3c92b44051a502ebbabd910e10a0c1fd9fa680c"),
    ROSTER: (82477, "ec79fabea38afd9f8c1856bb2e128a6f1c8bd237033354c1ba461d31703b1ec5"),
    EDU: (651186, "176926d4043a29a256b95c13583ba49d1ea160c5334758821b4235f1442f3a16"),
    AI_MAPPING: (2709, "439f2d309cb397dd9c9f90d34447d363ef7ca6ae22594cffe51772a543f11129"),
    AI_PROFILES: (181866, "c9903882aa7c08040be591f6f5c3d4d39c1a7f0613d1165364d94df23693a789"),
    AI_XML: (1356144, "a828919841cf17171ab001120a84720a107d050424c4f59d6a8f92e735ea10fe"),
}
BASELINE = (536304, "9d8abcdda65b9242aa9e8742cddcaba9b6596988fb5b92f42ae57798b0851dc5")
GRANADA = (536304, "81db942f74a6e0a6fb25c5284c9647e6d522ff324dda2151a1c996447bd402d1")
PAIR = (536262, "dfd20641f27a79f098b43618882f53641278b5744eede3ce31afafafc023b69d")
FINAL = (536262, "9891f7b24b295ab4d4a913f9a830e6ffd1f21187d503e069b0938fb3e3c9dfcf")
HEADERS = re.compile(rb"(?m)^faction[ \t]+([a-z0-9_]+)[ \t]*,")
SITES = (
    (778, "Granada_Province", [2350, 878], "", "independents", "almohads"),
    (118, "Almeria_Province", [2368, 872], "", "independents", "almohads"),
    (120, "Malaga_Province", [2339, 870], "", "independents", "almohads"),
    (849, "Vitoria_Province", [2340, 977], "castile", "castile", "navarre"),
)


def fingerprint(body):
    return len(body), hashlib.sha256(body).hexdigest()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def verify(body, expected, label):
    need(fingerprint(body) == expected, f"Unexpected {label} size or SHA-256")


@dataclass(frozen=True)
class Step:
    name: str
    before: tuple
    after: tuple
    cuts: tuple
    order: tuple
    records: dict
    edits: dict

    def replay(self, body, *, inverse=False):
        verify(body, self.after if inverse else self.before, f"{self.name} preimage")
        bounds = (0, *self.cuts, self.before[0])
        sizes = [end - start for start, end in zip(bounds, bounds[1:])]
        if inverse:
            for index, (old, new) in self.edits.items():
                sizes[index] += len(new) - len(old)
        original_order = tuple(range(len(sizes)))
        pieces = [b""] * len(sizes)
        pos = 0
        for index in self.order if inverse else original_order:
            pieces[index] = body[pos:pos + sizes[index]]
            pos += sizes[index]
        need(pos == len(body), f"{self.name} partition differs")
        for index, expected in self.records.items():
            piece = pieces[index]
            need(body.count(piece) == 1, f"{self.name} record duplicated")
            if index in self.edits:
                old, new = self.edits[index]
                if inverse:
                    old, new = new, old
                need(piece.startswith(old), f"{self.name} resident header differs")
                pieces[index] = new + piece[len(old):]
            verify(pieces[index] if inverse else piece, expected, f"{self.name} source record")
        result = b"".join(pieces[i] for i in (original_order if inverse else self.order))
        verify(result, self.before if inverse else self.after, f"{self.name} postimage")
        return result


STEPS = (
    Step("Granada", BASELINE, GRANADA, (86432, 92200, 183604, 183794, 390801, 390930),
         (0, 3, 1, 5, 2, 4, 6),
         {3: (190, "7322eb1d263585be3a991ac63d68e12c37519df42f7034429d9f0d11a99f1201"),
          5: (129, "0c9d3dfce4b1be41c97eb1f40395f34dab5db9825ffa25a04dd689d5628b9249")}, {}),
    Step("Málaga–Almería", GRANADA, PAIR, (92390, 95786, 117458, 117648, 117837, 345131, 345259, 345387),
         (0, 3, 4, 1, 6, 7, 2, 5, 8),
         {3: (190, "7d6ca9c7d16f6e5676c07f94dae44e0442e216d85dedbb18e2be06950f12d9b6"),
          4: (189, "1a8583547205e2e80944ab9a6936cc62ba83987bcc02aac778c071edfc1cd978"),
          6: (128, "03125f9868d5aef538835ed7a0c0bc6c32e3cd836f512c01aeac69e8089a558f"),
          7: (128, "1d233580dca3851b6b497c15896f1627d0d924d9d47d1dea4de3e1b689beb53c")},
         {6: (b"character\tsub_faction almohads, A_id,", b"character\tMiswar,"),
          7: (b"character\tsub_faction almohads, Aban,", b"character\tAban,")}),
    Step("Vitoria", PAIR, FINAL, (500975, 501166, 501608, 501713, 512892, 513088),
         (0, 2, 4, 1, 5, 3, 6),
         {1: (191, "77f981f173488ff03f109347fb63d9412aff5425ed6bec7f010c2cf5cd3690f4"),
          3: (105, "c3a5adefb93a427d160a18bdcc7216f7e34425e9f2c2c562d006131e9b5c84ac")}, {}),
)


def replay(body, *, inverse=False):
    for step in reversed(STEPS) if inverse else STEPS:
        body = step.replay(body, inverse=inverse)
    return body


def git_read(repo, path, commit=BASE):
    return subprocess.check_output(["git", "-C", str(repo), "show", f"{commit}:{path}"])


def read_inputs(repo):
    tree = subprocess.check_output(["git", "-C", str(repo), "rev-parse", BASE + "^{tree}"], text=True)
    need(tree.strip() == TREE, "Selected Main tree differs")
    return {path: git_read(repo, path) for path in (SCENE, *INPUTS)}


def owner_rows(bodies):
    for path, expected in INPUTS.items():
        verify(bodies[path], expected, path)
    ids = [key.decode() for key in re.findall(rb"(?m)^faction[ \t]+([a-z0-9_]+)", bodies[ROSTER])]
    need(len(ids) == len(set(ids)) == 93 and {"independents", "almohads", "navarre"} <= set(ids)
         and "slave" not in ids, "Unexpected selected faction declarations")
    for faction, name in ((b"almohads", b"Miswar"), (b"navarre", b"Alvaro")):
        blocks = re.findall(rb"(?ms)^faction:[ \t]+" + faction + rb"[ \t]*\r?\n(.*?)(?=^faction:|\Z)",
                            bodies[NAMES])
        need(len(blocks) == 1 and len(re.findall(rb"(?m)^[ \t]*" + name + rb"[ \t]*\r?$", blocks[0])) == 1,
             f"Standalone name absent or ambiguous for {faction.decode()}")
    units = {unit.decode("cp1252").strip()
             for unit in re.findall(rb"(?m)^type[ \t]+([^\r\n]+)", bodies[EDU])}
    for unit, owner in ((b"ME Peasants", b"almohads"), (b"Peasants", b"navarre")):
        records = re.findall(rb"(?ms)^type[ \t]+" + unit + rb"[ \t]*\r?\n(.*?)(?=^type[ \t]|\Z)", bodies[EDU])
        owners = re.findall(rb"(?m)^ownership[ \t]+([^\r\n;]+)", records[0]) if len(records) == 1 else []
        need(len(owners) == 1 and owner in [key.strip() for key in owners[0].split(b",")],
             f"Missing target-owner eligibility for {unit.decode()}")
    rows = json.loads(bodies[CROSSWALK])
    for index, region, tile, owner, _, _ in SITES:
        selected = [r for r in rows if r["index"] == index or r["region"] == region]
        need(len(selected) == 1 and selected[0]["active"] is True
             and (selected[0]["index"], selected[0]["region"], selected[0]["city_game_xy"], selected[0]["owner"])
             == (index, region, tile, owner), f"Crosswalk site differs: {region}")
    scope = {}
    exec(compile(bodies[RECEIVER], RECEIVER, "exec"), scope)
    args = (set(ids), "independents", units)
    ai = (json.loads(bodies[AI_MAPPING]), json.loads(bodies[AI_PROFILES]), bodies[AI_XML])

    def inspect(body, *, vitoria=False):
        if vitoria:
            verify(body, FINAL, "Vitoria expectation receiver")
        expectation = [dict(row, owner="navarre") if vitoria and row["index"] == 849 else row for row in rows]
        return scope["inspect_current_scene"](body, *args, expectation, *ai)

    return inspect


def site_owner(snapshot):
    return {region: owner for owner, record in snapshot.items() for region in record["settlement_regions"]}


def review(bodies, *, scenario):
    need(scenario == SCENARIO, "Expected the explicit Imperial Summer 1180 scenario")
    baseline = bodies[SCENE]
    verify(baseline, BASELINE, "selected Imperial source")
    inspect = owner_rows(bodies)
    before, counts = inspect(baseline)
    initial = site_owner(before)
    expected = initial.copy()
    candidate = baseline
    receipts = []
    for slot, (step, targets) in enumerate(zip(STEPS, (SITES[:1], SITES[1:3], SITES[3:]))):
        result = step.replay(candidate)
        need(step.replay(result, inverse=True) == candidate, f"{step.name} inverse changed the preimage")
        snapshot, totals = inspect(result, vitoria=slot == 2)
        for _, region, _, _, source, destination in targets:
            need(initial[region] == source, f"Wrong receiving owner for {region}")
            expected[region] = destination
        need(site_owner(snapshot) == expected, f"{step.name} changed other settlement ownership")
        need(totals == {**counts, "typed_character_subfaction_refs":
                        counts["typed_character_subfaction_refs"] - (2 if slot >= 1 else 0)},
             f"{step.name} changed other scene counts")
        receipts.append({"step": step.name, "after": fingerprint(result), "inverse": fingerprint(candidate)})
        candidate = result
    restored = replay(candidate, inverse=True)
    need(restored == baseline, "Ordered inverse differs from Main")
    return candidate, {
        "status": "PASS_SOURCE_PARITY_REPLAY_ONLY", "base": BASE, "tree": TREE,
        "scene": IMPERIAL, "before": BASELINE, "steps": receipts, "after": FINAL,
        "inverse": fingerprint(restored), "native_qualified": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--scenario", choices=[SCENARIO], required=True)
    args = parser.parse_args()
    try:
        _, receipt = review(read_inputs(args.repo), scenario=args.scenario)
    except (ValueError, OSError, KeyError, subprocess.CalledProcessError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
