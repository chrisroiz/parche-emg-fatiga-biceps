# =============== D. Unión neuromuscular (zoom) =================
zx, zy, zr = 185, 835, 150
a(f'<g transform="translate({DX} {DY}) scale({SC})">')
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
a("</g>")
