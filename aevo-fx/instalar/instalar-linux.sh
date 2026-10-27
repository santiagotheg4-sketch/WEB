#!/bin/bash
# Copia las plantillas de Aevo FX a la carpeta de plantillas de DaVinci Resolve en Linux.

SRC="$(cd "$(dirname "$0")/../plantillas/Edit" && pwd)"
DST="$HOME/.local/share/DaVinciResolve/Fusion/Templates/Edit"

for T in Effects Transitions Titles Generators; do
  mkdir -p "$DST/$T/Aevo FX"
  cp -f "$SRC/$T/"*.setting "$DST/$T/Aevo FX/"
done

echo "Listo. Aevo FX quedó instalado en: $DST"
