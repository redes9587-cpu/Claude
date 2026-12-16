#!/usr/bin/env bash
# Mezcla voz + música bajo la voz (la música baja cuando habla el narrador).
# Uso: ./mezcla.sh video_sin_audio.mp4 salida.mp4
set -euo pipefail
ffmpeg -y -i "$1" -i audio/voz.mp3 -i audio/musica.mp3 -filter_complex "\
[1:a]apad,atrim=0:47.6,atempo=1.1,loudnorm=I=-16:TP=-2:LRA=11,aresample=48000,asplit=2[v][vsc];\
[2:a]atrim=0:43.27,loudnorm=I=-30:TP=-8,aresample=48000,afade=t=in:d=0.3,afade=t=out:st=42.2:d=1.07[m];\
[m][vsc]sidechaincompress=threshold=0.03:ratio=4:attack=20:release=400[mduck];\
[v][mduck]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.89[a]" \
-map 0:v -map "[a]" -c:v copy -c:a aac -b:a 192k -ar 48000 -movflags +faststart "$2"
