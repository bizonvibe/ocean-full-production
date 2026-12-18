#!/usr/bin/env bash
# Рендер PNG-превью всех сцен главы в OUT (для показа в чате) + контактный лист sheet.png
# Использование: tools/preview_sheet.sh <папка главы> <OUT>
set -e
CH="$1"; OUT="$2"; mkdir -p "$OUT"; rm -f "$OUT"/*.svg "$OUT"/*.png
for d in "$CH"/scene-*; do cp "$d/preview.svg" "$OUT/$(basename "$d").svg"; done
node "$(dirname "$0")/render_png.js" "$OUT"/*.svg
python3 - "$OUT" <<'PY'
import glob, sys
from PIL import Image
fs = sorted(glob.glob(sys.argv[1] + '/scene-*.png')); W, H = 640, 360; cols = 3
rows = (len(fs) + cols - 1) // cols
sheet = Image.new('RGB', (W * cols, H * rows), 'white')
for i, f in enumerate(fs): sheet.paste(Image.open(f).resize((W, H)), ((i % cols) * W, (i // cols) * H))
sheet.save(sys.argv[1] + '/sheet.png')
PY
