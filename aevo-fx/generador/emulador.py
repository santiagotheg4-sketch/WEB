"""Emulador aproximado de Fusion para ver las plantillas sin abrir DaVinci.

Lee los .setting generados (los mismos que se instalan), evalúa las expresiones
Lua de verdad (con lupa) y las del Custom Tool con numpy, y dibuja cada frame.
No es Fusion: los desenfoques, el texto y los modos de fusión son aproximados.
Sirve para comprobar que la lógica (tiempos, curvas, conexiones) hace lo que debe.

    python3 aevo-fx/generador/emulador.py            # todas las plantillas
    python3 aevo-fx/generador/emulador.py "Aevo VHS" # una sola
"""

import glob
import math
import os
import sys

import lupa
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from leer_setting import load_setting  # noqa: E402
import customexpr  # noqa: E402

REF_W = 1920.0  # las medidas en pixeles de las plantillas están pensadas para 1920x1080

DEFAULTS = {
    "Transform": {"Center": (0.5, 0.5), "Pivot": (0.5, 0.5), "Size": 1, "Aspect": 1, "Angle": 0,
                  "Edges": 0, "MotionBlur": 0, "Quality": 2, "ShutterAngle": 180},
    "Merge": {"Center": (0.5, 0.5), "Size": 1, "Angle": 0, "Blend": 1, "ApplyMode": "Normal"},
    "Blur": {"XBlurSize": 1, "YBlurSize": 1, "LockXY": 1, "Blend": 1},
    "DirectionalBlur": {"Type": 0, "Length": 0.05, "Angle": 0, "Center": (0.5, 0.5), "Blend": 1},
    "BrightnessContrast": {"Gain": 1, "Lift": 0, "Gamma": 1, "Contrast": 0, "Brightness": 0,
                           "Saturation": 1, "Low": 0, "High": 1, "ClipBlack": 0, "ClipWhite": 0,
                           "Alpha": 0, "Blend": 1},
    "ColorGain": {"GainRed": 1, "GainGreen": 1, "GainBlue": 1, "Blend": 1},
    "Dissolve": {"Mix": 0},
    "Background": {"TopLeftRed": 0, "TopLeftGreen": 0, "TopLeftBlue": 0, "TopLeftAlpha": 1},
    "Custom": {"Blend": 1, **{f"NumberIn{i}": 0 for i in range(1, 9)},
               **{f"PointIn{i}": (0.5, 0.5) for i in range(1, 5)}},
    "TextPlus": {"Center": (0.5, 0.5), "Size": 0.08, "CharacterSpacing": 1, "Red1": 1, "Green1": 1,
                 "Blue1": 1, "HorizontalLeftCenterRight": 0, "VerticalTopCenterBottom": 0,
                 "Style": "Regular", "StyledText": ""},
    "StyledTextFollower": {"Delay": 0, "Opacity1": 1, "CharacterAngleZ": 0, "CharacterSizeX": 1,
                           "CharacterSizeY": 1},
    "PipeRouter": {},
}

FONT_DIR = "/usr/share/fonts/truetype/dejavu"


