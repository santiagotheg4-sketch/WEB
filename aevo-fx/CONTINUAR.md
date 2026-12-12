# Para seguir desde el PC de Santiago

Este archivo es para una sesión de Claude que corre dentro del computador de Santiago, con acceso a su Chrome y a su DaVinci Resolve. La sesión anterior corría en un servidor en la nube y no podía ver su pantalla.

## Qué hay hecho

- `aevo-fx/` es el paquete **Aevo FX**: 18 plantillas de Fusion para DaVinci Resolve (9 efectos, 4 transiciones, 4 títulos, 1 fondo).
- `aevo-fx/Aevo FX.drfx` se instala con doble clic con DaVinci abierto.
- `aevo-fx/generador/` genera todo: `plantillas.py` (las plantillas), `construir.py`, `validar.py` (revisa cada parámetro contra 916 macros reales) y `emulador.py` (vistas previas).
- `aevo-fx/GUIA.md` es la guía para el usuario final.

## Qué pidió Santiago (diciembre 2026)

1. Investigar los efectos visuales del Instagram **_ivan.ramirez_** (sin tildes). Desde la nube Instagram bloquea todo, por eso hace falta su Chrome con la sesión iniciada.
2. Mejorar todos los efectos y hacer más, con calidad para **venderlos en redes** a gente que hace audiovisual.
3. No dejar nada a medias.

## Qué hacer en el PC

1. **Iván Ramírez.** En Chrome, abre `https://www.instagram.com/_ivan.ramirez_/` y revisa sus reels. Por cada efecto que valga la pena anota el link, en qué segundo pasa y cómo está hecho (zoom, glitch, transición, texto, máscara, velocidad, color). Si se puede, guarda el video o graba la pantalla en una carpeta de Google Drive llamada `Ivan efectos`, para que la sesión de la nube también lo vea.
2. **Probar en DaVinci de verdad.** Haz doble clic en `aevo-fx/Aevo FX.drfx` con DaVinci abierto. En la página Edit, prueba cada plantilla: los efectos sobre un clip, las transiciones entre dos clips, los títulos encima y el fondo solo. Por cada una anota si aparece, si hace lo que dice la guía y cualquier error (página Fusion › Workspace › Console). Toma capturas.
3. **Cambiar lo que falle** en `aevo-fx/generador/plantillas.py`, nunca a mano en los `.setting`. Después corre:
   ```
   pip install lupa numpy pillow
   python3 aevo-fx/generador/construir.py
   python3 aevo-fx/generador/validar.py
   ```
4. Haz commit y push a la rama `claude/davinci-resolve-visual-effects-7x5aq2`.

## Reglas de estilo para cualquier texto para Santiago

Español natural, frases cortas y largas mezcladas, sin rayas largas, sin frases de marketing genérico. Que suene a él, no a IA.
