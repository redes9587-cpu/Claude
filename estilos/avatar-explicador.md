# Avatar explicador ("Inventos que te salvan la vida", "Animales ingenieros", "Tu casa tiene un truco")
Estado: voz elegida por su sonido humano. Personaje pendiente de confirmar.

- Personaje: "Nico", personaje fijo que mira a cámara: muñeco de trazo redondeado, camiseta amarilla, gafas redondas negras, lápiz detrás de la oreja. Personalidad: el amigo curioso que lo sabe todo y te lo cuenta en el bar. Defecto cómico fijo: se emociona demasiado con los datos y se le caen las gafas.
- Voz del narrador: tú. Cercana, conversacional, sonrisa en la voz. ~170 palabras/min. Muletillas permitidas: "Fíjate.", "Ahora viene lo bueno.", "Y aquí está el truco." Prohibidas: "hoy les traigo", "suscríbete" al principio, "literalmente", "brutal", "¿sabías que…?".
- Voz sintetizada: ElevenLabs, Daniel (mexicano neutro, joven, cálido, "humana, sin sonar artificial", pausas naturales), `voice_id OBZYgl3mMau7WE6jCWvm`, modelo `eleven_v4`. Alternativa: Alex, colombiano neutro, `HQ5bXqNBmx4NxyFLSjCA`.
- Humor y giro: analogías cotidianas, una exageración física de Nico. Giro con dato real verificado. Cierre fijo: "Así que la próxima vez que [gesto cotidiano], acuérdate de [protagonista]."
- Visual: fondo crema #FFF6E5, amarillo Nico #FFC83D, azul tinta #1F3A5F, línea de 4 px redondeada. Objetos dibujados que entran con un "pop". Fechas y cifras en etiquetas azules.
- Sonido: ukelele o marimba suave de fondo; "pop" al entrar cada objeto; "ding" en el dato principal.
- Estructura: 45–60 s. Gancho con un gesto que haces cada día → historia → "Ahora viene lo bueno" + dato → pregunta a mitad → cierre fijo → CTA por identidad.
## Humanización (obligatoria en cada guion)
- **Modelo `eleven_v4`** (o `eleven_v3`): son los únicos que interpretan etiquetas de emoción. Nada de `multilingual_v2` para este estilo.
- **El texto se escribe como se habla:** frases cortas, puntos suspensivos para respirar ("Tienes… más o menos un minuto"), alguna MAYÚSCULA para el énfasis (una o dos por vídeo).
- **Etiquetas solo donde cambia el tono**, de 5 a 8 por vídeo, en inglés y entre corchetes: `[nervous]`, `[softly]`, `[exhales]`, `[chuckles]`, `[pause]`. Nunca acciones (`[runs]`): no se interpretan.
- **Un momento imperfecto por vídeo:** un suspiro, una risa corta o un comentario propio ("Yo me lo pienso"). Es lo que más suena a persona.
- **Palabras de la calle en español neutro:** "agarrar", no "coger" (en parte de América es vulgar); "móvil" o "celular" según el público objetivo.
- **Una sola toma por vídeo** (`generations_count: 1`): dos tomas cuestan el doble. Solo se repite si una palabra sale mal.
- **Sin `voice_settings` de velocidad:** el ritmo se marca con `[slowly]`, `[pause]` y la puntuación.
- El texto exacto que se envía a ElevenLabs va en `voz_v4.txt` dentro de la carpeta de cada guion.
- Prohibido: cifras sin fuente, tono de profesor que regaña, mezclar con el chaleco naranja o la cuenta atrás del estilo thriller.
