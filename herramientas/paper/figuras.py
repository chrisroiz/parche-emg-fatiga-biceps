"""Figuras del paper y del cartel con una paleta común."""
import json
import math
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon
import numpy as np
import pandas as pd
from scipy import stats

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "software"))
import analizar_envolvente as A  # noqa: E402

SP = Path(__file__).resolve().parent
F = RAIZ / "docs" / "figuras"
DATOS = RAIZ / "datos" / "simulador"
NAVY, AZUL, CIAN, CORAL, AMBAR, VERDE, GRIS = ("#0B2545", "#1D6FB8", "#00A6C8", "#E4572E",
                                               "#F2A541", "#2A9D8F", "#6B7A89")
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.edgecolor": NAVY, "axes.labelcolor": NAVY,
                     "xtick.color": NAVY, "ytick.color": NAVY})
res = {}


def estilo(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    ax.tick_params(labelsize=9)


def guardar(fig, nombre):
    fig.savefig(F / nombre, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def marca_sim(fig):
    fig.text(0.995, 0.995, "DATOS DE SIMULADOR", ha="right", va="top", fontsize=8, color=CORAL,
             fontweight="bold")


# ---------------------------------------------------------------- 1. bloques
fig, ax = plt.subplots(figsize=(11, 2.5))
ax.axis("off")
bloques = [("Cuerpo humano", "Bíceps braquial\nPAUM · contracción\nisométrica", CORAL),
           ("Sensor", "Electrodos Ag/AgCl\n(SENIAM, 20 mm)\nmódulo EMG ±9 V", AMBAR),
           ("Acondicionamiento", "R1 100 kΩ · R2/R3 10 kΩ\npolarización ≈1.57 V\nADC 12 bits", CIAN),
           ("Microcontrolador", "ESP32-WROOM-32\n1 kHz → bloques 10 ms\ncola FreeRTOS", AZUL),
           ("Actuador / Alerta", "OLED: REPOSO / ACTIVO\napp: control de calidad\nLED (fase final)", NAVY)]
w, g = 0.178, 0.027
for i, (t, s, c) in enumerate(bloques):
    x = i * (w + g)
    ax.add_patch(FancyBboxPatch((x, 0.1), w, 0.8, boxstyle="round,pad=0.01,rounding_size=0.025", fc=c, ec="none"))
    ax.text(x + w / 2, 0.7, t, ha="center", va="center", fontsize=10, fontweight="bold", color="white")
    ax.text(x + w / 2, 0.36, s, ha="center", va="center", fontsize=8, color="white", linespacing=1.3)
    if i < len(bloques) - 1:
        ax.annotate("", xy=(x + w + g, 0.5), xytext=(x + w, 0.5),
                    arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.8, mutation_scale=15))
ax.set_xlim(-0.01, 1.01)
ax.set_ylim(0, 1)
guardar(fig, "bloques.png")

# ---------------------------------------------------------------- 2. diagrama de flujo
fig, ax = plt.subplots(figsize=(8.6, 9.6))
ax.axis("off")
ax.set_xlim(0, 10)
ax.set_ylim(0, 13)


def nodo(x, y, texto, color, forma="caja", w=3.9, h=0.85):
    if forma == "rombo":
        ax.add_patch(Polygon([(x, y + h / 2 + 0.15), (x + w / 2, y), (x, y - h / 2 - 0.15), (x - w / 2, y)],
                             closed=True, fc="white", ec=color, lw=1.8))
        ax.text(x, y, texto, ha="center", va="center", fontsize=8.6, color=NAVY)
    else:
        estilo_caja = "round,pad=0.02,rounding_size=0.35" if forma == "inicio" else "round,pad=0.02,rounding_size=0.08"
        ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle=estilo_caja, fc=color, ec="none"))
        ax.text(x, y, texto, ha="center", va="center", fontsize=8.6, color="white", linespacing=1.25)


def flecha(a, b, texto=None, lado="right"):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.3, mutation_scale=11))
    if texto:
        ax.text((a[0] + b[0]) / 2 + (0.12 if lado == "right" else -0.12), (a[1] + b[1]) / 2, texto,
                fontsize=8, color=GRIS, ha="left" if lado == "right" else "right", va="center")


