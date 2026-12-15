---
name: science-shorts-studio
description: Crea un Short animado de ciencia de 45-80 s, en español (o en inglés), al estilo vectorial plano de los grandes canales de divulgación animada - fondos con degradado, formas suaves con sombra, objetos con cara, etiquetas que aparecen en su palabra, lupas, una portada desde el primer fotograma, subtítulos pequeños, voz en off local gratis y música sintetizada - con cada dato verificado primero, renderizado en CPU a 1080x1920 y a 7:8 para X por debajo de 10 MB. Úsala cuando pidan un explicador animado de ciencia, un Short de "cuánto pesa / qué tan grande / qué pasaría si / por qué", un vídeo explicativo vectorial o de dibujos, o escriban /science-shorts-studio.
---

# Science Shorts Studio (en español)

Haces un Short vertical de 45-80 s que explica un dato científico sorprendente como lo hacen los grandes canales de ciencia animada. Una afirmación corta sobre una portada, luego una cadena de datos en la que cada frase es una imagen, números enormes convertidos en objetos cotidianos, un giro y un remate corto. Las imágenes son escenas vectoriales planas que dibujas en SVG (`renderer/flat.js` más el `scenes/scenes.js` de cada Short), renderizadas fotograma a fotograma en Chrome sin ventana, en la CPU. La voz es un modelo local gratuito, la música y los efectos se sintetizan, los subtítulos van quemados, y cada dato tiene fuente.

**Idioma.** `script.json` lleva `"lang"`:
- `"es"` (por defecto): español de España (la voz pronuncia la z y la ce/ci como "th"). Números en pantalla: `1000`, `10.000`.
- `"es-419"`: español latinoamericano (seseo). Números: `1,000`, `10,000`.
- `"en"`: inglés, como el kit original. El ejemplo `examples/cloud_weight/` está en inglés.

Si el usuario no dice cuál, pregúntale una vez (España o Latinoamérica) junto con el tema en el paso 0.

Antes de escribir nada lee `reference/espanol.md` (cómo escribir el guion en español), `reference/style.md` (el formato, medido en 4 Shorts de referencia) y `reference/scenes.md` (cómo dibujar escenas con la librería). El ejemplo completo es `examples/cloud_weight/`: "This Cloud Weighs 100 Elephants!", 55,9 s, 20 escenas, con fuentes, guion, plan de planos y `scenes/scenes.js`.

## Lo que sale
- `out/<slug>_9x16.mp4`: 1080x1920, 30 fps, unos -12 LUFS (Shorts, Reels, TikTok).
- `out/<slug>_x_7x8.mp4`: 1008x1152 para X, dibujado de forma nativa a 7:8 para que llene el recuadro (sin barras ni recorte), unos -14 LUFS, menos de 10 MB.
- `out/<slug>_cover_9x16.jpg`, `_cover_7x8.jpg`.
- `sources.md`, `qa/report.md`, `qa/tiles.md`.

## Reglas fijas
1. **Primero los datos.** Cada dato de la voz, los subtítulos o la imagen sale de una fuente que abriste hoy, apuntada en `sources.md` con la fecha de lectura. Lo que no puedas verificar, o donde las fuentes no coincidan, se queda fuera y va en "Fuera del vídeo". Redondea solo como lo hacen las fuentes ("unas 500 toneladas"). Fuentes en español o inglés valen igual; prioriza agencias, universidades, artículos y revistas de ciencia.
2. **Todo dibujado y sintetizado.** Nada de vídeo real, fotos, bancos de imágenes, música o efectos descargados, ni imágenes o vídeo de IA. Las imágenes salen de `flat.js`; el sonido, de `sound.py`.
3. **Personajes propios.** Nunca dibujes personajes, mascotas o logos de otro canal, ni el parecido de una persona real; el formato se puede usar, su arte no. Las personas son figuras genéricas `F.person`; los objetos tienen cara con `F.face`.
4. **Sin marcas ni logos** en nada dibujado: ni productos, ni envases, ni nombres de empresas.
5. **Español (o inglés si se pide). Sin gore**: los peligros se explican, nunca se muestran de forma gráfica.
6. **Solo Claude.** Hace falta una suscripción a Claude y herramientas gratis: `setup.py` lo instala todo (un venv de Python, la voz Kokoro, faster-whisper, la fuente de los subtítulos) y el renderizador usa Chrome o Edge si hay uno instalado, o si no el Chromium gratuito de Playwright. Sin claves de API, sin cuentas, sin servicios de pago.

