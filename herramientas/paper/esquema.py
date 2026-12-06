"""Esquema eléctrico del prototipo con coordenadas absolutas (schemdraw)."""
import schemdraw
import schemdraw.elements as elm

NAVY, CORAL, AZUL, CIAN, GRIS = "#0B2545", "#E4572E", "#1D6FB8", "#00A6C8", "#6B7A89"
schemdraw.config(fontsize=11, lw=1.4, color=NAVY)
from pathlib import Path as _P
OUT = str(_P(__file__).resolve().parents[2] / "hardware" / "esquema")


def caja(d, x0, y0, x1, y1, titulo, color=NAVY):
    for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
        d += elm.Line().at(a).to(b).color(color).linewidth(2)
    d += elm.Label().at(((x0 + x1) / 2, (y0 + y1) / 2)).label(titulo, fontsize=12, color=color)


def wire(d, *pts):
    for a, b in zip(pts[:-1], pts[1:]):
        d += elm.Line().at(a).to(b)


def txt(d, xy, s, halign="center", color=NAVY, size=10):
    d += elm.Label().at(xy).label(s, halign=halign, fontsize=size, color=color)


with schemdraw.Drawing(show=False) as d:
    # ---- módulo EMG (0..4, 0..4)
    caja(d, 0, 0, 4, 4, "Módulo EMG\nanalógico", CORAL)
    for y, n, t in ((3, "E1 +", "E1 · bíceps"), (2, "E2 −", "E2 · bíceps"), (1, "REF", "E3 · codo")):
        txt(d, (0.15, y), n, "left", size=9)
        d += elm.Line().at((0, y)).to((-1.2, y))
        d += elm.Dot(open=True).at((-1.2, y))
        txt(d, (-1.4, y), t, "right", CORAL)
    for x, n in ((1, "+Vs"), (2, "GND"), (3, "−Vs")):
        txt(d, (x, 3.7), n, size=9)
    txt(d, (3.85, 2.25), "SIG", "right", size=9)

    # ---- baterías (x = 6.5)
    wire(d, (1, 4), (1, 8), (6.5, 8))
    d += elm.Battery().at((6.5, 8)).to((6.5, 6.5)).label("BT1 9 V", loc="bottom")
    wire(d, (2, 4), (2, 6.5), (6.5, 6.5))
    d += elm.Dot().at((6.5, 6.5))
    d += elm.Battery().at((6.5, 6.5)).to((6.5, 5)).label("BT2 9 V", loc="bottom")
    wire(d, (3, 4), (3, 5), (6.5, 5))
    d += elm.Line().at((6.5, 6.5)).to((8.6, 6.5))
    d += elm.Ground().at((8.6, 6.5))
    txt(d, (4.2, 8.3), "+9 V", color=AZUL)
    txt(d, (4.2, 6.8), "GND común (punto medio)", color=AZUL, size=9)
    txt(d, (4.7, 5.3), "−9 V", color=AZUL)

    # ---- red resistiva
    d += elm.Line().at((4, 2)).to((4.6, 2))
    d += elm.Resistor().at((4.6, 2)).to((7.6, 2)).label("R1  100 kΩ")
    d += elm.Dot().at((8.2, 2))
    d += elm.Line().at((7.6, 2)).to((8.2, 2))
    d += elm.Resistor().at((8.2, 2)).to((8.2, 4.6)).label("R2\n10 kΩ", loc="bottom")
    d += elm.Vdd().at((8.2, 4.6)).label("3V3")
    d += elm.Resistor().at((8.2, 2)).to((8.2, -0.6)).label("R3\n10 kΩ", loc="bottom")
    d += elm.Ground().at((8.2, -0.6))
    txt(d, (6.2, 0.9), "nodo ADC ≈ 1.57 V en reposo\nVn = 0.0476·Vsig + 1.571 V", "center", CIAN, 9)

    # ---- ESP32 (11..15, -1..5)
    caja(d, 11, -1, 15, 5, "ESP32-\nWROOM-32", AZUL)
    d += elm.Line().at((8.2, 2)).to((11, 2))
    txt(d, (11.1, 2.25), "GPIO34 (ADC1)", "left", size=8.5)
    d += elm.Line().at((11, 0)).to((10.2, 0))
    d += elm.Button().at((10.2, 0)).to((10.2, -1.6)).label("BOOT", loc="bottom")
    d += elm.Ground().at((10.2, -1.6))
    txt(d, (11.1, 0.25), "GPIO0", "left", size=8.5)
    pines_der = ((4, "GPIO21 SDA", "SDA"), (3, "GPIO22 SCL", "SCL"), (2, "3V3", "VCC"), (1, "GND", "GND"))
    for y, n, m in pines_der:
        txt(d, (14.9, y + 0.25), n, "right", size=8.5)
        d += elm.Line().at((15, y)).to((17.5, y))
        txt(d, (17.6, y + 0.25), m, "left", size=8.5)
    d += elm.Line().at((13, -1)).to((13, -2.2))
    txt(d, (13, -2.6), "USB · 115200 baud → laptop en batería (app de registro)", color=AZUL, size=9.5)

    # ---- OLED (17.5..20.5, 0.4..4.6)
    caja(d, 17.5, 0.4, 20.5, 4.6, "", NAVY)
    txt(d, (19.6, 2.5), "OLED 1.3\"\nSH1106\nI²C 0x3C", size=9.5)

    d.save(OUT + ".svg")
    d.save(OUT + ".png", dpi=300)
print("ok")
