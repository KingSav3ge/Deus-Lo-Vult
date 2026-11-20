"""Compile the selected 1180 opening ruler into the game's Imperial scene."""
import hashlib
import re


COMPONENT = "authoring/current-source36/opening-sovereign.json"
TARGET = "data/world/maps/campaign/imperial_campaign/descr_strat.txt"
PROVIDER = f"authoring/current-source36/{TARGET}"
FACTION = re.compile(rb"(?m)^faction[ \t]+([a-z0-9_]+),")
CHARACTER = re.compile(rb"(?m)^character[ \t]+[^\r\n]+")
LEADER = re.compile(
    rb"character\t(?P<name>[^,\r\n]+), named character, male, leader, "
    rb"age (?P<age>[0-9]+), x (?P<x>[0-9]+), y (?P<y>[0-9]+)$"
)
ARMY = re.compile(rb"\r?\narmy[ \t]*\r?\n(?:unit[ \t]+[^\r\n]+\r?\n)+")


def fingerprint(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def carrier(scene, locator):
    require(locator["role"] == "leader", "Unsupported opening-sovereign role")
    faction_id = locator["faction"].encode("ascii")
    sections = list(FACTION.finditer(scene))
    ends = [header.start() for header in sections[1:]] + [len(scene)]
    matching = [(header.start(), end) for header, end in zip(sections, ends)
                if header[1] == faction_id]
    require(len(matching) == 1, "Opening sovereign requires a unique faction section")
    low, high = matching[0]
    characters = list(CHARACTER.finditer(scene, low, high))
    actors = [match for match in characters if b", leader," in match[0]]
    require(len(actors) == 1, "Opening sovereign requires a unique faction leader")
    header = actors[0]
    parsed = LEADER.fullmatch(header[0])
    require(parsed is not None and [int(parsed["x"]), int(parsed["y"])] == locator["game_xy"],
            "Opening-sovereign locator conflicts with the selected scene")
    name = re.escape(parsed["name"])
    same_name = re.compile(rb"character[ \t]+(?:sub_faction[ \t]+[^,]+,[ \t]*)?" + name + rb",")
    require(sum(same_name.match(actor[0]) is not None for actor in characters) == 1,
            "Opening sovereign's full name collides within the selected faction")
    army = ARMY.match(scene, header.end(), high)
    require(army is not None, "Opening sovereign's original army is missing")
    return header.start(), army.end(), parsed


def _replace(scene, component, origin, destination):
    start, end, header = carrier(scene, component["locator"])
    require(fingerprint(scene[start:end]) == origin["header_and_army"]
            and header["name"] == origin["name"].encode("ascii")
            and int(header["age"]) == origin["age"],
            "Opening sovereign's actor or army span conflicts with the reviewed change")
    name_start, name_end = (start + offset for offset in header.span("name"))
    age_start, age_end = (start + offset for offset in header.span("age"))
    new_name = destination["name"].encode("ascii")
    new_age = str(destination["age"]).encode("ascii")
    result = (scene[:name_start] + new_name + scene[name_end:age_start] + new_age + scene[age_end:])
    result_end = end + len(new_name) - len(header["name"]) + len(new_age) - len(header["age"])
    require(fingerprint(result[start:result_end]) == destination["header_and_army"],
            "Opening sovereign's generated span differs")
    return result


def regenerate(scene, component, *, campaigns_pin=None, opening_reference=None):
    """Build from the retained provider, optionally on an exact reviewed Campaigns scene.

    For composition, opening_reference is the caller's exact pre-September date
    decision for the Campaigns receiver. It does not bind engine time.
    """
    require(component["schema"] == "dlva-imperial-opening-sovereign/1"
            and component["provider"] == PROVIDER and component["runtime_target"] == TARGET,
            "Unsupported opening-sovereign provider")
    before, after = component["before"], component["after"]
    actual = fingerprint(scene)
    if campaigns_pin is None:
        require(actual == before["scene"], "Opening sovereign requires the selected scene preimage")
    else:
        require(actual == campaigns_pin, "Campaigns scene does not match its approved input pin")
        require(opening_reference in {"1180-04-14-Julian", "1180-06-14"},
                "Campaigns opening date is outside the reviewed sovereign decision")
    start, end, _ = carrier(scene, component["locator"])
    require(re.findall(rb"(?m)^start_date[ \t]+([^\r\n]+)", scene) == [b"1180 summer"],
            "Opening sovereign has not been reviewed for this native opening")
    if campaigns_pin is not None and fingerprint(scene[start:end]) == after["header_and_army"]:
        # Campaigns composed against an existing hotfix. Preserve the approved bytes.
        result = scene
    else:
        result = _replace(scene, component, before, after)
    carrier(result, component["locator"])
    if campaigns_pin is None:
        require(fingerprint(result) == after["scene"], "Opening sovereign differs from the native-tested postimage")
    return result


def reverse(scene, component, *, source_pin=None, result_pin=None):
    """Produce the exact input of this component. Never reverse a composed hotfix owned elsewhere."""
    require((source_pin is None) == (result_pin is None), "Both composition pins are required")
    before, after = component["before"], component["after"]
    require(fingerprint(scene) == (result_pin or after["scene"]),
            "Opening sovereign inverse requires the exact staged result")
    result = _replace(scene, component, after, before)
    require(fingerprint(result) == (source_pin or before["scene"]), "Opening sovereign inverse restored a different input")
    return result