def load_font(bold, size):
    for name in (os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
                 "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
                 "arialbd.ttf" if bold else "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default(size)


# --- utilidades de imagen ---------------------------------------------------------

def sample(img, xs, ys, edges=0):
    """Muestreo bilineal en coordenadas de Fusion (0..1, y hacia arriba).
    edges: 0 transparente, 1 repetir, 2 estirar el borde, 3 espejo."""
    H, W = img.shape[:2]
    px = xs * W - 0.5
    py = (1 - ys) * H - 0.5
    if edges == 1:
        px = np.mod(px, W)
        py = np.mod(py, H)
    elif edges == 3:
        px = np.abs(np.mod(px + 0.5, 2 * W) - W) * -1 + W - 0.5
        py = np.abs(np.mod(py + 0.5, 2 * H) - H) * -1 + H - 0.5
    x0 = np.floor(px).astype(int)
    y0 = np.floor(py).astype(int)
    fx = (px - x0)[..., None]
    fy = (py - y0)[..., None]

    def at(xi, yi):
        if edges == 0:
            inside = ((xi >= 0) & (xi < W) & (yi >= 0) & (yi < H))[..., None]
            v = img[np.clip(yi, 0, H - 1), np.clip(xi, 0, W - 1)]
            return v * inside
        if edges == 1:
            return img[np.mod(yi, H), np.mod(xi, W)]
        return img[np.clip(yi, 0, H - 1), np.clip(xi, 0, W - 1)]

    a = at(x0, y0)
    b = at(x0 + 1, y0)
    c = at(x0, y0 + 1)
    d = at(x0 + 1, y0 + 1)
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def grid(W, H):
    xs = (np.arange(W) + 0.5) / W
    ys = 1 - (np.arange(H) + 0.5) / H
    return np.meshgrid(xs, ys)


def gaussian(img, sx, sy):
    def blur1d(a, sigma, axis):
        if sigma < 0.3:
            return a
        r = int(min(sigma * 3, a.shape[axis]))
        k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
        k /= k.sum()
        pad = [(0, 0)] * a.ndim
        pad[axis] = (r, r)
        p = np.pad(a, pad, mode="edge")
        out = np.zeros_like(a)
        for i, kv in enumerate(k):
            sl = [slice(None)] * a.ndim
            sl[axis] = slice(i, i + a.shape[axis])
            out += p[tuple(sl)] * kv
        return out
    return blur1d(blur1d(img, sx, 1), sy, 0)


def over(fg, bg):
    return fg + bg * (1 - fg[..., 3:4])


# --- Lua ----------------------------------------------------------------------------

class LuaBridge:
    def __init__(self, graph):
        self.g = graph
        self.rt = lupa.LuaRuntime(unpack_returned_tuples=True)
        self.stack = []
        self.cache = {}
        rt = self.rt
        rt.execute("""
            function __make_env(resolve)
              local env = {}
              setmetatable(env, { __index = function(_, k) return resolve(k) end })
              return env
            end
            function __point(x, y) return { X = x, Y = y, x, y } end
            function __proxy(get)
              local p = {}
              setmetatable(p, { __index = function(_, k)
                if k == "GetValue" then return function(self, name, t) return get(name, t) end end
                return get(k, nil)
              end })
              return p
            end
            function __iif(c, a, b) if c and c ~= 0 then return a end return b end
        """)
        self.point = rt.globals()["__point"]
        self.iif = rt.globals()["__iif"]
        self.math = rt.globals().math
        self.env = rt.globals()["__make_env"](self.resolve)
        self.proxies = {}

    def to_lua(self, v):
        if isinstance(v, tuple):
            return self.point(v[0], v[1])
        return v

    def resolve(self, name):
        tool, t = self.stack[-1]
        g = self.g
        if name == "time":
            return t
        if name == "comp":
            return self.rt.table_from({"RenderStart": g.start, "RenderEnd": g.end})
        if name == "iif":
            return self.iif
        if name == "Point":
            return self.point
        if name == "math":
            return self.math
        if name == "pi":
            return math.pi
        if name in ("floor", "min", "max", "abs", "sin", "cos", "exp", "sqrt"):
            return self.math[name]
        if name in g.tools:
            if name not in self.proxies:
                def get(inp, tt, _n=name):
                    return self.to_lua(g.value(_n, inp, self.stack[-1][1] if tt is None else tt))
                self.proxies[name] = self.rt.globals()["__proxy"](get)
            return self.proxies[name]
        if g.has_input(tool, name):
            return self.to_lua(g.value(tool, name, t))
        return None

    def run(self, tool, code, t):
        fn = self.cache.get(code)
        if fn is None:
            src = code[1:] if code.startswith(":") else "return " + code
            loader = self.rt.eval("function(src, env) return load(src, 'expr', 't', env) end")
            fn = loader(src, self.env)
            if fn is None:
                raise RuntimeError(f"expresión inválida: {code}")
            self.cache[code] = fn
        self.stack.append((tool, t))
        try:
            res = fn()
        finally:
            self.stack.pop()
        if lupa.lua_type(res) == "table":
            return (float(res["X"]), float(res["Y"]))
        if isinstance(res, bool):
            return 1.0 if res else 0.0
        return float(res) if res is not None else 0.0


# --- Custom Tool --------------------------------------------------------------------

def rands(a, b, seed):
    s = np.asarray(seed, dtype=np.float64)
    h = np.sin(s * 12.9898 + 78.233) * 43758.5453
    u = h - np.floor(h)
    return a + (b - a) * u


def eval_custom(node, env, samplers):
    k = node[0]
    if k == "num":
        return node[1]
    if k == "var":
        return env[node[1]]
    if k == "neg":
        return -eval_custom(node[1], env, samplers)
    if k == "not":
        return (np.asarray(eval_custom(node[1], env, samplers)) == 0).astype(float)
    if k == "bin":
        op = node[1]
        a = eval_custom(node[2], env, samplers)
        b = eval_custom(node[3], env, samplers)
        if op == "+": return a + b
        if op == "-": return a - b
        if op == "*": return a * b
        if op == "/": return a / np.where(np.asarray(b) == 0, 1e-12, b)
        if op == "%": return np.mod(a, b)
        if op == "^": return np.power(np.maximum(a, 0) if np.all(np.asarray(b) % 1 != 0) else a, b)
        if op == "<": return (np.asarray(a) < b).astype(float)
        if op == ">": return (np.asarray(a) > b).astype(float)
        if op == "<=": return (np.asarray(a) <= b).astype(float)
        if op == ">=": return (np.asarray(a) >= b).astype(float)
        if op == "==": return (np.asarray(a) == b).astype(float)
        if op == "!=": return (np.asarray(a) != b).astype(float)
        if op == "&&": return ((np.asarray(a) != 0) & (np.asarray(b) != 0)).astype(float)
        if op == "||": return ((np.asarray(a) != 0) | (np.asarray(b) != 0)).astype(float)
    if k == "call":
        name, args = node[1], node[2]
        v = [eval_custom(a, env, samplers) for a in args]
        if name == "if": return np.where(np.asarray(v[0]) != 0, v[1], v[2])
        if name == "abs": return np.abs(v[0])
        if name in ("floor", "int"): return np.floor(v[0]) if name == "floor" else np.trunc(v[0])
        if name == "sqrt": return np.sqrt(np.maximum(v[0], 0))
        if name == "min": return np.minimum(v[0], v[1])
        if name == "max": return np.maximum(v[0], v[1])
        if name == "sin": return np.sin(np.radians(v[0]))
        if name == "cos": return np.cos(np.radians(v[0]))
        if name == "tan": return np.tan(np.radians(v[0]))
        if name == "atan2": return np.degrees(np.arctan2(v[0], v[1]))
        if name == "clamp": return np.clip(v[0], 0, 1)
        if name == "rands": return rands(v[0], v[1], v[2])
        m = customexpr.SAMPLERS.match(name)
        if m:
            ch = "rgba".index(m.group(1))
            img = samplers[int(m.group(2))]
            edges = {"b": 0, "w": 1, "d": 2}[m.group(3)]
            xs = np.broadcast_to(v[0], env["x"].shape)
            ys = np.broadcast_to(v[1], env["x"].shape)
            return sample(img, xs, ys, edges)[..., ch]
    raise RuntimeError(f"no sé evaluar {node}")


# --- el grafo -------------------------------------------------------------------------

class Graph:
    def __init__(self, path, size=(480, 270), duration=48, inputs=()):
        data = load_setting(open(path, encoding="utf-8").read())
        top = {k: v for k, v in data["Tools"].items() if k != "__ctor"}
        self.name, self.group = next(iter(top.items()))
        self.tools = {k: v for k, v in self.group["Tools"].items() if k != "__ctor"}
        self.W, self.H = size
        self.scale = self.W / REF_W
        self.start, self.end = 0, duration - 1
        self.lua = LuaBridge(self)
        self.memo = {}
        self.external = {}
        for k, v in self.group["Inputs"].items():
            if k.startswith("MainInput"):
                idx = int(k[9:]) - 1
                self.external[(v["SourceOp"], v["Source"])] = inputs[idx]
        out = self.group["Outputs"]["MainOutput1"]
        self.out = out["SourceOp"]
        self.uc_defaults = {}
        for name, t in self.tools.items():
            for cid, spec in (t.get("UserControls") or {}).items():
                if cid != "__ctor" and isinstance(spec, dict):
                    self.uc_defaults[(name, cid)] = spec.get("INP_Default", 0)

    # valores --------------------------------------------------------------------
    def has_input(self, tool, name):
        t = self.tools[tool]
        return (name in (t.get("Inputs") or {}) or (tool, name) in self.uc_defaults
                or name in DEFAULTS.get(t["__ctor"], {}))

    def raw(self, tool, name):
        return (self.tools[tool].get("Inputs") or {}).get(name)

    def value(self, tool, name, t):
        key = (tool, name, round(t, 4))
        if key in self.memo:
            return self.memo[key]
        v = self.raw(tool, name)
        kind = self.tools[tool]["__ctor"]
        if (tool, name) in self.external:
            res = self.external[(tool, name)](t) if callable(self.external[(tool, name)]) else self.external[(tool, name)]
        elif isinstance(v, dict) and "Expression" in v:
            res = self.lua.run(tool, v["Expression"], t)
        elif isinstance(v, dict) and "SourceOp" in v:
            src = self.tools[v["SourceOp"]]
            if src["__ctor"] == "BezierSpline":
                res = spline_at(src, t)
            elif src["__ctor"] == "StyledTextFollower":
                res = ("follower", v["SourceOp"])
            else:
                res = self.image(v["SourceOp"], t)
        elif isinstance(v, dict) and "Value" in v:
            res = convert(v["Value"])
        elif (tool, name) in self.uc_defaults:
            res = self.uc_defaults[(tool, name)]
        else:
            res = DEFAULTS.get(kind, {}).get(name, 0)
        self.memo[key] = res
        return res

    def num(self, tool, name, t):
        v = self.value(tool, name, t)
        return float(v) if not isinstance(v, (tuple, np.ndarray)) else v

    # imágenes -------------------------------------------------------------------
    def blank(self):
        return np.zeros((self.H, self.W, 4), np.float32)

    def image(self, tool, t):
        key = (tool, "__img", round(t, 4))
        if key in self.memo:
            return self.memo[key]
        kind = self.tools[tool]["__ctor"]
        fn = getattr(self, "op_" + kind)
        img = fn(tool, t)
        self.memo[key] = img
        return img

    def input_image(self, tool, name, t):
        v = self.value(tool, name, t)
        return v if isinstance(v, np.ndarray) else self.blank()

    def blend(self, tool, base, result, t):
        b = self.num(tool, "Blend", t) if self.has_input(tool, "Blend") else 1
        return base * (1 - b) + result * b

    def op_PipeRouter(self, tool, t):
        return self.input_image(tool, "Input", t)

    def op_Background(self, tool, t):
        n = lambda k: self.num(tool, k, t)
        a = n("TopLeftAlpha")
        img = np.empty((self.H, self.W, 4), np.float32)
        img[..., 0], img[..., 1], img[..., 2], img[..., 3] = n("TopLeftRed") * a, n("TopLeftGreen") * a, n("TopLeftBlue") * a, a
        return img

    def transform(self, img, center, pivot, size, aspect, angle, edges):
        W, H = self.W, self.H
        X, Y = grid(W, H)
        px, py = X * W - center[0] * W, Y * H - center[1] * H
        th = math.radians(-angle)
        rx = px * math.cos(th) - py * math.sin(th)
        ry = px * math.sin(th) + py * math.cos(th)
        sx = max(size, 1e-6)
        sy = max(size * aspect, 1e-6)
        qx = (rx / sx + pivot[0] * W) / W
        qy = (ry / sy + pivot[1] * H) / H
        return sample(img, qx, qy, int(edges)).astype(np.float32)

    def op_Transform(self, tool, t):
        src = self.input_image(tool, "Input", t)

        def at(tt):
            return self.transform(src, self.value(tool, "Center", tt), self.value(tool, "Pivot", tt),
                                  self.num(tool, "Size", tt), self.num(tool, "Aspect", tt),
                                  self.num(tool, "Angle", tt), self.num(tool, "Edges", tt))
        if self.num(tool, "MotionBlur", t) >= 0.5:
            n = int(min(max(self.num(tool, "Quality", t), 2), 8))
            shutter = self.num(tool, "ShutterAngle", t) / 360.0
            acc = sum(at(t + (k / (n - 1) - 0.5) * shutter) for k in range(n))
            return acc / n
        return at(t)

    def op_Merge(self, tool, t):
        bg = self.input_image(tool, "Background", t)
        fg = self.input_image(tool, "Foreground", t)
        c, s, ang = self.value(tool, "Center", t), self.num(tool, "Size", t), self.num(tool, "Angle", t)
        if c != (0.5, 0.5) or s != 1 or ang != 0:
            fg = self.transform(fg, c, (0.5, 0.5), s, 1, ang, 0)
        mode = self.value(tool, "ApplyMode", t)
        if mode == "Screen":
            rgb = fg[..., :3] + bg[..., :3] - fg[..., :3] * bg[..., :3]
            a = fg[..., 3:4] + bg[..., 3:4] * (1 - fg[..., 3:4])
            res = np.concatenate([rgb, a], -1)
        else:
            res = over(fg, bg)
        return self.blend(tool, bg, res, t)

    def op_Dissolve(self, tool, t):
        bg = self.input_image(tool, "Background", t)
        fg = self.input_image(tool, "Foreground", t)
        m = self.num(tool, "Mix", t)
        return bg * (1 - m) + fg * m

    def op_Blur(self, tool, t):
        src = self.input_image(tool, "Input", t)
        sx = self.num(tool, "XBlurSize", t)
        sy = sx if self.num(tool, "LockXY", t) >= 0.5 else self.num(tool, "YBlurSize", t)
        res = gaussian(src, sx * 0.5 * self.scale, sy * 0.5 * self.scale)
        return self.blend(tool, src, res, t)

    def op_DirectionalBlur(self, tool, t):
        src = self.input_image(tool, "Input", t)
        L = self.num(tool, "Length", t)
        if L <= 1e-5:
            return src
        typ = int(self.num(tool, "Type", t))
        ang = math.radians(self.num(tool, "Angle", t))
        n = 24
        acc = np.zeros_like(src)
        X, Y = grid(self.W, self.H)
        for k in range(n):
            f = k / (n - 1)
            if typ == 3:
                c = self.value(tool, "Center", t)
                s = 1 + L * f
                acc += sample(src, c[0] + (X - c[0]) / s, c[1] + (Y - c[1]) / s, 2)
            else:
                d = (f - 0.5) * L if typ == 2 else f * L
                acc += sample(src, X - d * math.cos(ang), Y - d * math.sin(ang) * self.W / self.H, 2)
        return self.blend(tool, src, acc / n, t)

    def op_BrightnessContrast(self, tool, t):
        src = self.input_image(tool, "Input", t)
        n = lambda k: self.num(tool, k, t)
        rgb = src[..., :3] * n("Gain")
        rgb = rgb + n("Lift") * (1 - rgb)
        rgb = np.power(np.maximum(rgb, 0), 1 / max(n("Gamma"), 1e-3))
        rgb = (rgb - 0.5) * (1 + n("Contrast")) + 0.5 + n("Brightness")
        luma = (rgb * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
        rgb = luma + (rgb - luma) * n("Saturation")
        lo, hi = n("Low"), n("High")
        rgb = (rgb - lo) / max(hi - lo, 1e-6)
        if n("ClipBlack") >= 0.5:
            rgb = np.maximum(rgb, 0)
        res = np.concatenate([rgb, src[..., 3:4]], -1).astype(np.float32)
        return self.blend(tool, src, res, t)

    def op_ColorGain(self, tool, t):
        src = self.input_image(tool, "Input", t)
        g = np.array([self.num(tool, "GainRed", t), self.num(tool, "GainGreen", t), self.num(tool, "GainBlue", t), 1], np.float32)
        return self.blend(tool, src, src * g, t)

    def op_Custom(self, tool, t):
        imgs = {i: self.input_image(tool, f"Image{i}", t) for i in (1, 2, 3)}
        base = imgs[1]
        X, Y = grid(self.W, self.H)
        env = {"x": X, "y": Y, "w": float(self.W), "h": float(self.H), "e": math.e}
        for i in range(1, 9):
            env[f"n{i}"] = self.num(tool, f"NumberIn{i}", t)
        for i in range(1, 5):
            p = self.value(tool, f"PointIn{i}", t)
            env[f"p{i}x"], env[f"p{i}y"] = p
        for i, img in imgs.items():
            for j, ch in enumerate("rgba"):
                env[f"{ch}{i}"] = img[..., j]
        # las medidas en pixeles (separación RGB, grosor...) se escalan como si fuera 1920 de ancho
        env_px = dict(env)
        env_px["w"], env_px["h"] = REF_W, REF_W * self.H / self.W
        for i in range(1, 5):
            code = self.raw(tool, f"Setup{i}")
            env_px[f"s{i}"] = eval_custom(customexpr.parse(code["Value"]), env_px, imgs) if code else 0.0
        for i in range(1, 9):
            code = self.raw(tool, f"Intermediate{i}")
            env_px[f"i{i}"] = eval_custom(customexpr.parse(code["Value"]), env_px, imgs) if code else 0.0
        out = np.empty_like(base)
        for j, (ch, key) in enumerate(zip("rgba", ["RedExpression", "GreenExpression", "BlueExpression", "AlphaExpression"])):
            code = self.raw(tool, key)
            env_px["c1"], env_px["c2"] = env[f"{ch}1"], env[f"{ch}2"]
            if code:
                v = eval_custom(customexpr.parse(code["Value"]), env_px, imgs)
            else:
                v = env[f"{ch}1"]
            out[..., j] = np.broadcast_to(v, X.shape)
        return self.blend(tool, base, out, t)

    # texto --------------------------------------------------------------------------
    def op_TextPlus(self, tool, t):
        st = self.value(tool, "StyledText", t)
        follower = None
        if isinstance(st, tuple) and st[0] == "follower":
            follower = st[1]
            st = convert(self.raw(follower, "Text")["Value"])
        text = st if isinstance(st, str) else str(st)
        style = self.value(tool, "Style", t)
        bold = "Bold" in str(style)
        em = max(4, int(self.num(tool, "Size", t) * self.W * 0.75))
        font = load_font(bold, em)
        spacing = self.num(tool, "CharacterSpacing", t)
        rgb = (self.num(tool, "Red1", t), self.num(tool, "Green1", t), self.num(tool, "Blue1", t))
        adv = [font.getlength(ch) * spacing for ch in text]
        width = sum(adv) - (adv[-1] - font.getlength(text[-1]) if text else 0)
        asc, desc = font.getmetrics()
        height = asc + desc
        cx, cy = self.value(tool, "Center", t)
        ha = int(self.num(tool, "HorizontalLeftCenterRight", t))
        va = int(self.num(tool, "VerticalTopCenterBottom", t))
        x0 = cx * self.W - {-1: 0, 0: width / 2, 1: width}[ha]
        ytop = (1 - cy) * self.H - {-1: height, 0: height / 2, 1: 0}[va]
        canvas = Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))
        x = x0
        for i, ch in enumerate(text):
            op, ang, sxx, syy = 1, 0, 1, 1
            if follower:
                tt = t - i * self.num(follower, "Delay", t)
                op = self.num(follower, "Opacity1", tt)
                ang = self.num(follower, "CharacterAngleZ", tt)
                sxx = self.num(follower, "CharacterSizeX", tt)
                syy = self.num(follower, "CharacterSizeY", tt)
            if ch.strip() and op > 0.003:
                gw = int(font.getlength(ch)) + 4
                glyph = Image.new("RGBA", (gw, height + 4), (0, 0, 0, 0))
                ImageDraw.Draw(glyph).text((2, 2), ch, font=font, fill=(255, 255, 255, int(255 * min(op, 1))))
                nw, nh = max(1, int(gw * max(sxx, 0.01))), max(1, int((height + 4) * max(syy, 0.01)))
                glyph = glyph.resize((nw, nh)).rotate(ang, expand=True, resample=Image.BICUBIC)
                gx = int(x + font.getlength(ch) / 2 - glyph.width / 2)
                gy = int(ytop + height / 2 - glyph.height / 2)
                canvas.alpha_composite(glyph, (gx, gy)) if 0 <= gx and 0 <= gy and gx + glyph.width <= self.W and gy + glyph.height <= self.H else canvas.paste(glyph, (gx, gy), glyph)
            x += adv[i]
        a = np.asarray(canvas, np.float32)[..., 3:4] / 255.0
        out = np.concatenate([a * np.array(rgb, np.float32), a], -1)
        return out.astype(np.float32)