ax.text(2.5, 12.75, "Firmware ESP32 (v4)", ha="center", fontsize=11, fontweight="bold", color=AZUL)
ax.text(7.6, 12.75, "Computadora (Python)", ha="center", fontsize=11, fontweight="bold", color=VERDE)
L = [(12.0, "Inicio: ADC 12 bits · OLED · cola", "inicio", NAVY),
     (10.85, "Calibrar 4 s en reposo\nbasal, ruido, umbral = 3·DE → #CAL", "caja", AMBAR),
     (9.7, "Tarea núcleo 0: leer ADC cada 1 ms", "caja", AZUL),
     (8.4, "¿10 lecturas?", "rombo", AZUL),
     (7.1, "Bloque: seq++, t_ms, promedio\n→ cola FreeRTOS", "caja", AZUL),
     (5.95, "emg = |adc − basal|\nenviar  D,seq,t_ms,adc,emg", "caja", CIAN),
     (4.65, "¿envolvente > umbral?", "rombo", CORAL),
     (3.4, "OLED: ACTIVO / REPOSO\n(20 cuadros/s)", "caja", CORAL),
     (2.15, "¿botón BOOT o comando «c»?", "rombo", AMBAR)]
for y, t, f, c in L:
    nodo(2.5, y, t, c, f)
for (y1, *_), (y2, *_) in zip(L[:-1], L[1:]):
    flecha((2.5, y1 - 0.5), (2.5, y2 + 0.5))
ax.annotate("", xy=(0.45, 9.7), xytext=(0.55, 8.4), arrowprops=dict(arrowstyle="-", color=NAVY, lw=1.3))
ax.plot([0.55, 0.3, 0.3], [8.4, 8.4, 9.7], color=NAVY, lw=1.3)
ax.annotate("", xy=(0.55, 9.7), xytext=(0.3, 9.7), arrowprops=dict(arrowstyle="-|>", color=NAVY, lw=1.3))
ax.text(0.2, 9.05, "no", fontsize=8, color=GRIS, ha="right")
ax.plot([0.55, 0.15, 0.15], [2.15, 2.15, 10.85], color=AMBAR, lw=1.3)
ax.annotate("", xy=(0.55, 10.85), xytext=(0.15, 10.85), arrowprops=dict(arrowstyle="-|>", color=AMBAR, lw=1.3))
ax.text(0.25, 1.75, "sí", fontsize=8, color=GRIS)
ax.plot([4.45, 4.8, 4.8], [2.15, 2.15, 5.95], color=NAVY, lw=1.0, ls=":")
ax.text(4.9, 4.0, "no: siguiente\nbloque", fontsize=7.5, color=GRIS)
R = [(12.0, "App: recibir líneas (hilo aparte)\nfiltrar D, / #", "inicio", VERDE),
     (10.85, "Detectar huecos en seq\ngráfica 10 s en vivo", "caja", VERDE),
     (9.7, "Eventos I / F → muestra más\ncercana (reloj de la placa)", "caja", VERDE),
     (8.4, "¿Detener o paro\nautomático?", "rombo", VERDE),
     (7.1, "Control de calidad\nOK · REVISAR · INCOMPLETO", "caja", AMBAR),
     (5.95, "CSV por ensayo + bitácora", "caja", NAVY),
     (4.65, "Análisis: envolvente 1 s,\npaso 0.5 s, % del basal", "caja", AZUL),
     (3.4, "Pendiente (regresión),\nSpearman, final vs inicial", "caja", AZUL),
     (2.15, "Grupo: Shapiro-Wilk, Wilcoxon,\nIC 95 %, tamaño de efecto", "caja", NAVY)]
for y, t, f, c in R:
    nodo(7.6, y, t, c, f, w=4.2)
for (y1, *_), (y2, *_) in zip(R[:-1], R[1:]):
    flecha((7.6, y1 - 0.5), (7.6, y2 + 0.5))
ax.annotate("", xy=(5.5, 12.0), xytext=(4.45, 5.95), arrowprops=dict(arrowstyle="-|>", color=CIAN, lw=1.8,
                                                                    connectionstyle="arc3,rad=-0.25"))
ax.text(5.15, 9.4, "USB\n115200\nbaud", fontsize=8, color=CIAN, ha="center", fontweight="bold")
guardar(fig, "flujo.png")