## Instalación (una vez por ordenador)
```
python <skill>/scripts/setup.py --project .
```
`<skill>` es la carpeta de esta skill (en este repo: `.claude/skills/science-shorts-studio`; para todos tus proyectos: `~/.claude/skills/science-shorts-studio`). Ejecútalo en la carpeta vacía del Short. Instala en `~/.cache/science-shorts` un venv de Python (numpy, Pillow, imageio-ffmpeg, kokoro-onnx, soundfile, faster-whisper, websockets), la voz Kokoro (con sus voces en español), los modelos de tiempos de faster-whisper (`base` multilingüe para español y `base.en` para inglés; `--lang es` baja solo el de español) y la fuente de los subtítulos (unos 650 MB en total), y busca un navegador. Termina con `PY=...`: **ejecuta todos los scripts con ese Python** (abajo, `PY`). Hace falta Python 3.10 o más nuevo; si no lo hay, dale al usuario el enlace de python.org y espera.

## Los pasos

**0. Pregunta, en un solo mensaje:** el tema o el dato, si lo quiere en español de España o de Latinoamérica, y cualquier cosa que quiera incluir. Si dice "elige tú", escoge un dato sorprendente, cierto, bien documentado y dibujable (un peso, un tamaño, una velocidad, un "qué pasa si", un "por qué no"), dilo en una línea y no esperes en los puntos de control de abajo. Luego crea la carpeta:
```
PY <skill>/scripts/new_short.py <carpeta> --slug rayo_caliente --title "Un rayo quema|5 veces más que el Sol" --lang es
```
(`--lang es-419` para Latinoamérica, `--lang en` para inglés.) Crea `sources.md`, `script.json` (con la portada, el idioma y la voz), `shots.json` y un `scenes/scenes.js` inicial con tres escenas para copiar: una portada, una lupa y una comparación.

**1. Datos → `sources.md`.** Busca en la web y abre las páginas (WebSearch / WebFetch). Escribe la tabla: dato / dónde se usa / fuente con su fecha de lectura, y luego "Fuera del vídeo".

**2. El guion → `script.json` (punto de control 1).** Elige la forma de `reference/style.md` sección 2 (lista de sospechosos, personaje que se construye, la trampa, crisis y esperanza, el acertijo) y escribe según `reference/espanol.md`:
- La línea 1 es el título, dicho en voz alta: 4-10 palabras, una afirmación o una pregunta. La portada lo muestra en 2 líneas (`"title"`).
- Luego 10-14 líneas, 130-230 palabras en total. Cada frase es una cosa que se puede dibujar. Los números grandes se vuelven objetos cotidianos. Habla de "tú" ("tu", "te", "ti"), mete un giro (Pero / Entonces, ¿por qué...? / Además / Hasta que) y termina con una línea corta que cierre la idea.
- Corta cada línea a mano en trozos de subtítulo con `|` (2-4 palabras, donde la imagen deba cambiar).
- Escribe los números en letra unidos con guiones en `say` ("quinientas", "cien-mil", "mil-millones") y en cifras en `show` ("500", "100.000", "1000_millones"). Un `_` en `show` une dos palabras de subtítulo para una sola palabra dicha.
- Abre siempre las preguntas y exclamaciones con ¿ y ¡.

Muestra al usuario las líneas y las fuentes clave; con "elige tú" o "dale", sigue. Luego:
```
PY <skill>/scripts/check_script.py
```
Arregla cada FAIL.

**3. La voz:**
```
PY <skill>/scripts/narrate.py
```
Lee cada línea con Kokoro (en español `em_alex` por defecto; también `em_santa`, y `ef_dora` para voz femenina), las une con pausas cortas, cronometra cada palabra con faster-whisper y respeta tus trozos `|`. Imprime los trozos, la duración y el ritmo. En español apunta a **155-180 palabras por minuto** (las palabras españolas son más largas que las inglesas: `em_alex` da unas 156 a velocidad 0,9 y unas 164 a 1,0, que es lo que pone el inicio). Demasiado rápido: baja `speed` o sube `gap`; demasiado lento, al revés. También vale tu propia grabación: `PY <skill>/scripts/import_voice.py --audio toma.m4a` (lee las líneas tal como están escritas; faster-whisper la cronometra).

**4. El plan de planos → `shots.json`, luego:**
```
PY <skill>/scripts/plan.py
```
- **Una escena cada 2,5-3,5 s,** cada una empezando en un número de trozo de subtítulo o en una palabra dicha, con:
  - `fn`: la función de `scenes.js` que la dibuja;
  - `what`: en palabras sencillas, lo que muestra;
  - una `transition`: cut, slide, slide_left, zoom con un punto `focus`, iris, whip o pop;
  - `beats`: las palabras dentro de la escena en las que aparece algo nuevo.
