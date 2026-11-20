"""Verify the held Auvergne caption correction in memory from exact Git blobs."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess


TOKEN = "Auvergne_Province"
CURRENT = TOKEN
PROPOSED = "Auvergne"
AUTHORING = "authoring/current-source36"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], stderr=subprocess.PIPE)


def pin(body):
    return {"bytes": len(body), "sha256": hashlib.sha256(body).hexdigest()}


def change_caption(body, before, after):
    bom = b"\xff\xfe"
    require(body.startswith(bom), "Expected a UTF-16LE BOM")
    text = body[len(bom):].decode("utf-16-le")
    pattern = rf"(?m)^\{{{TOKEN}\}}(?P<caption>[^\r\n]*)"
    entries = list(re.finditer(pattern, text))
    require(len(entries) == 1, "Expected exactly one Auvergne region key")
    entry = entries[0]
    require(entry["caption"] == before, "Caption preimage mismatch")
    left, right = entry.span("caption")
    return bom + (text[:left] + after + text[right:]).encode("utf-16-le")


def verify(repo, proposal):
    commit = proposal["baseline"]["commit"]
    require(git(repo, "rev-parse", f"{commit}^{{tree}}").decode().strip()
            == proposal["baseline"]["tree"], "Unexpected baseline tree")
    readset = {}
    for path, expected in proposal["inputs"].items():
        body = git(repo, "cat-file", "blob", f"{commit}:{path}")
        require(pin(body) == expected, f"Blob mismatch at {path}")
        readset[path] = body
    crosswalk = json.loads(readset["CURRENT-REGION-CROSSWALK.json"])
    matches = [row for row in crosswalk if row["index"] == 74 or row["region"] == TOKEN]
    require(matches == [proposal["stable_row"]], "Stable row changed, missing or duplicated")
    require(matches[0]["index"] == 74 and matches[0]["region"] == TOKEN
            and matches[0]["settlement"] == "Clermont", "Unexpected region identity")

    province_path = f"{AUTHORING}/data/world/maps/base/descr_regions.txt"
    region_block = rb"(?m)^Auvergne_Province\r?\n[ \t]+legion:[ \t]+LAuvergne\r?\n[ \t]+Clermont\r?$"
    require(len(re.findall(region_block, readset[province_path])) == 1, "Region definition mismatch")
    scene_path = f"{AUTHORING}/data/world/maps/campaign/imperial_campaign/descr_strat.txt"
    headers_or_site = re.findall(
        rb"(?m)^faction[ \t]+([^,\s]+),[^\r\n]*|^[ \t]+region[ \t]+(Auvergne_Province)[ \t]*\r?$",
        readset[scene_path],
    )
    owners = []
    owner = None
    for faction, site in headers_or_site:
        if faction:
            owner = faction
        elif site:
            owners.append(owner)
    require(owners == [b"france"], "Imperial scene does not register one Auvergne under France")

    baseline = json.loads(readset["CURRENT-SOURCE-BASELINE.json"])
    runtime_map = json.loads(readset["reports/source36-sync/RUNTIME-TARGET-PROVIDER-MAP.json"])
    require(proposal["operation"] == {"key": TOKEN, "current_caption": CURRENT,
                                     "proposed_caption": PROPOSED, "scope": "caption_only"},
            "Unexpected change scope")
    results = {}
    for target, expected in proposal["virtual_postimages"].items():
        source = f"{AUTHORING}/{target}"
        body = readset[source]
        require(baseline["active_native_authoring_root"] == AUTHORING
                and baseline["active_authoring_data"][target] == pin(body), "Authoring pin mismatch")
        routes = [entry for entry in runtime_map["targets"] if entry["runtime_target_path"] == target]
        require(len(routes) == 1 and routes[0]["operation"] == "replace"
                and routes[0]["canonical_authoring_path"] == source
                and routes[0]["after"] == pin(body), "Selected mirror route mismatch")
        changed = change_caption(body, CURRENT, PROPOSED)
        require(pin(changed) == expected, "Virtual postimage pin mismatch")
        require(change_caption(changed, PROPOSED, CURRENT) == body, "Inverse mismatch")
        results[target] = {"before": pin(body), "after": pin(changed)}

    require(set(results) == {
        "data/text/imperial_campaign_regions_and_settlement_names.txt",
        "data/text/english/imperial_campaign_regions_and_settlement_names.txt",
    }, "Proposal requires both and only the selected campaign-name mirrors")
    return results


def refusal_checks():
    before = f"{{{TOKEN}}}{CURRENT}\r\n{{Clermont}}Clermont\r\n"
    expected = before.replace(f"}}{CURRENT}", f"}}{PROPOSED}", 1)
    require(change_caption(before.encode("utf-16"), CURRENT, PROPOSED) == expected.encode("utf-16"),
            "CRLF fixture or unrelated-caption preservation failed")
    for body in (
        before.encode("utf-16-le"),
        before.replace(TOKEN, "Burgundy_Province").encode("utf-16"),
        (before + before).encode("utf-16"),
        expected.encode("utf-16"),
        before.replace(f"}}{CURRENT}", f"}}{CURRENT} ").encode("utf-16"),
    ):
        try:
            change_caption(body, CURRENT, PROPOSED)
        except ValueError:
            continue
        raise ValueError("Invalid caption preimage was accepted")
    return 5


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Git history containing the pinned baseline")
    args = parser.parse_args()
    try:
        proposal = json.loads(Path(__file__).with_name("PROPOSAL.json").read_bytes())
        result = verify(args.repo, proposal)
        count = refusal_checks()
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"HOLD: {exc}\n")
    print(json.dumps({"status": "PASS_HELD_SOURCE_ONLY", "stable_id": 74, "mirror_receipts": result,
                      "refusals_passed": count, "native_test": "NOT_RUN"}, indent=2))


if __name__ == "__main__":
    main()