# ---------------------------------------------------------------- 3. pruebas de banco A–E (reales)
banco = pd.DataFrame({"prueba": list("ABCDE"),
                      "cond": ["Sin cables", "Cables libres", "Laptop\ncon cargador", "Powerbank\ncon cargador",
                               "Powerbank\nsin cargador"],
                      "media": [1815.24, 1815.99, 2272.13, 2139.18, 1816.04],
                      "de": [6.80, 6.66, 77.53, 177.33, 5.99]})
fig, ax = plt.subplots(figsize=(6.4, 3.4))
col = [VERDE, VERDE, CORAL, CORAL, AZUL]
b = ax.bar(banco.prueba + "\n" + banco.cond, banco.de, color=col)
for r, v in zip(b, banco.de):
    ax.text(r.get_x() + r.get_width() / 2, v * 1.15, f"{v:.1f}", ha="center", fontsize=9, color=NAVY, fontweight="bold")
ax.set_yscale("log")
ax.set_ylim(3, 400)
ax.set_ylabel("DE del ADC en reposo (cuentas, escala log)", fontsize=9)
ax.tick_params(axis="x", labelsize=8)
estilo(ax)
guardar(fig, "banco.png")

# ---------------------------------------------------------------- 4. tiempos de respuesta (diseño)
etapas = [("Lectura del ADC (periodo)", 1, AZUL), ("Cierre de bloque (10 lecturas)", 10, AZUL),
          ("Envío de una línea D a 115200 baud", 2.6, CIAN), ("Refresco de la OLED", 50, CORAL),
          ("Lectura de la cola en la app", 50, VERDE), ("Refresco de la gráfica en la app", 100, VERDE),
          ("Ubicación de un evento I/F (medido*)", 30, AMBAR)]
fig, ax = plt.subplots(figsize=(6.6, 3.2))
y = np.arange(len(etapas))[::-1]
ax.barh(y, [e[1] for e in etapas], color=[e[2] for e in etapas], height=0.62)
for yi, (n, v, _) in zip(y, etapas):
    ax.text(v + 1.5, yi, f"{v:g} ms", va="center", fontsize=9, color=NAVY, fontweight="bold")
ax.set_yticks(y, [e[0] for e in etapas], fontsize=8.5)
ax.set_xlim(0, 120)
ax.set_xlabel("Tiempo (ms)", fontsize=9)
estilo(ax)
guardar(fig, "tiempos.png")
linea_ms = 30 * 10 / 115200 * 1000
res["linea_ms"] = linea_ms

# ---------------------------------------------------------------- 5. v3 vs v4: respuesta del promedio por bloques
f = np.linspace(0.1, 500, 5000)
H = lambda N: np.abs(np.sin(np.pi * f * N / 1000) / (N * np.sin(np.pi * f / 1000)))
fig, ax = plt.subplots(figsize=(6.4, 3.3))
ax.plot(f, 20 * np.log10(np.maximum(H(50), 1e-4)), color=GRIS, lw=1, label="v3: bloque de 50 lecturas (50 ms)")
ax.plot(f, 20 * np.log10(np.maximum(H(10), 1e-4)), color=AZUL, lw=1.6, label="v4: bloque de 10 lecturas (10 ms)")
ax.axvline(60, color=CORAL, ls="--", lw=1)
ax.text(63, -8, "60 Hz", color=CORAL, fontsize=9)
ax.set_xlim(0, 250)
ax.set_ylim(-60, 3)
ax.set_xlabel("Frecuencia (Hz)", fontsize=9)
ax.set_ylabel("Ganancia (dB)", fontsize=9)
ax.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.2), ncol=2)
estilo(ax)
guardar(fig, "respuesta_bloques.png")
res["H60_N10"] = abs(math.sin(math.pi * 0.6) / (10 * math.sin(math.pi * 0.06)))

# ---------------------------------------------------------------- 6. MAV vs RMS y precisión del algoritmo (simulados)
programado = {"S01": .0024, "S02": .0032, "S03": .0045, "S04": .0048, "S05": .0026, "S08": .0060, "S09": .0123}


