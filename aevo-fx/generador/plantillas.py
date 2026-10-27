"""Las plantillas de Aevo FX.

Cada función devuelve (nombre_de_archivo, Template). Los nodos son nodos
normales de Fusion (Custom Tool, Transform, Merge, Blur, Text+...), así que
al abrir cualquier efecto en la página Fusion se ve exactamente cómo está hecho.

Coordenadas de Fusion: (0, 0) es la esquina de ABAJO a la izquierda y
(1, 1) la de arriba a la derecha. Los ángulos de Custom Tool van en grados;
los de las expresiones Lua (math.sin) van en radianes.
"""

from fusion import (Template, Tool, Ctrl, Link, Expr, FuID, Point, Raw,
                    eased_spline, slider, checkbox, combo, color, hidden)

# --- Lua compartido -------------------------------------------------------------

# Progreso 0 -> 1 a lo largo de todo el clip / transición.
PROGRESS = "math.min(math.max((time - comp.RenderStart) / math.max(comp.RenderEnd - comp.RenderStart, 1), 0), 1)"


def visibility(entry, exit, power=3):
    """0 -> 1 en los primeros `entry` frames y 1 -> 0 en los últimos `exit`.
    Entra frenando (ease out) y sale acelerando (ease in)."""
    return (":local t = time - comp.RenderStart; local e = comp.RenderEnd - time; "
            f"local a = 1; if {entry} > 0 then a = math.min(math.max(t / {entry}, 0), 1) end; "
            f"local b = 1; if {exit} > 0 then b = math.min(math.max(e / {exit}, 0), 1) end; "
            f"a = 1 - (1 - a) ^ {power}; b = 1 - (1 - b) ^ {power}; return math.min(a, b)")


def phase(entry, exit, start, length, out_start, out_length, power=4):
    """Como visibility(), pero cada pieza entra en su momento (fracciones de la
    entrada) y sale en el suyo (fracciones de la salida). Sirve para escalonar."""
    return (":local t = time - comp.RenderStart; local e = comp.RenderEnd - time; "
            f"local a = 1; if {entry} > 0 then a = math.min(math.max((t - {start} * {entry}) / ({length} * {entry}), 0), 1) end; "
            f"local b = 1; if {exit} > 0 then b = math.min(math.max((e - {out_start} * {exit}) / ({out_length} * {exit}), 0), 1) end; "
            f"a = 1 - (1 - a) ^ {power}; b = 1 - (1 - b) ^ {power}; return math.min(a, b)")


def custom_names(names, points=()):
    """Etiquetas de los NumberIn / PointIn de un Custom Tool (y oculta los que no se usan)."""
    ins = {"NumberControls": 1}
    for i in range(1, 9):
        if i in names:
            ins[f"NameforNumber{i}"] = names[i]
        else:
            ins[f"ShowNumber{i}"] = 0
    if points:
        ins["PointControls"] = 1
        for i in range(1, 5):
            if i <= len(points):
                ins[f"NameforPoint{i}"] = points[i - 1]
            else:
                ins[f"ShowPoint{i}"] = 0
    return ins


def transparent(name, pos):
    return Tool("Background", name, {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "TopLeftRed": 0, "TopLeftGreen": 0, "TopLeftBlue": 0, "TopLeftAlpha": 0,
    }, pos=pos)


def text_color_ctrls(op, name="Color del texto", group=10):
    return [
        Ctrl(op, "Red1Clone", name, 1, group=group),
        Ctrl(op, "Green1Clone", None, 1, group=group),
        Ctrl(op, "Blue1Clone", None, 1, group=group),
    ]


def bg_color_ctrls(op, name, rgb, group):
    return [
        Ctrl(op, "TopLeftRed", name, rgb[0], group=group),
        Ctrl(op, "TopLeftGreen", None, rgb[1], group=group),
        Ctrl(op, "TopLeftBlue", None, rgb[2], group=group),
    ]


def text_tool(name, text, style, size, pos, center=(0.5, 0.5), left=False, vanchor=None, extra=None):
    """vanchor: -1 = el texto queda ENCIMA del punto Center, 1 = queda DEBAJO."""
    ins = {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "Center": Point(*center),
        "StyledText": text,
        "Font": "Open Sans",
        "Style": style,
        "Size": size,
        "VerticalJustificationNew": 3,
        "HorizontalJustificationNew": 3,
    }
    if left:
        ins["HorizontalLeftCenterRight"] = -1
    if vanchor is not None:
        ins["VerticalTopCenterBottom"] = vanchor
    ins.update(extra or {})
    return Tool("TextPlus", name, ins, pos=pos)


# =============================================================================
# EFECTOS (se arrastran encima de un clip)
# =============================================================================

def glitch_digital():
    ct = Tool("Custom", "GlitchCT", {
        **custom_names({1: "Intensidad", 2: "Separación RGB (px)", 3: "Desplazamiento",
                        4: "Franjas", 5: "Cambia cada (frames)", 6: "Franjas rotas",
                        7: "Semilla", 8: "Paso (automático)"}),
        "NumberIn1": 0.6, "NumberIn2": 12, "NumberIn3": 0.05, "NumberIn4": 18,
        "NumberIn5": 2, "NumberIn6": 0.3, "NumberIn7": 0,
        "NumberIn8": Expr("floor(time / math.max(NumberIn5, 1)) + NumberIn7 * 101"),
        # i1 franja, i2 azar de la franja, i3 ¿está rota?, i4 cuánto se corre,
        # i5 x corrida, i6 separación de canales (más fuerte en franjas rotas)
        "Intermediate1": "floor(y * n4)",
        "Intermediate2": "rands(0, 1, i1 * 131 + n8 * 7919 + 17)",
        "Intermediate3": "(i2 < n6) * n1",
        "Intermediate4": "i3 * rands(-1, 1, i1 * 71 + n8 * 3571 + 29) * n3",
        "Intermediate5": "x + i4",
        "Intermediate6": "n2 / w * n1 * (1 + 2 * (i3 > 0))",
        "RedExpression": "getr1d(i5 + i6, y)",
        "GreenExpression": "getg1d(i5, y)",
        "BlueExpression": "getb1d(i5 - i6, y)",
        "AlphaExpression": "geta1d(i5, y)",
    }, pos=(110, 0))
    return "Aevo Glitch Digital", Template(
        "AevoGlitchDigital", "Effects", [ct], [
            Ctrl("GlitchCT", "NumberIn1", "Intensidad", 0.6, MinScale=0, MaxScale=1),
            Ctrl("GlitchCT", "NumberIn2", "Separación RGB (px)", 12, MinScale=0, MaxScale=60),
            Ctrl("GlitchCT", "NumberIn3", "Desplazamiento de franjas", 0.05, MinScale=0, MaxScale=0.3),
            Ctrl("GlitchCT", "NumberIn4", "Cantidad de franjas", 18, MinScale=2, MaxScale=80, MinAllowed=1),
            Ctrl("GlitchCT", "NumberIn6", "Franjas rotas", 0.3, MinScale=0, MaxScale=1),
            Ctrl("GlitchCT", "NumberIn5", "Cambia cada (frames)", 2, MinScale=1, MaxScale=12, MinAllowed=1),
            Ctrl("GlitchCT", "NumberIn7", "Semilla", 0, MinScale=0, MaxScale=100),
            Ctrl("GlitchCT", "Blend", "Mezcla", 1),
        ],
        inputs=[("GlitchCT", "Image1")], output=("GlitchCT", "Output"),
        description="Separación RGB y franjas que se corren, cambiando cada pocos frames.")


