"""Verify, apply, or undo the accepted Comminges words in one existing ground TGA."""

import sys

if __name__ == "__main__":
    sys.dont_write_bytecode = True

import argparse
from dataclasses import dataclass
import json
from mmap import ACCESS_READ, mmap
import os
from pathlib import Path
import stat

import replay

NATIVE_SHA256 = "8c518672b3c6a7e39ce0b09fd8c7bc6b02f095f1937645ed5eeae37e4f57661f"
BRESCIA_SHA256 = "d96802f020902b9819f0fb8d260843c09fd652d3cce6c5af29cf28d576377272"
GROUND_B = "1807a41000d342375153477eeb4752cb400453e3cfe4450bec5640daf80b09af"
ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Plan:
    header: bytes
    size: int
    baseline: str
    applied: str
    words: tuple
    protected: tuple


@dataclass(frozen=True)
class Image:
    state: str
    sha256: str
    words: tuple


def pinned_json(path, expected):
    raw = path.read_bytes()
    replay.need(replay.digest(raw) == expected, f"Pinned input differs: {path.name}")
    return json.loads(raw)


def load_plan(root=ROOT):
    ledger = pinned_json(root / "COMMINGES-LEDGER.json", replay.LEDGER_SHA)
    native = pinned_json(root / "NATIVE-ACCEPTED.json", NATIVE_SHA256)
    brescia_path = root.parent / "brescia-woodland-v1" / "BRESCIA-ONLY-LEDGER.json"
    brescia = pinned_json(brescia_path, BRESCIA_SHA256)
    forward = ledger["forward_rows"]
    words = tuple(replay.operations(forward))
    replay.need(ledger["inverse_rows"] == [[x, y, new, old] for x, y, old, new in forward],
                "Declared Comminges inverse differs")
    replay.need(len(words) == 46 and sum(a != b for _, old, new in words for a, b in zip(old, new)) == 70,
                "Expected the accepted 46 words and 70 changed bytes")
    width, height, stride = replay.LAYERS[replay.GROUND]
    header = replay.raster_header(width, height, stride)
    baseline, applied = replay.GROUND_A, GROUND_B
    replay.need(ledger["receiver_ground_sha256"] == {"A": baseline, "B": applied, "A_prime": baseline}
                and ledger["receiver_provider_sha256"][f"{replay.BASE}/{replay.GROUND}"] == baseline
                and brescia["after"] == native["base_ground_sha256"] == baseline
                and native["installed_ground_sha256"] == applied and native["class_changes"] == len(words),
                "Ledger, Brescia output and native acceptance hashes disagree")
    proof = ledger["brescia_protection"]
    replay.need(proof["published_sha256"] == BRESCIA_SHA256, "Brescia proof targets a different ledger")
    brescia_words = {(r["offset"], bytes.fromhex(r["new_hex"])) for r in brescia["forward"]}
    protected = tuple((len(header) + stride * (width * y + x), bytes.fromhex(value))
                      for x, y, value in proof["expected_postimage_xy_bgr"])
    replay.need(len(protected) == len(brescia["forward"]) == len(brescia_words) == 61
                and set(protected) == brescia_words
                and {offset for offset, _ in protected}.isdisjoint(offset for offset, _, _ in words),
                "The accepted Brescia words must be preserved")
    return Plan(header, len(header) + width * height * stride, baseline, applied, words, protected)


def entry(path):
    info = path.lstat()
    reparse = getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    replay.need(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not reparse,
                "Target must be an ordinary, singly linked ground file")
    return info


def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink, info.st_size,
            info.st_mtime_ns, info.st_ctime_ns, getattr(info, "st_birthtime_ns", None))


def file_stamps(path, handle):
    named = stamp(entry(path))
    opened = stamp(os.fstat(handle))
    # Windows path and open-handle ctime may represent different times.
    shared = (0, 1, 4, 5, 7) if os.name == "nt" else range(len(named))
    replay.need(stat.S_ISREG(opened[2]) and named[1] != 0 and all(named[i] == opened[i] for i in shared),
                "Path and open ground file identities differ")
    return named, opened


def lock_writer(handle, size):
    if os.name == "nt":
        import msvcrt
        os.lseek(handle, 0, os.SEEK_SET)
        msvcrt.locking(handle, msvcrt.LK_NBLCK, size)
    elif os.name == "posix":
        import fcntl
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
    else:
        raise ValueError("Exclusive ground-file locking is unavailable on this platform")


def projected_hash(data, plan, observed, to_new):
    changes = []
    for (offset, old, new), actual in zip(plan.words, observed):
        target = new if to_new else old
        if target != actual:
            changes.append((offset, actual, target))
    return replay.update_digest(data, changes)


