# Aevo FX

18 plantillas de efectos para DaVinci Resolve: 9 efectos, 4 transiciones, 4 títulos y 1 fondo animado. Todas están hechas con nodos normales de Fusion, así que funcionan en el **DaVinci Resolve gratis** (no usan nada de la versión Studio) y cualquiera se puede abrir para ver cómo está armada por dentro.

No se animan con keyframes fijos. Cada una lee cuánto dura el clip, la transición o el título y se acomoda sola. Si alargas un título, la salida se va con el final. Si acortas una transición, el cambio sigue cayendo justo en la mitad.

## Antes de empezar: lo que está probado y lo que no

Lo hice sin tener DaVinci abierto, así que la prueba de verdad es la tuya. Lo que sí revisé:

- **Los nombres de cada parámetro.** Cada uno lo comparé con 916 macros y composiciones reales de Fusion hechas por la comunidad. Si un nombre no aparecía en ninguna, lo cambié. Hay solo dos excepciones en «Letras en Cascada» (el tamaño por letra), sacadas de un ejemplo del foro de Blackmagic.
- **Las conexiones y las expresiones.** Un validador revisa que cada nodo exista, que cada cable llegue a algo real y que cada fórmula compile.
- **Las animaciones.** Escribí un emulador que lee los mismos archivos que instalas y dibuja los frames. De ahí salen las vistas previas de abajo. Se parecen a lo que vas a ver, pero no son DaVinci: el desenfoque y las letras van a verse algo distintos.

Si algo no funciona, abajo explico qué mandarme para arreglarlo rápido.

## Instalar

**La forma fácil.** Abre DaVinci Resolve y haz doble clic en `Aevo FX.drfx`. DaVinci pregunta si quieres instalar el paquete: dale a **Install**. Si no aparecen enseguida, cierra y vuelve a abrir DaVinci.

**Con el instalador.** Cierra DaVinci y abre la carpeta `instalar`:
- Windows: doble clic en `Instalar en Windows.bat`.
- Mac: clic derecho en `Instalar en Mac.command` y luego **Abrir** (la primera vez el Mac pide confirmar).

**A mano.** Copia lo que hay dentro de `plantillas/Edit` (las carpetas Effects, Transitions, Titles y Generators) a:
- Windows: `C:\Users\TU_USUARIO\AppData\Roaming\Blackmagic Design\DaVinci Resolve\Support\Fusion\Templates\Edit`
- Mac: `/Users/TU_USUARIO/Library/Application Support/Blackmagic Design/DaVinci Resolve/Fusion/Templates/Edit`

Usa una sola de las tres formas. Si usas dos, te salen repetidas.

**Dónde aparecen.** En la página Edit, abre la **Effects Library** (arriba a la izquierda) y busca «Aevo». Están en:
- Toolbox › Effects › Fusion Effects
- Toolbox › Video Transitions › Fusion Transitions
- Toolbox › Titles › Fusion Titles
- Toolbox › Generators › Fusion Generators

**Desinstalar.** Si usaste el `.drfx`, DaVinci guarda una copia dentro de la carpeta `Fusion/Templates` (la de arriba, sin entrar a `Edit`): bórrala y reinicia. Si usaste el instalador, borra las carpetas `Aevo FX` que quedaron dentro de `Templates/Edit/Effects`, `Transitions`, `Titles` y `Generators`.

## Las plantillas

Los controles salen en el **Inspector** (arriba a la derecha) cuando seleccionas el clip, la transición o el título.

### Efectos (arrástralos encima de un clip)