def vhs():
    ct = Tool("Custom", "VhsCT", {
        **custom_names({1: "Intensidad", 2: "Líneas de escaneo", 3: "Corrimiento de color (px)",
                        4: "Temblor (px)", 5: "Ruido", 6: "Banda de tracking",
                        7: "Tiempo (automático)"}),
        "NumberIn1": 0.7, "NumberIn2": 270, "NumberIn3": 4, "NumberIn4": 3,
        "NumberIn5": 0.08, "NumberIn6": 0.6,
        "NumberIn7": Expr("time"),
        # s1 = altura de la banda de tracking, que baja despacio por la imagen
        "Setup1": "1.1 - ((n7 * 0.004) % 1.25)",
        "Intermediate1": "floor(y * h / 2)",
        "Intermediate2": "rands(-1, 1, i1 * 17 + n7 * 7919) * n4 / w * n1",
        "Intermediate3": "max(0, 1 - abs(y - s1) / 0.035) * n6 * n1",
        "Intermediate4": "x + i2 + i3 * rands(-1, 1, i1 * 5 + n7 * 131) * 0.02",
        "Intermediate5": "n3 / w * n1 * (1 + i3 * 3)",
        "Intermediate6": "1 - n1 * 0.35 * (0.5 + 0.5 * cos(y * n2 * 360))",
        # ruido por pixel (hash con seno) + brillo de la banda
        "Intermediate7": "(((sin(x * w * 12.9898 + y * h * 78.233 + n7 * 37.719) * 43758.5453) % 1) * 2 - 1) * n5 * n1 + i3 * 0.12",
        "RedExpression": "getr1d(i4 + i5, y) * i6 + i7",
        "GreenExpression": "getg1d(i4, y) * i6 + i7",
        "BlueExpression": "getb1d(i4 - i5, y) * i6 + i7",
        "AlphaExpression": "geta1d(i4, y)",
    }, pos=(110, 0))
    blur = Tool("Blur", "VhsBlur", {
        "Input": Link("VhsCT"),
        "LockXY": 0,
        "XBlurSize": Expr("1.5 * VhsCT.NumberIn1", 1),
        "YBlurSize": 0,
    }, pos=(220, 0))
    col = Tool("BrightnessContrast", "VhsColor", {
        "Input": Link("VhsBlur"),
        "Saturation": Expr("1 - 0.25 * VhsCT.NumberIn1", 1),
    }, pos=(330, 0))
    return "Aevo VHS", Template(
        "AevoVHS", "Effects", [ct, blur, col], [
            Ctrl("VhsCT", "NumberIn1", "Intensidad", 0.7, MinScale=0, MaxScale=1),
            Ctrl("VhsCT", "NumberIn2", "Líneas de escaneo", 270, MinScale=50, MaxScale=1080),
            Ctrl("VhsCT", "NumberIn3", "Corrimiento de color (px)", 4, MinScale=0, MaxScale=20),
            Ctrl("VhsCT", "NumberIn4", "Temblor (px)", 3, MinScale=0, MaxScale=20),
            Ctrl("VhsCT", "NumberIn5", "Ruido", 0.08, MinScale=0, MaxScale=0.4),
            Ctrl("VhsCT", "NumberIn6", "Banda de tracking", 0.6, MinScale=0, MaxScale=1),
            Ctrl("VhsColor", "Blend", "Mezcla", 1),
        ],
        inputs=[("VhsCT", "Image1")], output=("VhsColor", "Output"),
        description="Cinta VHS: líneas, color corrido, temblor, ruido y banda de tracking.")


def temblor():
    t = ("local t = time * 0.12 * ShakeSpeed + ShakeSeed * 13.7; ")
    xf = Tool("Transform", "ShakeXf", {
        "Center": Expr(":" + t + "local a = 0.012 * ShakeAmount; "
                       "return Point(0.5 + a * (math.sin(t) * 0.55 + math.sin(t * 2.37 + 1.3) * 0.3 + math.sin(t * 5.13 + 4.1) * 0.15), "
                       "0.5 + a * 1.7 * (math.sin(t * 1.21 + 2.2) * 0.55 + math.sin(t * 2.89 + 0.7) * 0.3 + math.sin(t * 6.03 + 3.3) * 0.15))",
                       Point(0.5, 0.5)),
        "Angle": Expr(":" + t + "return ShakeRotation * (math.sin(t * 0.83 + 5.1) * 0.7 + math.sin(t * 3.31 + 2.4) * 0.3)"),
        "Size": 1.04,
        "Edges": 3,
        "MotionBlur": 1,
        "Quality": 6,
        "ShakeAmount": 1, "ShakeSpeed": 1, "ShakeRotation": 0.6, "ShakeSeed": 0,
    }, controls=[
        ("ShakeAmount", slider("Fuerza", 1, 0, 3, allowed=(0, 20))),
        ("ShakeSpeed", slider("Velocidad", 1, 0, 4, allowed=(0, 20))),
        ("ShakeRotation", slider("Rotación (grados)", 0.6, 0, 5)),
        ("ShakeSeed", slider("Semilla", 0, 0, 100)),
    ], pos=(110, 0))
    return "Aevo Temblor de Camara", Template(
        "AevoTemblor", "Effects", [xf], [
            Ctrl("ShakeXf", "ShakeAmount", "Fuerza", 1),
            Ctrl("ShakeXf", "ShakeSpeed", "Velocidad", 1),
            Ctrl("ShakeXf", "ShakeRotation", "Rotación (grados)", 0.6),
            Ctrl("ShakeXf", "Size", "Zoom (oculta los bordes)", 1.04, MinScale=1, MaxScale=1.3),
            Ctrl("ShakeXf", "MotionBlur", "Desenfoque de movimiento", 1),
            Ctrl("ShakeXf", "ShakeSeed", "Semilla", 0),
        ],
        inputs=[("ShakeXf", "Input")], output=("ShakeXf", "Output"),
        description="Cámara en mano orgánica (varias ondas mezcladas) con desenfoque de movimiento.")


def neon():
    pipe = Tool("PipeRouter", "NeonIn", {}, pos=(0, 0))
    key = Tool("BrightnessContrast", "NeonKey", {
        "Input": Link("NeonIn"), "Low": 0.55, "ClipBlack": 1,
    }, pos=(110, 35))
    gain = "(1 - NeonMix + NeonMix * NeonColor{c}) * NeonGain"
    tint = Tool("ColorGain", "NeonTint", {
        "Input": Link("NeonKey"),
        "GainRed": Expr(gain.format(c="Red"), 1),
        "GainGreen": Expr(gain.format(c="Green"), 1),
        "GainBlue": Expr(gain.format(c="Blue"), 1),
        "NeonColorRed": 0.15, "NeonColorGreen": 0.75, "NeonColorBlue": 1,
        "NeonMix": 0.7, "NeonGain": 1.3,
    }, controls=[
        ("NeonColorRed", color("Color del neón", 0, 0.15, 1)),
        ("NeonColorGreen", color("Color del neón", 1, 0.75, 1)),
        ("NeonColorBlue", color("Color del neón", 2, 1, 1)),
        ("NeonMix", slider("Teñir con el color", 0.7, 0, 1)),
        ("NeonGain", slider("Intensidad", 1.3, 0, 4, allowed=(0, 20))),
    ], pos=(220, 35))
    small = Tool("Blur", "NeonBlurA", {
        "Input": Link("NeonTint"), "Filter": FuID("Fast Gaussian"),
        "XBlurSize": Expr("NeonBlurB.XBlurSize * 0.2", 8),
    }, pos=(330, 70))
    big = Tool("Blur", "NeonBlurB", {
        "Input": Link("NeonTint"), "Filter": FuID("Fast Gaussian"), "XBlurSize": 40,
    }, pos=(330, 105))
    m1 = Tool("Merge", "NeonAddA", {
        "Background": Link("NeonIn"), "Foreground": Link("NeonBlurA"),
        "ApplyMode": FuID("Screen"), "PerformDepthMerge": 0,
    }, pos=(440, 0))
    m2 = Tool("Merge", "NeonAddB", {
        "Background": Link("NeonAddA"), "Foreground": Link("NeonBlurB"),
        "ApplyMode": FuID("Screen"), "PerformDepthMerge": 0,
    }, pos=(550, 0))
    return "Aevo Brillo Neon", Template(
        "AevoBrilloNeon", "Effects", [pipe, key, tint, small, big, m1, m2], [
            Ctrl("NeonKey", "Low", "Umbral (qué brilla)", 0.55, MinScale=0, MaxScale=1),
            Ctrl("NeonBlurB", "XBlurSize", "Tamaño del brillo", 40, MinScale=0, MaxScale=200),
            Ctrl("NeonTint", "NeonGain", "Intensidad", 1.3),
            Ctrl("NeonTint", "NeonColorRed", "Color del neón", 0.15, group=1),
            Ctrl("NeonTint", "NeonColorGreen", None, 0.75, group=1),
            Ctrl("NeonTint", "NeonColorBlue", None, 1, group=1),
            Ctrl("NeonTint", "NeonMix", "Teñir con el color", 0.7),
        ],
        inputs=[("NeonIn", "Input")], output=("NeonAddB", "Output"),
        description="Las partes claras brillan con un halo doble (cercano y lejano) del color que elijas.")


