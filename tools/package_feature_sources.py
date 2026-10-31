#!/usr/bin/env python3
"""Package exact reference bytes as inert compressed JSON, with no extraction."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path


def package(entries_path, output):
    if output.exists():
        raise ValueError("Output must be a new file")
    entries = json.loads(entries_path.read_text(encoding="utf-8-sig"))
    files = {}
    for entry in entries:
        sid = entry["id"]
        if sid in files:
            raise ValueError(f"Duplicate source ID: {sid}")
        data = Path(entry["path"]).read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if sha != entry["sha256"]:
            raise ValueError(f"Source changed or wrong source: {sid}")
        files[sid] = {key: value for key, value in entry.items() if key not in ("id", "path")}
        files[sid].update(bytes=len(data), encoding="gzip+base64",
                          payload=base64.b64encode(gzip.compress(data, compresslevel=9, mtime=0)).decode("ascii"))
    bundle = {"schema": "dlva-feature-source-bundle/1", "role": "inert_reference_sources_not_installed_game_data", "files": files}
    payload = (json.dumps(bundle, indent=2, ensure_ascii=True) + "\n").encode()
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        stream.write(payload)
    return {"file": output.name, "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest(),
            "source_files": len(files), "source_bytes": sum(entry["bytes"] for entry in files.values())}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--entries", type=Path, required=True, help="Local JSON input with ID, path, SHA256 and provenance per file")
    cli.add_argument("--output", type=Path, required=True)
    args = cli.parse_args()
    print(json.dumps(package(args.entries, args.output)))
