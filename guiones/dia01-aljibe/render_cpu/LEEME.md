# Render sin GPU (Cycles en CPU)

Así se hizo el vídeo del día 1 en un servidor sin tarjeta gráfica (4 CPU, unos 9 s por fotograma a 540×960):

1. `blender -b --factory-startup --python kit/build.py -- story --stills 0.5` (crea `story/scene.blend`).
2. Pase 1, un fotograma de cada dos (vídeo a 15 fps):
   `blender -b story/scene.blend --python cyc.py -- 50 6 1 2217 story/frames_c 2`
3. Pase 2, los fotogramas que faltan (vídeo a 30 fps):
   `blender -b story/scene.blend --python cyc.py -- 50 6 2 2217 story/frames_c 2`
4. `python fill.py $PWD/story/frames_c $PWD/story/frames_f 2217` (rellena los huecos con el fotograma anterior).
5. `python kit/sound.py story`, luego `FRAMES=$PWD/story/frames_f python kit/finish.py story` y `python kit/check.py story`.

Argumentos de cyc.py: porcentaje de resolución, muestras, primer fotograma, último fotograma, carpeta, paso.
Con GPU es mejor el camino normal del kit (`build.py --final`), a 1080×1920 y con desenfoque de movimiento.
