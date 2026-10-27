"""Revisa las plantillas generadas antes de entregarlas.

    pip install lupa
    python3 aevo-fx/generador/validar.py

Comprueba que:
  * cada .setting se lee como Lua (igual que lo lee Fusion);
  * cada conexión y cada control publicado apunta a un nodo y parámetro que existen;
  * cada parámetro que se usa existe de verdad en ese nodo: aparece en macros
    reales (parametros_conocidos.json) o es un control propio (UserControls);
  * las expresiones Lua compilan y solo nombran nodos y parámetros que existen;
  * las expresiones del Custom Tool usan funciones y variables válidas, en orden.
"""

import glob
import json
import os
import re
import sys

import lupa

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from leer_setting import load_setting  # noqa: E402
import customexpr  # noqa: E402

KNOWN = json.load(open(os.path.join(HERE, "parametros_conocidos.json"), encoding="utf-8"))

# Parámetros que no salen en el corpus pero se usan con evidencia de otra fuente.
INFERRED = {
    ("StyledTextFollower", "CharacterSizeX"): "aparece en un ejemplo del foro de Blackmagic (Follower + BezierSpline)",
    ("StyledTextFollower", "CharacterSizeY"): "par de CharacterSizeX (mismo grupo Size X/Y del Follower)",
}

MAIN_INPUTS = {"Effects": 1, "Transitions": 2, "Titles": 0, "Generators": 0}
OUTPUTS = {"BezierSpline": {"Value"}, "StyledTextFollower": {"StyledText"}}
IMAGE_INPUTS = {"Input", "Image1", "Image2", "Background", "Foreground"}
LUA_WORDS = {
    "and", "or", "not", "local", "return", "if", "then", "else", "elseif", "end", "true", "false", "nil",
    "time", "comp", "math", "iif", "Point", "floor", "min", "max", "abs", "sin", "cos", "pi", "exp", "sqrt",
}

lua = lupa.LuaRuntime()
compile_lua = lua.eval("function(src) local f, err = load(src, 'expr', 't', {}) if f then return 'ok' end return err end")


def known_inputs(kind):
    s = set(KNOWN["inputs"].get(kind, {})) | set(KNOWN["publicados"].get(kind, {}))
    s |= {k[1] for k in INFERRED if k[0] == kind}
    return s


def lua_identifiers(code):
    code = re.sub(r'"(?:\\.|[^"\\])*"', '""', code)
    refs = re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\s*([.:])\s*([A-Za-z_][A-Za-z0-9_]*)?", code)
    bare = []
    for m in re.finditer(r"(?<![.:\w])([A-Za-z_][A-Za-z0-9_]*)", code):
        bare.append(m.group(1))
    locals_ = set(re.findall(r"\blocal\s+([A-Za-z_][A-Za-z0-9_]*)", code))
    getvalue = re.findall(r'([A-Za-z_][A-Za-z0-9_]*):GetValue\("([A-Za-z0-9_]+)"', code)
    return refs, bare, locals_, getvalue


