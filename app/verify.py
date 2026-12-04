"""Check bounded school maths in a killable worker; uncertain results remain explicit."""

import ast
import atexit
import multiprocessing as mp
import operator
import re
import threading
import unicodedata
from app.i18n import digits

Unverifiable = None
_NAMES = set("x y z a b c d k m n p q r t u v pi e sqrt sin cos tan cot sec cosec csc log ln abs".split())
_FUNCS = set("sqrt sin cos tan cot sec cosec csc log ln abs".split())
_TOKEN = re.compile(r"\d+(?:\.\d+)?|\.\d+|[a-zA-Z]+|\*\*|[()+*/-]")
_lock = threading.Lock()
_worker = None
_pipe = None


def normalize(text):
    text = digits(text).translate(
        str.maketrans(
            {
                "²": "^2",
                "³": "^3",
                "½": "(1/2)",
                "¼": "(1/4)",
                "¾": "(3/4)",
                "√": "sqrt",
                "π": "pi",
                "−": "-",
                "–": "-",
                "—": "-",
                "‒": "-",
                "×": "*",
                "÷": "/",
                "·": "*",
                "⁄": "/",
            }
        )
    )
    text = (
        unicodedata.normalize("NFKC", text)
        .replace(r"\left", "")
        .replace(r"\right", "")
        .replace(r"\times", "*")
        .replace(r"\cdot", "*")
    )
    for _ in range(3):
        text = re.sub(r"\\(?:d?frac|tfrac)\{([^{}]+)\}\{([^{}]+)\}", r"((\1)/(\2))", text)
    text = re.sub(r"\\sqrt\{([^{}]+)\}", r"sqrt(\1)", text)
    text = re.sub(r"sqrt\s*(\d+)", r"sqrt(\1)", text)
    text = re.sub(r"(\d+(?:\.\d+)?)°", r"(\1*pi/180)", text)
    text = re.sub(r"(\d+(?:\.\d+)?)%", r"(\1/100)", text)
    return text.strip().replace("^", "**")


def _parse(source, denominators):
    import sympy as sp

    if not source or len(source) > 200:
        raise ValueError
    source = normalize(source)
    if re.search(r"\d[eE][+-]?\d", source):
        raise ValueError
    tokens = _TOKEN.findall(source)
    if "".join(tokens) != re.sub(r"\s+", "", source) or len(tokens) > 100:
        raise ValueError
    depth = 0
    pieces = []
    previous = ""
    for t in tokens:
        if t.isalpha() and t not in _NAMES:
            raise ValueError
        depth += (t == "(") - (t == ")")
        if not 0 <= depth <= 12:
            raise ValueError
        if (previous == ")" or previous.isalpha() or previous[:1].isdigit()) and (
            t == "(" or t.isalpha() or t[:1].isdigit()
        ):
            if not (previous in _FUNCS and t == "("):
                pieces.append("*")
        pieces.append(t)
        previous = t
    if depth:
        raise ValueError
    tree = ast.parse("".join(pieces), mode="eval")
    if sum(isinstance(n, ast.Pow) for n in ast.walk(tree)) > 8:
        raise ValueError
    funcs = {k: getattr(sp, {"ln": "log", "abs": "Abs", "cosec": "csc"}.get(k, k)) for k in _FUNCS}

    def convert(node):
        if isinstance(node, ast.Constant) and type(node.value) in (int, float):
            if abs(node.value) > 10**14:
                raise ValueError
            return sp.Rational(str(node.value))
        if isinstance(node, ast.Name) and node.id in _NAMES - _FUNCS:
            return {"pi": sp.pi, "e": sp.E}.get(node.id, sp.Symbol(node.id, real=True))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            v = convert(node.operand)
            return -v if isinstance(node.op, ast.USub) else v
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id in funcs
            and len(node.args) == 1
        ):
            return funcs[node.func.id](convert(node.args[0]))
        if isinstance(node, ast.BinOp):
            if isinstance(node.op, ast.Pow):
                power = node.right
                if isinstance(power, ast.UnaryOp):
                    power = power.operand
                if (
                    not isinstance(power, ast.Constant)
                    or abs(power.value) > 100
                    or any(isinstance(n, ast.Pow) for n in ast.walk(node.left))
                ):
                    raise ValueError
            a, b = convert(node.left), convert(node.right)
            if isinstance(node.op, ast.Div) or isinstance(node.op, ast.Pow) and b.is_negative:
                denominators.append(b if isinstance(node.op, ast.Div) else a)
            return {
                ast.Add: operator.add,
                ast.Sub: operator.sub,
                ast.Mult: operator.mul,
                ast.Div: operator.truediv,
                ast.Pow: operator.pow,
            }[type(node.op)](a, b)
        raise ValueError

    result = convert(tree.body)
    if result.has(sp.zoo, sp.oo, -sp.oo, sp.nan):
        raise ValueError
    return result


