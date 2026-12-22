# encode.sh <dossier_png> <sortie.mp4> : objet réduit à 70 %, centré, sur fond vert, 1920x1080, toutes images clés
ffmpeg -y -loglevel error -f lavfi -i color=c=0x0AF813:s=1920x1080:r=25 -framerate 25 -i "$1/f%04d.png" \
 -filter_complex "[1:v]scale=1344:756:flags=lanczos[f];[0:v][f]overlay=288:250:shortest=1,format=yuv420p" -c:v libx264 -crf 18 -preset slow -g 1 -movflags +faststart "$2"