def check_file(path):
    errors, notes = [], []
    kind = os.path.basename(os.path.dirname(path))
    text = open(path, encoding="utf-8").read()
    try:
        data = load_setting(text, os.path.basename(path))
    except SyntaxError as e:
        return [f"no se puede leer: {e}"], notes

    top = {k: v for k, v in data["Tools"].items() if k != "__ctor"}
    if len(top) != 1:
        errors.append("debe haber un solo grupo arriba")
    gname, group = next(iter(top.items()))
    if group.get("__ctor") != "GroupOperator":
        errors.append("el nodo de arriba no es un GroupOperator")
    if data.get("ActiveTool") != gname:
        errors.append("ActiveTool no coincide con el grupo")

    tools = {k: v for k, v in group["Tools"].items() if k != "__ctor"}
    controls_of = {}
    for name, t in tools.items():
        uc = t.get("UserControls") or {}
        controls_of[name] = {k for k in uc if k != "__ctor"}

    def has_input(tool_name, inp):
        t = tools[tool_name]
        kind_ = t["__ctor"]
        return inp in known_inputs(kind_) or inp in controls_of[tool_name] or inp in (t.get("Inputs") or {})

    # --- entradas y salidas del grupo
    ins = {k: v for k, v in group["Inputs"].items() if k != "__ctor"}
    mains = [k for k in ins if k.startswith("MainInput")]
    if len(mains) != MAIN_INPUTS[kind]:
        errors.append(f"{kind} necesita {MAIN_INPUTS[kind]} entradas de imagen y tiene {len(mains)}")
    published = set()
    for k, v in ins.items():
        op, src = v.get("SourceOp"), v.get("Source")
        if op not in tools:
            errors.append(f"{k}: el nodo «{op}» no existe")
            continue
        if not has_input(op, src):
            errors.append(f"{k}: «{op}» no tiene el parámetro «{src}»")
        if (op, src) in published:
            errors.append(f"{k}: «{op}.{src}» está publicado dos veces")
        published.add((op, src))
        tin = (tools[op].get("Inputs") or {}).get(src)
        if isinstance(tin, dict) and "Expression" in tin:
            errors.append(f"{k}: «{op}.{src}» tiene expresión, no se puede publicar")
        if k.startswith("MainInput") and isinstance(tin, dict) and "SourceOp" in tin:
            errors.append(f"{k}: «{op}.{src}» ya está conectado por dentro")
    outs = group["Outputs"]
    mo = outs.get("MainOutput1")
    if not mo or mo.get("SourceOp") not in tools:
        errors.append("falta MainOutput1 o apunta a un nodo que no existe")

    # --- nodos
    used = {mo.get("SourceOp")} if mo else set()
    for name, t in tools.items():
        kind_ = t["__ctor"]
        if kind_ == "BezierSpline":
            continue
        if kind_ not in KNOWN["inputs"]:
            errors.append(f"{name}: tipo de nodo «{kind_}» sin evidencia")
        tinputs = {k: v for k, v in (t.get("Inputs") or {}).items() if k != "__ctor"}
        for inp, v in tinputs.items():
            if not has_input(name, inp) or (inp not in known_inputs(kind_) and inp not in controls_of[name]):
                errors.append(f"{name}: parámetro «{inp}» no aparece en ningún {kind_} real")
            if (kind_, inp) in INFERRED:
                notes.append(f"{name}.{inp}: {INFERRED[(kind_, inp)]}")
            if not isinstance(v, dict):
                continue
            if "SourceOp" in v:
                src_op = v["SourceOp"]
                used.add(src_op)
                if src_op not in tools:
                    errors.append(f"{name}.{inp}: conecta a «{src_op}», que no existe")
                else:
                    want = OUTPUTS.get(tools[src_op]["__ctor"], {"Output"})
                    if v.get("Source") not in want:
                        errors.append(f"{name}.{inp}: «{src_op}» no tiene la salida «{v.get('Source')}»")
            if "Expression" in v:
                errors += check_expression(name, inp, v["Expression"], tools, has_input)
            if kind_ == "Custom" and isinstance(v.get("Value"), str) and re.match(r"(Red|Green|Blue|Alpha)Expression|Setup\d|Intermediate\d", inp):
                pass
        if kind_ == "Custom":
            errors += check_custom(name, tinputs)
    for name, t in tools.items():
        if name not in used and t["__ctor"] != "BezierSpline":
            errors.append(f"{name}: nadie usa su salida")
    # todo nodo de imagen debe recibir algo: del grupo (MainInput), de otro nodo, o generar su propia imagen
    fed = {v.get("SourceOp") for k, v in ins.items() if k.startswith("MainInput")}
    for name, t in tools.items():
        kind_ = t["__ctor"]
        if kind_ in ("Background", "TextPlus", "BezierSpline", "StyledTextFollower"):
            continue
        tin = t.get("Inputs") or {}
        if name not in fed and not any(isinstance(v, dict) and "SourceOp" in v and k in IMAGE_INPUTS for k, v in tin.items()):
            errors.append(f"{name}: no recibe ninguna imagen")
    return errors, notes


def check_expression(tool, inp, code, tools, has_input):
    errs = []
    src = code[1:] if code.startswith(":") else "return " + code
    res = compile_lua(src)
    if res != "ok":
        errs.append(f"{tool}.{inp}: la expresión Lua no compila: {res}")
        return errs
    refs, bare, locals_, getvalue = lua_identifiers(code[1:] if code.startswith(":") else code)
    for a, sep, b in refs:
        if a in tools and sep == "." and b:
            if b not in ("X", "Y") and not has_input(a, b):
                errs.append(f"{tool}.{inp}: «{a}.{b}» no existe")
    for a, b in getvalue:
        if a not in tools or not has_input(a, b):
            errs.append(f"{tool}.{inp}: GetValue de «{a}.{b}» no existe")
    for word in bare:
        if word in LUA_WORDS or word in locals_ or word in tools or word in ("X", "Y", "GetValue"):
            continue
        if not has_input(tool, word):
            errs.append(f"{tool}.{inp}: «{word}» no es un parámetro de {tool}")
    return errs


def check_custom(name, ins):
    errs = []
    defined = set()
    order = [f"Setup{i}" for i in range(1, 5)] + [f"Intermediate{i}" for i in range(1, 9)] + \
            ["RedExpression", "GreenExpression", "BlueExpression", "AlphaExpression"]
    for key in order:
        v = ins.get(key)
        if isinstance(v, dict) and isinstance(v.get("Value"), str):
            try:
                node = customexpr.parse(v["Value"])
            except customexpr.ParseError as e:
                errs.append(f"{name}.{key}: {e}")
                continue
            for p in customexpr.check(node, defined):
                errs.append(f"{name}.{key}: {p}")
            for var in re.findall(r"\b(n[1-8])\b", v["Value"]):
                if f"NumberIn{var[1]}" not in ins:
                    errs.append(f"{name}.{key}: usa {var} pero NumberIn{var[1]} no tiene valor")
        if key.startswith("Setup"):
            defined.add("s" + key[5:])
        elif key.startswith("Intermediate"):
            defined.add("i" + key[12:])
    return errs


def main():
    files = sorted(glob.glob(os.path.join(ROOT, "plantillas", "Edit", "*", "*.setting")))
    total = 0
    for f in files:
        errors, notes = check_file(f)
        rel = os.path.relpath(f, ROOT)
        print(("OK   " if not errors else "MAL  ") + rel)
        for e in errors:
            print("     ✗ " + e)
        for n in notes:
            print("     · " + n)
        total += len(errors)
    print(f"\n{len(files)} plantillas, {total} problemas")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
