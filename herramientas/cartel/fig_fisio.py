"""Figura central del cartel v3: de la motoneurona al electrodo (SVG detallado)."""
import math, random
from pathlib import Path
random.seed(7)
OUT = Path(__file__).parent / "img" / "fisio.svg"
COB, OSC, MED, CLA, PERI = "#2B3F98", "#172468", "#6F84D0", "#C9D3EE", "#E3E8F6"
CORAL, TINTA, GRIS = "#E1735A", "#1B2340", "#5E6480"
MUS_OSC, MUS_LIN = "#8E3B2C", "#A8503F"
MIEL, MIEL_B = "#F6EBCF", "#B49A5E"
W, H = 1000, 1210
o = []
def a(s): o.append(s)
def t(x, y, s, size=14, anchor="start", w=400, fill=TINTA, extra=""):
    size = size * 1.25 if size < 16 else size * 1.1
    a(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')
def lines(x, y, rows, size=13, anchor="start", fill=TINTA, w=400, lh=None):
    lh = lh or size * 1.25 * 1.18
    for i, r in enumerate(rows):
        t(x, y + i * lh, r, size, anchor, w, fill)
def lider(x1, y1, x2, y2, dot=True):
    a(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{TINTA}" stroke-width="1" fill="none"/>')
    if dot: a(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="2.6" fill="{TINTA}"/>')
def letra(x, y, L, titulo):
    a(f'<circle cx="{x}" cy="{y}" r="15" fill="{COB}"/>')
    t(x, y + 5.5, L, 17, "middle", 700, "#FFFFFF")
    t(x + 23, y + 6, titulo, 16, "start", 700, COB, 'letter-spacing="1.2"')
def P(pts):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)

a(f'<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg" font-family="Helvetica Neue, Helvetica, Arial, sans-serif" role="img" aria-label="Vía neuromuscular desde la motoneurona alfa hasta el registro de superficie">')
a(f'''<defs>
<marker id="mo" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{CORAL}"/></marker>
<marker id="mt" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{TINTA}"/></marker>
<marker id="mc" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto"><path d="M0,0 L10,5 L0,10 z" fill="{COB}"/></marker>
<linearGradient id="gMus" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F3C1B1"/><stop offset=".45" stop-color="#DE8C77"/><stop offset="1" stop-color="#B45C49"/></linearGradient>
<linearGradient id="gTen" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F7F1E6"/><stop offset="1" stop-color="#DCCFB8"/></linearGradient>
<radialGradient id="gCorte" cx=".4" cy=".35" r=".8"><stop offset="0" stop-color="#F7D3C7"/><stop offset="1" stop-color="#E7A491"/></radialGradient>
<radialGradient id="gSoma" cx=".38" cy=".35" r=".75"><stop offset="0" stop-color="#5D73C9"/><stop offset="1" stop-color="{OSC}"/></radialGradient>
<radialGradient id="gMed" cx=".45" cy=".4" r=".7"><stop offset="0" stop-color="#FBFAF6"/><stop offset="1" stop-color="#E6E3DA"/></radialGradient>
<linearGradient id="gBot" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#EEF1FA"/><stop offset="1" stop-color="#D3DAF0"/></linearGradient>
<linearGradient id="gSarc" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F8D7CC"/><stop offset="1" stop-color="#EDB4A3"/></linearGradient>
<pattern id="pGris" width="9" height="9" patternUnits="userSpaceOnUse"><rect width="9" height="9" fill="#BCC6E8"/><circle cx="2" cy="3" r="1.1" fill="#8E9DD3"/><circle cx="6.5" cy="7" r=".9" fill="#8E9DD3"/></pattern>
<clipPath id="cNMJ"><circle cx="185" cy="835" r="150"/></clipPath>
<clipPath id="cEC"><circle cx="815" cy="835" r="150"/></clipPath>
</defs>''')

# =============== A. Médula espinal (corte transversal) =================
letra(22, 22, "A", "MÉDULA ESPINAL · C5–C6")
cx, cy = 175, 205
a(f'<path d="M95 118 C70 95 45 80 18 72" stroke="#B9B2A2" stroke-width="9" fill="none" stroke-linecap="round"/>')
a(f'<ellipse cx="40" cy="80" rx="17" ry="11" transform="rotate(25 40 80)" fill="#E8E0CF" stroke="#9C927C"/>')
a(f'<path d="M255 118 C280 95 305 82 330 76" stroke="#B9B2A2" stroke-width="9" fill="none" stroke-linecap="round"/>')
a(f'<ellipse cx="310" cy="82" rx="17" ry="11" transform="rotate(-22 310 82)" fill="#E8E0CF" stroke="#9C927C"/>')
t(4, 58, "ganglio de la raíz dorsal", 11.5, fill=GRIS)
# sustancia blanca
a(f'<ellipse cx="{cx}" cy="{cy}" rx="148" ry="112" fill="url(#gMed)" stroke="#9C927C" stroke-width="2"/>')
a(f'<path d="M{cx-5} {cy+112} L{cx} {cy+62} L{cx+5} {cy+112} Z" fill="#B9B2A2"/>')
a(f'<path d="M{cx} {cy-112} L{cx} {cy-30}" stroke="#B9B2A2" stroke-width="1.6"/>')
# sustancia gris: mariposa (mitad izquierda y espejo)
izq = [((cx, cy - 22), (cx - 12, cy - 36), (cx - 30, cy - 70), (cx - 48, cy - 98)),
       ((cx - 48, cy - 98), (cx - 55, cy - 110), (cx - 70, cy - 106), (cx - 64, cy - 92)),
       ((cx - 64, cy - 92), (cx - 52, cy - 62), (cx - 40, cy - 40), (cx - 42, cy - 18)),
       ((cx - 42, cy - 18), (cx - 70, cy - 8), (cx - 92, cy + 14), (cx - 90, cy + 42)),
       ((cx - 90, cy + 42), (cx - 88, cy + 78), (cx - 46, cy + 86), (cx - 26, cy + 62)),
       ((cx - 26, cy + 62), (cx - 16, cy + 46), (cx - 12, cy + 26), (cx, cy + 22))]
def m(p): return (2 * cx - p[0], p[1])
der = [(m(d), m(c2), m(c1), m(p0)) for (p0, c1, c2, d) in reversed(izq)]
d = f"M{izq[0][0][0]} {izq[0][0][1]} " + " ".join(f"C{c1[0]} {c1[1]} {c2[0]} {c2[1]} {p[0]} {p[1]}" for (_, c1, c2, p) in izq + der) + " Z"
a(f'<path d="{d}" fill="url(#pGris)" stroke="{MED}" stroke-width="1.6"/>')
a(f'<circle cx="{cx}" cy="{cy}" r="5" fill="#FBFAF6" stroke="{MED}" stroke-width="1.2"/>')
t(cx - 108, cy + 72, "asta", 11.5, "middle", fill=GRIS); t(cx - 108, cy + 85, "ventral", 11.5, "middle", fill=GRIS)
# raicillas ventrales
for k in range(5):
    y0 = cy + 50 + k * 7
    a(f'<path d="M{cx+60} {y0} C{cx+110} {y0+10} {cx+130} {cy+75} {cx+158} {cy+72}" stroke="#B9B2A2" stroke-width="2.4" fill="none"/>')
# motoneurona 2 (más pequeña, UM 2)
def soma(x, y, r, col, grad=True, nd=6, rot=0):
    for i in range(nd):
        ang = rot + i * 2 * math.pi / nd + random.uniform(-.25, .25)
        L = r * random.uniform(2.2, 3.0)
        x1, y1 = x + r * .8 * math.cos(ang), y + r * .8 * math.sin(ang)
        x2, y2 = x + L * math.cos(ang), y + L * math.sin(ang)
        a(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{col}" stroke-width="{r*.45:.1f}" stroke-linecap="round"/>')
        for s in (-1, 1):
            ang2 = ang + s * .55
            L2 = r * random.uniform(.9, 1.4)
            a(f'<path d="M{x2:.1f} {y2:.1f} l{L2*math.cos(ang2):.1f} {L2*math.sin(ang2):.1f}" stroke="{col}" stroke-width="{r*.2:.1f}" stroke-linecap="round"/>')
    pts = [(x + r * (1 + .18 * math.sin(3 * q)) * math.cos(q), y + r * (1 + .18 * math.sin(3 * q)) * math.sin(q)) for q in [i * 2 * math.pi / 40 for i in range(40)]]
    a(f'<path d="{P(pts)} Z" fill="{"url(#gSoma)" if grad else col}"/>')
    a(f'<circle cx="{x-r*.15:.1f}" cy="{y-r*.1:.1f}" r="{r*.42:.1f}" fill="#E9EDFA"/>')
    a(f'<circle cx="{x-r*.1:.1f}" cy="{y-r*.12:.1f}" r="{r*.14:.1f}" fill="{OSC}"/>')
soma(cx + 46, cy + 58, 8, MED, grad=False, rot=.4)
soma(cx + 58, cy + 38, 13, OSC, rot=.1)
t(cx + 2, cy + 132, "motoneurona α", 13, "middle", 700, OSC)
t(cx + 2, cy + 147, "(cuerpo en el asta ventral)", 11.5, "middle", fill=GRIS)
# vía descendente
a(f'<path d="M{cx+30} 40 C{cx+40} 90 {cx+52} 150 {cx+56} {cy+22}" stroke="{OSC}" stroke-width="1.6" stroke-dasharray="5 4" fill="none" marker-end="url(#mt)"/>')
t(cx + 40, 52, "vía corticoespinal", 11.5, fill=GRIS)

# =============== B. Nervio y axones mielinizados =================
letra(372, 22, "B", "NERVIO Y AXÓN MIELINIZADO")
def bez(p0, p1, p2, p3, n=60):
    return [((1-u)**3*p0[0]+3*(1-u)**2*u*p1[0]+3*(1-u)*u*u*p2[0]+u**3*p3[0],
             (1-u)**3*p0[1]+3*(1-u)**2*u*p1[1]+3*(1-u)*u*u*p2[1]+u**3*p3[1]) for u in [i/n for i in range(n+1)]]
def recta(p0, p1, n=80):
    return [(p0[0]+(p1[0]-p0[0])*i/n, p0[1]+(p1[1]-p0[1])*i/n) for i in range(n+1)]
def tramo(pts, s0, s1):
    acc, out = 0, []
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d = math.hypot(x1-x0, y1-y0)
        if s0 <= acc + d and acc <= s1: out.append((x0, y0))
        acc += d
    return out
def largo(pts): return sum(math.hypot(b[0]-a_[0], b[1]-a_[1]) for a_, b in zip(pts, pts[1:]))
S1, S2 = (cx + 58, cy + 38), (cx + 46, cy + 58)
ext1 = bez((300, 262), (330, 262), (350, 228), (380, 228)) + recta((380, 228), (600, 228))[1:] + bez((600, 228), (660, 228), (704, 262), (706, 388))[1:]
ext2 = bez((300, 290), (335, 292), (350, 262), (380, 262)) + recta((380, 262), (590, 262))[1:] + bez((590, 262), (630, 262), (648, 300), (650, 394))[1:]
a(f'<rect x="362" y="200" width="248" height="90" rx="45" fill="{PERI}" fill-opacity=".55" stroke="{MED}" stroke-width="1.4" stroke-dasharray="6 4"/>')
t(486, 304, "nervio musculocutáneo", 11.5, "middle", fill=GRIS)
nodos1 = []
for (sx, sy), ext, wm, wa, col, guarda in ((S2, ext2, 16, 4, MED, False), (S1, ext1, 21, 6, OSC, True)):
    a(f'<path d="M{sx} {sy} L{ext[0][0]} {ext[0][1]}" stroke="{col}" stroke-width="{wa}" stroke-linecap="round"/>')
    Lt, seg, gap, s0 = largo(ext), 46, 8, 6
    while s0 + seg < Lt - 4:
        q = tramo(ext, s0, s0 + seg)
        if len(q) > 1:
            a(f'<path d="{P(q)}" stroke="{MIEL_B}" stroke-width="{wm+3}" fill="none" stroke-linecap="round"/>')
            a(f'<path d="{P(q)}" stroke="{MIEL}" stroke-width="{wm}" fill="none" stroke-linecap="round"/>')
            if guarda: nodos1.append(tramo(ext, s0 + seg + wm / 2 + 1, s0 + seg + wm / 2 + 3)[0])
        s0 += seg + gap + wm
    a(f'<path d="{P(ext)}" stroke="{col}" stroke-width="{wa}" fill="none" stroke-linecap="round"/>')
rectos = [n for n in nodos1 if abs(n[1] - 228) < 1 and 380 < n[0] < 600]
for (x0, _), (x1, _) in zip(rectos, rectos[1:]):
    a(f'<path d="M{x0+4:.1f} 210 Q{(x0+x1)/2:.1f} 176 {x1-4:.1f} 208" stroke="{CORAL}" stroke-width="2.4" fill="none" marker-end="url(#mo)"/>')
t((rectos[0][0] + rectos[-1][0]) / 2, 170, "conducción saltatoria", 12.5, "middle", 700, "#B34A33")
nx = rectos[1][0]
lider(nx, 330, nx, 232); t(nx, 344, "nodo de Ranvier", 11.5, "middle", fill=GRIS)
t(312, 344, "raíz ventral", 11.5, "middle", fill=GRIS); lider(312, 332, 304, 276)
# corte transversal del axón
a(f'<circle cx="440" cy="100" r="42" fill="#FBF8EF" stroke="{MED}" stroke-width="1.5"/>')
for i, rr in enumerate(range(40, 14, -3)):
    a(f'<circle cx="440" cy="100" r="{rr*.9:.1f}" fill="none" stroke="{MIEL_B}" stroke-width="1.2" opacity="{.5+.04*i:.2f}"/>')
a(f'<circle cx="440" cy="100" r="12" fill="{OSC}"/>')
a(f'<circle cx="436" cy="96" r="3" fill="#8E9DD3"/><circle cx="444" cy="104" r="2.4" fill="#8E9DD3"/>')
a(f'<path d="M450 141 L470 220" stroke="{MED}" stroke-width="1" stroke-dasharray="4 3"/>')
t(492, 86, "corte del axón:", 11.5, fill=GRIS); t(492, 100, "láminas de mielina", 11.5, fill=GRIS); t(492, 114, "alrededor del axón", 11.5, fill=GRIS)
# potencial de acción
gx, gy, gw, gh = 790, 62, 190, 100
a(f'<path d="M{gx} {gy} L{gx} {gy+gh} L{gx+gw} {gy+gh}" stroke="{TINTA}" stroke-width="1.2" fill="none"/>')
def vm(tt):
    if tt < .25: return -70
    if tt < .32: return -70 + (tt - .25) / .07 * 10
    if tt < .40: return -60 + (tt - .32) / .08 * 90
    if tt < .55: return 30 - (tt - .40) / .15 * 110
    if tt < .75: return -80 + (tt - .55) / .2 * 10
    return -70
pts = [(gx + 6 + tt * (gw - 10), gy + gh - 10 - (vm(tt) + 85) / 120 * (gh - 16)) for tt in [i / 120 for i in range(121)]]
a(f'<path d="{P(pts)}" stroke="{CORAL}" stroke-width="2.6" fill="none" stroke-linejoin="round"/>')
y70 = gy + gh - 10 - (15) / 120 * (gh - 16)
a(f'<path d="M{gx} {y70:.1f} L{gx+gw} {y70:.1f}" stroke="{GRIS}" stroke-width=".8" stroke-dasharray="3 3"/>')
t(gx - 5, y70 + 4, "−70", 11, "end", fill=GRIS); t(gx - 5, gy + 12, "+30 mV", 11, "end", fill=GRIS)
t(gx + gw, gy + gh + 16, "≈ 1–2 ms", 11, "end", fill=GRIS)
t(gx + gw / 2 + 10, gy - 8, "potencial de acción", 13, "middle", 700, "#B34A33")

# =============== C. Bíceps braquial y unidades motoras =================
X0, X1 = 140, 880
def forma(x):
    u = (x - X0) / (X1 - X0)
    if u < .55: h = 15 + 103 * math.sin(math.pi / 2 * u / .55)
    else: h = 118 - 13 * ((u - .55) / .45) ** 2
    return 507 + 8 * u, h
xs = [X0 + i * (X1 - X0) / 120 for i in range(121)]
top = [(x, forma(x)[0] - forma(x)[1]) for x in xs]
bot = [(x, forma(x)[0] + forma(x)[1]) for x in reversed(xs)]
# tendón proximal
a(f'<path d="M{X0+6} {forma(X0)[0]-14} C100 498 70 500 30 498 L30 512 C70 512 100 516 {X0+6} {forma(X0)[0]+14} Z" fill="url(#gTen)" stroke="#A99B80" stroke-width="1.4"/>')
for k in range(4):
    a(f'<path d="M36 {501+k*3} C80 {502+k*3} 110 {503+k*3} 146 {500+k*5}" stroke="#C4B79D" stroke-width=".8" fill="none"/>')
t(34, 540, "tendón", 11.5, fill=GRIS)
a(f'<path d="{P(top + bot)} Z" fill="url(#gMus)" stroke="{MUS_OSC}" stroke-width="2"/>')
def fibra(k, n=15):
    return [(x, forma(x)[0] + forma(x)[1] * (-1 + 2 * k / n) * .93) for x in xs[2:]]
for k in range(1, 15):
    a(f'<path d="{P(fibra(k))}" stroke="{MUS_LIN}" stroke-width="1.1" fill="none" opacity=".38"/>')
# corte del vientre muscular con fascículos
ecx, ecy, erx, ery = X1, forma(X1)[0], 40, forma(X1)[1]
a(f'<ellipse cx="{ecx}" cy="{ecy}" rx="{erx}" ry="{ery}" fill="url(#gCorte)" stroke="{MUS_OSC}" stroke-width="2"/>')
fasc = []
for _ in range(20000):
    r = random.uniform(5.5, 9.5)
    px, py = random.uniform(-1, 1), random.uniform(-1, 1)
    x, y = ecx + px * (erx - r), ecy + py * (ery - r)
    if ((x - ecx) / (erx - 2)) ** 2 + ((y - ecy) / (ery - 2)) ** 2 > (1 - r / erx) ** 2 * .98: continue
    if all(math.hypot(x - fx, y - fy) > r + fr + 1.5 for fx, fy, fr in fasc): fasc.append((x, y, r))
for x, y, r in fasc:
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#EBA894" stroke="{MUS_LIN}" stroke-width="1.1"/>')
    for _ in range(int(r * 1.6)):
        q, s = random.uniform(0, 6.283), random.uniform(0, r - 2.5)
        a(f'<circle cx="{x+s*math.cos(q):.1f}" cy="{y+s*math.sin(q):.1f}" r="1.1" fill="#C66F5B"/>')
lider(ecx + 46, ecy - 70, fasc[0][0] if False else ecx + 14, ecy - 70, True)
t(ecx + 50, ecy - 66, "fascículo", 11.5, fill=GRIS)
lider(ecx + 46, ecy + 70, ecx + 18, ecy + 60, True)
t(ecx + 50, ecy + 66, "perimisio", 11.5, fill=GRIS)
t(ecx + 50, ecy + 5, "fibras", 11.5, fill=GRIS)
# unidades motoras: fibras resaltadas y placas motoras
UM = [(OSC, (706, 388), [(3, 640), (6, 700), (9, 612)]), (MED, (650, 394), [(5, 560), (8, 520), (11, 585)])]
for col, (bx, by), fibras in UM:
    for k, xe in fibras:
        a(f'<path d="{P(fibra(k))}" stroke="{col}" stroke-width="2.6" fill="none" opacity=".85"/>')
for col, (bx, by), fibras in UM:
    for k, xe in fibras:
        ye = forma(xe)[0] + forma(xe)[1] * (-1 + 2 * k / 15) * .93
        a(f'<path d="M{bx} {by} C{bx} {(by+ye)/2:.1f} {xe} {by+10:.1f} {xe} {ye-6:.1f}" stroke="{col}" stroke-width="3" fill="none"/>')
        a(f'<ellipse cx="{xe}" cy="{ye:.1f}" rx="9" ry="5" fill="{col}" stroke="#FFFFFF" stroke-width="1.2"/>')
letra(22, 372, "C", "BÍCEPS BRAQUIAL · UNIDADES MOTORAS")
a(f'<rect x="732" y="420" width="16" height="5" fill="{OSC}"/>'); t(754, 427, "UM 1", 12, w=700, fill=OSC)
a(f'<rect x="732" y="438" width="16" height="5" fill="{MED}"/>'); t(754, 445, "UM 2", 12, w=700, fill="#4A5DAF")
t(732, 466, "placa motora", 11.5, fill=GRIS)
a(f'<ellipse cx="830" cy="461" rx="7" ry="4" fill="{OSC}" stroke="#fff"/>')
t(160, 660, "Cada motoneurona inerva varias fibras (unidad motora); la fuerza crece al reclutar más unidades.", 12.5, fill=GRIS)

# ---- conectores de zoom
xe, ye = 520, forma(520)[0] + forma(520)[1] * (-1 + 16 / 15) * .93
a(f'<path d="M{xe-8} {ye+4:.1f} L60 735 M{xe+8} {ye+4:.1f} L300 705" stroke="{MED}" stroke-width="1.3" stroke-dasharray="6 4" fill="none"/>')
a(f'<circle cx="{xe}" cy="{ye:.1f}" r="13" fill="none" stroke="{COB}" stroke-width="2"/>')
a(f'<circle cx="790" cy="560" r="13" fill="none" stroke="{COB}" stroke-width="2"/>')
a(f'<path d="M782 572 L700 735 M800 572 L935 735" stroke="{MED}" stroke-width="1.3" stroke-dasharray="6 4" fill="none"/>')

# =============== D. Unión neuromuscular (zoom) =================
zx, zy, zr = 185, 835, 150
a(f'<circle cx="{zx}" cy="{zy}" r="{zr+6}" fill="{PERI}"/>')
a(f'<g clip-path="url(#cNMJ)">')
a(f'<rect x="{zx-zr}" y="{zy-zr}" width="{2*zr}" height="{2*zr}" fill="#FBF8EF"/>')
a(f'<path d="M20 676 L350 676 L350 712 C300 702 70 702 20 712 Z" fill="{MIEL}" stroke="{MIEL_B}" stroke-width="1.4"/>')
a(f'<ellipse cx="250" cy="694" rx="16" ry="6" fill="#D9C38E"/>')
mem = lambda x: 838 + 0.0016 * (x - 185) ** 2
bout = [(40, 712)] + [(x, mem(x)) for x in range(40, 331, 6)] + [(330, 712)]
a(f'<path d="M40 712 C100 704 270 704 330 712 L330 {mem(330):.1f} ' + " ".join(f"L{x} {mem(x):.1f}" for x in range(330, 39, -6)) + ' Z" fill="url(#gBot)" stroke="' + COB + '" stroke-width="2.6"/>')
for mx, my, rot in ((105, 742, -12), (262, 738, 14)):
    a(f'<g transform="rotate({rot} {mx} {my})"><ellipse cx="{mx}" cy="{my}" rx="30" ry="12" fill="#F4D3A2" stroke="#B9883E" stroke-width="1.5"/>')
    a(f'<path d="M{mx-22} {my} q5 -9 10 0 t10 0 t10 0 t10 0" stroke="#B9883E" stroke-width="1.2" fill="none"/></g>')
zonas = (110, 185, 260)
ves = []
for zxa in zonas:
    ves += [(zxa - 11, mem(zxa) - 11), (zxa + 11, mem(zxa) - 11)]
for _ in range(400):
    x, y = random.uniform(55, 315), random.uniform(758, 815)
    if y > mem(x) - 22: continue
    if all(math.hypot(x - vx, y - vy) > 18.5 for vx, vy in ves): ves.append((x, y))
for x, y in ves:
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8" fill="#FFFFFF" stroke="{COB}" stroke-width="1.4"/>')
    for dx, dy in ((-2.5, -1.5), (2.5, -1), (0, 2.5)):
        a(f'<circle cx="{x+dx:.1f}" cy="{y+dy:.1f}" r="1.2" fill="{OSC}"/>')
# exocitosis en la zona activa central
fx = 185
a(f'<path d="M{fx-12} {mem(fx-12):.1f} C{fx-12} {mem(fx)-18:.1f} {fx+12} {mem(fx)-18:.1f} {fx+12} {mem(fx+12):.1f}" fill="#FFFFFF" stroke="{COB}" stroke-width="1.4"/>')
for zxa in zonas:
    for s in (-1, 1):
        x = zxa + s * 24
        a(f'<rect x="{x-3.5}" y="{mem(x)-7:.1f}" width="7" height="14" rx="1.5" fill="{OSC}"/>')
    a(f'<circle cx="{zxa+24}" cy="{mem(zxa)+20:.1f}" r="3.2" fill="{CORAL}"/>')
    a(f'<path d="M{zxa+30} {mem(zxa)+18:.1f} L{zxa+28} {mem(zxa)+6:.1f}" stroke="{CORAL}" stroke-width="1.6" marker-end="url(#mo)"/>')
# hendidura: lámina basal, ACh y AChE
a(f'<path d="' + P([(x, mem(x) + 17) for x in range(30, 345, 5)]) + f'" stroke="#A3A9C2" stroke-width="1.4" stroke-dasharray="5 3" fill="none"/>')
for _ in range(26):
    x = random.uniform(150, 225); y = random.uniform(mem(x) + 4, mem(x) + 28)
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.7" fill="{OSC}"/>')
for x in (95, 140, 235, 285):
    y = mem(x) + 17
    a(f'<path d="M{x} {y} l-4 -5 M{x} {y} l4 -5 M{x} {y} l0 6" stroke="#7C83A3" stroke-width="1.5"/>')
# membrana postsináptica con pliegues
base = lambda x: mem(x) + 34
pl = (75, 135, 185, 235, 295)
path = f"M20 {base(20):.1f}"
for p in pl:
    path += f" L{p-8} {base(p-8):.1f} C{p-8} {base(p)+40:.1f} {p-6} {base(p)+70:.1f} {p} {base(p)+70:.1f} C{p+6} {base(p)+70:.1f} {p+8} {base(p)+40:.1f} {p+8} {base(p+8):.1f}"
path += f" L350 {base(350):.1f} L350 1000 L20 1000 Z"
a(f'<path d="{path}" fill="url(#gSarc)" stroke="{MUS_OSC}" stroke-width="2.6"/>')
for x in (48, 105, 160, 210, 265, 322):
    y = base(x)
    a(f'<rect x="{x-7}" y="{y-9:.1f}" width="5.5" height="15" rx="2" fill="{COB}"/><rect x="{x+1.5}" y="{y-9:.1f}" width="5.5" height="15" rx="2" fill="{COB}"/>')
for p in pl:
    a(f'<rect x="{p-3}" y="{base(p)+58:.1f}" width="6" height="11" rx="1.5" fill="{OSC}"/>')
for x in (105, 210):
    a(f'<circle cx="{x}" cy="{base(x)+20:.1f}" r="3" fill="#4F67C2"/><path d="M{x} {base(x)-14:.1f} L{x} {base(x)+12:.1f}" stroke="#4F67C2" stroke-width="1.6" marker-end="url(#mc)"/>')
for y in range(958, 1000, 14):
    a(f'<path d="M20 {y} L350 {y}" stroke="#C97C68" stroke-width="5" opacity=".35"/>')
a('</g>')
a(f'<circle cx="{zx}" cy="{zy}" r="{zr}" fill="none" stroke="{COB}" stroke-width="3"/>')
letra(28, 1006, "D", "UNIÓN NEUROMUSCULAR")
# etiquetas D (a la derecha del círculo)
L = [((262, 742), 690, ["mitocondria"]),
     ((300, 790), 728, ["vesícula sináptica", "con ACh"]),
     ((285, mem(285) - 4), 778, ["canal de Ca²⁺", "dependiente de voltaje"]),
     ((235, mem(235) + 17), 828, ["hendidura, lámina", "basal y AChE"]),
     ((265, base(265) - 2), 878, ["receptor nicotínico:", "entra Na⁺"]),
     ((295, base(295) + 62), 928, ["pliegue de la unión", "con canales de Na⁺"])]
for (px, py), ly, rows in L:
    lider(352, ly - 4, px, py)
    lines(356, ly, rows, 12.5)

# =============== E. Acoplamiento excitación–contracción (zoom) =================
zx, zy = 815, 835
a(f'<circle cx="{zx}" cy="{zy}" r="{zr+6}" fill="{PERI}"/>')
a(f'<g clip-path="url(#cEC)">')
a(f'<rect x="{zx-zr}" y="{zy-zr}" width="{2*zr}" height="{2*zr}" fill="#FBF8EF"/>')
a(f'<rect x="660" y="712" width="320" height="300" fill="url(#gSarc)"/>')
a(f'<path d="M660 712 L807 712 L807 842 C807 852 823 852 823 842 L823 712 L980 712" stroke="{MUS_OSC}" stroke-width="3" fill="none"/>')
a(f'<rect x="808.5" y="712" width="13" height="132" fill="#FBF8EF"/>')
for s in (-1, 1):
    x0 = 815 + s * 12
    xa, xb = (x0 - 72, x0) if s < 0 else (x0, x0 + 72)
    a(f'<rect x="{min(xa,xb)+ (2 if s>0 else -2)}" y="772" width="72" height="56" rx="20" fill="#D8DEF2" stroke="{COB}" stroke-width="2"/>')
    a(f'<path d="M{x0 + s*72} 790 L{x0 + s*140} 790 M{x0 + s*72} 810 L{x0 + s*140} 810" stroke="{COB}" stroke-width="9" stroke-linecap="round" opacity=".35"/>')
    for y in (784, 800, 816):
        a(f'<rect x="{815 + s*9 - 3}" y="{y-4}" width="6" height="8" fill="{OSC}"/>')
        a(f'<rect x="{815 + s*15 - (0 if s>0 else 5)}" y="{y-3}" width="5" height="6" fill="{CORAL}"/>')
for x, y in ((760, 842), (782, 852), (744, 858), (868, 842), (850, 854), (886, 858), (800, 862), (835, 864)):
    a(f'<circle cx="{x}" cy="{y}" r="3.4" fill="{CORAL}"/>')
a(f'<path d="M770 830 L770 846" stroke="{CORAL}" stroke-width="1.6" marker-end="url(#mo)"/><path d="M860 830 L860 846" stroke="{CORAL}" stroke-width="1.6" marker-end="url(#mo)"/>')
# sarcómero
Z1, Z2, M_ = 716, 914, 815
for zz in (Z1, Z2):
    a(f'<path d="M{zz} 872 ' + " ".join(f"L{zz + (5 if i%2 else -5)} {872 + i*10}" for i in range(1, 12)) + f'" stroke="{TINTA}" stroke-width="3" fill="none"/>')
a(f'<path d="M{M_} 872 L{M_} 982" stroke="{TINTA}" stroke-width="1.4" stroke-dasharray="3 3"/>')
for j, y in enumerate(range(880, 983, 22)):
    for x in range(Z1 + 4, 795, 7):
        a(f'<circle cx="{x}" cy="{y + (1.5 if (x//7)%2 else -1.5)}" r="2.6" fill="#7D8FD6"/>')
    for x in range(Z2 - 4, 836, -7):
        a(f'<circle cx="{x}" cy="{y + (1.5 if (x//7)%2 else -1.5)}" r="2.6" fill="#7D8FD6"/>')
for y in range(891, 980, 22):
    a(f'<path d="M752 {y} L878 {y}" stroke="{OSC}" stroke-width="6" stroke-linecap="round"/>')
    for x in list(range(758, 806, 9)) + list(range(828, 875, 9)):
        s = -1 if x < M_ else 1
        hy = -1 if (x // 9) % 2 else 1
        col = CORAL if x in (776, 846) else OSC
        a(f'<path d="M{x} {y} l{s*5} {hy*6}" stroke="{col}" stroke-width="2.4" stroke-linecap="round"/>')
a('</g>')
a(f'<circle cx="{zx}" cy="{zy}" r="{zr}" fill="none" stroke="{COB}" stroke-width="3"/>')
letra(640, 1006, "E", "EXCITACIÓN–CONTRACCIÓN")
L = [((815, 740), 700, ["túbulo T"]),
     ((806, 784), 738, ["DHPR, sensor", "de voltaje"]),
     ((760, 790), 788, ["retículo sarco-", "plásmico (RyR1)"]),
     ((744, 858), 838, ["Ca²⁺ → troponina"]),
     ((735, 880), 872, ["actina"]),
     ((776, 897), 906, ["miosina y", "puentes cruzados"]),
     ((Z1, 905), 956, ["disco Z"])]
for (px, py), ly, rows in L:
    lider(640, ly - 4, px, py)
    lines(636, ly, rows, 12.5, "end")

# =============== F. Registro sEMG =================
letra(22, 1050, "F", "REGISTRO DE SUPERFICIE")
by = 1100
a(f'<rect x="20" y="{by+18}" width="300" height="10" fill="#E8C9A8"/>')
a(f'<rect x="20" y="{by+28}" width="300" height="12" fill="#F1DCC4"/>')
a(f'<rect x="20" y="{by+40}" width="300" height="14" fill="#F6EBC4"/>')
a(f'<rect x="20" y="{by+54}" width="300" height="34" fill="url(#gMus)"/>')
for k in range(4):
    a(f'<path d="M20 {by+60+k*8} L320 {by+60+k*8}" stroke="{MUS_LIN}" stroke-width="1" opacity=".5"/>')
for ex, lab, col in ((95, "E1", "#9AA0B4"), (155, "E2", "#9AA0B4"), (270, "REF", "#C7CBD8")):
    a(f'<rect x="{ex-18}" y="{by+6}" width="36" height="12" rx="3" fill="{col}" stroke="{GRIS}"/>')
    a(f'<rect x="{ex-10}" y="{by+12}" width="20" height="6" fill="#DADDE7"/>')
    t(ex, by + 1, lab, 11.5, "middle", 700, OSC)
for sx in (110, 140):
    a(f'<circle cx="{sx}" cy="{by+70}" r="4" fill="{OSC}"/>')
    for ex in (95, 155):
        a(f'<path d="M{sx} {by+66} Q{(sx+ex)/2} {by+44} {ex} {by+20}" stroke="{COB}" stroke-width="1" stroke-dasharray="3 3" fill="none"/>')
t(330, by + 27, "piel", 9.6, fill=GRIS); t(330, by + 40, "dermis", 9.6, fill=GRIS); t(330, by + 53, "grasa", 9.6, fill=GRIS); t(330, by + 75, "músculo", 9.6, fill=GRIS)
t(125, by - 14, "bipolar · 20 mm", 11.5, "middle", fill=GRIS)
# PAUM y suma
def traza(x0, y0, w, amp, seed, n=60, ruido=False):
    rnd = random.Random(seed); pts = []
    for i in range(n + 1):
        u = i / n
        if ruido:
            v = amp * rnd.gauss(0, 1) * (0.55 + 0.6 * u)
        else:
            v = amp * (math.exp(-((u - .45) / .06) ** 2) - .8 * math.exp(-((u - .55) / .06) ** 2) + .25 * math.exp(-((u - .66) / .07) ** 2))
        pts.append((x0 + u * w, y0 - v))
    return P(pts)
a(f'<path d="{traza(410, by+20, 110, 22, 1)}" stroke="{OSC}" stroke-width="2.2" fill="none"/>'); t(526, by + 24, "PAUM 1", 11.5, w=700, fill=OSC)
a(f'<path d="{traza(410, by+70, 110, 15, 2)}" stroke="{MED}" stroke-width="2.2" fill="none"/>'); t(526, by + 74, "PAUM 2", 11.5, w=700, fill="#4A5DAF")
t(612, by + 56, "Σ", 34, "middle", 300, TINTA)
a(f'<path d="{traza(650, by+46, 300, 13, 5, n=220, ruido=True)}" stroke="{COB}" stroke-width="1.2" fill="none"/>')
env = [(650 + u * 300, by + 46 - 13 * 1.25 * (0.55 + 0.6 * u)) for u in [i / 40 for i in range(41)]]
a(f'<path d="{P(env)}" stroke="{CORAL}" stroke-width="3" fill="none"/>')
t(800, by - 30, "sEMG = suma de PAUM; envolvente en coral", 12, "middle", 700, TINTA)
t(800, by + 96, "con la fatiga la amplitud de la envolvente aumenta", 11.5, "middle", fill=GRIS)
a('</svg>')
OUT.write_text("\n".join(o), encoding="utf-8")
print(len(o), "elementos")
