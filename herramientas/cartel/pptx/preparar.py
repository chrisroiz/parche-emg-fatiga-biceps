import re, sys
from pathlib import Path
B = Path(sys.argv[1]); h = (B/"cartel.html").read_text(encoding="utf-8")
def svg(n):
    s = (B/"img"/n).read_text(encoding="utf-8")
    s = re.sub(r'<\?xml[^>]*\?>', '', s); s = re.sub(r'<!DOCTYPE[^>]*>', '', s).strip()
    return re.sub(r'^<svg ', f'<svg class="fig" data-n="{n}" ', s, count=1)
chev = '<svg viewBox="0 0 10 12"><path d="M1.5 1 L7.5 6 L1.5 11" fill="none" stroke="#2B3F98" stroke-width="1.6"/></svg>' * 4
for k, n in (("FISIO","fisio.svg"),("ARQ","arquitectura.svg"),("FLUJO","flujo.svg"),("PROTOBOARD","protoboard.svg"),
             ("BANCO","banco.svg"),("ENV","envolvente.svg"),("CAMBIOS","cambios.svg")):
    h = h.replace(f"<!--{k}-->", svg(n))
h = h.replace("<!--CHEV-->", chev)
h = re.sub(r"<script>.*?</script>", "", h, flags=re.S)
js = Path(sys.argv[2]).read_text(encoding="utf-8")
h = h.replace("</body>", f'<pre id="medidas" style="display:none"></pre><script>document.fonts.ready.then(()=>{{const f={js};document.getElementById("medidas").textContent=JSON.stringify(f());document.title="LISTO";}});</script></body>')
(B/"medir_pptx.html").write_text(h, encoding="utf-8")