def zoom_golpe():
    env = (":local t = time - comp.RenderStart - PunchOffset; if t < 0 then return 0 end; "
           "if PunchEvery > 0 then t = t % PunchEvery end; "
           "if t < PunchAttack then local u = t / PunchAttack; return 1 - (1 - u) ^ 3 end; "
           "local u = (t - PunchAttack) / math.max(PunchDecay, 0.001); if u >= 1 then return 0 end; "
           "return (1 - u) ^ 2")
    xf = Tool("Transform", "PunchXf", {
        "Size": Expr("1 + PunchStrength * PunchEnv", 1),
        "Edges": 3,
        "MotionBlur": 1,
        "Quality": 8,
        "PunchStrength": 0.12, "PunchAttack": 2, "PunchDecay": 10, "PunchEvery": 0,
        "PunchOffset": 0, "PunchFlash": 0,
        "PunchEnv": Expr(env),
    }, controls=[
        ("PunchStrength", slider("Fuerza del zoom", 0.12, -0.3, 0.5)),
        ("PunchAttack", slider("Subida (frames)", 2, 0, 12, allowed=(0, 100))),
        ("PunchDecay", slider("Bajada (frames)", 10, 1, 48, allowed=(0.1, 500))),
        ("PunchEvery", slider("Repetir cada (frames, 0 = una vez)", 0, 0, 96, allowed=(0, 10000))),
        ("PunchOffset", slider("Empieza en el frame", 0, 0, 120, allowed=(0, 100000))),
        ("PunchFlash", slider("Destello en el golpe", 0, 0, 1, allowed=(0, 5))),
        ("PunchEnv", hidden("Golpe (automático)")),
    ], pos=(110, 0))
    flash = Tool("BrightnessContrast", "PunchGlow", {
        "Input": Link("PunchXf"),
        "Gain": Expr("1 + PunchXf.PunchFlash * PunchXf.PunchEnv", 1),
    }, pos=(220, 0))
    return "Aevo Zoom Golpe", Template(
        "AevoZoomGolpe", "Effects", [xf, flash], [
            Ctrl("PunchXf", "PunchStrength", "Fuerza del zoom", 0.12),
            Ctrl("PunchXf", "PunchAttack", "Subida (frames)", 2),
            Ctrl("PunchXf", "PunchDecay", "Bajada (frames)", 10),
            Ctrl("PunchXf", "PunchEvery", "Repetir cada (frames, 0 = una vez)", 0),
            Ctrl("PunchXf", "PunchOffset", "Empieza en el frame", 0),
            Ctrl("PunchXf", "PunchFlash", "Destello en el golpe", 0),
            Ctrl("PunchXf", "MotionBlur", "Desenfoque de movimiento", 1),
        ],
        inputs=[("PunchXf", "Input")], output=("PunchGlow", "Output"),
        description="Zoom de impacto al ritmo: sube rápido y vuelve frenando. Se puede repetir cada N frames.")


def barras_cine():
    anim = (":local t = time - comp.RenderStart; local e = comp.RenderEnd - time; "
            "local a = 1; if NumberIn2 > 0 then a = math.min(math.max(t / NumberIn2, 0), 1) end; "
            "local b = 1; if NumberIn3 > 0 then b = math.min(math.max(e / NumberIn3, 0), 1) end; "
            "local u = math.min(a, b); return 1 - (1 - u) ^ 3")
    ct = Tool("Custom", "BarsCT", {
        **custom_names({1: "Proporción", 2: "Entrada (frames)", 3: "Salida (frames)",
                        4: "Animación (automático)"}),
        "NumberIn1": 2.39, "NumberIn2": 12, "NumberIn3": 0,
        "NumberIn4": Expr(anim, 1),
        # i1 alto de cada barra (arriba/abajo), i2 ancho (izquierda/derecha si la proporción es más angosta)
        "Intermediate1": "max(0, (1 - (w / h) / n1) / 2) * n4",
        "Intermediate2": "max(0, (1 - n1 / (w / h)) / 2) * n4",
        "Intermediate3": "(y < i1) + (y > 1 - i1) + (x < i2) + (x > 1 - i2)",
        "RedExpression": "if(i3, 0, r1)",
        "GreenExpression": "if(i3, 0, g1)",
        "BlueExpression": "if(i3, 0, b1)",
        "AlphaExpression": "if(i3, 1, a1)",
    }, pos=(110, 0))
    return "Aevo Barras de Cine", Template(
        "AevoBarrasDeCine", "Effects", [ct], [
            Ctrl("BarsCT", "NumberIn1", "Proporción (2.39 = cine)", 2.39, MinScale=1, MaxScale=3, MinAllowed=0.1),
            Ctrl("BarsCT", "NumberIn2", "Entrada (frames)", 12, MinScale=0, MaxScale=60, MinAllowed=0),
            Ctrl("BarsCT", "NumberIn3", "Salida (frames)", 0, MinScale=0, MaxScale=60, MinAllowed=0),
        ],
        inputs=[("BarsCT", "Image1")], output=("BarsCT", "Output"),
        description="Barras negras con la proporción que quieras (2.39, 2.0, 1.85, 4:3...) que entran animadas.")


def lente_cromatica():
    ct = Tool("Custom", "LensCT", {
        **custom_names({1: "Aberración", 2: "Viñeta"}, points=["Centro"]),
        "NumberIn1": 0.006, "NumberIn2": 0.3, "PointIn1": Point(0.5, 0.5),
        "Intermediate1": "x - p1x",
        "Intermediate2": "y - p1y",
        "Intermediate3": "(i1 * w / h) * (i1 * w / h) + i2 * i2",
        "Intermediate4": "1 - n2 * min(1, i3 / 1.03) ^ 1.5",
        "RedExpression": "getr1d(p1x + i1 * (1 - n1), p1y + i2 * (1 - n1)) * i4",
        "GreenExpression": "g1 * i4",
        "BlueExpression": "getb1d(p1x + i1 * (1 + n1), p1y + i2 * (1 + n1)) * i4",
        "AlphaExpression": "a1",
    }, pos=(110, 0))
    return "Aevo Lente Cromatica", Template(
        "AevoLenteCromatica", "Effects", [ct], [
            Ctrl("LensCT", "NumberIn1", "Aberración cromática", 0.006, MinScale=0, MaxScale=0.04),
            Ctrl("LensCT", "NumberIn2", "Viñeta", 0.3, MinScale=0, MaxScale=1),
            Ctrl("LensCT", "PointIn1", "Centro de la lente", Point(0.5, 0.5)),
        ],
        inputs=[("LensCT", "Image1")], output=("LensCT", "Output"),
        description="Bordes de color hacia las esquinas como un lente real, más viñeta.")


