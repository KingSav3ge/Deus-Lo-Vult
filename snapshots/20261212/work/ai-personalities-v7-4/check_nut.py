"""Static checks for a Squirrel/Quirrel .nut without a compiler: bracket balance outside strings and
comments, `base` used as an identifier, and `delete` statements (Quirrel wants rawdelete)."""
import re, sys
from pathlib import Path

src = Path(sys.argv[1]).read_text(encoding="utf-8")
code = []  # source with strings/comments blanked, same length
i, n, line = 0, len(src), 1
stack, problems = [], []
pairs = {")": "(", "]": "[", "}": "{"}
while i < n:
    c = src[i]
    if src.startswith("//", i):
        j = src.find("\n", i); j = n if j < 0 else j
        code.append(" " * (j - i)); i = j; continue
    if src.startswith("/*", i):
        j = src.find("*/", i + 2); j = n if j < 0 else j + 2
        code.append(re.sub(r"[^\n]", " ", src[i:j])); line += src[i:j].count("\n"); i = j; continue
    if c == '"' or (c == "@" and i + 1 < n and src[i + 1] == '"'):
        verbatim = c == "@"; j = i + (2 if verbatim else 1)
        while j < n:
            if not verbatim and src[j] == "\\": j += 2; continue
            if src[j] == '"':
                if verbatim and j + 1 < n and src[j + 1] == '"': j += 2; continue
                break
            if src[j] == "\n" and not verbatim: problems.append(f"line {line}: unterminated string"); break
            j += 1
        seg = src[i:j + 1]; code.append(re.sub(r"[^\n]", " ", seg)); line += seg.count("\n"); i = j + 1; continue
    if c == "'":
        j = src.find("'", i + 1); seg = src[i:j + 1]; code.append(" " * len(seg)); i = j + 1; continue
    if c in "([{": stack.append((c, line))
    elif c in ")]}":
        if not stack or stack[-1][0] != pairs[c]:
            problems.append(f"line {line}: unmatched {c} (open {stack[-1] if stack else None})")
        else: stack.pop()
    if c == "\n": line += 1
    code.append(c); i += 1
for c, l in stack: problems.append(f"line {l}: unclosed {c}")
blank = "".join(code)
for m in re.finditer(r"\bbase\b", blank):
    problems.append(f"line {blank.count(chr(10), 0, m.start()) + 1}: identifier 'base'")
for m in re.finditer(r"\bdelete\b", blank):
    problems.append(f"line {blank.count(chr(10), 0, m.start()) + 1}: 'delete' (use rawdelete)")
# locals used before their definition among the v7.4 helpers
for name in ("FAITH_FAMILY", "faith_family", "family_of"):
    d = re.search(r"local (function )?%s\b" % name, blank)
    u = [m.start() for m in re.finditer(r"\b%s\b" % name, blank)]
    if d is None: problems.append(f"{name} not defined")
    elif u and min(u) < d.start(): problems.append(f"{name} used before definition")
print(f"{len(src.splitlines())} lines, {len(problems)} problems")
for p in problems[:50]: print(" ", p)
sys.exit(1 if problems else 0)
