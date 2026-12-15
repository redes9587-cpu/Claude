# Escribir el guion en español

`reference/style.md` mide el formato en Shorts en inglés. Las reglas de fondo son las mismas en español (una imagen por frase, números convertidos en objetos, hablar de "tú", un giro, un remate corto). Esto es lo que cambia al escribirlo en español.

## 1. Los números

| Dónde | Qué escribir | Ejemplo |
|---|---|---|
| `say` (lo que lee la voz) | en letra, unido con guiones si son varias palabras | `quinientas`, `cien-mil`, `mil-millones`, `dos-coma-cinco` |
| `show` (el subtítulo) | en cifras, una palabra por cada palabra de `say`; `_` une dos palabras de pantalla | `500`, `100,000`, `1,000_millones`, `2.5` |
| Etiquetas dibujadas (`F.tag`) | en cifras, en el formato del idioma | `500 t`, `1000 m³`, `½ gramo` |

- **Formato por idioma**: con `"lang": "es-419"` (Latinoamérica, por defecto) el renderizador usa `1,000` / `10,000` y punto decimal (`0.5`), como en México. Si tu público es de un país que usa punto de miles (Argentina, Colombia, Chile...), pon `window.LOCALE = "es-AR"` en `scenes.js` y escribe las etiquetas igual. Con `"es"` (España) los miles llevan punto desde 10.000 (`1000`, `10.000`) y los decimales coma (`0,5`).
- **Escalas largas**: el *billion* inglés = **mil millones**; el *trillion* inglés = **un billón** (un millón de millones). Revisa cada cifra de una fuente en inglés.
- **Concordancia**: quinient**as** toneladas / quinient**os** metros; doscient**as** gotas; **un** millón **de** gotas; **mil** millones **de** metros cúbicos; **veintiún** elefantes (no "veintiuno elefantes").
- **Fechas**: `mil-novecientos-ochenta-y-seis` → `1986`. Siglos con romanos solo en pantalla: say `siglo-diecinueve`, show `siglo_XIX`.
- **Unidades**: dilas enteras en `say` ("kilómetros por hora") y déjalas enteras también en el subtítulo; abrevia ("km/h") solo en la etiqueta dibujada.

## 2. Las palabras bisagra (el giro)

`check_script.py` busca una línea que empiece por una de estas:

- **Pero** ... / **Sin embargo**, ... / **Aun así**, ...
- **Entonces**, ¿por qué...? / **Entonces**, ¿cómo...? / **Así que** ...
- **Además**, ... / **En realidad**, ... / **De hecho**, ...
- **Hasta que** ... / **Mientras tanto**, ... / **Excepto** ... / **Salvo** ...

## 3. Hablarle al espectador

- Usa **tú**, no usted: "sobre **tu** cabeza", "**te** cae encima", "si **tú** la pesaras". `check_script.py` cuenta tú / tu / tus / te / ti / contigo (y usted / ustedes, si un público lo pide).
- Nada de "en este video", "suscríbete" ni llamadas a la acción.
- La primera línea es la portada dicha en voz alta: "Esta nube pesa cien elefantes." / "¿Por qué el mar es salado?"

## 4. Puntuación y ortografía

- Abre **siempre** las preguntas y exclamaciones: **¿**Por qué no se cae**?**, **¡**Cien elefantes**!** (en `say` y en `show`; `check_script.py` avisa si falta). Kokoro entona la pregunta mejor con los dos signos.
- Tildes y ñ siempre: la voz las usa para acentuar bien (canción, kilómetro, año). Sin tilde, puede leer mal la sílaba fuerte.
- Las comillas « » y " " se quitan de los subtítulos solas.

## 5. Los trozos de subtítulo (`|`)

- 2-4 palabras, cortadas donde cambia la imagen.
- **No termines un trozo** en artículo, preposición o conjunción: el, la, los, un, de, del, al, en, con, por, para, que, y, o, pero, su, tu... (`narrate.py` lo evita en los cortes automáticos; en los tuyos, cuídalo tú).
- No separes un número de su unidad ("quinientas | toneladas" no; "quinientas toneladas | de agua" sí).
- Las frases en español son más largas que en inglés: si una línea pasa de 16-18 palabras, pártela en dos líneas.

## 6. El ritmo y la voz

- Voces de Kokoro en español: **em_alex** (hombre, por defecto), **em_santa** (hombre, más grave) y **ef_dora** (mujer). Se pueden mezclar: `"em_alex:0.7+em_santa:0.3"`.
- `"es-419"` (por defecto) pronuncia con seseo, como en Latinoamérica; `"es"` como en España (z/ce/ci como "th"). La voz y el modelo son los mismos; cambia la pronunciación.
- Ritmo: **155-180 palabras por minuto**. `em_alex` da unas 156 a velocidad 0,9 y unas 164 a 1,0. Las palabras españolas son más largas, así que en el mismo tiempo caben menos que en inglés: para 60 s, unas 160-175 palabras.
- Kokoro en español suena más plano que en inglés: frases cortas, signos ¿ ¡ y pausas (`"pause": 0.2`) antes del giro y del remate ayudan mucho. Si la voz no convence, graba la tuya y usa `import_voice.py`.

## 7. Un ejemplo de líneas

```json
{"say": "Esta nube | pesa lo mismo que | cien elefantes.", "show": "Esta nube | pesa lo mismo que | 100 elefantes."},
{"say": "Entonces, ¿por qué | no se cae | sobre tu cabeza?"},
{"say": "Pero son | mil-millones | de metros cúbicos.", "show": "Pero son | 1,000_millones | de metros cúbicos."},
{"say": "Eso suma | quinientas toneladas | de agua flotando.", "show": "Eso suma | 500 toneladas | de agua flotando."}
```
