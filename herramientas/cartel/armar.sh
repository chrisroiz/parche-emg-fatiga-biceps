#!/bin/bash
cd "$(dirname "$0")"
python3 - <<'PY'
import re
h = open("cartel.html", encoding="utf-8").read()
def svg(n, cls="fig"):
    s = open("img/" + n, encoding="utf-8").read()
    s = re.sub(r'<\?xml[^>]*\?>', '', s); s = re.sub(r'<!DOCTYPE[^>]*>', '', s)
    s = s.strip()
    return re.sub(r'^<svg ', f'<svg class="{cls}" ', s, count=1)
chev = '<svg viewBox="0 0 10 12"><path d="M1.5 1 L7.5 6 L1.5 11" fill="none" stroke="#2B3F98" stroke-width="1.6"/></svg>' * 4
for k, n in (("FISIO", "fisio.svg"), ("ARQ", "arquitectura.svg"), ("FLUJO", "flujo.svg"), ("PROTOBOARD", "protoboard.svg"),
             ("BANCO", "banco.svg"), ("ENV", "envolvente.svg"), ("CAMBIOS", "cambios.svg")):
    h = h.replace(f"<!--{k}-->", svg(n))
h = h.replace("<!--CHEV-->", chev)
open("cartel_final.html", "w", encoding="utf-8").write(h)
PY
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --no-pdf-header-footer --print-to-pdf=cartel.pdf "file://$PWD/cartel_final.html" 2>/dev/null
python3 -c "
import pypdfium2 as p
d=p.PdfDocument('cartel.pdf'); print('páginas',len(d))
d[0].render(scale=0.32).to_pil().save('prev.png')"
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --disable-gpu --window-size=3402,4536 --virtual-time-budget=8000 --dump-dom "file://$PWD/cartel_final.html" 2>/dev/null | grep -o "<title>[^<]*"