def convert(v):
    if isinstance(v, dict):
        if v.get("__ctor") == "FuID":
            return v.get(1)
        if v.get("__ctor") == "StyledText":
            return v.get("Value", "")
        if 1 in v and 2 in v:
            return (float(v[1]), float(v[2]))
    return v


def spline_at(spline, t):
    keys = sorted((float(k), v) for k, v in spline["KeyFrames"].items() if k != "__ctor")
    if t <= keys[0][0]:
        return float(keys[0][1][1])
    if t >= keys[-1][0]:
        return float(keys[-1][1][1])
    for (f0, k0), (f1, k1) in zip(keys, keys[1:]):
        if f0 <= t <= f1:
            p0 = (f0, k0[1])
            p3 = (f1, k1[1])
            p1 = (float(k0["RH"][1]), float(k0["RH"][2])) if "RH" in k0 else p0
            p2 = (float(k1["LH"][1]), float(k1["LH"][2])) if "LH" in k1 else p3
            lo, hi = 0.0, 1.0
            for _ in range(40):
                u = (lo + hi) / 2
                xt = (1 - u) ** 3 * p0[0] + 3 * (1 - u) ** 2 * u * p1[0] + 3 * (1 - u) * u ** 2 * p2[0] + u ** 3 * p3[0]
                lo, hi = (u, hi) if xt < t else (lo, u)
            u = (lo + hi) / 2
            return (1 - u) ** 3 * p0[1] + 3 * (1 - u) ** 2 * u * p1[1] + 3 * (1 - u) * u ** 2 * p2[1] + u ** 3 * p3[1]
    return float(keys[-1][1][1])


