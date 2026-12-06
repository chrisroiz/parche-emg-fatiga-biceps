// Se inyecta en cartel_final.html: mide cada bloque en mm y lo escribe como JSON en <pre id="medidas">.
(function () {
  const MM = 96 / 25.4;
  const R = e => { const r = e.getBoundingClientRect(); return [r.left / MM, r.top / MM, r.width / MM, r.height / MM]; };
  const px2pt = v => parseFloat(v) * 0.75;
  const col = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(s => parseFloat(s));
    if (p.length === 4 && p[3] === 0) return null; return '#' + p.slice(0, 3).map(v => Math.round(v).toString(16).padStart(2, '0')).join('').toUpperCase(); };
  const estilo = e => { const s = getComputedStyle(e); return {
    fam: s.fontFamily, w: parseInt(s.fontWeight), it: s.fontStyle === 'italic', size: px2pt(s.fontSize), color: col(s.color),
    ls: s.letterSpacing === 'normal' ? 0 : px2pt(s.letterSpacing), caps: s.textTransform === 'uppercase',
    va: s.verticalAlign }; };
  // runs de texto conservando estilos
  function runs(el, skip) {
    const out = [];
    (function rec(n) {
      for (const c of n.childNodes) {
        if (c.nodeType === 3) { const t = c.textContent.replace(/\s+/g, ' '); if (t) out.push(Object.assign({ t }, estilo(n))); }
        else if (c.nodeType === 1 && !(skip && c.matches(skip))) {
          if (getComputedStyle(c).display === 'none') continue;
          if (c.tagName === 'BR') { out.push({ t: '\n' }); continue; }
          rec(c);
        }
      }
    })(el);
    // recorta espacios en extremos
    if (out.length) { out[0].t = out[0].t.replace(/^ /, ''); out[out.length - 1].t = out[out.length - 1].t.replace(/ $/, ''); }
    return out.filter(r => r.t);
  }
  function bloque(el, extra) {
    const s = getComputedStyle(el);
    const pad = ['Left', 'Top', 'Right', 'Bottom'].map(k => parseFloat(s['padding' + k]) / MM + parseFloat(s['border' + k + 'Width']) / MM);
    return Object.assign({ rect: R(el), pad, align: s.textAlign, lh: s.lineHeight === 'normal' ? null : px2pt(s.lineHeight),
      base: estilo(el), runs: runs(el, extra && extra.skip) }, extra || {});
  }
  const out = { cajas: [], textos: [], listas: [], tablas: [], imagenes: [], svgs: [], reglas: [] };
  // cajas decorativas: todo elemento con fondo o borde
  for (const el of document.querySelectorAll('.cartel *')) {
    if (el.closest('svg') || el.tagName === 'svg' || el.closest('table')) continue;
    const s = getComputedStyle(el); const bg = col(s.backgroundColor);
    const bw = parseFloat(s.borderTopWidth); const bl = parseFloat(s.borderLeftWidth);
    const tieneBorde = bw > 0 && s.borderTopStyle !== 'none';
    const soloIzq = !tieneBorde && bl > 0 && s.borderLeftStyle !== 'none';
    if (el.tagName === 'IMG') continue;
    if (!bg && !tieneBorde && !soloIzq) continue;
    // reglas solo arriba (autores, footer)
    const top = tieneBorde && parseFloat(s.borderBottomWidth) === 0 && parseFloat(s.borderLeftWidth) === 0;
    out.cajas.push({ cls: el.className, tag: el.tagName, rect: R(el), bg, radio: parseFloat(s.borderTopLeftRadius) / MM,
      borde: tieneBorde && !top ? { w: bw * 0.75, c: col(s.borderTopColor) } : null,
      lineaSup: top ? { w: bw * 0.75, c: col(s.borderTopColor) } : null,
      lineaIzq: soloIzq ? { w: bl / MM, c: col(s.borderLeftColor) } : null,
      conTexto: !!el.matches('.pildora, .eq, .insignia .pil, p.banda-peri') });
  }
  // reglas con pseudo-elementos
  for (const el of document.querySelectorAll('.regla')) out.reglas.push(R(el));
  // textos simples
  const simples = '.kicker span, h1, .titulo2, .sub > span:last-child, .insignia .pil, .insignia .fecha span, .autores span, h2, .eng, p, figcaption, .eq, .pildora, .cifra b, .cifra span, footer span';
  for (const el of document.querySelectorAll(simples)) {
    if (el.closest('svg') || el.closest('table') || el.matches('figcaption *, p *, h2 *')) continue;
    if (el.matches('.cifra *') && false) continue;
    out.textos.push(bloque(el, { cls: el.className, tag: el.tagName, gap: el.tagName === 'H2' }));
  }
  // listas
  for (const el of document.querySelectorAll('ul.lista, ol.concl, ol.refs')) {
    const s = getComputedStyle(el);
    out.listas.push({ cls: el.className, rect: R(el), cols: parseInt(s.columnCount) || 1, colgap: parseFloat(s.columnGap) / MM || 0,
      items: [...el.children].map(li => bloque(li, { ml: parseFloat(getComputedStyle(li).paddingLeft) / MM, mb: parseFloat(getComputedStyle(li).marginBottom) * 0.75 })) });
  }
  // tablas
  for (const t of document.querySelectorAll('table.datos')) {
    const cap = t.querySelector('caption');
    const filas = [...t.querySelectorAll('tr')].map(tr => ({ rect: R(tr), celdas: [...tr.children].map(td => bloque(td, { v: td.classList.contains('v') })) }));
    // el rect de la tabla incluye el caption; se toma desde la primera fila
    out.tablas.push({ rect: R(t), cap: cap ? bloque(cap) : null, filas });
  }
  for (const im of document.querySelectorAll('img')) out.imagenes.push({ src: im.getAttribute('src'), rect: R(im), foto: im.classList.contains('foto') });
  for (const sv of document.querySelectorAll('svg.fig')) out.svgs.push({ id: sv.getAttribute('data-n'), rect: R(sv) });
  const ch = document.querySelector('.chev'); if (ch) out.chev = R(ch);
  return out;
})
