# Claude
Redes

## Skills

### `science-shorts-studio` (en español)

Skill de Claude Code para hacer Shorts animados de ciencia (45-80 s, vertical) en estilo vectorial plano: datos con fuentes, guion, voz local gratis (Kokoro), subtítulos, música sintetizada y render en CPU a 1080x1920 y 7:8 para X.

Adaptada al español a partir del kit original (licencia MIT, en `.claude/skills/science-shorts-studio/LICENSE`):

- `"lang"` en `script.json`: `"es-419"` (Latinoamérica, por defecto), `"es"` (España) o `"en"` (inglés).
- Voces en español: `em_alex` (por defecto), `em_santa`, `ef_dora`.
- Tiempos de palabra con faster-whisper multilingüe (`base`).
- Revisión del guion en español: palabras bisagra (Pero, Entonces, ¿por qué...?, Además...), "tú", números en letra, signos ¿ ¡.
- Números en pantalla según el idioma (`10,000` en Latinoamérica, `10.000` en España).
- Guía de escritura: `.claude/skills/science-shorts-studio/reference/espanol.md`.

**Uso:** abre Claude Code en este repo y di *"haz un short de ciencia sobre ..."*. Para usarla en cualquier proyecto, copia la carpeta `.claude/skills/science-shorts-studio` a `~/.claude/skills/`.

La primera vez, Claude ejecuta `scripts/setup.py`, que descarga unos 650 MB de herramientas gratuitas en `~/.cache/science-shorts`. Hace falta Python 3.10 o más nuevo.
