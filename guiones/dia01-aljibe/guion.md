# Día 1 · Así se construye: "Cómo un hoyo en tu jardín se convierte en un aljibe"

- **Estilo:** `estilos/asi-se-construye.md` (kit 3D, Kokoro `em_alex`, 0 créditos)
- **Duración medida:** 73 s de voz (Kokoro, recortada como `voice.py`), ~75 s de vídeo
- **Guion para el kit:** `script.json` en esta carpeta. Cópialo a `story/script.json` y sigue el paso 4 de la guía.
- **Espectador:** de 25 a 45 años, con casa o patio, que paga el agua y ve llover pensando "cuánta agua se pierde".

## Guion (13 líneas)
1. Si cavas un hoyo en tu jardín y lo llenas con la lluvia del tejado, tienes un aljibe.
2. Pero la tierra se bebe el agua, y al día siguiente el hoyo está vacío.
3. Así que entierras un depósito de plástico grueso, y el canalón del tejado lo llena por un tubo.
4. Pero los primeros litros de cada lluvia arrastran el polvo, las hojas y la caca de pájaro.
5. Así que pones un tubo que se llena primero con esa agua sucia, y cuando está lleno, deja pasar la limpia. Esto es un desviador de primeras lluvias.
6. Pero cada chorro que cae dentro remueve el barro del fondo, y el agua se enturbia.
7. Así que el tubo baja hasta el fondo y se curva hacia arriba, y el agua entra despacio sin levantar el barro. Esto es un tranquilizador de entrada.
8. Para sacarla, la bomba aspira desde una boya, cerca de la superficie, lejos del barro y de lo que flota. Esto es una aspiración flotante.
9. Pero si le entra luz, el agua se vuelve verde. Por eso el depósito va enterrado y a oscuras: sin luz, las algas no crecen.
10. Pero llega una tormenta, el depósito se llena y el agua empieza a subir por el canalón.
11. Así que un tubo en lo alto se lleva lo que sobra a una zanja de grava. Esto es un rebosadero.
12. Y aquí viene lo increíble: un milímetro de lluvia sobre un metro cuadrado de tejado es un litro de agua. Una lluvia de un centímetro sobre un tejado de cien metros cuadrados son casi mil litros.
13. Conecta una manguera para regar el huerto. Felicidades, has construido un aljibe.

## Ideas de escena (para `scene.py`)
- **Abrir:** caja de hoyo con cavado en pantalla (`start=0.5`) y un bajante del canalón que vierte agua con `W.flow`.
- **Fuga:** `W.overlay` de tierra mojada que baja y el nivel del agua que cae.
- **Depósito:** `W.plastic_mat` verde oscuro, empezando en y = 0 para verlo en corte, y el tubo del canalón entrando con collarín.
- **Primeras lluvias:** un tubo vertical junto a la casa que se llena de agua turbia (ALGAE marrón), con una bola que flota y tapa la boca. Luego el agua limpia sigue hacia el depósito.
- **Tranquilizador:** el tubo baja hasta el fondo y gira en U. Flechas suaves hacia arriba, y la capa de barro en el fondo queda quieta.
- **Aspiración flotante:** una boya con manguera flexible hasta la bomba.
- **Rebosadero:** un tubo alto hasta una zanja con `W.gravel`.
- **Dato de los litros:** un cuadrado de 1 x 1 m sobre el tejado, flechas de lluvia y el contador "1 L". Luego el tejado entero y "≈ 1000 L".
- **Cierre:** manguera regando un huerto (`grass` + plantas), y un acercamiento al final.

## Texto de la publicación
Cómo un hoyo en tu jardín se convierte en un aljibe 🌧️ ¿Eres de los que guardan el agua de lluvia o de los que la dejan ir? Comenta GUARDO o SE VA.
#ingenieria #comofunciona #aguadelluvia #sabiasque #hogar

## Verificación de datos (`facts.md`)
| Afirmación | Estado | Fuente |
|---|---|---|
| La primera lluvia arrastra la suciedad del tejado; el desviador la aparta y luego deja pasar el agua limpia | segura | [Texas A&M, tratamiento previo](https://rainwaterharvesting.tamu.edu/pre-storage-treatment), [LibreTexts, First Flush](https://eng.libretexts.org/Bookshelves/Environmental_Engineering_(Sustainability_and_Conservation)/Book%3A_To_Catch_the_Rain_(Grafman)/02%3A_Components/2.04%3A_First-Flush) |
| La entrada que sube desde el fondo evita remover el sedimento | segura | [Texas A&M, entradas y salidas](https://rainwaterharvesting.tamu.edu/inlets-outlets-and-other-openings/), [Rain Harvesting, calmed inlet](https://rainharvesting.com.au/products/sediment-management/calmed-inlet/) |
| La aspiración flotante toma agua cerca de la superficie, lejos del fondo y de lo que flota | segura (la profundidad exacta varía según la fuente; por eso el guion dice "cerca") | [Texas A&M](https://rainwaterharvesting.tamu.edu/inlets-outlets-and-other-openings/), [HarvestH2o](https://harvesth2o.com/floatingfilter.shtml) |
| Sin luz las algas no crecen; por eso el depósito es opaco o enterrado | segura | las algas necesitan luz para la fotosíntesis |
| 1 mm de lluvia sobre 1 m² = 1 litro; 10 mm sobre 100 m² = 1000 L antes de pérdidas, por eso dice "casi" | segura (aritmética) | 1 mm × 1 m² = 0,001 m³ = 1 L |
| Nombres de las piezas en español | "rebosadero" y "desviador de primeras lluvias" son de uso común; "tranquilizador de entrada" y "aspiración flotante" son los nombres que usan los fabricantes en España | revisar con un vendedor local si el canal se orienta a un solo país |
| No es agua potable sin tratar | segura | **No se dice en la voz:** el guion solo habla de regar. Pon "No apta para beber sin tratar" en la descripción si alguien pregunta. |

## Cómo renderizarlo en tu PC (escena ya escrita y probada)
Necesitas la carpeta del kit ya preparada (pasos 1.1 a 1.5 de `whatif-3d-studio-es/whatif_guide_es.md`). Luego:
1. Copia `script.json` y `scene.py` de esta carpeta a `story/` dentro de la carpeta del kit.
2. `PY kit/voice.py story`: voz Kokoro `em_alex` y los tiempos reales de cada palabra (~73 s). La escena sigue a las palabras sola.
3. `BLENDER -b --factory-startup --python kit/build.py -- story --stills 0.5,11.5,21,33,46,57.5,66`: mira los fotogramas antes del render largo.
4. `BLENDER -b --factory-startup --python kit/build.py -- story --final`: ~2.200 fotogramas, 1-1,5 h en una RTX 3070.
5. `PY kit/sound.py story`, `PY kit/finish.py story` y `PY kit/check.py story`: debe decir PASS.
6. Publica `story/final.mp4` (y `final_x78.mp4` en X) con el texto de arriba.

O abre Claude Code en esa carpeta y dile: *"Renderiza story/ con la escena que ya está, siguiendo los pasos 4, 6 y 7 de CLAUDE.md."*
