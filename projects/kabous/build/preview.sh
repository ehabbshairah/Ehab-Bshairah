#!/bin/bash
# preview.sh t1 t2 ... -> sheets/sheet_N.png (6 stills per sheet, in time order)
cd "$(dirname "$0")"; rm -rf prev sheets; mkdir -p sheets
node ../../../templates/engine/render.js film.html timeline.json --preview prev "$@" 2>&1 | grep -v "^$" | sort | uniq -c
fs=(); for t in "$@"; do fs+=("prev/t_$t.png"); done
for ((i=0; i<${#fs[@]}; i+=6)); do g=("${fs[@]:i:6}"); n=${#g[@]}; args=(); fc=""; st=""
  for ((k=0;k<n;k++)); do args+=(-i "${g[k]}"); fc+="[$k]scale=360:640[s$k];"; st+="[s$k]"; done
  ffmpeg -loglevel error -y "${args[@]}" -filter_complex "${fc}${st}hstack=inputs=$n" sheets/sheet_$((i/6)).png; done
ls sheets
