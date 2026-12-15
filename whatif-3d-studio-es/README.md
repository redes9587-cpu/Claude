# whatif-3d-studio en español: "Cómo un hoyo en tu jardín se convierte en ___"

Adaptación al español del kit `whatif-3d-studio` (https://theoardley.com/r/whatif-3d-studio/): hace que Claude Code produzca un Short 3D vertical de 60 a 75 s, **narrado y subtitulado en español**, solo con herramientas gratis.

## Qué hay aquí
- **`whatif_guide_es.md`:** la guía, en español. Guardada como `CLAUDE.md` en una carpeta vacía, hace que Claude Code produzca un vídeo terminado. Trae su propio kit (8 archivos de Python que desempaqueta solo) y un ejemplo resuelto: el estanque, con su guion en español y su escena sincronizada con las palabras en español.
- **`rater/`:** el valorador a ciegas, en español (`RATER_PROMPT.md` + `rate_prep.py`). Puntúa 7 filas (gancho, premisa, aspecto, movimiento, subtítulos, voz y sonido, ritmo) y dice BUENO o MALO.

## Preparación en un solo paso
1. Crea una carpeta vacía y guarda `whatif_guide_es.md` dentro como `CLAUDE.md`.
2. Abre Claude Code ahí y di: *"Haz un vídeo. Tú eliges el tema."* (o di cuál).
3. Claude hace el resto: entorno de Python, paquetes, Blender, unos 570 MB de texturas y modelos CC0, la fuente, la voz, el guion, la escena, el render y las comprobaciones.

Solo necesitas una **suscripción de Claude** (para Claude Code) y un PC con GPU. Sin claves de API, cuentas ni herramientas de pago.

## Qué cambia respecto a la versión en inglés
| pieza | original | en español |
|---|---|---|
| guía y reglas del guion | inglés | español: "Si… tienes…", "Pero…", "Así que…", "Esto es un/una…", "Felicidades, has construido…", con reglas de concordancia, tuteo y vocabulario neutro |
| voz | Kokoro `am_michael`, `lang="en-us"` | Kokoro `em_alex`, `lang="es"` (`"lang"` en `script.json`) |
| tiempos de cada palabra | faster-whisper `base.en` (solo inglés) | faster-whisper `small` multilingüe, `language="es"` (`WHISPER_MODEL` lo cambia) |
| emparejar palabras | perdía las letras con tilde ("están" → "estn") | ignora tildes, mayúsculas y `¿ ¡ « »` |
| `T.word("id", "palabra")` | coincidencia exacta | sin tildes ni mayúsculas: `"amoniaco"` encuentra "amoníaco" |
| longitud del guion | 240 a 270 palabras | 230 a 265 palabras (medido: Kokoro `em_alex` a 1,2 = 218 palabras/min) |
| voz de reserva (edge-tts) | en-US | es-MX-JorgeNeural / es-MX-DaliaNeural |
| `check.py` | exige Kokoro | exige Kokoro **y** una voz en español |
| subtítulos | Nunito | igual: tildes, ñ y ü comprobadas |
| fragmento para desempaquetar (paso 1.2) | tenía los `\n` convertidos en saltos de línea reales, así que Python fallaba | arreglado |

## Qué se ha probado y qué no
Probado (en Linux, sin GPU):
- la guía desempaqueta sus 10 archivos y todos compilan;
- `voice.py` con el guion del estanque en español: 74,2 s, 270 palabras, `voice: kokoro em_alex (es)`;
- las 25 palabras clave de la escena del estanque se encuentran en `timing.json`;
- `sound.py`, `finish.py` y `check.py` (PASS) con fotogramas de prueba;
- los subtítulos con tildes, ñ y ü.

Sin probar:
- **El render 3D en Blender**, que no cambia respecto al original.
- **Los tiempos de palabra con Whisper en español:** aquí no se podía descargar el modelo, así que la prueba usó la estimación de reserva. En tu PC se descarga solo la primera vez.
- **La pronunciación de `em_alex`,** que hay que escuchar.

Las notas de `PROOF.md` del kit original (59/70) son del vídeo en inglés. La versión en español todavía no tiene valoraciones.

## Créditos
Kit original: whatif-3d-studio. El formato viene de la página "You Built It" (TikTok, YouTube, Instagram). Es una reconstrucción independiente con herramientas gratis; no incluye ninguno de sus vídeos ni recursos. Voz: Kokoro-82M (Apache-2.0). Texturas y modelos: Poly Haven (CC0). Fuente: Nunito (OFL).
