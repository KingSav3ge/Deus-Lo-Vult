"""Build the Religious War panel modules: splice screens/*.nut into copies of the live modules
(and the staged BB-port dlva_realm.nut), write stage/script/modules and BASE.json (live hashes)."""
import hashlib, json, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[1]
GAME = pathlib.Path(r"C:/Program Files (x86)/Steam/steamapps/common/Medieval II Total War")
LIVE = GAME / "script/modules"
REALM_SRC = ROOT.parent / "claude-bb-port-20261205/stage/script/modules/dlva_realm.nut"
OUT = ROOT / "stage/script/modules"
SCR = ROOT / "screens"
SEP = "// ---------------------------------------------------------------- "
END = '} catch (e) { log("onFrame unavailable: " + e) }\n'
KIT_TOGGLE = 'function dlva_{m}_toggle() {{ try {{ return ::dlvaUI.kit.toggle("{id}") }} catch (e) {{ return false }} }}'

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def must_replace(s, old, new, name):
    if s.count(old) != 1: sys.exit(f"{name}: expected one '{old[:60]}', found {s.count(old)}")
    return s.replace(old, new)
def splice(s, start, name, screen, to_end=False):
    i = s.find(start)
    if i < 0 or s.count(start) != 1: sys.exit(f"{name}: start marker not unique")
    if to_end: return s[:i] + screen
    j = s.find(END, i)
    if j < 0: sys.exit(f"{name}: end marker missing")
    return s[:i] + screen + s[j + len(END):]

def build():
    OUT.mkdir(parents=True, exist_ok=True)
    base = {}
    nl = lambda p: p.read_text(encoding="utf-8").replace("\r\n", "\n")
    # faiths
    p = LIVE / "dlva_faiths.nut"; base["script/modules/dlva_faiths.nut"] = sha(p); s = nl(p)
    s = splice(s, SEP + "screen\n", "faiths", nl(SCR / "faiths.nut"))
    s = must_replace(s, "log(text); ui.toast = text; ui.toastFrames = 600", "log(text); try { ::dlvaUI.kit.toast(text, 600) } catch (e) {}", "faiths")
    s = must_replace(s, "function dlva_faiths_toggle() { ui.open = !ui.open; return ui.open }", KIT_TOGGLE.format(m="faiths", id="faiths"), "faiths")
    s = must_replace(s, '// Screen:   "Faiths" button on the campaign map (top right) or console', '// Screen:   the faiths medallion on the right edge of the campaign map, or console', "faiths")
    yield "dlva_faiths.nut", s
    # victories
    p = LIVE / "dlva_victories.nut"; base["script/modules/dlva_victories.nut"] = sha(p); s = nl(p)
    s = splice(s, SEP + "progress for the screen\n", "victories", nl(SCR / "victories.nut"))
    s = must_replace(s, 'ui.toast = "Victory: " + title; ui.toastFrames = 600', 'try { ::dlvaUI.kit.toast("Victory: " + title, 600) } catch (e) {}', "victories")
    s = must_replace(s, "function dlva_victories_toggle() { ui.open = !ui.open; return ui.open }", KIT_TOGGLE.format(m="victories", id="victories"), "victories")
    s = must_replace(s, '// Screen: "Victories" button under "Faiths" (top right), or console', '// Screen: the crown medallion on the right edge of the campaign map, or console', "victories")
    yield "dlva_victories.nut", s
    # tech
    p = LIVE / "dlva_tech.nut"; base["script/modules/dlva_tech.nut"] = sha(p); s = nl(p)
    s = splice(s, SEP + "screen\n", "tech", nl(SCR / "tech.nut"))
    s = must_replace(s, 'ui.toast = "New technique: " + t.name; ui.toastFrames = 600', 'try { ::dlvaUI.kit.toast("New technique: " + t.name, 600) } catch (e) {}', "tech")
    s = must_replace(s, '{ ui.toast = "Open-ocean storms batter our fleet: our hulls are not built for the deep sea."; ui.toastFrames = 600 }',
                     '{ try { ::dlvaUI.kit.toast("Open-ocean storms batter our fleet: our hulls are not built for the deep sea.", 600) } catch (e) {} }', "tech")
    yield "dlva_tech.nut", s
    # realm (from the BB port stage)
    base["script/modules/dlva_realm.nut"] = None   # new file on live: must not exist, or match the bb-port stage
    base["bbport/dlva_realm.nut"] = sha(REALM_SRC)
    s = nl(REALM_SRC)
    s = splice(s, SEP + "screen\n", "realm", nl(SCR / "realm.nut"), to_end=True)
    s = must_replace(s, '// Screen: "Realm" button under "Technology", or sq ::dlva_realm_toggle().', '// Screen: the scales medallion on the right edge of the campaign map, or sq ::dlva_realm_toggle().', "realm")
    yield "dlva_realm.nut", s
    build.base = base

if __name__ == "__main__":
    CRLF = bytes([13, 10])
    eol = {n: CRLF in (LIVE / n).read_bytes() for n in ["dlva_faiths.nut", "dlva_victories.nut", "dlva_tech.nut"]}
    eol["dlva_realm.nut"] = CRLF in REALM_SRC.read_bytes()
    for name, s in build():
        if re.search(r"\bui\.(open|toastFrames|canvas)\b", s) and name != "dlva_faiths.nut":
            print("note:", name, "still mentions old ui fields")
        (OUT / name).write_bytes((s.replace("\n", "\r\n") if eol[name] else s).encode("utf-8"))
        print("wrote", name, hashlib.sha256((OUT / name).read_bytes()).hexdigest()[:8])
    base = build.base
    base["script/modules/dlva_00_ui_compat.nut"] = sha(LIVE / "dlva_00_ui_compat.nut")
    ov = GAME / "script/ui/dlva_ui_compat.nut"
    base["script/ui/dlva_ui_compat.nut"] = sha(ov) if ov.exists() else None
    (ROOT / "BASE.json").write_text(json.dumps(base, indent=1))
    print("BASE.json written")
