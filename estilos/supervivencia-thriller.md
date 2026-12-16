# Supervivencia / thriller ("¿Qué harías tú?", "¿Y si…?")
Estado: voz elegida por su sonido humano. Personaje pendiente de confirmar.

- Personaje: "Rafa", muñeco stickman de trazo negro grueso con chaleco naranja reflectante (siempre el mismo), cara expresiva de pánico contenido. Defecto cómico fijo: siempre hace primero lo que haría cualquiera (lo equivocado), y el narrador le corta.
- Voz del narrador: tú, segunda persona del singular. Tensa, frases de 3 a 8 palabras, pausas cortas antes de cada paso. ~165 palabras/min. Muletillas permitidas: "Tic, tac.", "No.", "Ahora sí." Prohibidas: "tranquilo", "fácil", "obviamente", "chicos", "amigos".
- Voz sintetizada: ElevenLabs, Miguel (latino neutro, grave, "optimizada para sonar humana"), `voice_id eA1KGxXkPw301wzoKzzz`, modelo `eleven_v4`. Alternativa más suave: Mac Mc, latino neutro natural, `6iWkTWoJzrCzM5FKyQ9g`.
- Humor y giro: casi nada de humor; el giro es "lo primero que harías es lo que te pone en peligro". Cierre fijo: resumen de los pasos en una frase y "¿Qué habrías hecho tú?".
- Visual: fondo gris azulado oscuro #1E2733, acentos naranja #FF7A1A y rojo alarma #E5484D, línea negra de 6 px. Cuenta atrás grande arriba (siempre la misma tipografía). Pasos numerados en tarjetas naranjas. Transición: corte seco con latido.
- Sonido: latido grave + tic-tac de reloj bajo la voz; "golpe" sordo en el gancho; silencio de 0,3 s antes del primer paso.
- Estructura: 45–60 s. Gancho con la situación en 3 s → el error que casi todos cometen → pregunta a mitad → pasos numerados → resumen → CTA por identidad. Fuente oficial en pantalla al final.
## Humanización (obligatoria en cada guion)
- **Modelo `eleven_v4`** (o `eleven_v3`): son los únicos que interpretan etiquetas de emoción. Nada de `multilingual_v2` para este estilo.
- **El texto se escribe como se habla:** frases cortas, puntos suspensivos para respirar ("Tienes… más o menos un minuto"), alguna MAYÚSCULA para el énfasis (una o dos por vídeo).
- **Etiquetas solo donde cambia el tono**, de 5 a 8 por vídeo, en inglés y entre corchetes: `[nervous]`, `[softly]`, `[exhales]`, `[chuckles]`, `[pause]`. Nunca acciones (`[runs]`): no se interpretan.
- **Un momento imperfecto por vídeo:** un suspiro, una risa corta o un comentario propio ("Yo me lo pienso"). Es lo que más suena a persona.
- **Palabras de la calle en español neutro:** "agarrar", no "coger" (en parte de América es vulgar); "móvil" o "celular" según el público objetivo.
- **Una sola toma por vídeo** (`generations_count: 1`): dos tomas cuestan el doble. Solo se repite si una palabra sale mal.
- **Sin `voice_settings` de velocidad:** el ritmo se marca con `[slowly]`, `[pause]` y la puntuación.
- El texto exacto que se envía a ElevenLabs va en `voz_v4.txt` dentro de la carpeta de cada guion.
- Prohibido: consejos sin fuente oficial o de experto citado; sangre o heridas; prometer que "así sobrevives siempre".
