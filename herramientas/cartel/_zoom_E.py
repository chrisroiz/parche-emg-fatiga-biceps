# =============== E. Acoplamiento excitación–contracción (zoom) =================
zx, zy = 815, 835
a(f'<g transform="translate({EX} {EY}) scale({SC})">')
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
a("</g>")
