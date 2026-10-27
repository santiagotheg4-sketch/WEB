#!/bin/bash
# Copia las plantillas de Aevo FX a la carpeta de plantillas de DaVinci Resolve.
# Cierra DaVinci Resolve antes de ejecutarlo.

SRC="$(cd "$(dirname "$0")/../plantillas/Edit" && pwd)"
DST="$HOME/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit"

if [ ! -d "$SRC" ]; then
  echo "No encuentro la carpeta de plantillas: $SRC"
  exit 1
fi

for T in Effects Transitions Titles Generators; do
  mkdir -p "$DST/$T/Aevo FX"
  cp -f "$SRC/$T/"*.setting "$DST/$T/Aevo FX/"
done

echo
echo "Listo. Aevo FX quedó instalado en:"
echo "$DST"
echo
echo "Abre DaVinci Resolve y busca «Aevo» en la Effects Library."
