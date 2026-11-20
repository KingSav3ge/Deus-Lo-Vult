"""Generate or reverse one staged guild-table replacement from exact bytes."""

import argparse
from hashlib import sha256
from pathlib import Path
import re

RUNTIME_TARGET = "data/export_descr_guilds.txt"
BEFORE = (69600, "05f9ffa7fa6f242585166f61c06bb16cf2f41798bcaa4d666ca05ccaeba3d83c")
AFTER = (69213, "677bca22cdfc61f76822badc4f9463b73d7aaf99a7e40878f7c44c2ae8ff421b")
RULES = (
    (
        b"0323_Recruit_Mace_Unit", b"0348_Recruit_Mace_Unit",
        b"Dismounted Ghulams", b"macesmiths_guild", 60160,
        "f5589b3c1e01e2dfe6dc74b33139ab5bac1e6c07882dd6894cc5a2d843845666",
    ),
    (
        b"0382_Recruit_Spear_Unit", b"0387_Recruit_Spear_Unit",
        b"Kartlian Spearmen", b"spearsmiths_guild", 67465,
        "976bbdf1e8d550cb395e1d927b50cd2533cbf15a85152f17f2de258e7db96f96",
    ),
)
TRIGGER = re.compile(rb"(?m)^[ \t]*Trigger[ \t]+(\w+)[ \t]*\r?$")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(body):
    return len(body), sha256(body).hexdigest()


def rule_block(identifier, unit, guild):
    return (b"\tTrigger " + identifier + b"\r\n"
            b"    WhenToTest UnitTrained\r\n\r\n"
            b"    Condition UnitType " + unit + b"\r\n\r\n"
            b"    Guild " + guild + b" s  15\r\n\r\n"
            b";------------------------------------------\r\n\r\n\r\n")


def trigger_records(body):
    headers = list(TRIGGER.finditer(body))
    require(headers and len({m[1] for m in headers}) == len(headers), "Trigger IDs missing or duplicated")
    ends = [m.start() for m in headers[1:]] + [len(body)]
    return body[:headers[0].start()], {m[1]: body[m.start():end] for m, end in zip(headers, ends)}


def verify_delta(before, after):
    require(digest(before) == BEFORE, "Guild source does not match the pinned preimage")
    require(digest(after) == AFTER, "Guild source does not match the pinned postimage")
    before_prelude, before_rules = trigger_records(before)
    after_prelude, after_rules = trigger_records(after)
    require(before_prelude == after_prelude, "Guild declarations changed")
    removed_rules = {rule[1] for rule in RULES}
    require(len(before_rules) == 310 and len(after_rules) == 308
            and list(after_rules) == [key for key in before_rules if key not in removed_rules],
            "Unexpected trigger identities or order")
    for identifier, block in after_rules.items():
        require(block == before_rules[identifier], "An unrelated trigger changed")
    for keep, remove, unit, guild, _, block_sha in RULES:
        target = rule_block(remove, unit, guild)
        require(sha256(target).hexdigest() == block_sha and before_rules[remove] == target,
                "Duplicate program differs from the reviewed block")
        require(before_rules[keep] == rule_block(keep, unit, guild),
                "Retained program differs from the reviewed block")


def generate(before):
    require(digest(before) == BEFORE, "Guild source does not match the pinned preimage")
    after = before
    for _, identifier, unit, guild, offset, _ in reversed(RULES):
        block = rule_block(identifier, unit, guild)
        require(after[offset:offset + len(block)] == block, "Duplicate block at an unexpected offset")
        after = after[:offset] + after[offset + len(block):]
    verify_delta(before, after)
    return after


def restore(after):
    require(digest(after) == AFTER, "Guild source does not match the pinned postimage")
    before = after
    for _, identifier, unit, guild, offset, _ in RULES:
        before = before[:offset] + rule_block(identifier, unit, guild) + before[offset:]
    verify_delta(before, after)
    return before


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("forward", "reverse"))
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-new", required=True, type=Path, help="Absent file in isolated staging")
    args = parser.parse_args()
    try:
        source = args.input.read_bytes()
        replacement = generate(source) if args.mode == "forward" else restore(source)
        with args.output_new.open("xb") as output:
            output.write(replacement)
    except (OSError, ValueError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    size, fingerprint = digest(replacement)
    print(f"PASS {args.mode} {RUNTIME_TARGET} {size} bytes SHA-256 {fingerprint}")


if __name__ == "__main__":
    main()
