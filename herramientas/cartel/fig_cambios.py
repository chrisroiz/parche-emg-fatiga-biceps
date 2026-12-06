import math, random
from pathlib import Path
COB, OSC, MED, CORAL, GRIS, TINTA = "#2B3F98", "#172468", "#6F84D0", "#E1735A", "#5E6480", "#1B2340"
o = ['<svg viewBox="0 0 640 210" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" role="img" aria-label="Esquema: con la fatiga aumenta la amplitud y el espectro se desplaza a frecuencias bajas">']
def t(x, y, s, size=14, anchor="start", w=400, fill=TINTA): o.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}">{s}</text>')
def P(pts): return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
# panel amplitud
rnd = random.Random(3)
for x0, amp, col, lab in ((10, 18, MED, "inicio"), (160, 34, COB, "con fatiga")):
    pts = [(x0 + i * 1.1, 95 - amp * rnd.gauss(0, 1) * .55) for i in range(121)]
    o.append(f'<path d="{P(pts)}" stroke="{col}" stroke-width="1.3" fill="none"/>')
    o.append(f'<path d="M{x0} {95-amp*1.1:.0f} L{x0+132} {95-amp*1.1:.0f}" stroke="{CORAL}" stroke-width="2.6"/>')
    t(x0 + 66, 168, lab, 14, "middle", 700, col)
t(150, 22, "AMPLITUD", 15, "middle", 700, OSC)
o.append(f'<path d="M150 186 L150 36" stroke="{GRIS}" stroke-width=".8" stroke-dasharray="3 3"/>')
t(150, 200, "envolvente (coral) ↑", 13, "middle", 400, GRIS)
# panel espectro
x0, y0, w, h = 350, 160, 270, 120
o.append(f'<path d="M{x0} {y0-h} L{x0} {y0} L{x0+w} {y0}" stroke="{TINTA}" stroke-width="1.2" fill="none"/>')
def esp(mu, s, k):
    return [(x0 + f * w, y0 - k * h * math.exp(-((math.log(f + 1e-3) - mu) ** 2) / (2 * s * s))) for f in [i / 120 for i in range(1, 121)]]
for mu, col, lab, k in ((math.log(.42), MED, "inicio", .82), (math.log(.27), COB, "con fatiga", .95)):
    pts = esp(mu, .55, k)
    o.append(f'<path d="{P(pts)}" stroke="{col}" stroke-width="2.6" fill="none"/>')
for xm, col in ((x0 + .42 * w * 1.0, MED), (x0 + .27 * w, COB)):
    o.append(f'<path d="M{xm:.0f} {y0} L{xm:.0f} {y0-h*.98:.0f}" stroke="{col}" stroke-width="1.2" stroke-dasharray="4 3"/>')
o.append(f'<path d="M{x0+.40*w:.0f} 40 L{x0+.29*w:.0f} 40" stroke="{CORAL}" stroke-width="2.4" marker-end="url(#m)"/>')
o.insert(1, f'<defs><marker id="m" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{CORAL}"/></marker></defs>')
t(x0 + w / 2, 22, "ESPECTRO", 15, "middle", 700, OSC)
t(x0 + w, y0 + 18, "frecuencia →", 13, "end", 400, GRIS)
t(x0 + .45 * w, 60, "MDF ↓", 13, "start", 700, "#B34A33")
t(x0 + .55 * w, 100, "inicio", 13, "start", 700, MED); t(x0 + .06 * w, 52, "fatiga", 13, "start", 700, COB)
o.append('</svg>')
Path("img/cambios.svg").write_text("\n".join(o), encoding="utf-8")
