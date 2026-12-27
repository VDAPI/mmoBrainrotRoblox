#!/bin/bash
# Renders ramka.png and czysta.png (transparent) from the sources.
cd "$(dirname "$0")/.."
bash ../../_kit/render.sh ramka.html ramka.png 1280 900
google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --default-background-color=00000000 --virtual-time-budget=3000 \
  --screenshot=czysta.png --window-size=900,324 "file://$PWD/zrodla/czysta.html" >/dev/null 2>&1 && echo ok czysta.png
