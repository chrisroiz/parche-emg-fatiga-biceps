"""Diagrama de flujo de líneas finas (cartel v3)."""
import math
from pathlib import Path
OUT = Path(__file__).parent / "img" / "flujo.svg"
COB, OSC, CORAL, SELLO, TXT_SELLO, GRIS = "#2B3F98", "#172468", "#E1735A", "#EE9A7E", "#4A1D12", "#5E6480"
W, H = 1000, 1010
o = []
def a(s): o.append(s)
LW = 1.7
def caja(cx, cy, w, rows, pregunta=False):
    h = 22 * len(rows) + 22
    a(f'<rect x="{cx-w/2}" y="{cy-h/2}" width="{w}" height="{h}" fill="#FBF8EF" stroke="{COB}" stroke-width="{LW}"/>')
    for i, r in enumerate(rows):
        a(f'<text x="{cx}" y="{cy - h/2 + 30 + i*22}" font-size="18" fill="{COB}" text-anchor="middle" letter-spacing=".3">{r}</text>')
    return h
def rama(x, y, s):
    a(f'<text x="{x}" y="{y}" font-size="14.5" font-weight="700" fill="{OSC}" text-anchor="middle" letter-spacing="1.6">{s}</text>')
def nota(x, y, s, anchor="middle"):
    a(f'<text x="{x}" y="{y}" font-size="16" font-style="italic" fill="{COB}" text-anchor="{anchor}">{s}</text>')
def lin(pts, flecha=False, color=COB, dash=""):
    d = "M" + " L".join(f"{x} {y}" for x, y in pts)
    a(f'<path d="{d}" stroke="{color}" stroke-width="{LW}" fill="none" {dash} {"marker-end=\'url(#ar)\'" if flecha else ""}/>')
def sello(cx, cy, r, rows, n=16):
    pts = []
    for i in range(2 * n):
        rr = r if i % 2 == 0 else r * .86
        q = math.pi * i / n - math.pi / 2
        pts.append(f"{cx + rr*math.cos(q):.1f},{cy + rr*math.sin(q):.1f}")
    a(f'<polygon points="{" ".join(pts)}" fill="{SELLO}" stroke="{SELLO}" stroke-width="3" stroke-linejoin="round"/>')
    for i, s in enumerate(rows):
        y = cy + (i - (len(rows) - 1) / 2) * 18 + 5.5
        a(f'<text x="{cx}" y="{y}" font-family="Georgia, Times New Roman, serif" font-size="15.5" font-weight="700" fill="{TXT_SELLO}" text-anchor="middle">{s}</text>')

