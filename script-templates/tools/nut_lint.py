"""Crude Squirrel lint: bracket balance outside strings/comments, unterminated strings, and identifiers used but never defined.
usage: python nut_lint.py FILE"""
import sys, re
s = open(sys.argv[1], encoding="utf-8").read()
stack = []; i = 0; line = 1; n = len(s); code = []
pairs = {")": "(", "]": "[", "}": "{"}
while i < n:
    c = s[i]
    if c == "\n": line += 1
    if s.startswith("//", i): j = s.find("\n", i); i = n if j < 0 else j; continue
    if s.startswith("/*", i): j = s.find("*/", i); line += s[i:j].count("\n"); i = j + 2; continue
    if c in "\"'":
        j = i + 1
        while j < n and s[j] != c:
            if s[j] == "\\": j += 1
            if s[j] == "\n": print(f"line {line}: newline in string"); break
            j += 1
        code.append(" "); i = j + 1; continue
    if c in "([{": stack.append((c, line))
    elif c in ")]}":
        if not stack or stack[-1][0] != pairs[c]: print(f"line {line}: unmatched {c} (open {stack[-1] if stack else None})"); sys.exit(1)
        stack.pop()
    code.append(c); i += 1
if stack: print("unclosed:", stack[-5:]); sys.exit(1)
src = "".join(code)
defined = set(re.findall(r"\blocal\s+function\s+(\w+)", src)) | set(re.findall(r"\blocal\s+(\w+)", src)) | set(re.findall(r"^function\s+(\w+)", src, re.M))
defined |= set(re.findall(r"function\s*\(([^)]*)\)", src) and sum([[p.split("=")[0].strip() for p in a.split(",")] for a in re.findall(r"function\s*\w*\s*\(([^)]*)\)", src)], []))
defined |= set(re.findall(r"foreach\s*\(\s*(\w+)\s*(?:,\s*(\w+))?\s+in", src) and sum([list(t) for t in re.findall(r"foreach\s*\(\s*(\w+)\s*(?:,\s*(\w+))?\s+in", src)], []))
defined |= set(re.findall(r"catch\s*\(\s*(\w+)", src))
kw = set("""local function return if else foreach for while in try catch null true false this delete typeof
 break continue throw class extends constructor static clone resume yield enum const base rawin instanceof println getroottable""".split())
used = set(re.findall(r"(?<![\.\w:])([A-Za-z_]\w*)\s*\(", src))
undef = sorted(u for u in used if u not in defined and u not in kw)
print("brackets OK; called but not defined locally:", undef)
