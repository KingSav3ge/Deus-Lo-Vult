"""Conservative structural load-context annotations for a Squirrel inventory.

Compound statement boundaries are walked separately from expressions so a loop,
handler or deferred body cannot change the following statement's classification.
This is a lexical inventory, not a compiler, interpreter or runtime path proof.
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
    """Inventory calls with explicit statement extents and load-context evidence."""
    pairs, parents, stack = {}, {}, []
    for i, (kind, value, line) in enumerate(parsed):
        parents[i] = stack[-1] if stack else None
        if kind == "symbol" and value in ("(", "{", "["):
            stack.append(i)
        elif kind == "symbol" and value in (")", "}", "]"):
            if not stack or parsed[stack[-1]][1] != {")": "(", "}": "{", "]": "["}[value]:
                raise PortError(f"Unbalanced Squirrel delimiter at line {line}")
            pairs[stack.pop()] = i
    if stack:
        raise PortError("Unclosed Squirrel delimiter")
    found, dynamic = [], []

    def value(i):
        return parsed[i][1] if 0 <= i < len(parsed) else None

    def symbol(i, token):
        return 0 <= i < len(parsed) and parsed[i][0] == "symbol" and value(i) == token

    def header(start, end):
        if not symbol(start, "(") or pairs[start] >= end:
            raise PortError("Missing or incomplete control-flow header")
        return (start + 1, pairs[start]), pairs[start] + 1

    def enclosing_end(start, end):
        parent = parents[start]
        return min(end, pairs[parent]) if parent is not None else end

    def closure(start, end):
        """Separate creation-time headers from the deferred function expression."""
        end = enclosing_end(start, end)
        params, headers = start + 1, []
        while params < end and not symbol(params, "("):
            if symbol(params, "["):
                close = pairs[params]
                headers.append((params+1, close))
                params = close + 1
            else:
                params += 1  # Optional declared name and namespace qualifiers.
        arguments, body_start = header(params, end)
        headers.append(arguments)
        if symbol(start, "@"):
            stop = generic_end(body_start, end, stop_comma=True, consume_semicolon=False)
            if stop <= body_start:
                raise PortError("Missing lambda body")
            return {"start": start, "kind": "lambda", "end": stop,
                    "headers": headers, "body_span": (body_start, stop)}
        body = statement(body_start, end)
        return {"start": start, "kind": "function", "end": body["end"], "headers": headers, "body": body}

    def is_closure(i):
        return symbol(i, "@") or (parsed[i][0] == "identifier" and value(i) == "function")

    def continues_line(previous, current, ternary_depth):
        before = value(previous)
        # A complete postfix expression ends at a newline; a prefix still needs
        # an operand. The tokenizer retains each punctuation character.
        postfix = False
        if before in ("+", "-") and symbol(previous-1, before):
            operand = previous-2
            postfix = operand >= 0 and (parsed[operand][0] in ("identifier", "string")
                                        or value(operand) in (")", "]")
                                        or str(value(operand)).isdigit())
        previous_operator = (parsed[previous][0] == "symbol" and before in
                             ("=", "<", ">", "+", "-", "*", "/", "%", "!", "~", "?", ":", "&", "|", "^", ",", "."))
        previous_keyword = parsed[previous][0] == "identifier" and before in ("in", "instanceof", "typeof", "clone", "delete", "resume")
        following_operator = (parsed[current][0] == "symbol" and value(current) in
                              ("=", "<", ">", "+", "-", "*", "/", "%", "&", "|", "^", "?", ",", ".", "(", "[", "{"))
        following_comparison = symbol(current, "!") and symbol(current+1, "=")
        following_colon = (ternary_depth > 0 and symbol(current, ":")
                           and not symbol(current+1, ":") and not symbol(current-1, ":"))
        return (previous_operator and not postfix) or previous_keyword or following_operator or following_comparison or following_colon

    def generic_end(start, end, stop_comma=False, consume_semicolon=True):
        stop = start
        ternary_depth = 0
        while stop < end:
            if any(symbol(stop, s) for s in (")", "]", "}")):
                break
            if stop_comma and symbol(stop, ","):
                break
            if stop > start and parsed[stop][0] == "identifier" and value(stop) in ("else", "catch", "case", "default"):
                break
            if stop > start and parsed[stop][2] > parsed[stop-1][2]:
                if not continues_line(stop-1, stop, ternary_depth):
                    break
            if symbol(stop, ";"):
                return stop + int(consume_semicolon)
            if is_closure(stop):
                item = closure(stop, end)
                stop = item["end"]
                if symbol(stop-1, ";"):
                    return stop
                continue
            if symbol(stop, "?"):
                ternary_depth += 1
            elif symbol(stop, ":") and not symbol(stop-1, ":") and not symbol(stop+1, ":"):
                ternary_depth = max(0, ternary_depth-1)
            if any(symbol(stop, s) for s in ("(", "{", "[")):
                stop = pairs[stop] + 1
            else:
                stop += 1
        return max(start + 1, stop)

    def sequence(start, end):
        nodes = []
        while start < end:
            item = statement(start, end)
            nodes.append(item)
            start = item["end"]
        return nodes

    def statement(start, end):
        if start >= end:
            raise PortError("Missing statement body")
        first = value(start)
        node = {"start": start}
        if symbol(start, ";"):
            return {**node, "kind": "empty", "end": start + 1}
        if symbol(start, "{"):
            close = pairs[start]
            return {**node, "kind": "block", "end": close + 1, "children": sequence(start+1, close)}
        if first == "if" and parsed[start][0] == "identifier":
            condition, body_start = header(start+1, end)
            body = statement(body_start, end)
            after = body["end"]
            other = None
            if value(after) == "else":
                other = statement(after+1, end)
                after = other["end"]
            return {**node, "kind": "if", "end": after, "condition": condition, "body": body, "other": other}
        if first in ("for", "foreach", "while") and parsed[start][0] == "identifier":
            condition, body_start = header(start+1, end)
            body = statement(body_start, end)
            return {**node, "kind": "loop", "end": body["end"], "condition": condition, "body": body}
        if first == "do" and parsed[start][0] == "identifier":
            body = statement(start+1, end)
            after = body["end"]
            if value(after) != "while":
                raise PortError("Missing do/while condition")
            condition, after = header(after+1, end)
            return {**node, "kind": "loop", "end": after + int(symbol(after, ";")), "condition": condition, "body": body}
        if first == "switch" and parsed[start][0] == "identifier":
            condition, body_start = header(start+1, end)
            if not symbol(body_start, "{"):
                raise PortError("Missing switch body")
            body = statement(body_start, end)
            return {**node, "kind": "loop", "end": body["end"], "condition": condition, "body": body}
        if first in ("case", "default") and parsed[start][0] == "identifier":
            stop = start + 1
            while stop < end and not symbol(stop, ":"):
                if any(symbol(stop, s) for s in ("(", "{", "[")):
                    stop = pairs[stop] + 1
                else:
                    stop += 1
            if stop >= end:
                raise PortError("Missing switch label colon")
            return {**node, "kind": "expression", "end": stop + 1, "span": (start+1, stop)}
        if first == "try" and parsed[start][0] == "identifier":
            body = statement(start+1, end)
            after = body["end"]
            if value(after) != "catch":
                raise PortError("Missing try/catch handler")
            _, handler_start = header(after+1, end)
            handler = statement(handler_start, end)
            rethrow = any(t[0] == "identifier" and t[1] == "throw" for t in parsed[handler["start"]:handler["end"]])
            return {**node, "kind": "try", "end": handler["end"], "body": body, "handler": handler,
                    "catch_line": parsed[after][2], "rethrow": rethrow}
        if first == "function" and parsed[start][0] == "identifier":
            return closure(start, end)
        if first == "class" and parsed[start][0] == "identifier":
            body_start = start + 1
            while body_start < end and not symbol(body_start, "{"):
                if any(symbol(body_start, s) for s in ("(", "[")):
                    body_start = pairs[body_start] + 1
                else:
                    body_start += 1
            if body_start >= end:
                raise PortError("Missing class body")
            body = statement(body_start, end)
            return {**node, "kind": "deferred", "end": body["end"], "condition": (start+1, body_start), "body": body}
        stop = generic_end(start, end)
        return {**node, "kind": "expression", "end": stop, "span": (start, stop)}

    def call(i, context):
        kind, name, line = parsed[i]
        if kind != "identifier" or name != "require":
            return
        if symbol(i-1, "."):
            return  # Object methods do not establish loader calls.
        root = symbol(i-1, ":") and symbol(i-2, ":")
        callee_start, argument_open, wrappers = i-2 if root else i, i+1, 0
        while symbol(callee_start-1, "(") and pairs[callee_start-1] == argument_open:
            callee_start -= 1
            argument_open += 1
            wrappers += 1
        if not symbol(argument_open, "("):
            return
        evidence = context or [{"kind": "top_level", "reason": "uncaught literal load-context call"}]
        record = {"line": line, "requirement": requirement(context), "evidence": evidence,
                  "call_form": "root_qualified" if root else "unqualified"}
        if wrappers:
            record["callee_parentheses"] = wrappers
        if pairs[argument_open] == argument_open+2 and parsed[argument_open+1][0] == "string":
            found.append({"name": value(argument_open+1), **record})
        else:
            dynamic.append({**record, "status": "dynamic_or_nonliteral_require_needs_review"})

    def expression(start, end, context):
        # Deferred expressions have their own extents, including unbraced bodies.
        surface, items, i = [], [], start
        while i < end:
            if is_closure(i):
                item = closure(i, end)
                items.append(("closure", item))
                i = item["end"]
            elif symbol(i, "{"):
                items.append(("brace", i))
                i = pairs[i] + 1
            else:
                surface.append(i)
                items.append(("token", i))
                i += 1
        if any(any(symbol(i, s) for s in ("?", "&", "|")) for i in surface):
            context = context + [{"kind": "guard", "value": None, "reason": "unevaluated expression control flow"}]
        for kind, item in items:
            if kind == "closure":
                annotate(item, context)
            elif kind == "brace":
                i = item
                nested = context + [{"kind": "unknown", "reason": "function/table/nested scope not evaluated"}]
                for child in sequence(i+1, pairs[i]):
                    annotate(child, nested)
            else:
                call(item, context)

    def annotate(node, context):
        kind = node["kind"]
        if kind == "block":
            for child in node["children"]:
                annotate(child, context)
        elif kind == "expression":
            expression(*node["span"], context)
        elif kind == "if":
            expression(*node["condition"], context)
            condition = parsed[slice(*node["condition"])]
            literal = None
            if len(condition) == 1 and condition[0][0] == "identifier":
                literal = {"true": True, "false": False}.get(condition[0][1])
            guard = {"kind": "guard", "value": literal, "expression": " ".join(t[1] for t in condition),
                     "line": parsed[node["start"]][2]}
            annotate(node["body"], context + [guard])
            if node["other"]:
                annotate(node["other"], context + [{**guard, "value": None if literal is None else not literal, "branch": "else"}])
        elif kind in ("loop", "deferred"):
            scope = context + [{"kind": "unknown", "reason": "unmodelled control-flow statement" if kind == "loop" else "function/class invocation not evaluated"}]
            expression(*node["condition"], scope)
            annotate(node["body"], scope)
        elif kind in ("function", "lambda"):
            for span in node["headers"]:
                expression(*span, context)
            scope = context + [{"kind": "unknown", "reason": "lambda invocation path not evaluated" if kind == "lambda" else "function/class invocation not evaluated"}]
            if kind == "lambda":
                expression(*node["body_span"], scope)
            else:
                annotate(node["body"], scope)
        elif kind == "try":
            handling = {"kind": "unknown" if node["rethrow"] else "caught", "line": node["catch_line"],
                        "reason": "catch may rethrow" if node["rethrow"] else "catch without lexical throw; fallback outcome untested"}
            annotate(node["body"], context + [handling])
            annotate(node["handler"], context + [{"kind": "guard", "value": None, "reason": "catch executes on exception"}])

    for node in sequence(0, len(parsed)):
        annotate(node, [])
    return found, dynamic