a(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Avenir Next Condensed, Helvetica Neue, Arial, sans-serif" role="img" aria-label="Diagrama de flujo del firmware y del procesamiento en la computadora">')
a(f'<defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,1 L9,5 L0,9" fill="none" stroke="{COB}" stroke-width="1.6"/></marker></defs>')
# encabezados
for x, s in ((250, "FIRMWARE · ESP32"), (750, "COMPUTADORA · APP Y ANÁLISIS")):
    a(f'<text x="{x}" y="30" font-size="21" font-weight="700" fill="{OSC}" text-anchor="middle" letter-spacing="3">{s}</text>')
    a(f'<path d="M{x-150} 44 L{x+150} 44" stroke="{OSC}" stroke-width="1"/>')

# ------------------------------------------------ firmware
X = 250
caja(X, 92, 300, ["Encendido: ADC, OLED y puerto serie"])
lin([(X, 114), (X, 156)])
caja(X, 178, 300, ["Calibración en reposo (2 s):", "media y σ"])
lin([(X, 211), (X, 250)])
caja(X, 272, 300, ["Muestreo a 1 kHz (FreeRTOS)"])
lin([(X, 294), (X, 334)])
caja(X, 356, 240, ["¿Ya hay 10 lecturas?"])
lin([(X - 120, 356), (60, 356), (60, 272), (X - 150, 272)], True); rama(92, 346, "NO")
nota(64, 318, "otra lectura", "start")
lin([(X, 378), (X, 420)]); rama(X + 22, 404, "SÍ")
caja(X, 453, 300, ["Promedia el bloque, numera", "(seq) y lo envía por USB"])
lin([(X, 486), (X, 528)])
caja(X, 550, 300, ["¿Envolvente > media + 3σ?"])
lin([(X, 572), (X, 600)]); lin([(X - 100, 600), (X + 100, 600)])
lin([(X - 100, 600), (X - 100, 626)]); lin([(X + 100, 600), (X + 100, 626)])
rama(X - 122, 618, "SÍ"); rama(X + 122, 618, "NO")
sello(X - 100, 684, 56, ["ACTIVO", "en la OLED"]); sello(X + 100, 684, 56, ["REPOSO", "en la OLED"])
lin([(X - 100, 742), (X - 100, 770), (X + 100, 770), (X + 100, 742)]); lin([(X, 770), (X, 806)])
caja(X, 828, 300, ["¿Botón BOOT o comando «c»?"])
lin([(X - 150, 828), (28, 828), (28, 178), (X - 150, 178)], True); rama(70, 818, "SÍ")
nota(36, 500, "recalibra", "start")
lin([(X + 150, 828), (440, 828), (440, 272), (X + 150, 272)], True); rama(420, 818, "NO")
nota(432, 560, "sigue", "end")
nota(X, 900, "cada 10 ms sale una línea D,seq,t_ms,adc,emg")

# ------------------------------------------------ enlace USB
lin([(X + 150, 453), (470, 453), (470, 178), (600, 178)], True, CORAL, 'stroke-dasharray="7 5"')
a(f'<text transform="translate(488 330) rotate(-90)" font-size="15" font-weight="700" fill="#B34A33" letter-spacing="1.5" text-anchor="middle">USB · 115200 BAUD</text>')

# ------------------------------------------------ computadora
X = 750
caja(X, 92, 300, ["Lista de verificación de seguridad"])
lin([(X, 114), (X, 145)])
caja(X, 178, 300, ["Graba hasta 75 s y marca", "inicio y fin de la contracción"])
lin([(X, 211), (X, 250)])
caja(X, 272, 300, ["¿Se interrumpió la grabación?"])
lin([(X, 294), (X, 320)]); lin([(X - 110, 320), (X + 120, 320)])
lin([(X + 120, 320), (X + 120, 350)]); rama(X + 140, 342, "SÍ")
sello(X + 120, 412, 64, ["INCOM-", "PLETO"])
lin([(X - 110, 320), (X - 110, 356)]); rama(X - 130, 342, "NO")
caja(X - 110, 398, 250, ["¿Pérdidas, eventos,", "duración ≥ 12 s y umbral?"])
lin([(X - 110, 431), (X - 110, 458)]); lin([(X - 200, 458), (X - 40, 458)])
lin([(X - 40, 458), (X - 40, 490)]); rama(X - 14, 482, "NO")
lin([(X - 200, 458), (X - 200, 490)]); rama(X - 226, 482, "SÍ")
sello(X - 200, 540, 48, ["OK"]); sello(X - 40, 546, 54, ["REVISAR"])
nota(X - 40, 622, "se revisa antes de usarlo", "start")
lin([(X - 200, 588), (X - 200, 628), (X, 628), (X, 650)])
caja(X, 672, 300, ["Envolvente MAV: ventanas", "de 1 s con paso de 0.5 s"])
lin([(X, 705), (X, 740)])
caja(X, 762, 300, ["Normaliza a % del basal (2–7 s)"])
lin([(X, 784), (X, 818)])
caja(X, 851, 300, ["Regresión, Spearman y Wilcoxon", "(final vs. inicial)"])
lin([(X, 884), (X, 908)])
sello(X, 950, 58, ["PENDIENTE", "%/s"])
a('</svg>')
OUT.write_text("\n".join(o), encoding="utf-8")
