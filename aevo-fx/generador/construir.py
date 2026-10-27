"""Genera las plantillas .setting y el paquete «Aevo FX.drfx».

    python3 aevo-fx/generador/construir.py
"""

import os
import shutil
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from plantillas import ALL  # noqa: E402

OUT = os.path.join(ROOT, "plantillas")
DRFX = os.path.join(ROOT, "Aevo FX.drfx")


def build():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    written = []
    for make in ALL:
        title, tpl = make()
        folder = os.path.join(OUT, "Edit", tpl.kind)
        os.makedirs(folder, exist_ok=True)
        path = os.path.join(folder, title + ".setting")
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(tpl.render(title))
        written.append(path)

    # .drfx = zip de la carpeta Edit con los .setting sueltos en cada tipo
    # (con sus carpetas, como lo comprime Windows o el Mac).
    with zipfile.ZipFile(DRFX, "w", zipfile.ZIP_DEFLATED) as z:
        folders = {"Edit/"} | {os.path.relpath(os.path.dirname(p), OUT).replace(os.sep, "/") + "/" for p in written}
        for d in sorted(folders):
            z.writestr(zipfile.ZipInfo(d), "")
        for path in sorted(written):
            z.write(path, os.path.relpath(path, OUT).replace(os.sep, "/"))
    return written


if __name__ == "__main__":
    files = build()
    for p in files:
        print(os.path.relpath(p, ROOT))
    print(f"{len(files)} plantillas + {os.path.relpath(DRFX, ROOT)}")