def _set(lhs, rhs, var):
    import sympy as sp

    excluded = []
    x = _parse(var, [])
    if not isinstance(x, sp.Symbol):
        raise ValueError
    residual = _parse(lhs, excluded) - _parse(rhs, excluded)
    result = sp.solveset(residual, x, domain=sp.S.Reals)
    for den in excluded:
        result -= sp.solveset(den, x, domain=sp.S.Reals)
    if result.has(sp.ConditionSet):
        raise ValueError
    return result


def _equal(a, b):
    import sympy as sp

    left, right = _parse(a, []), _parse(b, [])
    difference = sp.simplify(left - right)
    if difference == 0:
        return True
    variables = sorted(difference.free_symbols, key=str)
    if not variables:
        return abs(complex(difference.evalf())) < 1e-9
    checks = 0
    for x in [-3.7, -0.49, 0.31, 1.83, 2.49, 5.71]:
        val = difference.subs({s: x + 0.31 * i for i, s in enumerate(variables)}).evalf()
        if val.is_finite:
            if abs(complex(val)) > 1e-9:
                return False
            checks += 1
    return True if checks >= 4 else None


def _do(op, args):
    import sympy as sp

    if op == "parse":
        return str(_parse(args[0], []))
    if op == "equal":
        return _equal(*args)
    if op == "solve":
        result = _set(*args)
        if result == sp.S.EmptySet:
            return []
        if result == sp.S.Reals:
            return ["all real numbers"]
        if isinstance(result, sp.FiniteSet):
            return sorted(str(v) for v in result)
        return None
    if op == "line_roots":
        line, var = args
        line = normalize(line).replace("+/-", "±").replace("+-", "±")
        lhs, _, rhs = line.partition("=")
        alternatives = values(rhs)
        if lhs.strip() == var and len(alternatives) > 1:
            roots = [_parse(term, []) for term in alternatives]
            if all(root.is_real and not root.free_symbols for root in roots):
                return sorted({str(root) for root in roots})
            return None
        # Only expand a single sign pair. Multiple signs may be correlated.
        if line.count("±") > 1:
            return None
        variants = [line.replace("±", sign) for sign in ("+", "-")] if "±" in line else [line]
        found = sp.S.EmptySet
        for variant in variants:
            left, right = variant.split("=")
            if (_parse(left, []).free_symbols | _parse(right, []).free_symbols) != {
                sp.Symbol(var, real=True)
            }:
                return None
            found |= _set(left, right, var)
        return (
            sorted(str(value) for value in found) if isinstance(found, sp.FiniteSet) or not found else None
        )
    if op == "arithmetic":
        expressions = [_parse(piece, []) for piece in args[0].split("=")]
        if len(expressions) < 2 or any(expr.free_symbols for expr in expressions):
            return None
        return next(
            (
                (str(expressions[i - 1]), i)
                for i, expr in enumerate(expressions[1:], 1)
                if sp.simplify(expr - expressions[i - 1]).is_zero is False
            ),
            None,
        )
    if op == "steps":
        a, b = args
        left, right = a.split("="), b.split("=")
        if len(left) == len(right) == 2:
            syms = set.union(*[_parse(p, []).free_symbols for p in left + right])
            if len(syms) == 1:
                v = str(next(iter(syms)))
                return _set(*left, v) == _set(*right, v)
        return _equal(a, b)
    if op == "answers":
        left, right = args
        if len(left) != len(right):
            return False
        remaining = list(right)
        for value in left:
            for i, v in enumerate(remaining):
                if value == v or _equal(value, v):
                    remaining.pop(i)
                    break
            else:
                return False
        return True
    if op == "system":
        eqs, names = args
        variables = [_parse(v, []) for v in names]
        if len(variables) > 3 or len(eqs) > 3:
            return None
        expr = [_parse(e.split("=")[0], []) - _parse(e.split("=")[1], []) for e in eqs]
        result = sp.linsolve(expr, variables)
        if len(result) == 1:
            return [str(v) for v in next(iter(result))]
    return None