def movimiento_suave():
    p = (":local p = " + PROGRESS + "; "
         "if KbCurve == 1 then return p elseif KbCurve == 2 then return 1 - (1 - p) ^ 3 end; "
         "return p * p * (3 - 2 * p)")
    xf = Tool("Transform", "KbXf", {
        "Size": Expr("KbStart * (KbEnd / math.max(KbStart, 0.001)) ^ KbP", 1),
        "Center": Expr("Point(0.5 + KbPanX * KbP, 0.5 + KbPanY * KbP)", Point(0.5, 0.5)),
        "Angle": Expr("KbRot * KbP"),
        "Edges": 3,
        "KbStart": 1, "KbEnd": 1.12, "KbPanX": 0, "KbPanY": 0, "KbRot": 0, "KbCurve": 0,
        "KbP": Expr(p),
    }, controls=[
        ("KbStart", slider("Zoom al empezar", 1, 1, 1.5, allowed=(0.05, 10))),
        ("KbEnd", slider("Zoom al terminar", 1.12, 1, 1.5, allowed=(0.05, 10))),
        ("KbPanX", slider("Paneo horizontal", 0, -0.1, 0.1)),
        ("KbPanY", slider("Paneo vertical", 0, -0.1, 0.1)),
        ("KbRot", slider("Giro (grados)", 0, -5, 5)),
        ("KbCurve", combo("Curva", ["Suave (entra y sale despacio)", "Constante", "Frena al final"])),
        ("KbP", hidden("Progreso (automático)")),
    ], pos=(110, 0))
    return "Aevo Movimiento Suave", Template(
        "AevoMovimientoSuave", "Effects", [xf], [
            Ctrl("KbXf", "KbStart", "Zoom al empezar", 1),
            Ctrl("KbXf", "KbEnd", "Zoom al terminar", 1.12),
            Ctrl("KbXf", "KbPanX", "Paneo horizontal", 0),
            Ctrl("KbXf", "KbPanY", "Paneo vertical", 0),
            Ctrl("KbXf", "KbRot", "Giro (grados)", 0),
            Ctrl("KbXf", "KbCurve", "Curva", 0),
        ],
        inputs=[("KbXf", "Input")], output=("KbXf", "Output"),
        description="Ken Burns: acercamiento y paneo lento que dura exactamente lo que dura el clip.")


def entrada_pop():
    scale = (":local t = time - comp.RenderStart; local s = 1; "
             "if PopIn > 0 and t < PopIn then local u = math.max(t, 0) / PopIn; local k = 8 - 5 * PopBounce; "
             "s = 1 - math.exp(-k * u) * math.cos(7.853981634 * u) end; "
             "local e = comp.RenderEnd - time; "
             "if PopOut > 0 and e < PopOut then local w = 1 - math.max(e, 0) / PopOut; "
             "s = s * (1 + (0.05 + 0.15 * PopBounce) * math.sin(3.141592654 * w)) * (1 - w * w * w) end; "
             "return s")
    xf = Tool("Transform", "PopXf", {
        "Size": Expr("PopS", 1),
        "Aspect": Expr("math.min(math.max(1 + PopSquash * 1.2 * (PopXf:GetValue(\"PopS\", time + 0.5) - PopXf:GetValue(\"PopS\", time - 0.5)), 0.6), 1.6)", 1),
        "Angle": Expr(":local t = time - comp.RenderStart; if PopIn <= 0 or t >= PopIn then return 0 end; "
                      "local u = math.max(t, 0) / PopIn; return PopSpin * math.exp(-5 * u) * math.cos(4.71238898 * u)"),
        "MotionBlur": 1,
        "Quality": 6,
        "PopIn": 14, "PopOut": 10, "PopBounce": 0.6, "PopSquash": 0.5, "PopSpin": 12,
        "PopS": Expr(scale, 1),
    }, controls=[
        ("PopIn", slider("Entrada (frames)", 14, 0, 60, allowed=(0, 1000))),
        ("PopOut", slider("Salida (frames)", 10, 0, 60, allowed=(0, 1000))),
        ("PopBounce", slider("Rebote", 0.6, 0, 1)),
        ("PopSquash", slider("Estirar y aplastar", 0.5, 0, 1)),
        ("PopSpin", slider("Giro de entrada (grados)", 12, -90, 90)),
        ("PopS", hidden("Escala (automático)")),
    ], pos=(110, 0))
    return "Aevo Entrada Pop", Template(
        "AevoEntradaPop", "Effects", [xf], [
            Ctrl("PopXf", "PopIn", "Entrada (frames)", 14),
            Ctrl("PopXf", "PopOut", "Salida (frames)", 10),
            Ctrl("PopXf", "PopBounce", "Rebote", 0.6),
            Ctrl("PopXf", "PopSquash", "Estirar y aplastar", 0.5),
            Ctrl("PopXf", "PopSpin", "Giro de entrada (grados)", 12),
            Ctrl("PopXf", "Center", "Posición", Point(0.5, 0.5)),
            Ctrl("PopXf", "MotionBlur", "Desenfoque de movimiento", 1),
        ],
        inputs=[("PopXf", "Input")], output=("PopXf", "Output"),
        description="Para logos, fotos o textos: aparece con rebote, se estira y aplasta, y sale con anticipación.")


# =============================================================================
# TRANSICIONES (Entrada 1 = clip que sale, Entrada 2 = clip que entra)
# =============================================================================

def t_glitch():
    ct = Tool("Custom", "TGlitchCT", {
        **custom_names({1: "Intensidad", 2: "Separación RGB (px)", 3: "Desplazamiento",
                        4: "Franjas", 5: "Cambia cada (frames)", 6: "Progreso (automático)",
                        7: "Paso (automático)", 8: "Semilla"}),
        "NumberIn1": 1, "NumberIn2": 30, "NumberIn3": 0.12, "NumberIn4": 24, "NumberIn5": 1, "NumberIn8": 0,
        "NumberIn6": Expr(PROGRESS),
        "NumberIn7": Expr("floor(time / math.max(NumberIn5, 1)) + NumberIn8 * 101"),
        # s1 = joroba: 0 al principio y al final, 1 en la mitad
        "Setup1": "sin(n6 * 180)",
        "Intermediate1": "floor(y * n4)",
        "Intermediate2": "rands(0, 1, i1 * 131 + n7 * 7919 + 17)",
        "Intermediate3": "n6 > 0.5 + (i2 - 0.5) * 0.6 * n1",
        "Intermediate4": "(rands(0, 1, i1 * 71 + n7 * 3571 + 29) < 0.75 * s1) * rands(-1, 1, i1 * 37 + n7 * 997 + 41) * n3 * s1 * n1",
        "Intermediate5": "x + i4",
        "Intermediate6": "n2 / w * s1 * n1 * (1 + (abs(i4) > 0))",
        "RedExpression": "if(i3, getr2d(i5 + i6, y), getr1d(i5 + i6, y))",
        "GreenExpression": "if(i3, getg2d(i5, y), getg1d(i5, y))",
        "BlueExpression": "if(i3, getb2d(i5 - i6, y), getb1d(i5 - i6, y))",
        "AlphaExpression": "if(i3, geta2d(i5, y), geta1d(i5, y))",
    }, pos=(110, 0))
    return "Aevo Glitch", Template(
        "AevoTransGlitch", "Transitions", [ct], [
            Ctrl("TGlitchCT", "NumberIn1", "Intensidad", 1, MinScale=0, MaxScale=1),
            Ctrl("TGlitchCT", "NumberIn2", "Separación RGB (px)", 30, MinScale=0, MaxScale=100),
            Ctrl("TGlitchCT", "NumberIn3", "Desplazamiento de franjas", 0.12, MinScale=0, MaxScale=0.5),
            Ctrl("TGlitchCT", "NumberIn4", "Cantidad de franjas", 24, MinScale=2, MaxScale=80, MinAllowed=1),
            Ctrl("TGlitchCT", "NumberIn5", "Cambia cada (frames)", 1, MinScale=1, MaxScale=6, MinAllowed=1),
            Ctrl("TGlitchCT", "NumberIn8", "Semilla", 0, MinScale=0, MaxScale=100),
        ],
        inputs=[("TGlitchCT", "Image1"), ("TGlitchCT", "Image2")], output=("TGlitchCT", "Output"),
        description="El clip se rompe en franjas digitales y aparece el siguiente, franja por franja.")


