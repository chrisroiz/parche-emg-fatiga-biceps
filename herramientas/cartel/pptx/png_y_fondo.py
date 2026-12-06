"""Genera los PNG de respaldo de cada figura SVG y el fondo con cuadrícula para el .pptx.
Uso: python png_y_fondo.py medidas.json carpeta_img carpeta_salida
"""
import json, re, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

medidas, IMG, OUT = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
OUT.mkdir(parents=True, exist_ok=True)
CH = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
PX = 8  # px por mm
for s in json.load(open(medidas, encoding="utf-8"))["svgs"]:
    n = s["id"]; W, H = round(s["rect"][2] * PX), round(s["rect"][3] * PX)
    src = (IMG / n).read_text(encoding="utf-8")
    src = re.sub(r'<\?xml[^>]*\?>', '', src); src = re.sub(r'<!DOCTYPE[^>]*>', '', src).strip()
    src = re.sub(r'^<svg ', f'<svg style="width:{W}px;height:{H}px;display:block" ', src, count=1)
    h = OUT / f"{n}.html"; h.write_text(f'<html><body style="margin:0">{src}</body></html>', encoding="utf-8")
    subprocess.run([CH, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--default-background-color=00000000",
                    f"--window-size={W},{H}", f"--screenshot={OUT.resolve()}/{n[:-4]}.png", f"file://{h.resolve()}"],
                   capture_output=True)
    h.unlink()
K = 6; W, H = 900 * K, 1200 * K
im = Image.new("RGB", (W, H), (0xF3, 0xEE, 0xE3)); d = ImageDraw.Draw(im)
def mezcla(a): c = (0x2B, 0x3F, 0x98); b = (0xF3, 0xEE, 0xE3); return tuple(round(b[i] + (c[i] - b[i]) * a) for i in range(3))
for mm in range(0, 1201, 5):
    big = mm % 25 == 0; c = mezcla(.10 if big else .045); t = 2 if big else 1
    if mm <= 900: d.rectangle([mm * K, 0, mm * K + t - 1, H], fill=c)
    d.rectangle([0, mm * K, W, mm * K + t - 1], fill=c)
im.save(OUT / "fondo.png", optimize=True)