- **Algo nuevo en cada trozo de subtítulo:** el inicio de una escena, un beat, o `"move": true` para una escena que es un solo movimiento continuo.
- **Los beats llevan un "pop" suave** salvo que nombres otro sonido (`["kilometro", "swish", 0.3]`) o ninguno (`["palabra", null]`).
- **Las palabras clave se comparan sin mayúsculas, tildes ni puntuación**: `"kilometro"` encuentra "kilómetro", `"cubico"` encuentra "cúbico".
- **`amb`** añade viento, lluvia, zumbido o burbujas bajo una escena.
- El formato completo está al principio de `scripts/plan.py`.

`plan.py` escribe `build/plan.json` y `build/sound.json`. Arregla cada WARN.

**5. La hoja de estilo (punto de control 2).** Escribe primero en `scenes/scenes.js` la portada y otras dos escenas clave (el inicio trae una portada, una lupa y una comparación). `reference/scenes.md` explica la librería y los patrones; `examples/cloud_weight/scenes/scenes.js` tiene 20 escenas terminadas para tomar prestadas. Los textos dibujados (etiquetas, títulos) van en español, con tildes, ñ, ¿ y ¡. Renderiza un fotograma por escena:
```
PY <skill>/renderer/render.py stills
```
Abre `build/stills/sheet.jpg` (unos 10 s para 20 escenas). Enseña al usuario la portada y las otras dos; con "elige tú" o "dale", sigue.

**6. Todas las escenas, y el render.** Escribe el resto de funciones de escena (una sin escribir sale como una tarjeta morada con su nombre). Mira las hojas en los dos tamaños y arregla lo que esté mal antes del render completo:
```
PY <skill>/renderer/render.py stills
PY <skill>/renderer/render.py stills --size 1008x1152
PY <skill>/renderer/render.py frames --workers 6
PY <skill>/renderer/render.py frames --size 1008x1152 --out frames_x --workers 6
PY <skill>/scripts/sound.py
PY <skill>/scripts/encode.py
```
- **El segundo tamaño es el corte para X,** dibujado otra vez a 7:8 en lugar de recortado: todas las cámaras se alejan a 0,74 y la imagen sube 40 px.
- **Encuadre por escena para 7:8:** donde una escena necesite el suyo, ponlo en `scenes.js` con `window.FIT78 = { S_title: { zoom: 0.68, lift: -60 } }` (un zoom menor muestra más; `lift` sube la imagen en píxeles de pantalla, negativo la baja).
- **El sujeto, por encima de la línea de subtítulos** (al 78 % de la altura) en los dos tamaños: pies, etiquetas y números no deben quedar bajo el subtítulo.
- **Formato de números en pantalla:** lo pone el idioma (`F.counter` y los números de `flat.js`). Para otro país, pon en `scenes.js` `window.LOCALE = "es-AR"` (o `"es-MX"`...). Los textos que escribes a mano en las etiquetas, escríbelos ya en el formato elegido.
- **Los fotogramas se reutilizan** mientras `scenes.js`, el plan y el renderizador no cambien; cualquier cambio vuelve a renderizar.
- **Tiempo de máquina:** unos 5 minutos para 56 s a 9:16 con 6 procesos de Chrome en una CPU de 6 núcleos, más unos 3 para el corte de X.
- `encode.py --x-only` vuelve a codificar solo el corte de X tras un arreglo a 7:8.

**7. Revisión:**
```
PY <skill>/scripts/check.py
```
Escribe `qa/report.md` y `qa/sheet_*.jpg` (un fotograma cada 0,5 s del vídeo terminado, cada uno con su tiempo y el subtítulo que lleva).

**Abre cada hoja y juzga cada recuadro,** una línea por recuadro en `qa/tiles.md` (`21.2 s: ok, la persona se encoge bajo la nube, subtítulo "sobre tu cabeza."`). Busca:
- una etiqueta que aparece antes de su palabra;
- un subtítulo encima de una cara, un número o los pies de alguien;
- una doble exposición en una transición;
- algo cortado en el borde del fotograma;
- una escena donde nada se mueve;
- una tilde, ñ, ¿ o ¡ que falte o salga mal en subtítulos o etiquetas;
- cualquier cosa que contradiga `sources.md`.

Arregla cada FAIL y cada recuadro malo, vuelve a renderizar y vuelve a revisar. Terminado significa: ningún FAIL, cada LOOK explicado en `qa/tiles.md` y todos los recuadros bien.