# --- imágenes de prueba y salida ------------------------------------------------------

def test_card(W, H, warm=True):
    X, Y = grid(W, H)
    img = np.zeros((H, W, 4), np.float32)
    top = np.array([0.95, 0.55, 0.25]) if warm else np.array([0.15, 0.35, 0.75])
    bot = np.array([0.25, 0.08, 0.15]) if warm else np.array([0.02, 0.08, 0.15])
    img[..., :3] = bot + (top - bot) * Y[..., None]
    sun = ((X - (0.68 if warm else 0.3)) * W / H) ** 2 + (Y - 0.58) ** 2 < 0.018
    img[..., :3][sun] = [1.0, 0.95, 0.8] if warm else [0.9, 0.95, 1.0]
    for i, c in enumerate([[1, 0.2, 0.3], [0.2, 1, 0.4], [0.2, 0.5, 1], [1, 1, 0.2], [1, 1, 1]]):
        band = (Y < 0.22) & (X > 0.1 + i * 0.16) & (X < 0.22 + i * 0.16)
        img[..., :3][band] = c
    hills = Y < 0.32 + 0.06 * np.sin(X * 9 + (0 if warm else 2))
    img[..., :3][hills & (Y >= 0.22)] *= 0.35
    img[..., 3] = 1
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(pil)
    f = load_font(True, int(H * 0.12))
    d.text((W * 0.08, H * 0.1), "CLIP A" if warm else "CLIP B", font=f, fill=(255, 255, 255, 255))
    return np.asarray(pil, np.float32) / 255.0


