def strip(t):
    """Blank out comments and string/char literals, keeping newlines (Squirrel/Quirrel lexing)."""
    out = []
    i = 0
    n = len(t)
    BS = chr(92)
    while i < n:
        c = t[i]
        if c == '/' and i + 1 < n and t[i + 1] == '/':
            j = t.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == '#':
            j = t.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == '/' and i + 1 < n and t[i + 1] == '*':
            j = t.find('*/', i + 2)
            j = n if j < 0 else j + 2
            out.append('\n' * t.count('\n', i, j))
            i = j
            continue
        if c == '@' and i + 1 < n and t[i + 1] == '"':
            j = i + 2
            while j < n:
                if t[j] == '"':
                    if j + 1 < n and t[j + 1] == '"':
                        j += 2
                        continue
                    break
                j += 1
            out.append('""' + '\n' * t.count('\n', i, j))
            i = j + 1
            continue
        if c == '"' or c == "'":
            j = i + 1
            while j < n and t[j] != c and t[j] != '\n':
                if t[j] == BS:
                    j += 1
                j += 1
            out.append(c + c)
            i = j + 1
            continue
        out.append(c)
        i += 1
    return ''.join(out)
