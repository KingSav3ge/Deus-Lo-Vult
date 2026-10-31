"""Conservative load-context annotations for a lexical Squirrel inventory.

Only literal true/false guards are evaluated. Function bodies, flag expressions,
catch rethrows and unmodelled scopes retain uncertainty; this is not a parser or
an assertion about the engine's execution path.
"""
from absorb_campaign_features import PortError


def requirement(context):
    if any(c.get("value") is False for c in context):
        return "disabled"
    if any(c.get("kind") == "caught" for c in context):
        return "optional"
    if any(c.get("kind") == "unknown" for c in context):
        return "unknown"
    if any(c.get("kind") == "guard" and c.get("value") is None for c in context):
        return "conditional"
    return "required"


def combine(inherited, local):
    if "disabled" in (inherited, local):
        return "disabled"
    for state in ("optional", "unknown", "conditional"):
        if state in (inherited, local):
            return state
    return "required"


def annotate_imports(parsed):
    """Return literal/dynamic calls with scope evidence and conservative states."""
    pairs, stack = {}, []
    for i, (kind, value, line) in enumerate(parsed):
        if kind == "symbol" and value in ("(", "{", "["):
            stack.append(i)
        elif kind == "symbol" and value in (")", "}", "]"):
            if not stack or parsed[stack[-1]][1] != {")": "(", "}": "{", "]": "["}[value]:
                raise PortError(f"Unbalanced Squirrel delimiter at line {line}")
            start = stack.pop()
            pairs[start] = i
    if stack:
        raise PortError("Unclosed Squirrel delimiter")
    found, dynamic = [], []

    def value(i):
        return parsed[i][1] if i < len(parsed) else None

    def call(i, context):
        kind, name, line = parsed[i]
        if kind != "identifier" or name != "require" or value(i+1) != "(":
            return
        if i and value(i-1) in (".", ":"):
            return  # Member methods are not established loader calls.
        evidence = context or [{"kind": "top_level", "reason": "uncaught literal load-context call"}]
        record = {"line": line, "requirement": requirement(context), "evidence": evidence}
        if pairs[i+1] == i+3 and parsed[i+2][0] == "string":
            found.append({"name": value(i+2), **record})
        else:
            dynamic.append({**record, "status": "dynamic_or_nonliteral_require_needs_review"})

    def expression(start, end, context):
        if any(parsed[i][0] == "symbol" and value(i) == "@" for i in range(start, end)):
            context = context + [{"kind": "unknown", "reason": "lambda invocation path not evaluated"}]
        # Short-circuit and ternary execution is not evaluated.
        if any(parsed[i][0] == "symbol" and value(i) in ("?", "&", "|") for i in range(start, end)):
            context = context + [{"kind": "guard", "value": None, "reason": "unevaluated expression control flow"}]
        i = start
        while i < end:
            call(i, context)
            if parsed[i][0] == "symbol" and value(i) == "{":
                sequence(i+1, pairs[i], context + [{"kind": "unknown", "reason": "function/table/nested scope not evaluated"}])
                i = pairs[i] + 1
            else:
                i += 1

    def sequence(start, end, context):
        while start < end:
            start = statement(start, end, context)

    def statement(start, end, context):
        first = value(start)
        if first == ";":
            return start + 1
        if first == "{" and parsed[start][0] == "symbol":
            sequence(start+1, pairs[start], context)
            return pairs[start] + 1
        if first == "if" and value(start+1) == "(":
            close = pairs[start+1]
            expression(start+2, close, context)
            condition = parsed[start+2:close]
            literal = None
            if len(condition) == 1 and condition[0][0] == "identifier":
                literal = {"true": True, "false": False}.get(condition[0][1])
            guard = {"kind": "guard", "value": literal,
                     "expression": " ".join(t[1] for t in condition), "line": parsed[start][2]}
            after = statement(close+1, end, context + [guard])
            if value(after) == "else":
                other = {**guard, "value": None if literal is None else not literal, "branch": "else"}
                after = statement(after+1, end, context + [other])
            return after
        if first == "try" and value(start+1) == "{":
            close = pairs[start+1]
            catch = close + 1
            if value(catch) == "catch" and value(catch+1) == "(":
                body = pairs[catch+1] + 1
                if value(body) == "{":
                    catch_end = pairs[body]
                    rethrow = any(t[0] == "identifier" and t[1] == "throw" for t in parsed[body+1:catch_end])
                    handling = {"kind": "unknown" if rethrow else "caught", "line": parsed[catch][2],
                                "reason": "catch may rethrow" if rethrow else "catch without lexical throw; fallback outcome untested"}
                    sequence(start+2, close, context + [handling])
                    sequence(body+1, catch_end, context + [{"kind": "guard", "value": None, "reason": "catch executes on exception"}])
                    return catch_end + 1
            sequence(start+2, close, context + [{"kind": "unknown", "reason": "unmodelled try handler"}])
            return close + 1
        # Treat a generic statement's nested braces as unknown invocation scopes.
        if first in ("for", "foreach", "while", "do", "switch", "class"):
            context = context + [{"kind": "unknown", "reason": "unmodelled control-flow statement"}]
        stop = start
        while stop < end:
            if stop > start and parsed[stop][0] == "identifier" and value(stop) == "else":
                break
            if stop > start and parsed[stop][2] > parsed[stop-1][2]:
                # Multiline declarations/calls inside delimiters are skipped below.
                if value(stop-1) not in ("=", "<", "-", ",", ".") and value(stop) not in ("{", "("):
                    break
            if parsed[stop][0] == "symbol" and value(stop) == ";":
                stop += 1
                break
            if parsed[stop][0] == "symbol" and value(stop) in ("(", "{", "["):
                stop = pairs[stop] + 1
            else:
                stop += 1
        expression(start, stop, context)
        return max(start+1, stop)

    sequence(0, len(parsed), [])
    return found, dynamic
