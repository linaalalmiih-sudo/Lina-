#!/bin/sh
# Copie three.js (installé par npm) dans assets/lib/three pour que le rendu n'ait pas besoin de node_modules.
set -e
cd "$(dirname "$0")/.."
T=node_modules/three
rm -rf assets/lib/three && mkdir -p assets/lib/three/build assets/lib/three/jsm/loaders
cp $T/build/three.module.min.js $T/build/three.core.min.js $T/build/three.module.js $T/build/three.core.js assets/lib/three/build/
for d in postprocessing shaders objects environments geometries math utils; do cp -r $T/examples/jsm/$d assets/lib/three/jsm/; done
cp $T/examples/jsm/loaders/FontLoader.js assets/lib/three/jsm/loaders/
cp $T/LICENSE assets/lib/three/