def t_zoom():
    first = "local p = math.min(TZoomMix.TZP * 2, 1); "
    second = "local q = math.max(TZoomMix.TZP * 2 - 1, 0); "
    a = Tool("Transform", "TZoomA", {
        "Pivot": Point(0.5, 0.5),
        "Center": Expr("Point(Pivot.X, Pivot.Y)", Point(0.5, 0.5)),
        "Size": Expr(":" + first + "return TZoomMix.TZAmount ^ (p * p * p)", 1),
        "Angle": Expr(":" + first + "return TZoomMix.TZSpin * p * p * p"),
        "Edges": 3, "MotionBlur": 1, "Quality": 8,
    }, pos=(110, 0))
    b = Tool("Transform", "TZoomB", {
        "Pivot": Expr("Point(TZoomA.Pivot.X, TZoomA.Pivot.Y)", Point(0.5, 0.5)),
        "Center": Expr("Point(TZoomA.Pivot.X, TZoomA.Pivot.Y)", Point(0.5, 0.5)),
        "Size": Expr(":" + second + "local e = 1 - (1 - q) ^ 3; return TZoomMix.TZAmount ^ (e - 1)", 1),
        "Angle": Expr(":" + second + "return -TZoomMix.TZSpin * (1 - q) ^ 3"),
        "Edges": 3,
        "MotionBlur": Expr("TZoomA.MotionBlur", 1),
        "Quality": 8,
    }, pos=(110, 70))
    mix = Tool("Dissolve", "TZoomMix", {
        "Background": Link("TZoomA"), "Foreground": Link("TZoomB"),
        "Mix": Expr("iif(TZP >= 0.5, 1, 0)"),
        "TZAmount": 2.5, "TZSpin": 0,
        "TZP": Expr(PROGRESS),
    }, controls=[
        ("TZAmount", slider("Cantidad de zoom", 2.5, 1.2, 6, allowed=(1.01, 50))),
        ("TZSpin", slider("Giro (grados)", 0, -90, 90)),
        ("TZP", hidden("Progreso (automático)")),
    ], pos=(220, 35))
    return "Aevo Zoom", Template(
        "AevoTransZoom", "Transitions", [a, b, mix], [
            Ctrl("TZoomMix", "TZAmount", "Cantidad de zoom", 2.5),
            Ctrl("TZoomMix", "TZSpin", "Giro (grados)", 0),
            Ctrl("TZoomA", "Pivot", "Centro del zoom", Point(0.5, 0.5)),
            Ctrl("TZoomA", "MotionBlur", "Desenfoque de movimiento", 1),
        ],
        inputs=[("TZoomA", "Input"), ("TZoomB", "Input")], output=("TZoomMix", "Output"),
        description="Zoom continuo: el primer clip acelera hacia adentro y el segundo llega frenando, con desenfoque real.")


def t_barrido():
    center_a = (":local d = TWhipMerge.TWDir; local e = TWhipMerge.TWE; "
                "if d == 0 then return Point(0.5 - e, 0.5) elseif d == 1 then return Point(0.5 + e, 0.5) "
                "elseif d == 2 then return Point(0.5, 0.5 + e) end; return Point(0.5, 0.5 - e)")
    center_b = (":local d = TWhipMerge.TWDir; local e = TWhipMerge.TWE; "
                "if d == 0 then return Point(1.5 - e, 0.5) elseif d == 1 then return Point(-0.5 + e, 0.5) "
                "elseif d == 2 then return Point(0.5, -0.5 + e) end; return Point(0.5, 1.5 - e)")
    a = Tool("Transform", "TWhipA", {"Center": Expr(center_a, Point(0.5, 0.5))}, pos=(110, 0))
    b = Tool("Transform", "TWhipB", {"Center": Expr(center_b, Point(1.5, 0.5))}, pos=(110, 70))
    ease = ":local p = TWP; if p < 0.5 then return 0.5 * (2 * p) ^ 4 end; return 1 - 0.5 * (2 - 2 * p) ^ 4"
    m = Tool("Merge", "TWhipMerge", {
        "Background": Link("TWhipA"), "Foreground": Link("TWhipB"), "PerformDepthMerge": 0,
        "TWDir": 0, "TWBlur": 0.25,
        "TWP": Expr(PROGRESS),
        "TWE": Expr(ease),
    }, controls=[
        ("TWDir", combo("Dirección", ["Hacia la izquierda", "Hacia la derecha", "Hacia arriba", "Hacia abajo"])),
        ("TWBlur", slider("Desenfoque", 0.25, 0, 0.6, allowed=(0, 2))),
        ("TWP", hidden("Progreso (automático)")),
        ("TWE", hidden("Recorrido (automático)")),
    ], pos=(220, 35))
    blur = Tool("DirectionalBlur", "TWhipBlur", {
        "Input": Link("TWhipMerge"),
        "Type": 2,
        "Length": Expr("TWhipMerge.TWBlur * math.sin(TWhipMerge.TWP * math.pi) ^ 2"),
        "Angle": Expr("iif(TWhipMerge.TWDir < 2, 0, 90)"),
    }, pos=(330, 35))
    return "Aevo Barrido", Template(
        "AevoTransBarrido", "Transitions", [a, b, m, blur], [
            Ctrl("TWhipMerge", "TWDir", "Dirección", 0),
            Ctrl("TWhipMerge", "TWBlur", "Desenfoque", 0.25),
        ],
        inputs=[("TWhipA", "Input"), ("TWhipB", "Input")], output=("TWhipBlur", "Output"),
        description="Whip pan: los dos clips se deslizan juntos con aceleración y barrido de movimiento.")


def t_destello():
    bump = "math.sin(TFP * math.pi) ^ TFSharp"
    mix = Tool("Dissolve", "TFlashMix", {
        "Mix": Expr("math.min(math.max((TFP - 0.5) / 0.12 + 0.5, 0), 1)"),
        "TFAmount": 1, "TFSharp": 3, "TFBlur": 20, "TFGlow": 1.5,
        "TFP": Expr(PROGRESS),
        "TFBump": Expr(bump),
    }, controls=[
        ("TFAmount", slider("Intensidad", 1, 0, 1)),
        ("TFSharp", slider("Dureza del destello", 3, 1, 8, allowed=(0.2, 50))),
        ("TFBlur", slider("Desenfoque", 20, 0, 100, allowed=(0, 1000))),
        ("TFGlow", slider("Sobreexposición", 1.5, 0, 4, allowed=(0, 20))),
        ("TFP", hidden("Progreso (automático)")),
        ("TFBump", hidden("Destello (automático)")),
    ], pos=(110, 35))
    over = Tool("BrightnessContrast", "TFlashGain", {
        "Input": Link("TFlashMix"),
        "Gain": Expr("1 + TFlashMix.TFGlow * TFlashMix.TFBump", 1),
    }, pos=(220, 35))
    col = Tool("Background", "TFlashColor", {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "TopLeftRed": 1, "TopLeftGreen": 1, "TopLeftBlue": 1, "TopLeftAlpha": 1,
    }, pos=(220, 105))
    m = Tool("Merge", "TFlashMerge", {
        "Background": Link("TFlashGain"), "Foreground": Link("TFlashColor"), "PerformDepthMerge": 0,
        "Blend": Expr("TFlashMix.TFAmount * TFlashMix.TFBump", 0),
    }, pos=(330, 35))
    blur = Tool("Blur", "TFlashBlur", {
        "Input": Link("TFlashMerge"), "Filter": FuID("Fast Gaussian"),
        "XBlurSize": Expr("TFlashMix.TFBlur * TFlashMix.TFBump"),
    }, pos=(440, 35))
    return "Aevo Destello", Template(
        "AevoTransDestello", "Transitions", [mix, over, col, m, blur], [
            Ctrl("TFlashMix", "TFAmount", "Intensidad", 1),
            Ctrl("TFlashMix", "TFSharp", "Dureza del destello", 3),
            Ctrl("TFlashMix", "TFGlow", "Sobreexposición", 1.5),
            Ctrl("TFlashMix", "TFBlur", "Desenfoque", 20),
            *bg_color_ctrls("TFlashColor", "Color del destello", (1, 1, 1), 1),
        ],
        inputs=[("TFlashMix", "Background"), ("TFlashMix", "Foreground")], output=("TFlashBlur", "Output"),
        description="Flash de luz: la imagen se quema hacia el color que elijas y aparece el siguiente clip.")