def _serve(pipe):
    import sympy  # noqa: F401

    pipe.send("ready")
    while True:
        try:
            op, args = pipe.recv()
        except EOFError:
            return
        try:
            result = _do(op, args)
        except Exception:
            result = None
        pipe.send(result)


def _stop():
    global _worker, _pipe
    if _worker:
        _worker.terminate()
        _worker.join(1)
        _worker = None
    if _pipe:
        _pipe.close()
        _pipe = None


atexit.register(_stop)


def _call(op, *args):
    global _worker, _pipe
    with _lock:
        try:
            if not _worker or not _worker.is_alive():
                _stop()
                ctx = mp.get_context("spawn")
                _pipe, child = ctx.Pipe()
                _worker = ctx.Process(target=_serve, args=(child,), daemon=True)
                _worker.start()
                child.close()
                if not _pipe.poll(12):
                    raise TimeoutError
                _pipe.recv()
            _pipe.send((op, args))
            if not _pipe.poll(2):
                raise TimeoutError
            return _pipe.recv()
        except (OSError, EOFError, TimeoutError):
            _stop()
            return None


def parse_safe(s):
    return _call("parse", s)


def equal(a, b):
    return _call("equal", a, b)


def solve_equation(lhs, rhs="0", var="x"):
    return _call("solve", lhs, rhs, var)


def line_roots(line, var):
    return _call("line_roots", line, var)


def arithmetic_error(line):
    return _call("arithmetic", line)


def same_solution_set(a, b):
    return _call("steps", a, b)


def step_equivalent(a, b):
    if re.search(r"±|\+-|\+/-|\bor\b|\band\b|या|और", a + " " + b):
        variables = set(re.findall(r"\b[a-z]\b", normalize(a + " " + b)))
        if len(variables) == 1:
            variable = variables.pop()
            left, right = line_roots(a, variable), line_roots(b, variable)
            if left is not None and right is not None:
                return answers_match(left, right)
    return same_solution_set(a, b)


def values(s):
    chunks = re.split(r"\s*(?:,|;|\bor\b|\band\b|या|और)\s*", s.strip(), flags=re.I)
    return [re.sub(r"^[a-z]\s*=\s*", "", v.strip()) for v in chunks if v.strip()]


def answers_match(student, reference):
    left = values(student) if isinstance(student, str) else student
    right = values(reference) if isinstance(reference, str) else reference
    return _call("answers", left, right)


def check_spec(check, answers):
    if not check:
        return None
    if check.kind == "value":
        return equal(check.expr, answers[0]) if len(answers) == 1 else False
    actual = (
        solve_equation(check.lhs, check.rhs, check.var)
        if check.kind == "equation"
        else _call("system", check.eqs, check.vars)
    )
    return answers_match(actual, answers) if actual is not None else None
