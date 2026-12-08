"""Convierte el cartel HTML (medido en Chrome) en una diapositiva editable de PowerPoint de 90 x 120 cm.

Uso: python generar_pptx.py medidas.json carpeta_img carpeta_png fondo.png salida.pptx
- Textos, listas y tablas quedan como objetos nativos editables.
- Las figuras van como SVG (con PNG de respaldo): en PowerPoint se pueden convertir en forma.
"""
import json, sys, copy
from pathlib import Path
from lxml import etree
from pptx import Presentation
from pptx.util import Emu, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.opc.constants import RELATIONSHIP_TYPE as RT

medidas, IMG, PNG, FONDO, SALIDA = sys.argv[1:6]
from fontTools.ttLib import TTCollection
_CARAS = {}
for _f in ("/System/Library/Fonts/HelveticaNeue.ttc", "/System/Library/Fonts/Avenir Next Condensed.ttc"):
    for _t in TTCollection(_f).fonts:
        _n = _t["name"]
        _CARAS[(_n.getDebugName(1), _n.getDebugName(2))] = (_t.getBestCmap(), _t["hmtx"].metrics, _t["head"].unitsPerEm)


def _cara(st):
    nombre, negrita = fuente(st["fam"], st["w"])
    sub = ("Bold " if negrita else "") + ("Italic" if st.get("it") else "")
    sub = sub.strip() or ("Italic" if st.get("it") else "Regular")
    return _CARAS.get((nombre, sub)) or _CARAS.get((nombre, "Regular"))


def lineas(runs, ancho_mm, spc_extra=0.0):
    """Cuenta líneas con corte voraz en espacios, como PowerPoint (sin guiones)."""
    palabras, act = [], 0.0
    for r in runs:
        if r["t"] == "\n": continue
        cmap, met, upm = _cara(r)
        tam = round(r["size"] * 2) / 2
        for ch in (r["t"].upper() if r.get("caps") else r["t"]):
            g = cmap.get(ord(ch)); adv = met[g][0] if g in met else upm / 2
            w = (adv * tam / upm + (r.get("ls") or 0) + spc_extra) / 72 * 25.4
            if ch == " ":
                palabras.append((act, w)); act = 0.0
            else:
                act += w
    palabras.append((act, 0))
    n, x = 1, 0.0
    for (w, esp) in palabras:
        if x > 0 and x + w > ancho_mm: n += 1; x = 0.0
        x += w + esp
    return n

J = json.load(open(medidas, encoding="utf-8"))
IMG, PNG = Path(IMG), Path(PNG)
MM = 36000
E = lambda mm: Emu(round(mm * MM))
COB = "2B3F98"

prs = Presentation()
prs.slide_width, prs.slide_height = E(900), E(1200)
slide = prs.slides.add_slide(prs.slide_layouts[6])

# ---------- fondo con cuadrícula (no seleccionable) ----------
_, rid = slide.part.get_or_add_image_part(FONDO)
bg = etree.SubElement(slide._element.find(qn("p:cSld")), qn("p:bg"))
slide._element.find(qn("p:cSld")).insert(0, bg)
bg.append(etree.fromstring(
    f'<p:bgPr xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    f'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
    f'<a:blipFill dpi="0" rotWithShape="1"><a:blip r:embed="{rid}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'
    f'<a:effectLst/></p:bgPr>'))


def fuente(fam, w):
    if "Avenir" in fam:
        if w >= 800: return "Avenir Next Condensed Heavy", False
        if w >= 700: return "Avenir Next Condensed", True
        if w >= 600: return "Avenir Next Condensed Demi Bold", False
        return "Avenir Next Condensed", False
    return "Helvetica Neue", w >= 600


