"""Figura 1 del cartel v4: de la motoneurona al electrodo, versión compacta.

Tres franjas: (A) médula y (B) axón mielinizado; (C) bíceps y unidades motoras;
(D) unión neuromuscular, (E) excitación-contracción y (F) registro de superficie.
Los acercamientos D y E usan marcadores numerados con su leyenda debajo.
"""
import math, random
from pathlib import Path
random.seed(7)
AQUI = Path(__file__).parent
OUT = AQUI / "img" / "fisio.svg"
COB, OSC, MED, CLA, PERI = "#2B3F98", "#172468", "#6F84D0", "#C9D3EE", "#E3E8F6"
CORAL, TINTA, GRIS = "#E1735A", "#1B2340", "#5E6480"
MUS_OSC, MUS_LIN = "#8E3B2C", "#A8503F"
MIEL, MIEL_B = "#F6EBCF", "#B49A5E"
W, H = 1000, 925
ET, LEY, TIT = 16, 16, 18          # tamaños: etiquetas, leyendas, títulos de panel
o = []
def a(s): o.append(s)
def t(x, y, s, size=ET, anchor="start", w=400, fill=TINTA, extra=""):
    a(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{w}" fill="{fill}" text-anchor="{anchor}" {extra}>{s}</text>')
def lider(x1, y1, x2, y2, dot=True):
    a(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{TINTA}" stroke-width="1.1" fill="none"/>')
    if dot: a(f'<circle cx="{x2:.1f}" cy="{y2:.1f}" r="2.8" fill="{TINTA}"/>')
def letra(x, y, L, titulo):
    a(f'<circle cx="{x}" cy="{y}" r="15" fill="{COB}"/>')
    t(x, y + 6, L, 18, "middle", 700, "#FFFFFF")
    t(x + 23, y + 6.5, titulo, TIT, "start", 700, COB, 'letter-spacing="1"')
def num(x, y, n):
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="11" fill="{COB}"/>')
    t(x, y + 5, str(n), 14, "middle", 700, "#FFFFFF")
def P(pts):
    return "M" + " L".join(f"{x:.1f} {y:.1f}" for x, y in pts)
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

# acercamientos: el dibujo original usa centros (185, 835) y (815, 835) con r = 150
SC = 0.80
DCX, DCY = 150, 682
ECX, ECY = 478, 682
DX, DY = DCX - SC * 185, DCY - SC * 835
EX, EY = ECX - SC * 815, ECY - SC * 835
TD = lambda p: (DX + SC * p[0], DY + SC * p[1])
TE = lambda p: (EX + SC * p[0], EY + SC * p[1])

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
<pattern id="pGris" width="8" height="8" patternUnits="userSpaceOnUse"><rect width="8" height="8" fill="#BCC6E8"/><circle cx="2" cy="3" r="1" fill="#8E9DD3"/><circle cx="6" cy="6.5" r=".8" fill="#8E9DD3"/></pattern>
<clipPath id="cNMJ"><circle cx="185" cy="835" r="150"/></clipPath>
<clipPath id="cEC"><circle cx="815" cy="835" r="150"/></clipPath>
</defs>''')

# =============== A. Médula espinal =================
letra(18, 18, "A", "MÉDULA ESPINAL")
cx, cy, K = 150, 140, 0.76
a(f'<path d="M{cx-62} {cy-60} C{cx-85} {cy-80} {cx-105} {cy-88} {cx-128} {cy-92}" stroke="#B9B2A2" stroke-width="8" fill="none" stroke-linecap="round"/>')
a(f'<ellipse cx="{cx-120}" cy="{cy-90}" rx="14" ry="9" transform="rotate(20 {cx-120} {cy-90})" fill="#E8E0CF" stroke="#9C927C"/>')
a(f'<path d="M{cx+62} {cy-60} C{cx+85} {cy-80} {cx+105} {cy-88} {cx+128} {cy-92}" stroke="#B9B2A2" stroke-width="8" fill="none" stroke-linecap="round"/>')
a(f'<ellipse cx="{cx+120}" cy="{cy-90}" rx="14" ry="9" transform="rotate(-20 {cx+120} {cy-90})" fill="#E8E0CF" stroke="#9C927C"/>')
a(f'<ellipse cx="{cx}" cy="{cy}" rx="{148*K:.0f}" ry="{112*K:.0f}" fill="url(#gMed)" stroke="#9C927C" stroke-width="2"/>')
a(f'<path d="M{cx-4} {cy+112*K:.0f} L{cx} {cy+62*K:.0f} L{cx+4} {cy+112*K:.0f} Z" fill="#B9B2A2"/>')
a(f'<path d="M{cx} {cy-112*K:.0f} L{cx} {cy-30*K:.0f}" stroke="#B9B2A2" stroke-width="1.5"/>')
izq = [((0, -22), (-12, -36), (-30, -70), (-48, -98)), ((-48, -98), (-55, -110), (-70, -106), (-64, -92)),
       ((-64, -92), (-52, -62), (-40, -40), (-42, -18)), ((-42, -18), (-70, -8), (-92, 14), (-90, 42)),
       ((-90, 42), (-88, 78), (-46, 86), (-26, 62)), ((-26, 62), (-16, 46), (-12, 26), (0, 22))]
izq = [tuple((cx + K * x, cy + K * y) for x, y in seg) for seg in izq]
def m(p): return (2 * cx - p[0], p[1])
der = [(m(d), m(c2), m(c1), m(p0)) for (p0, c1, c2, d) in reversed(izq)]
d = f"M{izq[0][0][0]:.1f} {izq[0][0][1]:.1f} " + " ".join(f"C{c1[0]:.1f} {c1[1]:.1f} {c2[0]:.1f} {c2[1]:.1f} {p[0]:.1f} {p[1]:.1f}" for (_, c1, c2, p) in izq + der) + " Z"
a(f'<path d="{d}" fill="url(#pGris)" stroke="{MED}" stroke-width="1.5"/>')
a(f'<circle cx="{cx}" cy="{cy}" r="4" fill="#FBFAF6" stroke="{MED}" stroke-width="1.1"/>')
def soma(x, y, r, col, grad=True, nd=6, rot=0):
    for i in range(nd):
        ang = rot + i * 2 * math.pi / nd + random.uniform(-.25, .25)
        L = r * random.uniform(2.2, 3.0)
        x1, y1 = x + r * .8 * math.cos(ang), y + r * .8 * math.sin(ang)
        x2, y2 = x + L * math.cos(ang), y + L * math.sin(ang)
        a(f'<path d="M{x1:.1f} {y1:.1f} L{x2:.1f} {y2:.1f}" stroke="{col}" stroke-width="{r*.45:.1f}" stroke-linecap="round"/>')
        for s in (-1, 1):
            ang2 = ang + s * .55; L2 = r * random.uniform(.9, 1.4)
            a(f'<path d="M{x2:.1f} {y2:.1f} l{L2*math.cos(ang2):.1f} {L2*math.sin(ang2):.1f}" stroke="{col}" stroke-width="{r*.2:.1f}" stroke-linecap="round"/>')
    pts = [(x + r * (1 + .18 * math.sin(3 * q)) * math.cos(q), y + r * (1 + .18 * math.sin(3 * q)) * math.sin(q)) for q in [i * 2 * math.pi / 40 for i in range(40)]]
    a(f'<path d="{P(pts)} Z" fill="{"url(#gSoma)" if grad else col}"/>')
    a(f'<circle cx="{x-r*.15:.1f}" cy="{y-r*.1:.1f}" r="{r*.42:.1f}" fill="#E9EDFA"/>')
    a(f'<circle cx="{x-r*.1:.1f}" cy="{y-r*.12:.1f}" r="{r*.14:.1f}" fill="{OSC}"/>')
S2, S1 = (cx + 36, cy + 46), (cx + 46, cy + 30)
soma(*S2, 7, MED, grad=False, rot=.4)
soma(*S1, 11, OSC, rot=.1)
# vía descendente
a(f'<path d="M{cx+22} 44 C{cx+30} 80 {cx+42} 110 {cx+45} {cy+16}" stroke="{OSC}" stroke-width="1.5" stroke-dasharray="5 4" fill="none" marker-end="url(#mt)"/>')
t(cx + 50, 60, "vía corticoespinal", 14, fill=GRIS)
t(cx, cy + 112 * K + 24, "motoneurona α", ET + 1, "middle", 700, OSC)
t(cx, cy + 112 * K + 43, "en el asta ventral", 14, "middle", fill=GRIS)

# =============== B. Axón mielinizado =================
letra(318, 18, "B", "AXÓN MIELINIZADO")
ext1 = bez((262, 166), (290, 166), (305, 140), (335, 140)) + recta((335, 140), (600, 140))[1:] + bez((600, 140), (660, 140), (700, 180), (702, 322))[1:]
ext2 = bez((262, 188), (292, 190), (308, 168), (335, 168)) + recta((335, 168), (588, 168))[1:] + bez((588, 168), (628, 168), (644, 210), (646, 328))[1:]
a(f'<rect x="322" y="112" width="282" height="84" rx="42" fill="{PERI}" fill-opacity=".55" stroke="{MED}" stroke-width="1.4" stroke-dasharray="6 4"/>')
nodos1 = []
for (sx, sy), ext, wm, wa, col, guarda in ((S2, ext2, 14, 4, MED, False), (S1, ext1, 19, 6, OSC, True)):
    a(f'<path d="M{sx} {sy} L{ext[0][0]} {ext[0][1]}" stroke="{col}" stroke-width="{wa}" stroke-linecap="round"/>')
    Lt, seg, gap, s0 = largo(ext), 44, 8, 6
    while s0 + seg < Lt - 4:
        q = tramo(ext, s0, s0 + seg)
        if len(q) > 1:
            a(f'<path d="{P(q)}" stroke="{MIEL_B}" stroke-width="{wm+3}" fill="none" stroke-linecap="round"/>')
            a(f'<path d="{P(q)}" stroke="{MIEL}" stroke-width="{wm}" fill="none" stroke-linecap="round"/>')
            if guarda: nodos1.append(tramo(ext, s0 + seg + wm / 2 + 1, s0 + seg + wm / 2 + 3)[0])
        s0 += seg + gap + wm
    a(f'<path d="{P(ext)}" stroke="{col}" stroke-width="{wa}" fill="none" stroke-linecap="round"/>')
rectos = [n for n in nodos1 if abs(n[1] - 140) < 1 and 335 < n[0] < 600]
for (x0, _), (x1, _) in zip(rectos, rectos[1:]):
    a(f'<path d="M{x0+4:.1f} 122 Q{(x0+x1)/2:.1f} 88 {x1-4:.1f} 120" stroke="{CORAL}" stroke-width="2.4" fill="none" marker-end="url(#mo)"/>')
t((rectos[0][0] + rectos[-1][0]) / 2, 78, "conducción saltatoria", ET, "middle", 700, "#B34A33")
nx = rectos[-1][0]
lider(nx, 222, nx, 144); t(nx + 6, 238, "nodo de Ranvier", 14, "middle", fill=GRIS)
t(330, 222, "vaina de mielina", 14, fill=GRIS); lider(380, 209, 385, 172)
# potencial de acción
gx, gy, gw, gh = 770, 52, 200, 96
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
y70 = gy + gh - 10 - 15 / 120 * (gh - 16)
a(f'<path d="M{gx} {y70:.1f} L{gx+gw} {y70:.1f}" stroke="{GRIS}" stroke-width=".8" stroke-dasharray="3 3"/>')
t(gx - 6, y70 + 5, "−70", 13, "end", fill=GRIS); t(gx - 6, gy + 12, "+30 mV", 13, "end", fill=GRIS)
t(gx + gw, gy + gh + 19, "≈ 1–2 ms", 13, "end", fill=GRIS)
t(gx + gw / 2, gy - 12, "potencial de acción", ET, "middle", 700, "#B34A33")

# =============== C. Bíceps braquial y unidades motoras =================
letra(18, 282, "C", "BÍCEPS · UNIDADES MOTORAS")
X0, X1, YC = 150, 878, 410
def forma(x):
    u = (x - X0) / (X1 - X0)
    if u < .55: h = 12 + 70 * math.sin(math.pi / 2 * u / .55)
    else: h = 82 - 9 * ((u - .55) / .45) ** 2
    return YC + 6 * u, h
xs = [X0 + i * (X1 - X0) / 120 for i in range(121)]
top = [(x, forma(x)[0] - forma(x)[1]) for x in xs]
bot = [(x, forma(x)[0] + forma(x)[1]) for x in reversed(xs)]
a(f'<path d="M{X0+6} {YC-11} C110 {YC-8} 80 {YC-9} 30 {YC-9} L30 {YC+5} C80 {YC+5} 110 {YC+8} {X0+6} {YC+11} Z" fill="url(#gTen)" stroke="#A99B80" stroke-width="1.4"/>')
t(32, YC + 32, "tendón", 14, fill=GRIS)
a(f'<path d="{P(top + bot)} Z" fill="url(#gMus)" stroke="{MUS_OSC}" stroke-width="2"/>')
NF = 12
def fibra(k):
    return [(x, forma(x)[0] + forma(x)[1] * (-1 + 2 * k / NF) * .93) for x in xs[2:]]
for k in range(1, NF):
    a(f'<path d="{P(fibra(k))}" stroke="{MUS_LIN}" stroke-width="1.1" fill="none" opacity=".38"/>')
ecx, ecy, erx, ery = X1, forma(X1)[0], 30, forma(X1)[1]
a(f'<ellipse cx="{ecx}" cy="{ecy}" rx="{erx}" ry="{ery}" fill="url(#gCorte)" stroke="{MUS_OSC}" stroke-width="2"/>')
fasc = []
for _ in range(20000):
    r = random.uniform(5, 8)
    px, py = random.uniform(-1, 1), random.uniform(-1, 1)
    x, y = ecx + px * (erx - r), ecy + py * (ery - r)
    if ((x - ecx) / (erx - 2)) ** 2 + ((y - ecy) / (ery - 2)) ** 2 > (1 - r / erx) ** 2 * .98: continue
    if all(math.hypot(x - fx, y - fy) > r + fr + 1.5 for fx, fy, fr in fasc): fasc.append((x, y, r))
for x, y, r in fasc:
    a(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.1f}" fill="#EBA894" stroke="{MUS_LIN}" stroke-width="1"/>')
    for _ in range(int(r * 1.4)):
        q, s = random.uniform(0, 6.283), random.uniform(0, r - 2.5)
        a(f'<circle cx="{x+s*math.cos(q):.1f}" cy="{y+s*math.sin(q):.1f}" r="1" fill="#C66F5B"/>')
lider(ecx + 40, ecy - 48, ecx + 12, ecy - 40); t(ecx + 44, ecy - 43, "fascículos", 14, fill=GRIS)
lider(ecx + 40, ecy + 40, ecx + 16, ecy + 30); t(ecx + 44, ecy + 45, "fibras", 14, fill=GRIS)
UM = [(OSC, (702, 322), [(3, 640), (5, 690), (8, 612)]), (MED, (646, 328), [(4, 560), (7, 515), (9, 585)])]
for col, (bx, by), fibras in UM:
    for k, xe in fibras:
        a(f'<path d="{P(fibra(k))}" stroke="{col}" stroke-width="2.6" fill="none" opacity=".85"/>')
for col, (bx, by), fibras in UM:
    for k, xe in fibras:
        ye = forma(xe)[0] + forma(xe)[1] * (-1 + 2 * k / NF) * .93
        a(f'<path d="M{bx} {by} C{bx} {(by+ye)/2:.1f} {xe} {by+10:.1f} {xe} {ye-6:.1f}" stroke="{col}" stroke-width="3" fill="none"/>')
        a(f'<ellipse cx="{xe}" cy="{ye:.1f}" rx="8" ry="4.5" fill="{col}" stroke="#FFFFFF" stroke-width="1.2"/>')
a(f'<rect x="728" y="268" width="18" height="5" fill="{OSC}"/>'); t(752, 276, "UM 1", 15, w=700, fill=OSC)
a(f'<rect x="728" y="290" width="18" height="5" fill="{MED}"/>'); t(752, 298, "UM 2", 15, w=700, fill="#4A5DAF")
a(f'<ellipse cx="826" cy="281" rx="8" ry="4.5" fill="{OSC}" stroke="#fff"/>'); t(840, 287, "placa motora", 14, fill=GRIS)
t(X0, 520, "Una motoneurona y las fibras que inerva forman una unidad motora; la fuerza crece al reclutar más unidades.", 14.5, fill=GRIS)

# conectores de zoom (D desde una placa de UM 2, E desde el vientre)
pD = (515, forma(515)[0] + forma(515)[1] * (-1 + 2 * 7 / NF) * .93)
pE = (760, forma(760)[0] + 30)
a(f'<circle cx="{pD[0]}" cy="{pD[1]:.1f}" r="12" fill="none" stroke="{COB}" stroke-width="2"/>')
a(f'<circle cx="{pE[0]}" cy="{pE[1]:.1f}" r="12" fill="none" stroke="{COB}" stroke-width="2"/>')
for (px_, py_), L_ in ((pD, "D"), (pE, "E")):
    a(f'<circle cx="{px_+22:.1f}" cy="{py_+20:.1f}" r="11" fill="#FFFFFF" stroke="{COB}" stroke-width="1.6"/>')
    t(px_ + 22, py_ + 25.5, L_, 14, "middle", 700, COB)

# =============== D y E: acercamientos =================
letra(18, 546, "D", "UNIÓN NEUROMUSCULAR")
letra(346, 546, "E", "EXCITACIÓN–CONTRACCIÓN")
zr = 150
exec(open(AQUI / "_zoom_D.py", encoding="utf-8").read())
exec(open(AQUI / "_zoom_E.py", encoding="utf-8").read())
mem = lambda x: 838 + 0.0016 * (x - 185) ** 2
base = lambda x: mem(x) + 34
LD = [((248, 778), "vesícula sináptica con ACh"),
      ((285, mem(285) - 4), "canal de Ca²⁺ dependiente de voltaje"),
      ((205, mem(205) + 17), "ACh en la hendidura; la degrada la AChE"),
      ((265, base(265) - 2), "receptor nicotínico: entra Na⁺"),
      ((295, base(295) + 62), "pliegue de la unión con canales de Na⁺")]
LE = [((815, 742), "túbulo T"),
      ((806, 790), "DHPR y RyR1: liberan Ca²⁺ del retículo"),
      ((868, 842), "Ca²⁺ se une a la troponina"),
      ((846, 897), "actina y miosina: puentes cruzados"),
      ((Z2 := 914, 925), "disco Z: límite del sarcómero")]
yl0 = DCY + 150
for (L, T, x0, xm, lado) in ((LD, TD, 18, DCX + 150, 1), (LE, TE, 346, ECX + 150, 1)):
    for i, (p, txt) in enumerate(L):
        fx, fy = T(p)
        my = (DCY - 104) + i * 52
        a(f'<path d="M{xm-10:.1f} {my:.1f} L{fx:.1f} {fy:.1f}" stroke="{TINTA}" stroke-width="1.1" fill="none"/>')
        a(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="2.8" fill="{TINTA}"/>')
        num(xm, my, i + 1)
        num(x0 + 11, yl0 + i * 22 - 5, i + 1)
        t(x0 + 28, yl0 + i * 22, txt, 14.5)

# =============== F. Registro de superficie =================
letra(684, 546, "F", "REGISTRO sEMG")
fx0, fw, by = 684, 304, 610
capas = (("piel", 20, "#E8C9A8"), ("dermis", 20, "#F1DCC4"), ("grasa", 22, "#F6EBC4"), ("músculo", 36, None))
yy = by + 16
for nom, hh, col in capas:
    a(f'<rect x="{fx0}" y="{yy}" width="{fw}" height="{hh}" fill="{col or "url(#gMus)"}"/>')
    t(fx0 + fw - 6, yy + hh / 2 + 5, nom, 13, "end", fill=TINTA if col else "#FFFFFF")
    yy += hh
for k in range(3):
    a(f'<path d="M{fx0} {by+80+k*9} L{fx0+fw-70} {by+80+k*9}" stroke="{MUS_LIN}" stroke-width="1" opacity=".5"/>')
for ex, lab, col in ((fx0 + 50, "E1", "#9AA0B4"), (fx0 + 120, "E2", "#9AA0B4"), (fx0 + 220, "REF", "#C7CBD8")):
    a(f'<rect x="{ex-20}" y="{by+3}" width="40" height="13" rx="3" fill="{col}" stroke="{GRIS}"/>')
    a(f'<rect x="{ex-11}" y="{by+9}" width="22" height="7" fill="#DADDE7"/>')
    t(ex, by - 4, lab, 14, "middle", 700, OSC)
for sx in (fx0 + 70, fx0 + 100):
    a(f'<circle cx="{sx}" cy="{by+92}" r="4.5" fill="{OSC}"/>')
    for ex in (fx0 + 50, fx0 + 120):
        a(f'<path d="M{sx} {by+88} Q{(sx+ex)/2} {by+60} {ex} {by+18}" stroke="{COB}" stroke-width="1" stroke-dasharray="3 3" fill="none"/>')
t(fx0 + 85, by + 140, "bipolar, 20 mm entre E1 y E2", 13.5, "middle", fill=GRIS)
def traza(x0, y0, w, amp, seed, n=60, ruido=False):
    rnd = random.Random(seed); pts = []
    for i in range(n + 1):
        u = i / n
        v = amp * rnd.gauss(0, 1) * (0.55 + 0.6 * u) if ruido else \
            amp * (math.exp(-((u - .45) / .06) ** 2) - .8 * math.exp(-((u - .55) / .06) ** 2) + .25 * math.exp(-((u - .66) / .07) ** 2))
        pts.append((x0 + u * w, y0 - v))
    return P(pts)
ty = by + 168
a(f'<path d="{traza(fx0, ty, 110, 20, 1)}" stroke="{OSC}" stroke-width="2.2" fill="none"/>'); t(fx0 + 118, ty + 5, "PAUM 1", 14, w=700, fill=OSC)
a(f'<path d="{traza(fx0, ty+40, 110, 14, 2)}" stroke="{MED}" stroke-width="2.2" fill="none"/>'); t(fx0 + 118, ty + 45, "PAUM 2", 14, w=700, fill="#4A5DAF")
t(fx0 + 232, ty + 36, "Σ", 40, "middle", 300, TINTA)
a(f'<path d="M{fx0+258} {ty+22} L{fx0+290} {ty+22}" stroke="{TINTA}" stroke-width="1.4" marker-end="url(#mt)"/>')
a(f'<path d="{traza(fx0, ty+92, fw, 12, 5, n=200, ruido=True)}" stroke="{COB}" stroke-width="1.2" fill="none"/>')
env = [(fx0 + u * fw, ty + 92 - 12 * 1.25 * (0.55 + 0.6 * u)) for u in [i / 40 for i in range(41)]]
a(f'<path d="{P(env)}" stroke="{CORAL}" stroke-width="3" fill="none"/>')
t(fx0, ty + 126, "sEMG = suma de PAUM; envolvente en coral", 14, "start", 700, TINTA)
t(fx0, ty + 145, "con la fatiga, la envolvente aumenta", 14, "start", fill=GRIS)
a('</svg>')
OUT.write_text("\n".join(o), encoding="utf-8")
print(len(o), "elementos")