| | Qué hace | Controles que más vas a tocar |
|---|---|---|
| ![](vistas-previas/Aevo%20Glitch%20Digital.gif) | **Aevo Glitch Digital.** Separa los colores y corre franjas de la imagen, cambiando cada pocos frames. | Intensidad, Separación RGB, Cantidad de franjas, Cambia cada (frames). |
| ![](vistas-previas/Aevo%20VHS.gif) | **Aevo VHS.** Cinta vieja: líneas, color corrido, temblor por línea, ruido y la banda de tracking que baja por la imagen. | Intensidad, Ruido, Banda de tracking. |
| ![](vistas-previas/Aevo%20Temblor%20de%20Camara.gif) | **Aevo Temblor de Cámara.** Cámara en mano que se siente real: mezcla tres ondas distintas en vez de un temblor robótico, con desenfoque de movimiento. Los bordes se reflejan, nunca sale negro. | Fuerza, Velocidad, Rotación. |
| ![](vistas-previas/Aevo%20Brillo%20Neon.gif) | **Aevo Brillo Neón.** Lo que es claro brilla con dos halos, uno pegado y otro abierto, del color que elijas. | Umbral (qué brilla), Tamaño, Intensidad, Color. |
| ![](vistas-previas/Aevo%20Zoom%20Golpe.gif) | **Aevo Zoom Golpe.** Zoom de impacto: sube rápido y vuelve frenando. Se puede repetir al ritmo de la música. | Fuerza, Subida, Bajada, Repetir cada (frames), Destello. |
| ![](vistas-previas/Aevo%20Barras%20de%20Cine.gif) | **Aevo Barras de Cine.** Barras negras con la proporción que quieras, entrando animadas. También funciona en video vertical. | Proporción (2.39, 2.0, 1.85, 1.33), Entrada, Salida. |
| ![](vistas-previas/Aevo%20Lente%20Cromatica.gif) | **Aevo Lente Cromática.** Bordes de color que crecen hacia las esquinas como en un lente de verdad, más viñeta. | Aberración, Viñeta, Centro. |
| ![](vistas-previas/Aevo%20Movimiento%20Suave.gif) | **Aevo Movimiento Suave.** Ken Burns: acercamiento y paneo lento que dura exactamente lo que dura el clip. Ideal para fotos. | Zoom al empezar y al terminar, Paneo, Curva. |
| ![](vistas-previas/Aevo%20Entrada%20Pop.gif) | **Aevo Entrada Pop.** Para logos, fotos o textos: aparece con rebote, se estira y se aplasta, y al final se infla un poco antes de desaparecer. | Entrada, Salida, Rebote, Estirar y aplastar, Giro. |

### Transiciones (arrástralas entre dos clips)

| | Qué hace | Duración que funciona bien |
|---|---|---|
| ![](vistas-previas/Aevo%20Glitch.gif) | **Aevo Glitch.** El clip se rompe en franjas y el siguiente aparece franja por franja. | 6 a 12 frames |
| ![](vistas-previas/Aevo%20Zoom.gif) | **Aevo Zoom.** El primer clip acelera hacia adentro y el segundo llega frenando, sin cortar la velocidad. Puedes elegir el punto del zoom y sumarle giro. | 10 a 16 frames |
| ![](vistas-previas/Aevo%20Barrido.gif) | **Aevo Barrido.** Whip pan: los dos clips se deslizan juntos con barrido. Elige la dirección. | 8 a 12 frames |
| ![](vistas-previas/Aevo%20Destello.gif) | **Aevo Destello.** La imagen se quema hacia el color que elijas y aparece el siguiente clip. | 6 a 10 frames |

### Títulos (arrástralos a una pista encima del video)

| | Qué hace |
|---|---|
| ![](vistas-previas/Aevo%20Titulo%20Cinematico.gif) | **Aevo Título Cinemático.** Estilo tráiler: entra desenfocado, las letras se separan despacio durante todo el título y se va igual. |
| ![](vistas-previas/Aevo%20Titulo%20Glitch.gif) | **Aevo Título Glitch.** Entra parpadeando y roto en franjas, se calma, tiene algún glitch suelto en el medio y se rompe otra vez al salir. |
| ![](vistas-previas/Aevo%20Letras%20en%20Cascada.gif) | **Aevo Letras en Cascada.** Las letras saltan una tras otra: crecen pasándose, giran, se estiran y se asientan. |
| ![](vistas-previas/Aevo%20Lower%20Third.gif) | **Aevo Lower Third.** Nombre y rol. Crece una línea, el nombre sube desde detrás de ella y el rol baja. Al salir se esconden detrás de la línea y la línea se recoge. |

Todos tienen texto, fuente, tamaño, color y posición, además de **Entrada** y **Salida** en frames.

### Fondo (arrástralo a la línea de tiempo como un clip)

| | Qué hace |
|---|---|
| ![](vistas-previas/Aevo%20Fondo%20Digital.gif) | **Aevo Fondo Digital.** Cuadrícula que se desliza, puntos que brillan en los cruces, pulso y líneas de escaneo. Sirve de fondo para textos o, con el modo de composición en Screen, encima de un video. |

## Tiempos que funcionan

Los valores por defecto ya están pensados, pero esto ayuda cuando los cambies:

- **Entradas.** De 8 a 14 frames se sienten con energía. De 18 a 24, elegantes. Más de 30 empieza a sentirse lento.
- **Salidas.** Que duren más o menos dos tercios de la entrada. Lo que se va no necesita tanta atención como lo que llega.
- **Zoom Golpe al ritmo.** «Repetir cada» va en frames. La cuenta es `fps × 60 ÷ BPM`:

  | BPM | 24 fps | 25 fps | 30 fps |
  |---|---|---|---|
  | 90 | 16 | 16.7 | 20 |
  | 100 | 14.4 | 15 | 18 |
  | 120 | 12 | 12.5 | 15 |
  | 128 | 11.25 | 11.7 | 14 |
  | 140 | 10.3 | 10.7 | 12.9 |

  Pon el efecto en el clip y usa «Empieza en el frame» para que el primer golpe caiga en el beat.