def estilo_run(r, st):
    nombre, negrita = fuente(st["fam"], st["w"])
    f = r.font
    f.name = nombre; f.bold = negrita; f.italic = bool(st.get("it"))
    f.size = Pt(round(st["size"] * 2) / 2)
    if st.get("color"): f.color.rgb = RGBColor.from_string(st["color"][1:])
    rPr = r._r.get_or_add_rPr()
    for tag in ("a:cs",):
        el = etree.SubElement(rPr, qn(tag)); el.set("typeface", nombre)
    if st.get("ls"): rPr.set("spc", str(round(st["ls"] * 100)))
    if st.get("caps"): rPr.set("cap", "all")
    if st.get("va") == "sub": rPr.set("baseline", "-25000")
    if st.get("va") == "super": rPr.set("baseline", "30000")


ALINEA = {"left": PP_ALIGN.LEFT, "start": PP_ALIGN.LEFT, "justify": PP_ALIGN.JUSTIFY,
          "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT, "end": PP_ALIGN.RIGHT}


def marco(tf, pad=(0, 0, 0, 0), envolver=True, ancla=MSO_ANCHOR.TOP):
    tf.word_wrap = envolver
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left, tf.margin_top, tf.margin_right, tf.margin_bottom = (E(p) for p in pad)
    tf.vertical_anchor = ancla


def llenar(par, runs, base, lh, prefijo=None):
    if lh: par.line_spacing = Pt(lh)
    if prefijo:
        r = par.add_run(); r.text = prefijo[0]; estilo_run(r, prefijo[1])
    for rr in runs:
        if rr["t"] == "\n":
            continue
        r = par.add_run(); r.text = rr["t"]; estilo_run(r, rr)
    if not par.runs:  # párrafo vacío: conservar tamaño
        par.font.size = Pt(base["size"])


def parrafos(tf, b, prefijo=None):
    """Escribe un bloque (posibles saltos de línea) en el text frame."""
    grupos, act = [], []
    for rr in b["runs"]:
        if rr["t"] == "\n": grupos.append(act); act = []
        else: act.append(rr)
    grupos.append(act)
    for i, g in enumerate(grupos):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = ALINEA.get(b["align"], PP_ALIGN.LEFT)
        llenar(p, g, b["base"], b["lh"], prefijo if i == 0 else None)


def sin_linea(sh): sh.line.fill.background()


def forma(rect, bg=None, radio=0, borde=None, nombre=None, prst=None):
    x, y, w, h = rect
    tipo = prst or (MSO_SHAPE.ROUNDED_RECTANGLE if radio > 0.05 else MSO_SHAPE.RECTANGLE)
    sh = slide.shapes.add_shape(tipo, E(x), E(y), E(w), E(h))
    if radio > 0.05 and tipo in (MSO_SHAPE.ROUNDED_RECTANGLE, MSO_SHAPE.ROUND_2_SAME_RECTANGLE):
        sh.adjustments[0] = min(0.5, radio / min(w, h))
    if bg: sh.fill.solid(); sh.fill.fore_color.rgb = RGBColor.from_string(bg[1:])
    else: sh.fill.background()
    if borde:
        sh.line.color.rgb = RGBColor.from_string(borde["c"][1:]); sh.line.width = Pt(borde["w"])
    else: sin_linea(sh)
    sh.shadow.inherit = False
    if nombre: sh.name = nombre
    return sh


def mismo(a, b): return all(abs(p - q) < 0.05 for p, q in zip(a, b))


# ---------- 1. cajas decorativas ----------
cajas_texto = []
for c in J["cajas"]:
    if c["conTexto"]:
        cajas_texto.append(c); continue
    x, y, w, h = c["rect"]
    nombre = "Caja " + (c["cls"] or c["tag"].lower())
    if c["bg"] or c["borde"]:
        r = c["rect"]
        if c["borde"]:  # el borde CSS va por dentro; PowerPoint lo centra en el contorno
            d = c["borde"]["w"] / 72 * 25.4 / 2
            r = [x + d, y + d, w - 2 * d, h - 2 * d]
        forma(r, c["bg"], c["radio"], c["borde"], nombre)
    for lado, l in c.get("lados", {}).items():
        g = l["w"]
        rr = {"Top": [x, y, w, g], "Bottom": [x, y + h - g, w, g], "Left": [x, y, g, h], "Right": [x + w - g, y, g, h]}[lado]
        forma(rr, l["c"], nombre=f"Línea ({lado.lower()}) " + (c["cls"] or c["tag"].lower()))

# remates de las reglas de sección (pseudo-elementos ::before y ::after)
for (x, y, w, h) in J["reglas"]:
    forma([x, y - 0.9, 22, 2.3], "#" + COB, nombre="Regla (remate)")
    forma([x + w - 2.3, y - 0.9, 2.3, 2.3], "#" + COB, nombre="Regla (punto)", prst=MSO_SHAPE.OVAL)

# chevrones del subtítulo
for ch in J.get("chevs", []):
    x0, y0, wch, h = ch["rect"]
    for i in range(4):
        s = (wch - 3 * 1.2) / 4 / 10
        bx = x0 + i * (10 * s + 1.2); by = y0 + (h - 12 * s) / 2
        xs_ = (1.5, 7.5, 1.5) if not ch["der"] else (8.5, 2.5, 8.5)
        pts = [(bx + xs_[0] * s, by + 1 * s), (bx + xs_[1] * s, by + 6 * s), (bx + xs_[2] * s, by + 11 * s)]
        fb = slide.shapes.build_freeform(E(pts[0][0]), E(pts[0][1]), scale=1.0)
        fb.add_line_segments([(E(px), E(py)) for px, py in pts[1:]], close=False)
        sh = fb.convert_to_shape(); sh.fill.background()
        sh.line.color.rgb = RGBColor.from_string(COB); sh.line.width = Pt(1.6 * s / 25.4 * 72)
        sh.shadow.inherit = False; sh.name = "Chevrón"

# ---------- 2. imágenes y figuras ----------
for im in J["imagenes"]:
    x, y, w, h = im["rect"]
    pic = slide.shapes.add_picture(str(IMG / Path(im["src"]).name), E(x), E(y), E(w), E(h))
    pic.name = "Foto " + Path(im["src"]).stem
    if im["foto"]:
        pic.auto_shape_type = MSO_SHAPE.ROUNDED_RECTANGLE
        prst = pic._element.spPr.find(qn("a:prstGeom"))
        av = prst.find(qn("a:avLst"))
        if av is None: av = etree.SubElement(prst, qn("a:avLst"))
        gd = etree.SubElement(av, qn("a:gd")); gd.set("name", "adj"); gd.set("fmla", f"val {round(2 / min(w, h) * 100000)}")
        pic.line.color.rgb = RGBColor.from_string(COB); pic.line.width = Pt(0.6 / 25.4 * 72)

SVG_EXT = "{96DAC541-7B7A-43D3-8B79-37D633B846F1}"
for i, s in enumerate(J["svgs"], 1):
    x, y, w, h = s["rect"]; n = s["id"]
    pic = slide.shapes.add_picture(str(PNG / (n[:-4] + ".png")), E(x), E(y), E(w), E(h))
    pic.name = "Figura " + n[:-4]
    part = Part(PackURI(f"/ppt/media/figura_{n[:-4]}.svg"), "image/svg+xml", slide.part.package,
                (IMG / n).read_bytes())
    rid = slide.part.relate_to(part, RT.IMAGE)
    blip = pic._element.find(".//" + qn("a:blip"))
    ext = etree.SubElement(etree.SubElement(blip, qn("a:extLst")), qn("a:ext")); ext.set("uri", SVG_EXT)
    sb = etree.SubElement(ext, "{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip",
                          nsmap={"asvg": "http://schemas.microsoft.com/office/drawing/2016/SVG/main"})
    sb.set(qn("r:embed"), rid)

# ---------- 3. tablas ----------
def borde_celda(tc, arriba, abajo):
    tcPr = tc.get_or_add_tcPr()
    for ch in list(tcPr): tcPr.remove(ch)
    def ln(tag, w=None, c=None):
        el = etree.SubElement(tcPr, qn(tag))
        if w is None:
            el.set("w", "0"); etree.SubElement(el, qn("a:noFill"))
        else:
            el.set("w", str(round(w * MM))); sf = etree.SubElement(el, qn("a:solidFill"))
            etree.SubElement(sf, qn("a:srgbClr")).set("val", c)
    ln("a:lnL"); ln("a:lnR")
    ln("a:lnT", *arriba) if arriba else ln("a:lnT")
    ln("a:lnB", *abajo) if abajo else ln("a:lnB")
    etree.SubElement(tcPr, qn("a:noFill"))

for t in J["tablas"]:
    if t["cap"]:
        c = t["cap"]; x, y, w, h = c["rect"]
        tb = slide.shapes.add_textbox(E(x), E(y), E(w + 2), E(h)); tb.name = "Título de tabla"
        marco(tb.text_frame, envolver=False); parrafos(tb.text_frame, c)
    filas = t["filas"]
    x0, y0 = filas[0]["celdas"][0]["rect"][:2]
    anchos = [c["rect"][2] for c in filas[0]["celdas"]]
    alto = sum(f["rect"][3] for f in filas)
    gt = slide.shapes.add_table(len(filas), len(anchos), E(x0), E(y0), E(sum(anchos)), E(alto))
    gt.name = "Tabla " + (t["cap"]["runs"][0]["t"] if t["cap"] else "")
    tbl = gt.table
    tblPr = tbl._tbl.tblPr
    for a in ("firstRow", "bandRow"): tblPr.set(a, "0")
    sid = tblPr.find(qn("a:tableStyleId"))
    if sid is not None: sid.text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"  # "Sin estilo, sin cuadrícula"
    else: etree.SubElement(tblPr, qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
    for j, a in enumerate(anchos): tbl.columns[j].width = E(a)
    for i, f in enumerate(filas):
        tbl.rows[i].height = E(f["rect"][3])
        for j, c in enumerate(f["celdas"]):
            cell = tbl.cell(i, j)
            pl, pt_, pr, pb = c["pad"]
            cell.margin_left, cell.margin_top, cell.margin_right, cell.margin_bottom = E(pl), E(pt_), E(pr), E(pb)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            parrafos(tf, c)
            grueso = (0.7, COB); fino = (0.3, "C9D3EE")
            borde_celda(cell._tc, grueso if i == 0 else None, grueso if i == len(filas) - 1 else fino)

# ---------- 4. listas ----------
for L in J["listas"]:
    x, y, w, h = L["rect"]
    if L["cls"] == "concl" and L["cols"] == 1:
        for k, li in enumerate(L["items"]):
            lx, ly, lw, lh_ = li["rect"]
            tb = slide.shapes.add_textbox(E(lx), E(ly - 2), E(lw + 1.5), E(lh_ + 4)); tb.name = f"Conclusión {k+1:02d}"
            tf = tb.text_frame; marco(tf)
            p = tf.paragraphs[0]; p.line_spacing = Pt(44 * 1.0)
            r = p.add_run(); r.text = f"{k+1:02d}"; estilo_run(r, {"fam": "Avenir Next Condensed", "w": 800, "size": 44, "color": "#E1735A"})
            p2 = tf.add_paragraph(); p2.space_before = Pt(2)
            llenar(p2, li["runs"], li["base"], li["lh"])
        continue
    tb = slide.shapes.add_textbox(E(x), E(y), E(w + 1.5), E(h + 2))
    tb.name = {"lista": "Lista", "concl": "Conclusiones", "refs": "Referencias"}.get(L["cls"], "Lista")
    tf = tb.text_frame; marco(tf)
    if L["cols"] > 1:
        bp = tf._txBody.bodyPr; bp.set("numCol", str(L["cols"])); bp.set("spcCol", str(round(L["colgap"] * MM)))
    for k, li in enumerate(L["items"]):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = ALINEA.get(li["align"], PP_ALIGN.LEFT)
        pPr = p._p.get_or_add_pPr()
        sangria = li["ml"] if L["cls"] != "refs" else li["rect"][0] - x
        pPr.set("marL", str(round(sangria * MM))); pPr.set("indent", str(-round(sangria * MM)))
        if L["cls"] == "lista":
            etree.SubElement(pPr, qn("a:buClr")).append(etree.fromstring(f'<a:srgbClr xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" val="{COB}"/>'))
            etree.SubElement(pPr, qn("a:buSzPct")).set("val", "80000")
            etree.SubElement(pPr, qn("a:buFont")).set("typeface", "Arial")
            etree.SubElement(pPr, qn("a:buChar")).set("char", "●")
            prefijo = None
        elif L["cls"] == "refs":
            etree.SubElement(pPr, qn("a:buFont")).set("typeface", "+mj-lt")
            etree.SubElement(pPr, qn("a:buAutoNum")).set("type", "arabicPeriod")
            prefijo = None
        else:
            num = {"fam": "Avenir Next Condensed", "w": 800, "size": 19, "color": "#E1735A"}
            prefijo = (f"{k + 1:02d}\t", num)
        if li.get("mb"): p.space_after = Pt(li["mb"])
        llenar(p, li["runs"], li["base"], li["lh"], prefijo)

# ---------- 5. textos ----------
for b in J["textos"]:
    x, y, w, h = b["rect"]
    caja = next((c for c in cajas_texto if mismo(c["rect"], b["rect"])), None)
    lh = b["lh"] or b["base"]["size"] * 1.2
    una_linea = h - b["pad"][1] - b["pad"][3] < lh / 72 * 25.4 * 1.5
    if b.get("gap") and len(b["runs"]) > 1:
        b["runs"][0] = dict(b["runs"][0], t=b["runs"][0]["t"] + " ")
    if caja:
        prst = MSO_SHAPE.ROUND_2_SAME_RECTANGLE if "pil" == b["cls"] else None
        r = caja["radio"] if prst is None else 3.2
        sh = forma(b["rect"], caja["bg"], r, None, "Píldora " + b["runs"][0]["t"][:30], prst=prst)
        tf = sh.text_frame
        marco(tf, b["pad"], envolver=not una_linea, ancla=MSO_ANCHOR.MIDDLE)
        parrafos(tf, b)
        continue
    extra = 0 if una_linea else 1.2
    if lh < b["base"]["size"]:  # interlineado menor que la letra (título): PowerPoint lo sube
        y += (b["base"]["size"] - lh) / 72 * 25.4
    if not una_linea:
        objetivo = round((h - b["pad"][1] - b["pad"][3]) / (lh / 72 * 25.4))
        util = w + extra - b["pad"][0] - b["pad"][2] - 0.3
        spc = 0.0
        while lineas(b["runs"], util, spc) > objetivo and spc > -0.8:
            spc -= 0.1
        if spc:
            print("  condensado", round(spc, 1), "pt:", b["runs"][0]["t"][:40])
            for rr in b["runs"]: rr["ls"] = (rr.get("ls") or 0) + spc
    if b["align"] in ("right", "end"): x -= extra
    elif b["align"] == "center": x -= extra / 2
    tb = slide.shapes.add_textbox(E(x), E(y), E(w + extra), E(h))
    tb.name = ("Título " if b["tag"] in ("H1", "H2") else "Texto ") + b["runs"][0]["t"][:30]
    marco(tb.text_frame, b["pad"], envolver=not una_linea)
    parrafos(tb.text_frame, b)

prs.save(SALIDA)
print("guardado", SALIDA, len(slide.shapes), "objetos")
