"""Apply or reverse this packet against the exact installed UI files."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile


PACKET = Path(__file__).resolve().parent
GAME = Path(r"C:\Program Files (x86)\Steam\steamapps\common\Medieval II Total War")
MODULES = (
    "dlva_00_ui_compat",
    "dlva_cultures",
    "dlva_faiths",
    "dlva_realm",
    "dlva_tech",
    "dlva_victories",
)
PATHS = [Path("script", "modules", f"{name}.nut") for name in MODULES]
PATHS.append(Path("script", "ui", "dlva_ui_compat.nut"))


def digest(content):
    return hashlib.sha256(content).hexdigest()


def require_game_closed():
    processes = subprocess.check_output(
        ["powershell.exe", "-NoProfile", "-Command",
         "Get-Process -Name M2EX,medieval2,kingdoms -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName; exit 0"],
        text=True,
    )
    if processes.strip():
        raise SystemExit("Close M2EX before writing the installed panel scripts.")


def replace_file(path, expected, content):
    if path.read_bytes() != expected:
        raise RuntimeError(f"File changed during the operation: {path}")
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=".dlva-panel-", delete=False) as fd:
        temporary = Path(fd.name)
        fd.write(content)
    try:
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def run(mode, installation):
    require_game_closed()
    root = GAME.resolve(strict=True)
    baseline = {p: (PACKET / "baseline" / p).read_bytes() for p in PATHS}
    candidate = {p: (PACKET / "candidate" / p).read_bytes() for p in PATHS}
    if mode == "rollback":
        applied = json.loads(installation.read_text(encoding="utf-8"))
        for p in PATHS:
            pins = applied["files"][p.as_posix()]
            if pins != {"before": digest(baseline[p]), "after": digest(candidate[p])}:
                raise SystemExit(f"The current packet no longer matches the installation receipt: {p}")
        baseline, candidate = candidate, baseline
    for p in PATHS:
        path = root / p
        if path.resolve(strict=True) != path or path.read_bytes() != baseline[p]:
            raise SystemExit(f"Installed baseline mismatch: {p}")

    if mode == "check":
        print(f"{len(PATHS)} installed scripts match the packet baseline.")
        return

    changed = []
    try:
        for p in PATHS:
            replace_file(root / p, baseline[p], candidate[p])
            changed.append(p)
        for p in PATHS:
            if (root / p).read_bytes() != candidate[p]:
                raise RuntimeError(f"Installed readback differs for {p}")
    except Exception:
        for p in reversed(changed):
            replace_file(root / p, candidate[p], baseline[p])
        raise

    now = datetime.now(timezone.utc)
    receipt = PACKET / f"{mode.upper()}-{now:%Y%m%dT%H%M%S%fZ}.json"
    payload = {
        "operation": mode,
        "utc": now.isoformat(),
        "engine_sha256": digest((root / "M2EX.exe").read_bytes()),
        "files": {p.as_posix(): {"before": digest(baseline[p]), "after": digest(candidate[p])} for p in PATHS},
    }
    receipt.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument("--apply", action="store_true")
    action.add_argument("--rollback", type=Path, metavar="RECEIPT")
    options = parser.parse_args()
    run("rollback" if options.rollback else ("apply" if options.apply else "check"), options.rollback)