- **Un efecto protagonista por momento.** Si en el mismo segundo hay glitch, temblor y destello, ninguno se nota. Elige uno y deja que los demás descansen.

## Aprender Fusion con estas plantillas

Esto es lo mejor del paquete: cada plantilla es una pequeña composición de Fusion que puedes desarmar.

**Cómo verla por dentro.**
1. Abre el `.setting` de la carpeta `plantillas` con el Bloc de notas (Windows) o TextEdit (Mac) y copia todo.
2. En DaVinci, ve a la página **Fusion**, haz clic en el área de los nodos y pega (Ctrl+V o Cmd+V).
3. Aparece un nodo de grupo. Ábrelo con el botoncito de su esquina, o haz clic derecho › **Ungroup** para dejar los nodos sueltos. Ahí están todos, cada uno con su nombre.

**Los nodos que se usan, y qué hacen.**
- **Custom Tool.** Calcula cada pixel con una fórmula. `x` e `y` van de 0 a 1 (0,0 es la esquina de **abajo** a la izquierda). `getr1d(x, y)` lee el rojo de la imagen en ese punto, así que leerla un poco corrida (`getr1d(x + 0.01, y)`) es todo el secreto de la separación RGB. Los ángulos de `sin` y `cos` van en grados. Está en el Glitch, el VHS, las Barras, la Lente y el Fondo.
- **Transform.** Mueve, escala y gira. Si le pones una expresión a Center o Size, se anima solo. Está en el Temblor, el Zoom Golpe, el Pop y el Ken Burns.
- **Merge.** Pone una imagen encima de otra. Su Blend sirve como opacidad.
- **Text+ y Follower.** El Follower anima cada letra con un retraso, que es lo que hace la cascada.
- **Blur, Directional Blur, Brightness Contrast, Color Gain, Dissolve.** Los de siempre.

**Las expresiones.** Selecciona un nodo y mira el Inspector: los parámetros que se animan solos tienen la fórmula escrita justo debajo. Los controles que dicen «(automático)» son cálculos que usan los demás nodos. Las fórmulas que empiezan con `:` son pequeños programas en Lua. Las palabras que más vas a ver:
- `time` es el frame actual.
- `comp.RenderStart` y `comp.RenderEnd` son el primer y el último frame del clip. Con eso cada plantilla sabe cuánto dura.
- `1 - (1 - u) ^ 3` es una curva que frena al final (ease out). `u ^ 3` acelera (ease in).

**Tres cambios para practicar.**
1. **Barras de colores.** En Aevo Barras de Cine, en el Custom Tool, cambia `if(i3, 0, r1)` por `if(i3, 1, r1)`. Las barras se vuelven rojas. Haz lo mismo en verde y azul para elegir el color.
2. **Terremoto.** En Aevo Temblor de Cámara, en la expresión de Center del Transform, cambia `0.012` por `0.04`.
3. **Entrada más seca.** En Aevo Título Cinemático, selecciona el nodo CineMerge y busca «Visibilidad (automático)». Cambia los dos `^ 3` de su fórmula por `^ 6`. La entrada frena más fuerte.

Un buen orden para aprender: Barras de Cine (una sola fórmula), Movimiento Suave (una expresión de tiempo), Temblor (ondas), Lower Third (varias piezas escalonadas) y al final el Glitch.

## Si algo no funciona

Mándame:
1. Qué plantilla y qué pasa (no aparece, sale negro, no se mueve, sale un error).
2. Tu versión de DaVinci (menú DaVinci Resolve › About).
3. Una captura del Inspector con la plantilla seleccionada.
4. Si hay error, el texto de la consola: en la página Fusion, menú **Workspace › Console**.

Con eso lo arreglo directo en el generador y te paso el paquete nuevo.

## Rendimiento

El Custom Tool trabaja con el procesador, no con la tarjeta de video. En 4K el Glitch, el VHS y el Fondo pueden no reproducirse en tiempo real. Activa el caché: menú Playback › Render Cache › Smart, o clic derecho en el clip › Render Cache Fusion Output › On.

## Para modificar o agregar plantillas

Todo se genera desde `generador/plantillas.py`. Necesitas Python 3 y `pip install lupa numpy pillow`.

```
python3 generador/construir.py   # escribe plantillas/ y Aevo FX.drfx
python3 generador/validar.py     # revisa nombres, conexiones y fórmulas
python3 generador/emulador.py    # dibuja las vistas previas
```

`generador/parametros_conocidos.json` es la lista de parámetros sacada de los macros reales. Si una plantilla usa un nombre que no está ahí, el validador avisa.
