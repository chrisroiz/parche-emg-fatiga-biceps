# 1. Bíceps braquial: brazo flexionado con electrodos y cables
cx = 150
capa(cx, 22, "CUERPO HUMANO")
PIEL, PIEL_L = "#B07A5C", "#9A6448"
SIL = ("M40 90 C66 72 96 50 138 54 C176 58 192 86 198 112 C204 96 210 72 216 58 "
       "C206 40 214 20 236 18 C258 16 268 32 262 48 C258 56 252 60 250 62 "
       "C248 100 240 140 226 168 C218 184 198 190 184 186 C140 182 90 176 56 168 "
       "C36 162 28 140 30 118 C31 104 34 94 40 88 Z")
a(f'<path d="{SIL}" fill="#F7E1D2"/>')
# huesos: húmero, radio y cúbito
for d, wd in (("M54 130 L194 160", 13), ("M204 168 L232 66", 7), ("M214 172 L242 70", 7)):
    a(f'<path d="{d}" stroke="#C8B996" stroke-width="{wd+3}" stroke-linecap="round" fill="none"/>')
    a(f'<path d="{d}" stroke="#F1E9D6" stroke-width="{wd}" stroke-linecap="round" fill="none"/>')
# deltoides y tríceps
a(f'<path d="M32 122 C36 98 52 86 74 92 C66 110 58 130 46 152 C38 146 32 136 32 122 Z" fill="#E3A08B" opacity=".75" stroke="#B5644F" stroke-width="1"/>')
a(f'<path d="M58 152 C100 172 158 176 204 170 C176 160 112 150 58 152 Z" fill="#E3A08B" opacity=".75" stroke="#B5644F" stroke-width="1"/>')
# bíceps con sus tendones
a(f'<path d="M62 104 C88 60 160 52 190 98 C182 118 132 124 62 112 Z" fill="url(#gBic)" stroke="#8E3B2C" stroke-width="1.6"/>')
a(f'<path d="M188 104 C196 116 204 130 210 144 L216 142 C210 126 202 112 192 98 Z" fill="#F2E4D0" stroke="#B5A07E" stroke-width="1"/>')
a(f'<path d="M62 104 C56 100 50 98 44 99 L44 104 C50 104 56 106 62 110 Z" fill="#F2E4D0" stroke="#B5A07E" stroke-width="1"/>')
for k in range(5):
    a(f'<path d="M{70+k*2} {106-k*1.5} C{98} {80-k*5} {150} {72-k*5} {184-k*2} {100-k*.5}" stroke="#8E3B2C" stroke-width=".9" fill="none" opacity=".45"/>')
a(f'<ellipse cx="124" cy="70" rx="28" ry="5" fill="#FFFFFF" opacity=".3"/>')
# piel (contorno), pliegue del codo y puño
a(f'<path d="{SIL}" fill="none" stroke="{PIEL}" stroke-width="2.2"/>')
a(f'<path d="M198 112 C204 124 208 134 212 146" stroke="{PIEL}" stroke-width="1.4" fill="none"/>')
for yy in (28, 38, 48):
    a(f'<path d="M238 {yy} C246 {yy-3} 256 {yy-2} 262 {yy+2}" stroke="{PIEL_L}" stroke-width="1.3" fill="none" opacity=".8"/>')
a(f'<path d="M214 52 C222 46 232 45 242 49" stroke="{PIEL_L}" stroke-width="1.5" fill="none"/>')
t(84, 144, "húmero", 12, "middle", 400, "#8C7A55")
# electrodos sobre el vientre (E1, E2) y referencia sobre el codo
def electrodo_mini(x, y, col):
    a(f'<circle cx="{x}" cy="{y}" r="10" fill="#FFFFFF" stroke="#8A90A4" stroke-width="1.2"/>')
    a(f'<circle cx="{x}" cy="{y}" r="6" fill="#DCE2F2"/>')
    a(f'<rect x="{x-4.5}" y="{y-6}" width="9" height="9" rx="2.5" fill="{col}" stroke="#2A2A2A" stroke-width=".6"/>')
for (x, y, col, d) in ((116, 76, "#D8322B", "M116 70 C130 40 192 44 224 80 C242 96 262 104 292 112"),
                       (144, 73, "#2E9A52", "M144 67 C164 50 204 60 228 90 C246 106 266 110 292 115"),
                       (212, 176, "#2A2A2A", "M212 170 C230 152 250 132 268 124 C278 120 286 119 292 118")):
    a(f'<path d="{d}" stroke="#1E1E1E" stroke-width="4.6" fill="none" stroke-linecap="round"/>')
    a(f'<path d="{d}" stroke="{col}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    electrodo_mini(x, y, col)
a(f'<rect x="288" y="106" width="16" height="17" rx="4" fill="#2A2F3D"/>')
nombre(cx, 218, "Bíceps braquial", ["contracción isométrica"])

# 2. Electrodos Ag/AgCl con broches y cables
cx = 455
capa(cx, 22, "SENSOR")
EY = 96
for ex, lab, col in ((402, "E1", "#D8322B"), (458, "E2", "#2E9A52"), (522, "REF", "#2A2A2A")):
    a(f'<circle cx="{ex+2}" cy="{EY+3}" r="25" fill="#000" opacity=".08"/>')
    a(f'<circle cx="{ex}" cy="{EY}" r="25" fill="#FFFFFF" stroke="#9AA0B4" stroke-width="1.6"/>')
    a(f'<circle cx="{ex}" cy="{EY}" r="20" fill="none" stroke="#C5CAD8" stroke-width="1" stroke-dasharray="2 2.5"/>')
    a(f'<circle cx="{ex}" cy="{EY}" r="13" fill="url(#gGel)" stroke="#9AA0B4" stroke-width="1"/>')
    a(f'<circle cx="{ex}" cy="{EY}" r="6.5" fill="url(#gMet)" stroke="#6E7385" stroke-width="1.1"/>')
    a(f'<circle cx="{ex-2}" cy="{EY-2}" r="2" fill="#FFFFFF" opacity=".9"/>')
    t(ex, EY - 34, lab, 16, "middle", 700, OSC)
# cables desde cada broche hasta el divisor y la clavija
cables = {402: ("#D8322B", "M402 112 C402 140 430 150 470 158"), 458: ("#2E9A52", "M458 112 C458 136 466 148 472 158"),
          522: ("#2A2A2A", "M522 112 C522 140 500 152 476 159")}
for ex, (col, d) in cables.items():
    a(f'<path d="{d}" stroke="#1E1E1E" stroke-width="4.6" fill="none" stroke-linecap="round"/>')
    a(f'<path d="{d}" stroke="{col}" stroke-width="3" fill="none" stroke-linecap="round"/>')
    a(f'<rect x="{ex-7}" y="{EY+4}" width="14" height="12" rx="3.5" fill="{col}" stroke="#1E1E1E" stroke-width=".8"/>')
a(f'<rect x="462" y="152" width="22" height="14" rx="4" fill="#2A2F3D"/>')
a(f'<path d="M484 159 C510 159 524 160 546 160" stroke="#1E1E1E" stroke-width="5" fill="none"/>')
a(f'<rect x="546" y="154" width="16" height="12" rx="2" fill="#2A2F3D"/><path d="M562 160 L578 160" stroke="#B9BECB" stroke-width="4.5"/><path d="M566 157 L566 163 M571 157 L571 163" stroke="#6E7385" stroke-width="1"/>')
nombre(cx, 218, "Electrodos Ag/AgCl", ["E1–E2 a 20 mm · REF en el codo"])
