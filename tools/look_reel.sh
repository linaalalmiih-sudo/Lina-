#!/usr/bin/env bash
# Finition « caméra réelle » gratuite pour des images Blender :
# caméra à la main, halo lumineux (bloom), aberration chromatique légère, vignettage, grain.
# Usage : look_reel.sh <dossier_png> <sortie.mp4> <durée_totale_s>
set -euo pipefail
IN="$1"; OUT="$2"; DUR="$3"
SH='scale=1166:2074:flags=lanczos,crop=1080:1920:x=43+14*sin(t*1.31)+6*sin(t*3.7+1)+2*sin(t*9.1):y=77+11*sin(t*1.07+2)+5*sin(t*4.1)+2*sin(t*8.3+0.5)'
ffmpeg -y -loglevel error -framerate 24 -i "$IN/f%04d.png" -filter_complex "\
[0]tpad=stop_mode=clone:stop_duration=$DUR,$SH,format=gbrp,split[a][b];\
[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=30[g];\
[a][g]blend=all_mode=screen:all_opacity=0.25,\
rgbashift=rh=-2:bh=2,\
curves=all='0/0 0.25/0.21 0.75/0.79 1/1',eq=saturation=1.08,\
vignette=angle=PI/5.5,\
noise=alls=7:allf=t+u,\
unsharp=5:5:0.3,format=yuv420p[v]" \
-map "[v]" -t "$DUR" -r 30 -c:v libx264 -crf 15 -preset slow -g 15 -movflags +faststart "$OUT"
