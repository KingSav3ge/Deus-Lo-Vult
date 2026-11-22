"""Stage or reverse the Konigsberg Hanseatic guild selector correction."""

import argparse
from hashlib import sha256
from pathlib import Path

TARGET = "data/export_descr_guilds.txt"
BEFORE = (69214, "8f30876787edab90603b40b52ffc16c01147128442dc88c5e081835a9667a438")
AFTER = (69217, "9cac7d23982979ea5041b28e0345e426a381250ac62b3841fe0fb07676044463")
OLD = b"    Condition SettlementName Bisleda\r\n"
NEW = b"    Condition SettlementName Konigsberg\r\n"
HEADER = b"Trigger 0286_Hanseatic_Control_Bisleda\r\n    WhenToTest SettlementTurnStart\r\n\r\n"
TAIL = (b"          and I_EventCounter hanseatic_constructed = 0\r\n\r\n"
        b"    Guild hanseatic_guild s  3\r\n    Guild hanseatic_guild a  3\r\n")


def pin(body):
    return len(body), sha256(body).hexdigest()


def change(body, reverse=False):
    expected, result = (AFTER, BEFORE) if reverse else (BEFORE, AFTER)
    if pin(body) != expected:
        raise ValueError("Input does not match the exact shipped preimage or staged postimage for this direction")
    old, new = (NEW, OLD) if reverse else (OLD, NEW)
    old_block, new_block = HEADER + old + TAIL, HEADER + new + TAIL
    if body.count(old_block) != 1 or new_block in body:
        raise ValueError("Reviewed trigger must occur exactly once")
    output = body.replace(old_block, new_block, 1)
    if pin(output) != result:
        raise ValueError("Generated output does not match the reviewed digest")
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("forward", "reverse"))
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output-new", type=Path, required=True, help="Absent file in isolated staging")
    args = parser.parse_args()
    try:
        output = change(args.input.read_bytes(), args.mode == "reverse")
        with args.output_new.open("xb") as target:
            target.write(output)
    except (OSError, ValueError) as error:
        parser.exit(2, f"HOLD: {error}\n")
    size, fingerprint = pin(output)
    print(f"PASS {args.mode} {TARGET} {size} bytes SHA-256 {fingerprint}")


if __name__ == "__main__":
    main()