# =============================================================================
# TÍTULOS
# =============================================================================

def t_cinematico():
    txt = text_tool("CineText", "AEVO SPECT", "Regular", 0.07, (110, 0), extra={
        "CharacterSpacing": Expr("CineSpacing + CineExpand * CineMerge.CineP", 1.15),
        "CineSpacing": 1.15, "CineExpand": 0.25,
    })
    txt.controls = [
        ("CineSpacing", slider("Espaciado entre letras", 1.15, 0.8, 3, allowed=(0, 20))),
        ("CineExpand", slider("Las letras se separan", 0.25, 0, 1.5)),
    ]
    blur = Tool("Blur", "CineBlur", {
        "Input": Link("CineText"), "Filter": FuID("Fast Gaussian"),
        "XBlurSize": Expr("CineMerge.CineBlurAmt * (1 - CineMerge.CineVis)"),
    }, pos=(220, 0))
    bg = transparent("CineBg", (220, -70))
    m = Tool("Merge", "CineMerge", {
        "Background": Link("CineBg"), "Foreground": Link("CineBlur"), "PerformDepthMerge": 0,
        "Blend": Expr("CineVis", 1),
        "Size": Expr("1 + CineDrift * CineP", 1),
        "CineIn": 24, "CineOut": 24, "CineBlurAmt": 12, "CineDrift": 0.06,
        "CineP": Expr(PROGRESS),
        "CineVis": Expr(visibility("CineIn", "CineOut")),
    }, controls=[
        ("CineIn", slider("Entrada (frames)", 24, 0, 96, allowed=(0, 10000))),
        ("CineOut", slider("Salida (frames)", 24, 0, 96, allowed=(0, 10000))),
        ("CineBlurAmt", slider("Desenfoque al entrar y salir", 12, 0, 50, allowed=(0, 500))),
        ("CineDrift", slider("Acercamiento lento", 0.06, 0, 0.3)),
        ("CineP", hidden("Progreso (automático)")),
        ("CineVis", hidden("Visibilidad (automático)")),
    ], pos=(330, 0))
    return "Aevo Titulo Cinematico", Template(
        "AevoTituloCinematico", "Titles", [txt, blur, bg, m], [
            Ctrl("CineText", "StyledText", "Texto"),
            Ctrl("CineText", "Font", "Fuente", group=2),
            Ctrl("CineText", "Style", "Estilo", group=2),
            Ctrl("CineText", "Size", "Tamaño", 0.07, MinScale=0, MaxScale=0.3),
            *text_color_ctrls("CineText"),
            Ctrl("CineText", "Center", "Posición", Point(0.5, 0.5)),
            Ctrl("CineText", "CineSpacing", "Espaciado entre letras", 1.15),
            Ctrl("CineText", "CineExpand", "Las letras se separan", 0.25),
            Ctrl("CineMerge", "CineIn", "Entrada (frames)", 24),
            Ctrl("CineMerge", "CineOut", "Salida (frames)", 24),
            Ctrl("CineMerge", "CineBlurAmt", "Desenfoque al entrar y salir", 12),
            Ctrl("CineMerge", "CineDrift", "Acercamiento lento", 0.06),
        ],
        output=("CineMerge", "Output"),
        description="Título de tráiler: aparece desenfocado, las letras se separan despacio y se va igual.")


def t_glitch_titulo():
    txt = text_tool("GTText", "AEVO SPECT", "Bold", 0.09, (110, 0))
    env = (":local t = time - comp.RenderStart; local e = comp.RenderEnd - time; "
           "local a = 0; if GTMerge.GTIn > 0 then a = (1 - math.min(math.max(t / GTMerge.GTIn, 0), 1)) ^ 2 end; "
           "local b = 0; if GTMerge.GTOut > 0 then b = (1 - math.min(math.max(e / GTMerge.GTOut, 0), 1)) ^ 2 end; "
           "local s = floor(time / 3); local h = (math.sin(s * 12.9898 + 4.1) * 43758.5453) % 1; "
           "local c = 0; if h < GTMerge.GTFreq then c = 0.5 end; "
           "return math.max(a, b, c)")
    ct = Tool("Custom", "GTGlitch", {
        **custom_names({1: "Intensidad (automático)", 2: "Separación RGB (px)", 3: "Desplazamiento",
                        4: "Franjas", 6: "Franjas rotas", 8: "Paso (automático)"}),
        "Image1": Link("GTText"),
        "NumberIn1": Expr(env),
        "NumberIn2": 24, "NumberIn3": 0.08, "NumberIn4": 14, "NumberIn6": 0.45,
        "NumberIn8": Expr("floor(time / 2)"),
        "Intermediate1": "floor(y * n4)",
        "Intermediate2": "rands(0, 1, i1 * 131 + n8 * 7919 + 17)",
        "Intermediate3": "(i2 < n6) * n1",
        "Intermediate4": "i3 * rands(-1, 1, i1 * 71 + n8 * 3571 + 29) * n3",
        "Intermediate5": "x + i4",
        "Intermediate6": "n2 / w * n1 * (1 + 2 * (i3 > 0))",
        "RedExpression": "getr1b(i5 + i6, y)",
        "GreenExpression": "getg1b(i5, y)",
        "BlueExpression": "getb1b(i5 - i6, y)",
        "AlphaExpression": "max(geta1b(i5 + i6, y), max(geta1b(i5, y), geta1b(i5 - i6, y)))",
    }, pos=(220, 0))
    flicker = (":local t = time - comp.RenderStart; local e = comp.RenderEnd - time; "
               "local h = (math.sin(floor(time) * 78.233 + 1.7) * 43758.5453) % 1; "
               "if GTIn > 0 and t < GTIn and h > t / GTIn then return 0.15 end; "
               "if GTOut > 0 and e < GTOut and h > e / GTOut then return 0.15 end; "
               "if GTOut > 0 and e <= 0 then return 0 end; return 1")
    bg = transparent("GTBg", (220, -70))
    m = Tool("Merge", "GTMerge", {
        "Background": Link("GTBg"), "Foreground": Link("GTGlitch"), "PerformDepthMerge": 0,
        "Blend": Expr(flicker, 1),
        "GTIn": 14, "GTOut": 10, "GTFreq": 0.08,
    }, controls=[
        ("GTIn", slider("Entrada (frames)", 14, 0, 60, allowed=(0, 10000))),
        ("GTOut", slider("Salida (frames)", 10, 0, 60, allowed=(0, 10000))),
        ("GTFreq", slider("Glitches sueltos en el medio", 0.08, 0, 0.5)),
    ], pos=(330, 0))
    return "Aevo Titulo Glitch", Template(
        "AevoTituloGlitch", "Titles", [txt, ct, bg, m], [
            Ctrl("GTText", "StyledText", "Texto"),
            Ctrl("GTText", "Font", "Fuente", group=2),
            Ctrl("GTText", "Style", "Estilo", group=2),
            Ctrl("GTText", "Size", "Tamaño", 0.09, MinScale=0, MaxScale=0.3),
            *text_color_ctrls("GTText"),
            Ctrl("GTText", "Center", "Posición", Point(0.5, 0.5)),
            Ctrl("GTMerge", "GTIn", "Entrada (frames)", 14),
            Ctrl("GTMerge", "GTOut", "Salida (frames)", 10),
            Ctrl("GTMerge", "GTFreq", "Glitches sueltos en el medio", 0.08),
            Ctrl("GTGlitch", "NumberIn2", "Separación RGB (px)", 24, MinScale=0, MaxScale=80),
            Ctrl("GTGlitch", "NumberIn3", "Desplazamiento de franjas", 0.08, MinScale=0, MaxScale=0.3),
            Ctrl("GTGlitch", "NumberIn4", "Cantidad de franjas", 14, MinScale=2, MaxScale=60, MinAllowed=1),
        ],
        output=("GTMerge", "Output"),
        description="El texto entra parpadeando y roto en franjas, se calma, y se rompe otra vez al salir.")