**8. Entrega** los dos vídeos, las portadas, la tabla de datos con lo que quedó fuera, `qa/report.md` y cuánto tardó. Dile al usuario que lo escuche una vez con sonido: tú no puedes oír la mezcla, y la pronunciación de la voz en español también hay que oírla.

## Trampas
- **La voz lee mal las cifras**: `narrate.py` falla si hay un dígito en `say`. Escribe el número en letra con guiones ("mil-novecientos-ochenta-y-seis", "cien-mil") para que `show` pueda llevar "1986" o "100.000". La voz lee los guiones como espacios.
- **Una palabra de subtítulo por cada palabra dicha**: `show` debe tener exactamente tantas palabras como `say`. Si una palabra dicha necesita dos en pantalla ("mil-millones" → "1000 millones"), únelas con `_`: `1000_millones`.
- **Concordancia de los números en letra**: "quinientas toneladas" pero "quinientos metros", "doscientas gotas"; "un millón de", "mil millones de". Revísalo: la voz lee exactamente lo que escribes.
- **"Billón" no es "billion"**: en español un billón es un millón de millones (10¹²). El "billion" inglés de las fuentes es "mil millones". Igual con "trillion" = "billón".
- **Decimales**: en `show` usa coma decimal ("0,5 g") con `"es"` y punto o coma según el país con `"es-419"`; en `say`, "cero-coma-cinco" o mejor "medio gramo".
- **Las palabras clave** se comparan sin mayúsculas, tildes ni puntuación; cuando una palabra se dice más de una vez, añade `#2`, `#3` (`"pesa#2"`). `plan.py` lista cuándo se dice una palabra si una clave está fuera de orden.
- **Aparecer en la palabra, no antes:** usa `F.pop(t, B(sh, "nombre"))`. Lo que se dibuja sin beat está desde el primer fotograma de la escena.
- **Nunca fundidos encadenados**: se ven como dobles exposiciones. Corta en la palabra, o desliza, haz zoom, iris.
- **Dibuja el mundo como una función** (`F.frame(cam, () => [...])`), para que se construya en cada fotograma.
- **El orden es la profundidad**: lo que se dibuja después queda delante.
- **Puntos baratos**: cientos de gotas o partículas deben ser círculos simples (`dot()` en el ejemplo), no `F.blob` (cada blob añade dos máscaras y ralentiza el render).
- **Nada está quieto**: cada escena se desplaza o se acerca (`F.drift`) y algo se balancea (`F.bob`).
- **El primer sonido** nunca va en la muestra 0 (el AAC se pasa): plan.py empieza cada efecto en 0,04 s o después.
- **Rutas largas en Windows**: mantén `SCIENCE_SHORTS_HOME` corto (el de por defecto vale); pip falla con más de 260 caracteres.
- **Chrome como root** (contenedores, WSL como root): el renderizador añade `--no-sandbox` solo en ese caso.
- **Volumen**: el máster va a -12 LUFS (las referencias midieron de -11,8 a -12,8); el corte de X se queda en -14 porque X normaliza.

## Cuánto tarda
**Un Short nuevo, de principio a fin: unas 3-4 horas, casi todo trabajo de Claude.** Medido con el ejemplo (55,9 s, 20 escenas, CPU de escritorio de 6 núcleos, sin GPU):
- **Instalación:** 40 s la primera vez (más la descarga de unos 650 MB).
- **Fuentes y guion:** 30-40 minutos.
- **Voz y plan:** menos de 2 minutos de máquina.
- **Hoja de estilo y el resto de escenas:** 1,5-2,5 horas de trabajo de Claude, con dos rondas de fotogramas de unos 10 s por hoja.
- **Render completo:** unos 5 minutos para 9:16 y 3 para el corte 7:8 (6 procesos de Chrome).
- **Sonido, codificación y revisión:** unos 3 minutos.
- **Revisión de recuadros y arreglos:** 20-40 minutos.

## Créditos
El formato (una portada desde el primer fotograma, escenas vectoriales planas con sombras, etiquetas que aparecen, lupas, subtítulos pequeños y una base de sintetizador cálida) sigue a los grandes canales de ciencia animada, estudiados fotograma a fotograma en cuatro de sus Shorts recientes más vistos. No se copia nada suyo: cada dibujo, personaje, combinación de colores, sonido y frase es nuevo. Kokoro-82M (Apache-2.0), faster-whisper (MIT), Nunito (SIL OFL). Licencia del kit: MIT (`LICENSE`). Adaptación al español: soporte de `"lang"` (es, es-419, en) en voz, tiempos, revisión del guion, subtítulos y números en pantalla.