def backdrop(W, H):
    X, Y = grid(W, H)
    img = np.zeros((H, W, 4), np.float32)
    img[..., 0] = 0.05 + 0.08 * Y
    img[..., 1] = 0.06 + 0.07 * Y
    img[..., 2] = 0.1 + 0.12 * Y
    img[..., 3] = 1
    return img


def to_rgb8(img):
    a = img[..., 3:4]
    rgb = img[..., :3] + (1 - a) * 0  # ya está sobre fondo
    return (np.clip(rgb, 0, 1) * 255).astype(np.uint8)


SPECS = {
    "Effects": dict(duration=48),
    "Transitions": dict(duration=24),
    "Titles": dict(duration=72),
    "Generators": dict(duration=48),
}


def render(path, out_dir, size=(384, 216), every=1, sheet=False):
    kind = os.path.basename(os.path.dirname(path))
    title = os.path.splitext(os.path.basename(path))[0]
    dur = SPECS[kind]["duration"]
    # el ruido del VHS no se comprime en GIF: vista previa más corta
    if title == "Aevo VHS":
        dur, every = 24, 2
    W, H = size
    a, b = test_card(W, H, True), test_card(W, H, False)
    inputs = {"Effects": [a], "Transitions": [a, b]}.get(kind, [])
    g = Graph(path, size, dur, inputs)
    frames = []
    for f in range(0, dur, every):
        img = g.image(g.out, f)
        if kind == "Titles":
            img = over(img, backdrop(W, H))
        frames.append(Image.fromarray(to_rgb8(img)))
        g.memo = {}
    os.makedirs(out_dir, exist_ok=True)
    gif = os.path.join(out_dir, title + ".gif")
    frames[0].save(gif, save_all=True, append_images=frames[1:], duration=int(1000 / 24 * every), loop=0, optimize=True)
    if not sheet:
        return gif
    # hoja con 6 frames para revisar de un vistazo
    picks = np.linspace(0, len(frames) - 1, 6).astype(int)
    sheet = Image.new("RGB", (W * 3, H * 2))
    for i, p in enumerate(picks):
        sheet.paste(frames[p], ((i % 3) * W, (i // 3) * H))
        ImageDraw.Draw(sheet).text(((i % 3) * W + 6, (i // 3) * H + 4), f"frame {p * every}", fill=(255, 255, 0))
    sheet.save(os.path.join(out_dir, title + ".png"))
    return gif


if __name__ == "__main__":
    args = sys.argv[1:]
    sheets = "--hojas" in args
    only = [a for a in args if a != "--hojas"]
    out = os.path.join(ROOT, "vistas-previas")
    for p in sorted(glob.glob(os.path.join(ROOT, "plantillas", "Edit", "*", "*.setting"))):
        name = os.path.splitext(os.path.basename(p))[0]
        if only and name not in only:
            continue
        print("renderizando", name, "...", flush=True)
        render(p, out, sheet=sheets)