def cascada():
    txt = text_tool("CasText", Link("CasFollow", "StyledText"), "Bold", 0.09, (220, 0),
                    extra={"LayoutRotation": 1})
    follow = Tool("StyledTextFollower", "CasFollow", {
        "Delay": 1.5,
        "Text": Raw('StyledText {\n\t\t\t\t\t\t\t\tValue = "AEVO SPECT"\n\t\t\t\t\t\t\t}'),
        "TransformRotation": 1,
        "Opacity1": Link("CasOpacity", "Value"),
        "CharacterAngleZ": Link("CasAngle", "Value"),
        "CharacterSizeX": Link("CasSizeX", "Value"),
        "CharacterSizeY": Link("CasSizeY", "Value"),
        **{f"Softness{i}": 1 for i in range(1, 9)},
    })
    # Cada letra: aparece (0-5), crece pasándose (anticipa el tamaño final),
    # se aplasta un poco y se asienta. Y va adelante que X: estirar y aplastar.
    op = eased_spline("CasOpacity", [(0, 0), (5, 1)], (164, 193, 252))
    ang = eased_spline("CasAngle", [(0, 25), (7, -6), (12, 0)], (255, 80, 80))
    sx = eased_spline("CasSizeX", [(0, 0.3), (6, 1.12), (10, 0.97), (13, 1)], (250, 200, 40))
    sy = eased_spline("CasSizeY", [(0, 0.3), (4, 1.25), (8, 0.92), (12, 1)], (40, 220, 120))
    bg = transparent("CasBg", (220, -70))
    m = Tool("Merge", "CasMerge", {
        "Background": Link("CasBg"), "Foreground": Link("CasText"), "PerformDepthMerge": 0,
        "Blend": Expr(visibility(0, "CasOut"), 1),
        "CasOut": 10,
    }, controls=[
        ("CasOut", slider("Salida (frames)", 10, 0, 60, allowed=(0, 10000))),
    ], pos=(330, 0))
    return "Aevo Letras en Cascada", Template(
        "AevoLetrasCascada", "Titles", [follow, op, ang, sx, sy, txt, bg, m], [
            Ctrl("CasText", "StyledText", "Texto"),
            Ctrl("CasText", "Font", "Fuente", group=2),
            Ctrl("CasText", "Style", "Estilo", group=2),
            Ctrl("CasText", "Size", "Tamaño", 0.09, MinScale=0, MaxScale=0.3),
            *text_color_ctrls("CasText"),
            Ctrl("CasText", "Center", "Posición", Point(0.5, 0.5)),
            Ctrl("CasFollow", "Delay", "Retraso entre letras (frames)", 1.5, MinScale=0, MaxScale=6),
            Ctrl("CasMerge", "CasOut", "Salida (frames)", 10),
        ],
        output=("CasMerge", "Output"),
        description="Las letras saltan una tras otra: crecen, giran, se estiran y se asientan.")


def lower_third():
    line_y, x0 = 0.19, 0.1
    # El nombre se apoya ENCIMA de la línea y el rol cuelga DEBAJO de ella.
    name = text_tool("LTName", "SANTIAGO", "Bold", 0.055, (110, 0), center=(x0, line_y + 0.014),
                     left=True, vanchor=-1)
    role = text_tool("LTRole", "Director creativo · Aevo Spect", "Regular", 0.03, (110, 140),
                     center=(x0, line_y - 0.014), left=True, vanchor=1,
                     extra={"Red1": 0.85, "Green1": 0.85, "Blue1": 0.85})
    # El nombre sube desde detrás de la línea y el rol baja desde detrás de ella.
    # Se mueven 2.2 veces su tamaño para quedar escondidos del todo al empezar.
    name_xf = Tool("Transform", "LTNameXf", {
        "Input": Link("LTName"),
        "Center": Expr("Point(0.5, 0.5 - 2.2 * LTName.Size * (1 - LTPlace.LTPN))", Point(0.5, 0.5)),
    }, pos=(220, 0))
    role_xf = Tool("Transform", "LTRoleXf", {
        "Input": Link("LTRole"),
        "Center": Expr("Point(0.5, 0.5 + 2.2 * LTRole.Size * (1 - LTPlace.LTPR))", Point(0.5, 0.5)),
    }, pos=(220, 140))
    cut_name = Tool("Custom", "LTNameCut", {
        **custom_names({1: "Línea de corte"}),
        "Image1": Link("LTNameXf"),
        "NumberIn1": Expr(f"{line_y} + LTLine.NumberIn3 / 1080 * 0.6", line_y),
        "Intermediate1": "clamp((y - n1) * h)",
        "RedExpression": "r1 * i1", "GreenExpression": "g1 * i1",
        "BlueExpression": "b1 * i1", "AlphaExpression": "a1 * i1",
    }, pos=(330, 0))
    cut_role = Tool("Custom", "LTRoleCut", {
        **custom_names({1: "Línea de corte"}),
        "Image1": Link("LTRoleXf"),
        "NumberIn1": Expr(f"{line_y} - LTLine.NumberIn3 / 1080 * 0.6", line_y),
        "Intermediate1": "clamp((n1 - y) * h)",
        "RedExpression": "r1 * i1", "GreenExpression": "g1 * i1",
        "BlueExpression": "b1 * i1", "AlphaExpression": "a1 * i1",
    }, pos=(330, 140))
    bg = transparent("LTBg", (220, 70))
    col = Tool("Background", "LTColor", {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "TopLeftRed": 1, "TopLeftGreen": 0.78, "TopLeftBlue": 0.25, "TopLeftAlpha": 1,
    }, pos=(220, 105))
    # La línea crece de izquierda a derecha (n4 = cuánto se ve).
    line = Tool("Custom", "LTLine", {
        **custom_names({1: "Inicio", 2: "Largo", 3: "Grosor (px)", 4: "Crecimiento (automático)", 5: "Altura"}),
        "Image1": Link("LTBg"), "Image2": Link("LTColor"),
        "NumberIn1": x0, "NumberIn2": 0.24, "NumberIn3": 4, "NumberIn5": line_y,
        "NumberIn4": Expr("LTPlace.LTPB"),
        "Intermediate1": "clamp((x - n1) * w + 0.5) * clamp((n1 + n2 * n4 - x) * w + 0.5)",
        "Intermediate2": "clamp(n3 / 2 - abs(y - n5) * h + 0.5)",
        "Intermediate3": "i1 * i2 * (n4 > 0)",
        "RedExpression": "r2 * i3", "GreenExpression": "g2 * i3",
        "BlueExpression": "b2 * i3", "AlphaExpression": "i3",
    }, pos=(330, 70))
    m1 = Tool("Merge", "LTM1", {"Background": Link("LTLine"), "Foreground": Link("LTNameCut"), "PerformDepthMerge": 0}, pos=(440, 70))
    m2 = Tool("Merge", "LTM2", {"Background": Link("LTM1"), "Foreground": Link("LTRoleCut"), "PerformDepthMerge": 0}, pos=(550, 70))
    place = Tool("Transform", "LTPlace", {
        "Input": Link("LTM2"),
        "LTIn": 24, "LTOut": 16,
        # Entrada: (empieza, dura) como fracción de la entrada.
        # Salida: (queda listo cuando falta, dura) como fracción de la salida.
        # Entra la línea, luego el nombre y el rol; salen el nombre y el rol, y la línea al final.
        "LTPB": Expr(phase("LTIn", "LTOut", 0, 0.45, 0, 0.35)),
        "LTPN": Expr(phase("LTIn", "LTOut", 0.25, 0.6, 0.4, 0.55)),
        "LTPR": Expr(phase("LTIn", "LTOut", 0.4, 0.6, 0.3, 0.6)),
    }, controls=[
        ("LTIn", slider("Entrada (frames)", 24, 0, 96, allowed=(0, 10000))),
        ("LTOut", slider("Salida (frames)", 16, 0, 96, allowed=(0, 10000))),
        ("LTPB", hidden("Línea (automático)")),
        ("LTPN", hidden("Nombre (automático)")),
        ("LTPR", hidden("Rol (automático)")),
    ], pos=(660, 70))
    return "Aevo Lower Third", Template(
        "AevoLowerThird", "Titles", [name, role, name_xf, role_xf, cut_name, cut_role, bg, col, line, m1, m2, place], [
            Ctrl("LTName", "StyledText", "Nombre"),
            Ctrl("LTName", "Font", "Fuente del nombre", group=2),
            Ctrl("LTName", "Style", "Estilo del nombre", group=2),
            Ctrl("LTName", "Size", "Tamaño del nombre", 0.055, MinScale=0, MaxScale=0.2),
            *text_color_ctrls("LTName", "Color del nombre", 10),
            Ctrl("LTRole", "StyledText", "Rol / descripción"),
            Ctrl("LTRole", "Font", "Fuente del rol", group=3),
            Ctrl("LTRole", "Style", "Estilo del rol", group=3),
            Ctrl("LTRole", "Size", "Tamaño del rol", 0.03, MinScale=0, MaxScale=0.15),
            *bg_color_ctrls("LTColor", "Color de la línea", (1, 0.78, 0.25), 11),
            Ctrl("LTLine", "NumberIn2", "Largo de la línea", 0.24, MinScale=0, MaxScale=0.8),
            Ctrl("LTLine", "NumberIn3", "Grosor de la línea (px)", 4, MinScale=1, MaxScale=20, MinAllowed=0),
            Ctrl("LTPlace", "Center", "Posición", Point(0.5, 0.5)),
            Ctrl("LTPlace", "Size", "Tamaño general", 1, MinScale=0.3, MaxScale=2),
            Ctrl("LTPlace", "LTIn", "Entrada (frames)", 24),
            Ctrl("LTPlace", "LTOut", "Salida (frames)", 16),
        ],
        output=("LTPlace", "Output"),
        description="Nombre y rol: una línea crece, el nombre sube y el rol baja desde detrás de ella.")


