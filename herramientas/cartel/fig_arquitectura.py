"""Arquitectura del sistema en capas isométricas (cartel v3)."""
import math
from pathlib import Path
OUT = Path(__file__).parent / "img" / "arquitectura.svg"
COB, OSC, MED, PERI, CORAL, TINTA, GRIS = "#2B3F98", "#172468", "#6F84D0", "#E3E8F6", "#E1735A", "#1B2340", "#5E6480"
W, H = 720, 1030
HW, HH, GR = 200, 80, 14          # semiancho, semialto, grosor de la placa
o = []
def a(s): o.append(s)
def t(x, y, s, size=13, anchor="start", w=400, fill=TINTA, extra=""):
    a(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')
n = math.hypot(HW, HH); ca, sa = HW / n, HH / n
def placa(cx, cy, oscura, texto, sub):
    top = f"M{cx} {cy-HH} L{cx+HW} {cy} L{cx} {cy+HH} L{cx-HW} {cy} Z"
    lado_i = f"M{cx-HW} {cy} L{cx} {cy+HH} L{cx} {cy+HH+GR} L{cx-HW} {cy+GR} Z"
    lado_d = f"M{cx+HW} {cy} L{cx} {cy+HH} L{cx} {cy+HH+GR} L{cx+HW} {cy+GR} Z"
    if oscura:
        a(f'<path d="{lado_i}" fill="{OSC}"/><path d="{lado_d}" fill="#0E1747"/><path d="{top}" fill="{COB}"/>')
        col, col2 = "#FFFFFF", "#C9D3EE"
    else:
        a(f'<path d="{lado_i}" fill="#FFFFFF" stroke="{OSC}" stroke-width="2"/><path d="{lado_d}" fill="{PERI}" stroke="{OSC}" stroke-width="2"/>')
        a(f'<path d="{top}" fill="#FFFFFF" stroke="{OSC}" stroke-width="2.4"/>')
        col, col2 = OSC, GRIS
    m = f"matrix({ca:.4f} {-sa:.4f} {ca:.4f} {sa:.4f} {cx} {cy})"
    a(f'<g transform="{m}"><text x="0" y="2" font-family="Avenir Next Condensed, Helvetica Neue, sans-serif" font-size="{min(27, 192/(0.53*len(texto))):.1f}" font-weight="700" letter-spacing=".6" fill="{col}" text-anchor="middle">{texto}</text>'
      f'<text x="0" y="26" font-size="14" fill="{col2}" text-anchor="middle" letter-spacing=".6">{sub}</text></g>')
# iconos de línea
def ico(kind, x, y):
    s = f'stroke="{OSC}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    if kind == "musculo":
        a(f'<path d="M{x-20} {y} C{x-10} {y-14} {x+10} {y-14} {x+20} {y} C{x+10} {y+14} {x-10} {y+14} {x-20} {y} Z M{x-28} {y} L{x-20} {y} M{x+20} {y} L{x+28} {y} M{x-10} {y-5} C{x} {y-8} {x+5} {y-8} {x+12} {y-4} M{x-12} {y+4} C{x} {y+8} {x+5} {y+8} {x+10} {y+5}" {s}/>')
    elif kind == "electrodo":
        a(f'<circle cx="{x}" cy="{y}" r="16" {s}/><circle cx="{x}" cy="{y}" r="7" {s}/><circle cx="{x}" cy="{y}" r="2" fill="{OSC}"/>')
    elif kind == "modulo":
        a(f'<rect x="{x-17}" y="{y-12}" width="34" height="24" rx="3" {s}/><path d="M{x-11} {y+2} l5 0 l3 -8 l4 14 l3 -6 l7 0" {s}/>')
    elif kind == "resistor":
        a(f'<path d="M{x-24} {y} L{x-14} {y} l3 -8 l5 16 l5 -16 l5 16 l5 -16 l3 8 L{x+24} {y}" {s}/>')
    elif kind == "chip":
        a(f'<rect x="{x-13}" y="{y-13}" width="26" height="26" rx="3" {s}/>' + "".join(f'<path d="M{x-8+i*8} {y-13} l0 -6 M{x-8+i*8} {y+13} l0 6 M{x-13} {y-8+i*8} l-6 0 M{x+13} {y-8+i*8} l6 0" {s}/>' for i in range(3)))
    elif kind == "oled":
        a(f'<rect x="{x-20}" y="{y-13}" width="40" height="26" rx="2" {s}/><path d="M{x-14} {y+4} l7 0 l3 -8 l4 10 l3 -4 l11 0" {s}/>')
    elif kind == "laptop":
        a(f'<rect x="{x-16}" y="{y-14}" width="32" height="21" rx="2" {s}/><path d="M{x-23} {y+12} L{x+23} {y+12} L{x+19} {y+7} L{x-19} {y+7} Z" {s}/>')
def nota(lado, x, y, icono, titulo, rows, hacia):
    ix = x + (22 if lado == "i" else -22)
    ico(icono, ix, y)
    tx = x + (50 if lado == "i" else -50)
    anc = "start" if lado == "i" else "end"
    t(tx, y - 4, titulo, 13.5, anc, 700, OSC, 'letter-spacing="1"')
    for k, r in enumerate(rows):
        t(tx, y + 13 + k * 15, r, 12.5, anc, 400, GRIS)
    hx, hy = hacia
    sx = x + (20 if lado == "i" else -20)
    yb = y + 8 + len(rows) * 15
    a(f'<path d="M{sx} {yb} L{tx + (130 if lado == "i" else -130)} {yb} L{hx} {hy}" stroke="{OSC}" stroke-width="1.1" stroke-dasharray="4 3" fill="none"/>')
    a(f'<circle cx="{hx}" cy="{hy}" r="3" fill="{CORAL}"/>')

a(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" role="img" aria-label="Arquitectura del sistema en cinco capas: cuerpo humano, sensor, acondicionamiento, microcontrolador y actuador o alerta">')
a(f'<defs><marker id="fl" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{CORAL}"/></marker>'
  f'<radialGradient id="sombra"><stop offset="0" stop-color="#8D8473" stop-opacity=".45"/><stop offset="1" stop-color="#8D8473" stop-opacity="0"/></radialGradient></defs>')
capas = [  # cx, cy, oscura, texto, sub
    (340, 100, True, "CUERPO HUMANO", "bíceps braquial"),
    (380, 296, False, "SENSOR", "electrodos y módulo EMG"),
    (340, 492, True, "ACONDICIONAMIENTO", "red resistiva"),
    (380, 688, False, "MICROCONTROLADOR", "ESP32-WROOM-32"),
    (340, 884, True, "ACTUADOR / ALERTA", "OLED y app de registro"),
]
a(f'<ellipse cx="360" cy="1000" rx="240" ry="22" fill="url(#sombra)"/>')
senal = ["PAUM · µV–mV", "envolvente analógica", "0 – 3.3 V", "datos por USB e I²C"]
for i in range(len(capas) - 1, -1, -1):
    cx, cy, osc, tx, sub = capas[i]
    if i < len(capas) - 1:
        nx, ny = capas[i + 1][0], capas[i + 1][1]
        x = (cx + nx) / 2
        a(f'<path d="M{x} {cy+HH+GR+2} L{x} {ny-HH-4}" stroke="{CORAL}" stroke-width="2.4" stroke-dasharray="6 4" marker-end="url(#fl)"/>')
        t(x + 14, (cy + HH + GR + ny - HH) / 2 + 5, senal[i], 13, "start", 700, "#B34A33", 'font-style="italic"')
    placa(cx, cy, osc, tx, sub)
N = [("i", "musculo", "CONTRACCIÓN", ["isométrica sostenida"]), ("d", "electrodo", "PIEL", ["registro no invasivo"]),
     ("i", "electrodo", "Ag/AgCl", ["E1 · E2 · REF", "SENIAM, 20 mm"]), ("d", "modulo", "MÓDULO EMG", ["amplifica, rectifica", "y suaviza"]),
     ("i", "resistor", "R1 · R2 · R3", ["100 kΩ · 10 kΩ"]), ("d", "resistor", "OFFSET 1.57 V", ["ganancia 0.048"]),
     ("i", "chip", "ADC 12 BIT", ["GPIO34 · 1 kHz"]), ("d", "chip", "FreeRTOS", ["bloques de 10 ms", "umbral 3σ"]),
     ("i", "oled", "OLED", ["REPOSO / ACTIVO"]), ("d", "laptop", "APP", ["gráfica en vivo", "y archivo CSV"])]
for k, (lado, ic, tit, rows) in enumerate(N):
    cx, cy = capas[k // 2][:2]
    if lado == "i":
        nota("i", 0, cy - 62, ic, tit, rows, (cx - HW * .62, cy - HH * .38))
    else:
        nota("d", 720, cy - 62, ic, tit, rows, (cx + HW * .62, cy - HH * .38))
a('</svg>')
OUT.write_text("\n".join(o), encoding="utf-8")