def inspect(path, stream, plan, *, allow_partial=False):
    before = file_stamps(path, stream.fileno())
    replay.need(before[1][4] == plan.size, "Ground TGA length differs")
    with mmap(stream.fileno(), 0, access=ACCESS_READ) as ground:
        replay.need(ground[:len(plan.header)] == plan.header, "Ground TGA layout differs")
        for offset, expected in plan.protected:
            replay.need(ground[offset:offset+len(expected)] == expected,
                        f"Protected Brescia word differs at byte {offset}")
        actual = replay.digest(ground)
        observed = tuple(ground[offset:offset+len(old)] for offset, old, _ in plan.words)
        if actual == plan.baseline:
            state = "baseline"
            replay.need(observed == tuple(old for _, old, _ in plan.words)
                        and projected_hash(ground, plan, observed, True) == plan.applied,
                        "Forward words or whole-file projection differ")
        elif actual == plan.applied:
            state = "applied"
            replay.need(observed == tuple(new for _, _, new in plan.words)
                        and projected_hash(ground, plan, observed, False) == plan.baseline,
                        "Inverse words or whole-file projection differ")
        else:
            replay.need(allow_partial, f"Ground SHA-256 is outside the accepted receiver pair: {actual}")
            for (offset, old, new), word in zip(plan.words, observed):
                replay.need(all(value in (a, b) for value, a, b in zip(word, old, new)),
                            f"Unrecognized partial word at byte {offset}")
            replay.need(projected_hash(ground, plan, observed, False) == plan.baseline
                        and projected_hash(ground, plan, observed, True) == plan.applied,
                        "Drift outside the Comminges words prevents recovery")
            state = "partial"
    replay.need(file_stamps(path, stream.fileno()) == before, "Ground file changed while reading")
    return Image(state, actual, observed)


def seek_word(stream, offset, current):
    stream.seek(offset)
    replay.need(stream.read(len(current)) == current, f"Ground word changed at byte {offset}")
    stream.seek(offset)


def write_word(stream, offset, target):
    if stream.write(target) != len(target):
        raise OSError(f"Short ground write at byte {offset}")


def change(path, stream, plan, initial, target):
    attempted = set()
    try:
        for index, ((offset, _, _), current, desired) in enumerate(zip(plan.words, initial.words, target.words)):
            if current != desired:
                seek_word(stream, offset, current)
                attempted.add(index)
                write_word(stream, offset, desired)
        os.fsync(stream.fileno())
        result = inspect(path, stream, plan)
        replay.need(result == target, "Written ground differs from the exact target")
    except (OSError, ValueError, KeyboardInterrupt) as failure:
        try:
            current = inspect(path, stream, plan, allow_partial=True)
            replay.need(all(index in attempted or value == original
                            for index, (value, original) in enumerate(zip(current.words, initial.words))),
                        "A word outside the attempted writes changed")
            for index in attempted:
                actual, desired = current.words[index], initial.words[index]
                if actual != desired:
                    offset = plan.words[index][0]
                    seek_word(stream, offset, actual)
                    write_word(stream, offset, desired)
            os.fsync(stream.fileno())
            replay.need(inspect(path, stream, plan, allow_partial=True) == initial,
                        "Could not verify the original pre-operation bytes")
        except (OSError, ValueError, KeyboardInterrupt) as rollback:
            raise ValueError(f"Ground write failed: {failure!r}. Restoration could not be verified: "
                             f"{rollback!r}. Leave the receiver idle and check recovery eligibility.") from rollback
        raise ValueError(f"Ground write failed: {failure!r}. Exact pre-operation bytes restored.") from failure
    return len(attempted)


def execute(path, action, plan):
    path = Path(path).absolute()
    replay.need(path.name == replay.GROUND, f"Expected an explicit {replay.GROUND} path")
    replay.need(action in ("verify", "apply", "inverse", "recover"), "Unknown ground action")
    entry(path)
    writing = action != "verify"
    flags = (os.O_RDWR if writing else os.O_RDONLY)
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
    with os.fdopen(os.open(path, flags), "r+b" if writing else "rb", buffering=0) as stream:
        stamps = file_stamps(path, stream.fileno())
        replay.need(stamps[1][4] == plan.size, "Ground TGA length differs")
        if writing:
            lock_writer(stream.fileno(), plan.size)
        initial = inspect(path, stream, plan, allow_partial=action == "recover")
        target = initial
        written = 0
        if writing:
            required = {"apply": "baseline", "inverse": "applied", "recover": "partial"}[action]
            replay.need(initial.state == required, f"{action} requires {required} ground; found {initial.state}")
            state, sha, index = ("applied", plan.applied, 2) if action == "apply" else ("baseline", plan.baseline, 1)
            target = Image(state, sha, tuple(row[index] for row in plan.words))
            written = change(path, stream, plan, initial, target)
    return {"status": "PASS", "action": action, "before_state": initial.state, "after_state": target.state,
            "before_sha256": initial.sha256, "after_sha256": target.sha256,
            "pinned_baseline_sha256": plan.baseline, "pinned_applied_sha256": plan.applied,
            "ledger_words": len(plan.words), "written_words": written, "protected_words": len(plan.protected)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("verify", "apply", "inverse", "recover"))
    parser.add_argument("ground", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args.ground, args.action, load_plan()), indent=2))
    except (OSError, ValueError) as error:
        print(json.dumps({"action": args.action, "status": "REFUSED", "reason": str(error)}))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
