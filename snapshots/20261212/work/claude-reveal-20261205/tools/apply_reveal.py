"""Insert (or replace) the DLVA REVEAL block in campaign_script.txt.

  python apply_reveal.py stage <campaign_script.txt> <out dir>   build a staged copy from any base file
  python apply_reveal.py install                                 patch the LIVE file (backup + RECEIPT)
  python apply_reveal.py rollback <backup dir>                   put the backed-up file back

The block goes right after '; DLVA AI v4 END' (or before the first monitor if that marker is gone),
so it chains on whichever campaign_script is live, including the staged Novgorod/Mosul change.
"""
import hashlib, json, shutil, sys, time
from pathlib import Path

LIVE = Path("C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War/mods/Deus_Lo_Vult_Ascendance_Beta_1180/data/world/maps/campaign/imperial_campaign/campaign_script.txt")
HERE = Path(__file__).resolve().parent.parent
BLOCK = HERE / "out" / "reveal_block.txt"
BEGIN, END = "; DLVA REVEAL BEGIN", "; DLVA REVEAL END"

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def patched(text):
    lines = text.replace("\r\n", "\n").split("\n")
    if any(l.startswith(BEGIN) for l in lines):           # replace an older block
        a = next(i for i, l in enumerate(lines) if l.startswith(BEGIN))
        b = next(i for i, l in enumerate(lines) if l.startswith(END))
        del lines[a:b + 1]
    blk = BLOCK.read_text(encoding="latin-1").replace("\r\n", "\n").rstrip("\n").split("\n")
    at = next((i + 1 for i, l in enumerate(lines) if l.startswith("; DLVA AI v4 END")), None)
    if at is None: at = next(i for i, l in enumerate(lines) if l.startswith("monitor_event"))
    lines[at:at] = [""] + blk
    return "\r\n".join(lines)

def check(text):
    """Structural checks: balanced if/end_if and monitor/end_monitor, block once, script ends right."""
    ls = [l.split(";")[0].strip() for l in text.split("\r\n")]
    depth_if = depth_mon = 0
    for n, l in enumerate(ls, 1):
        w = l.split()
        if not w: continue
        if w[0] in ("monitor_event", "monitor_conditions"): depth_mon += 1
        elif w[0] == "end_monitor": depth_mon -= 1
        elif w[0] == "if": depth_if += 1
        elif w[0] == "end_if": depth_if -= 1
        assert depth_if >= 0 and depth_mon >= 0, f"unbalanced at line {n}"
    assert depth_if == 0 and depth_mon == 0, "unbalanced if/monitor"
    assert text.count(BEGIN) == 1 and text.count(END) == 1
    tail = [l for l in ls if l][-2:]
    assert tail == ["wait_monitors", "end_script"], tail

def stage(base, outdir):
    outdir = Path(outdir); outdir.mkdir(parents=True, exist_ok=True)
    t = patched(Path(base).read_bytes().decode("latin-1")); check(t)
    (outdir / "campaign_script.txt").write_bytes(t.encode("latin-1"))
    json.dump({"base": str(base), "base_sha256": sha(base), "out_sha256": sha(outdir / "campaign_script.txt")},
              open(outdir / "BASE.json", "w"), indent=1)
    print("staged", outdir / "campaign_script.txt", sha(outdir / "campaign_script.txt")[:8], "on", sha(base)[:8])

def install():
    bdir = HERE / ("backup-" + time.strftime("%Y%m%d-%H%M%S")); bdir.mkdir()
    before = sha(LIVE); shutil.copy2(LIVE, bdir / "campaign_script.txt")
    t = patched(LIVE.read_bytes().decode("latin-1")); check(t)
    LIVE.write_bytes(t.encode("latin-1"))
    rec = {"when_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "file": str(LIVE),
           "before_sha256": before, "after_sha256": sha(LIVE), "block_sha256": sha(BLOCK)}
    json.dump(rec, open(bdir / "RECEIPT.json", "w"), indent=1); print(json.dumps(rec, indent=1))

def rollback(bdir):
    rec = json.load(open(Path(bdir) / "RECEIPT.json"))
    assert sha(LIVE) == rec["after_sha256"], "live file changed since install; restore by hand"
    shutil.copy2(Path(bdir) / "campaign_script.txt", LIVE); print("restored", sha(LIVE)[:8])

if __name__ == "__main__":
    c = sys.argv[1]
    if c == "stage": stage(sys.argv[2], sys.argv[3])
    elif c == "install": install()
    elif c == "rollback": rollback(sys.argv[2])
