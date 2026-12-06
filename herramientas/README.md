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
| `fig_fisio.py` | Figura 1: vía neuromuscular, de la motoneurona al electrodo. |
| `fig_arquitectura.py` | Figura 2: arquitectura en capas isométricas. |
| `fig_flujo.py` | Figura 5: diagrama de flujo del firmware y de la app. |
| `fig_cambios.py` | Esquema de los cambios de la sEMG con la fatiga. |
| `graficas.py` | Gráficas de banco y de la envolvente. |
| `cartel.html` | Maqueta del cartel; `armar.sh` incrusta los SVG e imprime el PDF con Google Chrome. |
| `protoboard_fuente.html` | Fuente de la ilustración en protoboard. |

```bash
cd herramientas/cartel
python3 fig_fisio.py && python3 fig_arquitectura.py && python3 fig_flujo.py && python3 fig_cambios.py && python3 graficas.py
./armar.sh            # genera cartel.pdf
```

La maqueta usa las fuentes Helvetica Neue y Avenir Next Condensed (incluidas en macOS).
