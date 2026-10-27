"""Serializador mínimo de plantillas de Fusion (.setting).

Escribe el mismo formato Lua que guarda Fusion cuando exportas un macro:
un GroupOperator con sus InstanceInput/InstanceOutput y los nodos adentro.
"""


class FuID:
    def __init__(self, name):
        self.name = name


class Raw:
    """Texto Lua que se escribe tal cual."""

    def __init__(self, text):
        self.text = text


class Point:
    def __init__(self, x, y):
        self.x, self.y = x, y


class Link:
    """Conexión a la salida de otro nodo o modificador."""

    def __init__(self, op, source="Output"):
        self.op, self.source = op, source


class Expr:
    """Valor con expresión (Simple Expression de Fusion, en Lua)."""

    def __init__(self, expression, value=0):
        self.expression, self.value = expression, value


def lua_str(s):
    out = s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n").replace("\r", "")
    return f'"{out}"'


def lua_key(k):
    if isinstance(k, int):
        return f"[{k}]"
    if k.isidentifier():
        return k
    return f"[{lua_str(k)}]"


def lua_num(v):
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, int):
        return str(v)
    r = repr(float(v))
    if r.endswith(".0"):
        r = r[:-2]
    return r


def value(v, ind):
    pad = "\t" * ind
    if isinstance(v, Raw):
        return v.text
    if isinstance(v, FuID):
        return f"FuID {{ {lua_str(v.name)} }}"
    if isinstance(v, Point):
        return f"{{ {lua_num(v.x)}, {lua_num(v.y)} }}"
    if isinstance(v, bool) or isinstance(v, (int, float)):
        return lua_num(v)
    if isinstance(v, str):
        return lua_str(v)
    if isinstance(v, (list, tuple)):
        inner = ", ".join(value(x, ind + 1) for x in v)
        return f"{{ {inner} }}"
    if isinstance(v, dict):
        if not v:
            return "{ }"
        lines = ["{"]
        for k, x in v.items():
            lines.append(f"{pad}\t{lua_key(k)} = {value(x, ind + 1)},")
        lines.append(f"{pad}}}")
        return "\n".join(lines)
    raise TypeError(f"no sé escribir {type(v)}: {v!r}")


def ctor(name, fields, ind, ordered=False):
    pad = "\t" * ind
    head = f"{name} {{" if not ordered else f"{name}() {{"
    if not fields:
        return head + " }"
    lines = [head]
    for k, x in fields:
        lines.append(f"{pad}\t{lua_key(k)} = {x},")
    lines.append(f"{pad}}}")
    return "\n".join(lines)


def input_value(v, ind):
    """Un Input { ... } dentro de Inputs de un nodo."""
    if isinstance(v, Link):
        return ctor("Input", [("SourceOp", lua_str(v.op)), ("Source", lua_str(v.source))], ind)
    if isinstance(v, Expr):
        return ctor("Input", [("Value", value(v.value, ind + 1)), ("Expression", lua_str(v.expression))], ind)
    return ctor("Input", [("Value", value(v, ind + 1))], ind)


class Tool:
    def __init__(self, kind, name, inputs=None, controls=None, pos=(0, 0), extra=None):
        self.kind = kind
        self.name = name
        self.inputs = dict(inputs or {})
        self.controls = list(controls or [])  # lista de (id, dict de UserControl)
        self.pos = pos
        self.extra = dict(extra or {})

    def render(self, ind):
        fields = [("CtrlWZoom", "false")]
        for k, v in self.extra.items():
            fields.append((k, value(v, ind + 1)))
        if self.inputs:
            ins = [(k, input_value(v, ind + 2)) for k, v in self.inputs.items()]
            fields.append(("Inputs", ctor("", ins, ind + 1).lstrip()))
        if self.kind not in MODIFIER_KINDS:
            fields.append(("ViewInfo", f"OperatorInfo {{ Pos = {{ {lua_num(self.pos[0])}, {lua_num(self.pos[1])} }} }}"))
        if self.controls:
            ucs = [(cid, value(spec, ind + 2)) for cid, spec in self.controls]
            fields.append(("UserControls", ctor("ordered", ucs, ind + 1, ordered=True)))
        return ctor(self.kind, fields, ind)


MODIFIER_KINDS = {"BezierSpline", "StyledTextFollower", "PolyPath"}


class Spline:
    """BezierSpline con claves {frame: (valor, LH, RH, flags)}."""

    def __init__(self, name, keys, color=(180, 120, 250)):
        self.name = name
        self.kind = "BezierSpline"
        self.keys = keys
        self.color = color
        self.inputs = {}
        self.controls = []

    def render(self, ind):
        pad = "\t" * ind
        lines = [f"BezierSpline {{",
                 f"{pad}\tSplineColor = {{ Red = {self.color[0]}, Green = {self.color[1]}, Blue = {self.color[2]} }},",
                 f"{pad}\tCtrlWZoom = false,",
                 f"{pad}\tKeyFrames = {{"]
        for frame, k in sorted(self.keys.items()):
            parts = [lua_num(k["v"])]
            if "LH" in k:
                parts.append(f"LH = {{ {lua_num(k['LH'][0])}, {lua_num(k['LH'][1])} }}")
            if "RH" in k:
                parts.append(f"RH = {{ {lua_num(k['RH'][0])}, {lua_num(k['RH'][1])} }}")
            if k.get("linear"):
                parts.append("Flags = { Linear = true }")
            lines.append(f"{pad}\t\t[{lua_num(frame)}] = {{ {', '.join(parts)} }},")
        lines.append(f"{pad}\t}}")
        lines.append(f"{pad}}}")
        return "\n".join(lines)


