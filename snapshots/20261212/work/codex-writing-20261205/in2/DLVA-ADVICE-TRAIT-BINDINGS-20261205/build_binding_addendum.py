"""Inventory exact references to the drafted advice and trait localization keys."""

import csv
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "Deus-Lo-Vult" / "runtime-overlay" / "files" / "data"
PINS = {}


def records(filename):
    body = (DATA / filename).read_bytes()
    PINS[filename] = {"bytes": len(body), "sha256": sha256(body).hexdigest()}
    for number, row in enumerate(body.decode("ascii").splitlines(), 1):
        fields = row.partition(";")[0].split()
        if fields:
            yield number, fields


def advice_records():
    consumers = defaultdict(list)
    triggers = defaultdict(list)
    audio = defaultdict(list)
    timing = defaultdict(list)
    thread = item = trigger = game_area = ""
    for line, fields in records("export_descr_advice.txt"):
        token = fields[0]
        if token == "Trigger":
            trigger = f"{fields[1]}:{line}"
        elif token == "AdviceThread":
            if trigger:
                triggers[fields[1]].append(f"{trigger}→{line}")
            else:
                thread, item, game_area = fields[1], "", ""
        elif token == "GameArea":
            game_area = fields[1]
        elif token == "Item":
            item = fields[1]
        elif token in {"Title", "Text"} and item and not trigger:
            consumers[fields[1]].append((thread, game_area, item, token, line))

    audio_key = folder = ""
    for line, fields in records("export_descr_sounds_advice.txt"):
        if fields[0] == "text":
            audio_key, folder = fields[1], ""
        elif fields[0] == "folder":
            folder = fields[1]
        elif len(fields) == 1 and fields[0].lower().endswith((".mp3", ".wav")):
            audio[audio_key].append(f"{line}:{folder}/{fields[0]}")

    for line, fields in records("export_descr_advice_timing.txt"):
        if len(fields) == 2:
            timing[fields[0]].append(f"{line}:{fields[1]}")
    return consumers, triggers, audio, timing


def trait_records():
    result = defaultdict(list)
    trait = level = ""
    for line, fields in records("export_descr_character_traits.txt"):
        token = fields[0]
        if token == "Trait":
            trait, level = fields[1], ""
        elif token == "Level":
            level = fields[1]
        elif token in {"Description", "GainMessage", "LoseMessage", "EffectsDescription", "Epithet"}:
            result[fields[1]].append(f"{trait}/{level}/{token}:{line}")
    return result


def main():
    consumers, triggers, audio, timing = advice_records()
    traits = trait_records()
    with (HERE / "DELTA.tsv").open(encoding="utf-8", newline="") as source:
        draft = list(csv.DictReader(source, delimiter="\t"))
    counts = Counter()
    with (HERE / "BINDINGS.tsv").open("w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output, delimiter="\t", lineterminator="\n")
        writer.writerow(["file", "key", "draft_status", "source_consumers", "static_trigger_refs",
                         "audio_routes", "timing_rows", "qualification"])
        for row in draft:
            filename, key, status = (row[field] for field in ("file", "key", "status"))
            if filename == "export_advice.txt":
                items = consumers[key]
                refs = [f"{thread}/{area}/{item}/{token}:{line}" for thread, area, item, token, line in items]
                trigger_refs = sorted({ref for thread, *_ in items for ref in triggers[thread]})
                counts.update({"advice_rows": 1, "advice_consumer_found": bool(items),
                               "advice_static_trigger_found": bool(trigger_refs),
                               "advice_audio_route_found": bool(audio[key]),
                               "advice_timing_found": bool(timing[key])})
                if "Initial_Advice" in key:
                    counts.update({"legacy_opening_advice_rows": 1,
                                   "legacy_opening_static_trigger_found": bool(trigger_refs)})
                pending = ["LIVE_PROVIDER_UNVERIFIED"]
                if not items:
                    pending.append("SOURCE_CONSUMER_UNRESOLVED")
                elif not trigger_refs:
                    pending.append("SOURCE_TRIGGER_UNRESOLVED")
                if audio[key] or timing[key]:
                    pending.append("REVIEW_VOICE_AND_TIMING")
                writer.writerow([filename, key, status, " | ".join(refs), " | ".join(trigger_refs),
                                 " | ".join(audio[key]), " | ".join(timing[key]), " | ".join(pending)])
            elif filename == "export_VnVs.txt":
                counts.update({"trait_rows": 1, "trait_consumer_found": bool(traits[key])})
                qualification = "LIVE_PROVIDER_UNVERIFIED" if traits[key] else "SOURCE_CONSUMER_UNRESOLVED"
                writer.writerow([filename, key, status, " | ".join(traits[key]), "", "", "", qualification])
    if (counts["advice_rows"], counts["trait_rows"]) != (98, 100):
        raise ValueError(f"Unexpected binding audit scope: {counts}")
    result = {"input_pins": PINS, "delta_sha256": sha256((HERE / "DELTA.tsv").read_bytes()).hexdigest(),
              "counts": dict(counts), "native_readback": "NOT_RUN"}
    (HERE / "BINDINGS-RECEIPT.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
