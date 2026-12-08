# Herramientas para generar documentos

Estos scripts generan las figuras, el paper y el cartel a partir del código y de los datos del repositorio. Todas las rutas son relativas al repositorio.

> Las fotos del prototipo (`foto_prototipo.jpg` y `foto_brazo_c.jpg`) no están en el repositorio. Para regenerar el paper o el cartel, cópialas en `docs/figuras/` (paper) y en `herramientas/cartel/img/` (cartel).

## Paper (`paper/`)

| Archivo | Qué hace |
|---|---|
| `figuras.py` | Genera las figuras del paper en `docs/figuras/` y los archivos intermedios `resultados.json` y `comparativo.csv`. |
| `esquema.py` | Dibuja el esquema eléctrico con schemdraw y lo guarda en `hardware/`. |
| `generar_paper.py` | Arma el Word del paper (python-docx) en `docs/paper/`. |
| `por_sujeto.csv`, `resultados.json`, `comparativo.csv` | Resultados intermedios que usa el paper. |

```bash
pip install python-docx schemdraw
python herramientas/paper/figuras.py
python herramientas/paper/generar_paper.py
soffice --headless --convert-to pdf --outdir docs/paper docs/paper/Paper_Sistema_EMG_fatiga_biceps_v2.docx
```

## Cartel de 90 × 120 cm (`cartel/`)

| Archivo | Qué hace |
|---|---|
| `fig_fisio.py` | Figura 1: vía neuromuscular, de la motoneurona al electrodo (usa `_zoom_D.py` y `_zoom_E.py` para los acercamientos). |
| `fig_arquitectura.py` | Figura 2: arquitectura con una ilustración por componente (el brazo y los electrodos están en `_brazo.py`). |
| `fig_flujo.py` | Figura 5: diagrama de flujo del firmware y de la app. |
| `fig_cambios.py` | Esquema de los cambios de la sEMG con la fatiga. |
| `graficas.py` | Gráficas de banco y de la envolvente. |
| `cartel.html` | Maqueta del cartel; `armar.sh` incrusta los SVG e imprime el PDF con Google Chrome. |
| `protoboard_fuente.html` | Fuente de la ilustración en protoboard. |
| `img/logo_*.png`, `img/qr_*.png` | Logotipos institucionales y códigos QR de las referencias y del repositorio. |

```bash
cd herramientas/cartel
python3 fig_fisio.py && python3 fig_arquitectura.py && python3 fig_flujo.py && python3 fig_cambios.py && python3 graficas.py
./armar.sh            # genera cartel.pdf
```

La maqueta usa las fuentes Helvetica Neue y Avenir Next Condensed (incluidas en macOS).

### Versión editable en PowerPoint (`cartel/pptx/`)

`docs/cartel/Cartel_Parche_EMG_90x120cm.pptx` es una diapositiva de 90 × 120 cm con textos, listas y tablas editables. Las figuras van como SVG: en PowerPoint, clic derecho → *Convertir en forma* para editar sus partes. Para regenerarla desde la maqueta HTML (requiere python-pptx, Pillow y fontTools):

```bash
cd herramientas/cartel && mkdir -p pptx/salida
python3 pptx/preparar.py . pptx/medir.js          # crea medir_pptx.html
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless=new --window-size=3402,4536 \
  --virtual-time-budget=8000 --dump-dom "file://$PWD/medir_pptx.html" > pptx/salida/dom.html
python3 -c "import re,html,json;d=open('pptx/salida/dom.html').read();open('pptx/salida/medidas.json','w').write(html.unescape(re.search(r'<pre id=\"medidas\"[^>]*>(.*?)</pre>',d,re.S).group(1)))"
python3 pptx/png_y_fondo.py pptx/salida/medidas.json img pptx/salida
python3 pptx/generar_pptx.py pptx/salida/medidas.json img pptx/salida pptx/salida/fondo.png cartel.pptx
```

`generar_pptx.py` mide cada párrafo con las fuentes del sistema; si PowerPoint necesitaría una línea más (no divide palabras con guion), reduce un poco el espaciado entre letras.