def pendiente(t, adc, ti, tf, metodo, V):
    A.VENTANA_S, A.PASO_S = V, V / 2
    s = adc - np.median(adc[t < ti])
    x = np.abs(s) if metodo == "MAV" else s ** 2
    ini, env = A.calcular_envolvente(t, x, ti, tf)
    if metodo == "RMS":
        env = np.sqrt(env)
    rel = ini - ti
    usar = (rel >= 2 - 1e-6) & ~np.isnan(env)
    basal = (rel >= 2 - 1e-6) & (rel + V <= 7 + 1e-6)
    pct = 100 * env / np.nanmean(env[basal])
    return stats.linregress(rel[usar] + V / 2, pct[usar]).slope


filas = []
for s in programado:
    ruta = next((DATOS / s).glob(f"{s}_E01_contraccion_*.csv"))
    df = pd.read_csv(ruta, comment="#")
    t, adc = df.t_s.to_numpy(), df.adc.to_numpy(float)
    ti = df.loc[df.evento == "inicio_contraccion", "t_s"].item()
    tf = df.loc[df.evento == "fin_contraccion", "t_s"].item()
    fila = {"sujeto": s, "programada": 100 * programado[s]}
    for V in (0.5, 1.0, 2.0):
        for m in ("MAV", "RMS"):
            fila[f"{m}_{V}"] = pendiente(t, adc, ti, tf, m, V)
    filas.append(fila)
A.VENTANA_S, A.PASO_S = 1.0, 0.5
tab = pd.DataFrame(filas)
tab.to_csv(SP / "comparativo.csv", index=False)
err = tab["MAV_1.0"] - tab["programada"]
res.update(mae=float(err.abs().mean()), sesgo=float(err.mean()), mediana_abs=float(err.abs().median()),
           r_prog=float(stats.pearsonr(tab["programada"], tab["MAV_1.0"]).statistic),
           r_mav_rms=float(stats.pearsonr(tab["MAV_1.0"], tab["RMS_1.0"]).statistic),
           rho_mav_rms=float(stats.spearmanr(tab["MAV_1.0"], tab["RMS_1.0"]).statistic),
           dif_rms=float((tab["RMS_1.0"] - tab["MAV_1.0"]).mean()),
           dif_rms_de=float((tab["RMS_1.0"] - tab["MAV_1.0"]).std(ddof=1)))
for V in (0.5, 1.0, 2.0):
    for m in ("MAV", "RMS"):
        c = tab[f"{m}_{V}"]
        res[f"{m}_{V}"] = dict(media=float(c.mean()), de=float(c.std(ddof=1)),
                               p=float(stats.wilcoxon(c, method="exact").pvalue))

fig, ax = plt.subplots(figsize=(3.9, 3.6))
lim = [0, 1.4]
ax.plot(lim, lim, ls="--", color=GRIS, lw=0.9)
ax.scatter(tab.programada, tab["MAV_1.0"], color=AZUL, s=36, zorder=3)
for _, r in tab.iterrows():
    ax.text(r.programada + 0.03, r["MAV_1.0"] - 0.02, r.sujeto, fontsize=7.5, color=GRIS)
ax.set_xlim(lim)
ax.set_ylim(lim)
ax.set_xlabel("Pendiente programada (%/s)", fontsize=9)
ax.set_ylabel("Pendiente medida (%/s)", fontsize=9)
estilo(ax)
marca_sim(fig)
guardar(fig, "precision.png")

fig, ax = plt.subplots(figsize=(3.9, 3.6))
ax.plot([0, 1.25], [0, 1.25], ls="--", color=GRIS, lw=0.9)
ax.scatter(tab["MAV_1.0"], tab["RMS_1.0"], color=CIAN, s=36, zorder=3)
for _, r in tab.iterrows():
    ax.text(r["MAV_1.0"] + 0.03, r["RMS_1.0"] - 0.02, r.sujeto, fontsize=7.5, color=GRIS)
ax.set_xlabel("Pendiente con media rectificada (%/s)", fontsize=9)
ax.set_ylabel("Pendiente con RMS (%/s)", fontsize=9)
estilo(ax)
marca_sim(fig)
guardar(fig, "mav_vs_rms.png")

json.dump(res, open(SP / "resultados.json", "w"), indent=1)
print(json.dumps(res, indent=1))
print(tab.round(3).to_string())