def eased_spline(name, points, color=(180, 120, 250)):
    """points: lista de (frame, valor). Curvas suaves con tiradores a 1/3
    y planos en los extremos (slow in / slow out entre cada par de claves)."""
    keys = {}
    for i, (f, v) in enumerate(points):
        k = {"v": v}
        if i > 0:
            pf, pv = points[i - 1]
            k["LH"] = (f - (f - pf) / 3.0, v)
        if i < len(points) - 1:
            nf, nv = points[i + 1]
            k["RH"] = (f + (nf - f) / 3.0, v)
        keys[f] = k
    return Spline(name, keys, color)


class Ctrl:
    """Control publicado en el Inspector (InstanceInput del grupo)."""

    def __init__(self, op, source, name=None, default=None, group=None, page=None, **kw):
        self.op, self.source, self.name = op, source, name
        self.default, self.group, self.page = default, group, page
        self.kw = kw


class Template:
    def __init__(self, name, kind, tools, controls, inputs=(), output=None, description=""):
        self.name = name              # nombre del grupo (identificador)
        self.kind = kind              # Effects / Transitions / Titles / Generators
        self.tools = tools
        self.controls = controls
        self.inputs = list(inputs)    # [(op, input)] -> MainInput1, MainInput2
        self.output = output          # (op, output)
        self.description = description

    def render(self, title):
        ind = 2
        ins = []
        for i, (op, src) in enumerate(self.inputs, 1):
            ins.append((f"MainInput{i}", ctor("InstanceInput", [("SourceOp", lua_str(op)), ("Source", lua_str(src))], ind + 2)))
        for i, c in enumerate(self.controls, 1):
            f = [("SourceOp", lua_str(c.op)), ("Source", lua_str(c.source))]
            if c.name:
                f.append(("Name", lua_str(c.name)))
            if c.page:
                f.append(("Page", lua_str(c.page)))
            if c.group is not None:
                f.append(("ControlGroup", lua_num(c.group)))
            if c.default is not None:
                if isinstance(c.default, Point):
                    f.append(("DefaultX", lua_num(c.default.x)))
                    f.append(("DefaultY", lua_num(c.default.y)))
                elif isinstance(c.default, str):
                    f.append(("DefaultText", lua_str(c.default)))
                else:
                    f.append(("Default", lua_num(c.default)))
            for k, v in c.kw.items():
                f.append((k, value(v, ind + 3)))
            ins.append((f"Input{i}", ctor("InstanceInput", f, ind + 2)))
        outs = [("MainOutput1", ctor("InstanceOutput", [("SourceOp", lua_str(self.output[0])), ("Source", lua_str(self.output[1]))], ind + 2))]
        tools = [(t.name, t.render(ind + 2)) for t in self.tools]
        group = ctor("GroupOperator", [
            ("CtrlWZoom", "false"),
            ("Inputs", ctor("ordered", ins, ind + 1, ordered=True)),
            ("Outputs", ctor("", outs, ind + 1).lstrip()),
            ("ViewInfo", "GroupInfo { Pos = { 0, 0 } }"),
            ("Tools", ctor("ordered", tools, ind + 1, ordered=True)),
        ], ind)
        # Sin comentarios antes de la llave: así empiezan las plantillas del Edit page.
        body = ctor("", [("Tools", ctor("ordered", [(self.name, group)], 1, ordered=True)),
                         ("ActiveTool", lua_str(self.name))], 0).lstrip()
        return body + "\n"


# --- Ayudas para UserControls -------------------------------------------------

def slider(name, default, lo, hi, allowed=None, integer=False, page="Controls"):
    d = {
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "SliderControl",
        "INP_Default": default,
        "INP_MinScale": lo,
        "INP_MaxScale": hi,
        "ICS_ControlPage": page,
    }
    if allowed:
        d["INP_MinAllowed"], d["INP_MaxAllowed"] = allowed
    if integer:
        d["INP_Integer"] = True
    return d


def checkbox(name, default, page="Controls"):
    return {
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "CheckboxControl",
        "INP_Integer": True,
        "INP_Default": default,
        "ICS_ControlPage": page,
    }


def combo(name, options, default=0, page="Controls"):
    d = {i + 1: {"CCS_AddString": o} for i, o in enumerate(options)}
    d.update({
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "ComboControl",
        "INP_Integer": True,
        "INP_Default": default,
        "INP_MinAllowed": 0,
        "INP_MaxAllowed": len(options) - 1,
        "CC_LabelPosition": "Horizontal",
        "ICS_ControlPage": page,
    })
    return d


def color(name, channel, default, group, page="Controls"):
    d = {
        "LINKID_DataType": "Number",
        "INPID_InputControl": "ColorControl",
        "IC_ControlGroup": group,
        "IC_ControlID": channel,
        "INP_Default": default,
        "CLRC_ColorSpace": 0,
        "ICS_ControlPage": page,
    }
    if channel == 0:
        d["LINKS_Name"] = name
    return d


def hidden(name, page="Controls"):
    """Control interno que solo guarda un cálculo (no se publica en el Inspector)."""
    return {
        "LINKS_Name": name,
        "LINKID_DataType": "Number",
        "INPID_InputControl": "SliderControl",
        "INP_Default": 0,
        "INP_MinScale": 0,
        "INP_MaxScale": 1,
        "ICS_ControlPage": page,
    }
