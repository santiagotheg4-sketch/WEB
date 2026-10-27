"""Lector de las expresiones del Custom Tool de Fusion.

Lo usan el validador (para revisar funciones y variables) y el emulador
(para calcular la imagen con numpy). Gramática: números, variables, llamadas
a funciones, unarios - y !, y los operadores ^  * / %  + -  < > <= >= == !=  && ||.
Los ángulos de sin/cos/tan van en GRADOS, como en Fusion.
"""

import re

TOKEN = re.compile(r"\s*(?:(\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?|([A-Za-z_][A-Za-z0-9_]*)|(&&|\|\||<=|>=|==|!=|[-+*/%^()<>!,]))")

FUNCS = {
    "if": 3, "abs": 1, "floor": 1, "int": 1, "sqrt": 1, "min": 2, "max": 2,
    "sin": 1, "cos": 1, "tan": 1, "atan2": 2, "clamp": 1, "rands": 3,
}
SAMPLERS = re.compile(r"^get([rgba])([1-3])([bwd])$")
VARS = re.compile(r"^(x|y|w|h|e|[rgbac][1-3]|n[1-8]|p[1-4][xy]|s[1-4]|i[1-8])$")

BINARY = [
    ("||",), ("&&",), ("==", "!="), ("<", ">", "<=", ">="), ("+", "-"), ("*", "/", "%"),
]


class ParseError(Exception):
    pass


def tokenize(src):
    pos, out = 0, []
    src = src.rstrip()
    while pos < len(src):
        m = TOKEN.match(src, pos)
        if not m or m.end() == pos:
            raise ParseError(f"carácter inesperado en «{src[pos:pos + 12]}»")
        num, ident, op = m.groups()
        if num is not None:
            out.append(("num", float(m.group(0).strip())))
        elif ident is not None:
            out.append(("id", ident))
        else:
            out.append(("op", op))
        pos = m.end()
    return out


class Parser:
    def __init__(self, src):
        self.toks = tokenize(src)
        self.i = 0

    def peek(self):
        return self.toks[self.i] if self.i < len(self.toks) else (None, None)

    def take(self, op=None):
        t = self.peek()
        if op is not None and t != ("op", op):
            raise ParseError(f"se esperaba «{op}»")
        self.i += 1
        return t

    def parse(self):
        node = self.binary(0)
        if self.i != len(self.toks):
            raise ParseError(f"sobra «{self.toks[self.i][1]}»")
        return node

    def binary(self, level):
        if level == len(BINARY):
            return self.power()
        left = self.binary(level + 1)
        while self.peek()[0] == "op" and self.peek()[1] in BINARY[level]:
            op = self.take()[1]
            left = ("bin", op, left, self.binary(level + 1))
        return left

    def power(self):
        base = self.unary()
        if self.peek() == ("op", "^"):
            self.take()
            return ("bin", "^", base, self.power())
        return base

    def unary(self):
        t = self.peek()
        if t == ("op", "-"):
            self.take()
            return ("neg", self.unary())
        if t == ("op", "!"):
            self.take()
            return ("not", self.unary())
        if t == ("op", "+"):
            self.take()
            return self.unary()
        return self.atom()

    def atom(self):
        kind, v = self.take()
        if kind == "num":
            return ("num", v)
        if kind == "op" and v == "(":
            node = self.binary(0)
            self.take(")")
            return node
        if kind == "id":
            if self.peek() == ("op", "("):
                self.take()
                args = []
                if self.peek() != ("op", ")"):
                    args.append(self.binary(0))
                    while self.peek() == ("op", ","):
                        self.take()
                        args.append(self.binary(0))
                self.take(")")
                return ("call", v, args)
            return ("var", v)
        raise ParseError(f"no esperaba «{v}»")


def parse(src):
    return Parser(src).parse()


def check(node, defined):
    """Devuelve una lista de problemas (funciones o variables desconocidas)."""
    problems = []

    def walk(n):
        k = n[0]
        if k == "var":
            if not VARS.match(n[1]):
                problems.append(f"variable desconocida «{n[1]}»")
            elif n[1][0] in "is" and n[1][1:].isdigit() and n[1] not in defined:
                problems.append(f"«{n[1]}» se usa antes de calcularse")
        elif k == "call":
            name, args = n[1], n[2]
            if name in FUNCS:
                if len(args) != FUNCS[name]:
                    problems.append(f"{name}() recibe {FUNCS[name]} valores y le pasé {len(args)}")
            elif SAMPLERS.match(name):
                if len(args) != 2:
                    problems.append(f"{name}() recibe 2 valores")
            else:
                problems.append(f"función desconocida «{name}»")
            for a in args:
                walk(a)
        elif k == "bin":
            walk(n[2])
            walk(n[3])
        elif k in ("neg", "not"):
            walk(n[1])

    walk(node)
    return problems
