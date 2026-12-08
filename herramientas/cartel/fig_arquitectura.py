"""Figura 2 del cartel v4: arquitectura del sistema con una ilustración por componente.

Recorrido en dos filas: bíceps → electrodos → módulo EMG (fila 1); red resistiva → ESP32 → OLED y app (fila 2).
Sobre cada componente va su capa (cuerpo, sensor, acondicionamiento, microcontrolador, alerta);
en coral, la señal que pasa de un componente al siguiente.
"""
import math
from pathlib import Path
OUT = Path(__file__).parent / "img" / "arquitectura.svg"
COB, OSC, MED, CLA, PERI = "#2B3F98", "#172468", "#6F84D0", "#C9D3EE", "#E3E8F6"
CORAL, CORAL_O, TINTA, GRIS = "#E1735A", "#B34A33", "#1B2340", "#5E6480"
W, H = 900, 616
o = []
def a(s): o.append(s)
def t(x, y, s, size=17, anchor="middle", w=400, fill=TINTA, extra=""):
    a(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')
def capa(x, y, s):
    t(x, y, s, 17, "middle", 700, CORAL_O, 'font-family="Avenir Next Condensed, Helvetica Neue, sans-serif" letter-spacing="2"')
def nombre(x, y, s, filas):
    t(x, y, s, 23, "middle", 700, OSC)
    for i, f in enumerate(filas):
        t(x, y + 25 + i * 22, f, 18.5, "middle", 400, GRIS)
def flecha(d, etiqueta=None, lx=0, ly=0, anchor="middle", rot=None):
    a(f'<path d="{d}" stroke="{CORAL}" stroke-width="2.6" fill="none" stroke-dasharray="7 5" marker-end="url(#fl)"/>')
    if etiqueta:
        extra = 'font-style="italic"' + (f' transform="rotate({rot} {lx} {ly})"' if rot else "")
        t(lx, ly, etiqueta, 17, anchor, 700, CORAL_O, extra)

a(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" role="img" aria-label="Arquitectura del sistema: bíceps, electrodos, módulo EMG, red resistiva, ESP32, pantalla OLED y aplicación">')
a(f'''<defs>
<marker id="fl" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{CORAL}"/></marker>
<linearGradient id="gBic" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F0A893"/><stop offset="1" stop-color="#C8604B"/></linearGradient>
<linearGradient id="gPielB" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3D2BC"/><stop offset=".6" stop-color="#E4B396"/><stop offset="1" stop-color="#C98E70"/></linearGradient>
<linearGradient id="gPielA" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#E9BEA2"/><stop offset=".5" stop-color="#F4D6C2"/><stop offset="1" stop-color="#D49C7E"/></linearGradient>
<radialGradient id="gGel" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#EEF2FB"/><stop offset="1" stop-color="#B9C4E2"/></radialGradient>
<linearGradient id="gPiel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F6DFCF"/><stop offset="1" stop-color="#E9C3AA"/></linearGradient>
<linearGradient id="gMet" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F2F3F6"/><stop offset="1" stop-color="#B9BECB"/></linearGradient>
<linearGradient id="gPcbR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#D2463A"/><stop offset="1" stop-color="#A9302A"/></linearGradient>
<linearGradient id="gPant" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#FBFCFF"/><stop offset="1" stop-color="#E3E8F6"/></linearGradient>
</defs>''')

# ---------------- fila 1 ----------------
Y1 = 125          # centro de las ilustraciones de la fila 1
exec(open(Path(__file__).parent / "_brazo.py", encoding="utf-8").read())

# 3. Módulo EMG
cx = 750
capa(cx, 22, "SENSOR")
x0, y0, w0, h0 = 668, 62, 164, 104
a(f'<rect x="{x0}" y="{y0}" width="{w0}" height="{h0}" rx="7" fill="url(#gPcbR)" stroke="#7E2620" stroke-width="2"/>')
for hx, hy in ((x0 + 10, y0 + 10), (x0 + w0 - 10, y0 + 10), (x0 + 10, y0 + h0 - 10), (x0 + w0 - 10, y0 + h0 - 10)):
    a(f'<circle cx="{hx}" cy="{hy}" r="4.5" fill="#F3EEE3" stroke="#E7C36A" stroke-width="1.6"/>')
a(f'<rect x="{x0-8}" y="{y0+28}" width="34" height="26" rx="3" fill="url(#gMet)" stroke="#6E7385" stroke-width="1.2"/>')
a(f'<circle cx="{x0+9}" cy="{y0+41}" r="6" fill="#3A3F4E"/>')
a(f'<rect x="{x0+52}" y="{y0+24}" width="40" height="30" rx="2" fill="#23262F"/>')
for i in range(5):
    a(f'<path d="M{x0+56+i*8} {y0+24} l0 -5 M{x0+56+i*8} {y0+54} l0 5" stroke="#C8CCD6" stroke-width="2"/>')
a(f'<rect x="{x0+108}" y="{y0+24}" width="30" height="30" rx="3" fill="#3E63C9" stroke="#24408F"/><path d="M{x0+116} {y0+39} l14 0 M{x0+123} {y0+32} l0 14" stroke="#FFFFFF" stroke-width="2.4"/>')
a(f'<path d="M{x0+30} {y0+76} l12 0 l6 -12 l8 22 l6 -14 l5 4 l18 0" stroke="#FFFFFF" stroke-width="2" fill="none" stroke-linejoin="round"/>')
for i, lab in enumerate(("+Vs", "GND", "−Vs", "SIG")):
    px = x0 + 100 + i * 15
    a(f'<rect x="{px-4}" y="{y0+h0-24}" width="8" height="8" fill="#E7C36A"/>')
nombre(cx, 218, "Módulo EMG", ["amplifica, rectifica, suaviza"])

# flechas fila 1
flecha(f"M308 114 L366 102", "PAUM", 330, 90)
flecha(f"M584 160 L654 140", "diferencial", 616, 135)
# bajada del módulo a la red resistiva (por el margen derecho)
flecha(f"M840 {Y1+20} L878 {Y1+20} L878 458 L842 458", "envolvente analógica, ±9 V", 896, 292, "middle", -90)
a(f'<path d="M0 300 L{W} 300" stroke="{CLA}" stroke-width="1.2" stroke-dasharray="2 5"/>')

# ---------------- fila 2 ----------------
Y2 = 445
# 4. Red resistiva (esquema con resistencias)
cx = 750
capa(cx, 334, "ACONDICIONAMIENTO")
def resistor(x, y, ang=0, bandas=("#8B5A2B", "#1B1B1B", "#E8B731")):
    a(f'<g transform="rotate({ang} {x} {y})"><path d="M{x-34} {y} L{x-20} {y} M{x+20} {y} L{x+34} {y}" stroke="{TINTA}" stroke-width="2"/>'
      f'<rect x="{x-20}" y="{y-8}" width="40" height="16" rx="7" fill="#E9D3A8" stroke="#9C7F4A" stroke-width="1.2"/>'
      + "".join(f'<rect x="{x-12+i*7}" y="{y-8}" width="3.5" height="16" fill="{c}"/>' for i, c in enumerate(bandas)) + '</g>')
nx, ny = 712, Y2
a(f'<path d="M842 {ny} L{nx} {ny}" stroke="{TINTA}" stroke-width="2"/>')
resistor(792, ny, 0, ("#8B5A2B", "#1B1B1B", "#E8B731"))
t(792, ny - 16, "R1 100 kΩ", 14, "middle", 700, OSC)
a(f'<path d="M{nx} {ny-70} L{nx} {ny+70}" stroke="{TINTA}" stroke-width="2"/>')
resistor(nx, ny - 38, 90, ("#8B5A2B", "#1B1B1B", "#E36C1F")); resistor(nx, ny + 38, 90, ("#8B5A2B", "#1B1B1B", "#E36C1F"))
t(nx + 16, ny - 34, "R2", 14, "start", 700, OSC); t(nx + 16, ny + 43, "R3", 14, "start", 700, OSC)
a(f'<path d="M{nx-16} {ny-70} L{nx+16} {ny-70}" stroke="{TINTA}" stroke-width="2.4"/>'); t(nx, ny - 78, "3V3", 13, "middle", 700, OSC)
a(f'<path d="M{nx-16} {ny+70} L{nx+16} {ny+70} M{nx-10} {ny+76} L{nx+10} {ny+76} M{nx-4} {ny+82} L{nx+4} {ny+82}" stroke="{TINTA}" stroke-width="2.2"/>')
a(f'<circle cx="{nx}" cy="{ny}" r="5" fill="{CORAL}"/>')
nombre(cx, 552, "Red resistiva", ["V<tspan font-size=\"12\" dy=\"4\">n</tspan><tspan dy=\"-4\"> = 0.0476·V</tspan><tspan font-size=\"12\" dy=\"4\">SIG</tspan><tspan dy=\"-4\"> + 1.571 V</tspan>"])

# 5. ESP32-WROOM-32
cx = 450
capa(cx, 334, "MICROCONTROLADOR")
x0, y0, w0, h0 = 352, 392, 196, 106
a(f'<rect x="{x0}" y="{y0}" width="{w0}" height="{h0}" rx="5" fill="#1F2533" stroke="#0E121B" stroke-width="2"/>')
for i in range(15):
    px = x0 + 14 + i * 12
    a(f'<rect x="{px-3}" y="{y0+5}" width="6" height="6" fill="#E7C36A"/><rect x="{px-3}" y="{y0+h0-11}" width="6" height="6" fill="#E7C36A"/>')
a(f'<rect x="{x0+30}" y="{y0+20}" width="112" height="66" rx="3" fill="url(#gMet)" stroke="#6E7385" stroke-width="1.4"/>')
t(x0 + 86, y0 + 52, "ESP32", 17, "middle", 700, "#4A5064", 'font-family="Avenir Next Condensed, Helvetica Neue, sans-serif" letter-spacing="1"')
t(x0 + 86, y0 + 72, "WROOM-32", 12, "middle", 400, "#4A5064")
a(f'<path d="M{x0+150} {y0+30} l8 0 l0 12 l10 0 l0 -12 l10 0 l0 12 l10 0 l0 -12 l6 0 l0 46" stroke="#E7C36A" stroke-width="2.2" fill="none"/>')
a(f'<rect x="{x0-10}" y="{y0+40}" width="20" height="26" rx="2" fill="url(#gMet)" stroke="#6E7385"/>')
a(f'<rect x="{x0+14}" y="{y0+24}" width="10" height="10" rx="1.5" fill="#D9DCE4"/><rect x="{x0+14}" y="{y0+72}" width="10" height="10" rx="1.5" fill="#D9DCE4"/>')
a(f'<circle cx="{x0+19}" cy="{y0+53}" r="3" fill="#FF5A4A"/>')
nombre(cx, 552, "ESP32-WROOM-32", ["ADC 12 bits a 1 kHz (GPIO34)", "FreeRTOS · umbral media + 3σ"])

# 6. OLED (arriba) y 7. App (abajo), columna izquierda
cx = 150
capa(cx, 334, "ACTUADOR / ALERTA")
x0, y0 = 14, 352
a(f'<rect x="{x0}" y="{y0}" width="132" height="76" rx="4" fill="#24356E" stroke="#141E45" stroke-width="1.6"/>')
for i in range(4):
    a(f'<circle cx="{x0+45+i*14}" cy="{y0+7}" r="3" fill="#E7C36A"/>')
a(f'<rect x="{x0+10}" y="{y0+15}" width="112" height="54" fill="#0B0E16"/>')
t(x0 + 22, y0 + 36, "ACTIVO", 13, "start", 700, "#9FD1FF", 'letter-spacing="1"')
a(f'<path d="M{x0+16} {y0+56} l14 0 l5 -10 l6 18 l5 -12 l4 4 l16 0 l5 -8 l5 12 l5 -4 l25 0" stroke="#9FD1FF" stroke-width="1.6" fill="none"/>')
t(160, y0 + 28, "OLED", 21, "start", 700, OSC)
t(160, y0 + 51, "REPOSO /", 17.5, "start", 400, GRIS); t(160, y0 + 72, "ACTIVO", 17.5, "start", 400, GRIS)
# laptop
x0, y0 = 22, 474
a(f'<rect x="{x0}" y="{y0}" width="120" height="76" rx="5" fill="#2A2F3D" stroke="#141822" stroke-width="1.6"/>')
a(f'<rect x="{x0+8}" y="{y0+8}" width="104" height="60" fill="url(#gPant)"/>')
a(f'<path d="M{x0+12} {y0+42} L{x0+108} {y0+42}" stroke="{CORAL}" stroke-width="1.4" stroke-dasharray="4 3"/>')
pts = " ".join(f"L{x0+12+i*3.2:.1f} {y0+54-12*math.sin(i*.9)*(.4+i/40):.1f}" for i in range(30))
a(f'<path d="M{x0+12} {y0+54} {pts}" stroke="{COB}" stroke-width="1.6" fill="none"/>')
a(f'<path d="M{x0-12} {y0+86} L{x0+132} {y0+86} L{x0+124} {y0+77} L{x0-4} {y0+77} Z" fill="#9AA0B4" stroke="#6E7385" stroke-width="1.2"/>')
t(160, y0 + 28, "App", 21, "start", 700, OSC)
t(160, y0 + 51, "gráfica en", 17.5, "start", 400, GRIS); t(160, y0 + 72, "vivo y CSV", 17.5, "start", 400, GRIS)

# flechas fila 2
flecha(f"M672 {Y2} L556 {Y2}", "0–3.3 V", 614, Y2 - 14)
flecha(f"M352 {Y2-30} L300 {Y2-30} L300 390 L252 390", "I²C", 312, Y2 - 50, "start")
flecha(f"M352 {Y2+30} L300 {Y2+30} L300 512 L252 512", "USB", 312, Y2 + 64, "start")
a('</svg>')
OUT.write_text("\n".join(o), encoding="utf-8")
print("ok")
