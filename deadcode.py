'''Implement a program that detects redundant computations,
dead code, and strength reduction.'''

import re
import ast
import operator

_ALLOWED_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARYOPS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def eval_const_expr(expr):
    """Safely evaluate a constant arithmetic expression using AST."""
    node = ast.parse(expr, mode="eval")

    def _eval(n):
        if isinstance(n, ast.Expression):
            return _eval(n.body)
        if isinstance(n, ast.Constant):  # covers all literals (int, float, str, etc.)
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _ALLOWED_BINOPS:
            left = _eval(n.left)
            right = _eval(n.right)
            return _ALLOWED_BINOPS[type(n.op)](left, right)
        if isinstance(n, ast.UnaryOp) and type(n.op) in _ALLOWED_UNARYOPS:
            return _ALLOWED_UNARYOPS[type(n.op)](_eval(n.operand))
        raise ValueError("Unsupported expression")

    return _eval(node)


def find_names(expr):
    """Return variable names used in an expression."""
    return re.findall(r"\b[a-zA-Z_]\w*\b", expr)


def simplify_strength(expr):
    """Simplify common redundant operations like *1, +0, *0, etc."""
    expr = re.sub(r"\b([a-zA-Z_]\w*|\d+)\s*\*\s*1\b", r"\1", expr)
    expr = re.sub(r"\b1\s*\*\s*([a-zA-Z_]\w*|\d+)\b", r"\1", expr)
    expr = re.sub(r"\b([a-zA-Z_]\w*|\d+)\s*\+\s*0\b", r"\1", expr)
    expr = re.sub(r"\b0\s*\+\s*([a-zA-Z_]\w*|\d+)\b", r"\1", expr)
    expr = re.sub(r"\b([a-zA-Z_]\w*|\d+)\s*\*\s*0\b", "0", expr)
    expr = re.sub(r"\b0\s*\*\s*([a-zA-Z_]\w*|\d+)\b", "0", expr)
    return re.sub(r"\s+", " ", expr).strip()


def optimize_code(code_lines):
    assigns = []
    for line in code_lines:
        s = line.strip()
        if "=" not in s:
            continue
        lhs, rhs = map(str.strip, s.split("=", 1))
        assigns.append({"lhs": lhs, "rhs": rhs})

    
    for a in assigns:
        a["rhs"] = simplify_strength(a["rhs"])
        names = find_names(a["rhs"])
        if not any(re.fullmatch(r"[A-Za-z_]\w*", n) for n in names):
            try:
                val = eval_const_expr(a["rhs"])
                if isinstance(val, float) and val.is_integer():
                    val = int(val)
                a["rhs"] = str(val)
            except Exception:
                pass

  
    alias = {}
    for a in assigns:
        rhs = a["rhs"].strip()

        def _rep(m):
            name = m.group(0)
            return alias.get(name, name)

        rhs = re.sub(r"\b[a-zA-Z_]\w*\b", _rep, rhs)
        a["rhs"] = rhs

        if re.fullmatch(r"[A-Za-z_]\w*", rhs):
            alias[a["lhs"]] = alias.get(rhs, rhs)

  
    for a in assigns:
        a["rhs"] = simplify_strength(a["rhs"])
        names = find_names(a["rhs"])
        if not any(re.fullmatch(r"[A-Za-z_]\w*", n) for n in names):
            try:
                val = eval_const_expr(a["rhs"])
                if isinstance(val, float) and val.is_integer():
                    val = int(val)
                a["rhs"] = str(val)
            except Exception:
                pass

  
    if not assigns:
        return []

    needed = {assigns[-1]["lhs"]}
    final_assigns = []
    for a in reversed(assigns):
        if a["lhs"] in needed:
            final_assigns.append(a)
            for name in find_names(a["rhs"]):
                if re.fullmatch(r"[A-Za-z_]\w*", name):
                    needed.add(name)
    final_assigns.reverse()

    return [f"{a['lhs']} = {a['rhs']}" for a in final_assigns]


input_code = [
    "x = 2 * 8",
    "y = x * 1",
    "z = y + 0",
]

output = optimize_code(input_code)

print("Optimized Code:\n")
for line in output:
    print(line)