# =============================================================================
# GENERADORES
# =============================================================================

def fondo_digital():
    base = Tool("Background", "FDBase", {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "TopLeftRed": 0.015, "TopLeftGreen": 0.02, "TopLeftBlue": 0.05, "TopLeftAlpha": 1,
    }, pos=(0, 0))
    line = Tool("Background", "FDLine", {
        "Width": 1920, "Height": 1080, "UseFrameFormatSettings": 1,
        "TopLeftRed": 0.1, "TopLeftGreen": 0.75, "TopLeftBlue": 1, "TopLeftAlpha": 1,
    }, pos=(0, 70))
    ct = Tool("Custom", "FDGrid", {
        **custom_names({1: "Tamaño de la cuadrícula (px)", 2: "Grosor (px)", 3: "Velocidad (px por frame)",
                        4: "Brillo de las líneas", 5: "Viñeta", 6: "Pulso", 7: "Líneas de escaneo",
                        8: "Tiempo (automático)"}),
        "Image1": Link("FDBase"), "Image2": Link("FDLine"),
        "NumberIn1": 80, "NumberIn2": 1.5, "NumberIn3": 0.6, "NumberIn4": 0.5,
        "NumberIn5": 0.6, "NumberIn6": 0.3, "NumberIn7": 0.15,
        "NumberIn8": Expr("time"),
        "Setup1": "1 - n6 * 0.5 * (1 + sin(n8 * 6))",
        "Intermediate1": "x * w + n8 * n3",
        "Intermediate2": "y * h + n8 * n3 * 0.5",
        "Intermediate3": "min(i1 % n1, n1 - i1 % n1)",
        "Intermediate4": "min(i2 % n1, n1 - i2 % n1)",
        "Intermediate5": "max(max(0, 1 - i3 / n2), max(0, 1 - i4 / n2)) + max(0, 1 - sqrt(i3 * i3 + i4 * i4) / (n2 * 3)) * 1.5",
        "Intermediate6": "(1 - n5 * min(1, ((x - 0.5) * (x - 0.5) * w * w / (h * h) + (y - 0.5) * (y - 0.5)) * 1.3)) * (1 - n7 * (0.5 + 0.5 * cos(y * h * 180)))",
        "RedExpression": "(r1 + r2 * i5 * n4 * s1) * i6",
        "GreenExpression": "(g1 + g2 * i5 * n4 * s1) * i6",
        "BlueExpression": "(b1 + b2 * i5 * n4 * s1) * i6",
        "AlphaExpression": "1",
    }, pos=(110, 35))
    return "Aevo Fondo Digital", Template(
        "AevoFondoDigital", "Generators", [base, line, ct], [
            *bg_color_ctrls("FDBase", "Color de fondo", (0.015, 0.02, 0.05), 1),
            *bg_color_ctrls("FDLine", "Color de las líneas", (0.1, 0.75, 1), 2),
            Ctrl("FDGrid", "NumberIn1", "Tamaño de la cuadrícula (px)", 80, MinScale=10, MaxScale=300, MinAllowed=2),
            Ctrl("FDGrid", "NumberIn2", "Grosor de las líneas (px)", 1.5, MinScale=0.3, MaxScale=8, MinAllowed=0.1),
            Ctrl("FDGrid", "NumberIn3", "Velocidad (px por frame)", 0.6, MinScale=0, MaxScale=5),
            Ctrl("FDGrid", "NumberIn4", "Brillo de las líneas", 0.5, MinScale=0, MaxScale=1),
            Ctrl("FDGrid", "NumberIn6", "Pulso", 0.3, MinScale=0, MaxScale=1),
            Ctrl("FDGrid", "NumberIn5", "Viñeta", 0.6, MinScale=0, MaxScale=1),
            Ctrl("FDGrid", "NumberIn7", "Líneas de escaneo", 0.15, MinScale=0, MaxScale=1),
        ],
        output=("FDGrid", "Output"),
        description="Fondo tecnológico: cuadrícula que se desliza, nodos que brillan, pulso y líneas de escaneo.")


ALL = [
    glitch_digital, vhs, temblor, neon, zoom_golpe, barras_cine, lente_cromatica,
    movimiento_suave, entrada_pop,
    t_glitch, t_zoom, t_barrido, t_destello,
    t_cinematico, t_glitch_titulo, cascada, lower_third,
    fondo_digital,
]
