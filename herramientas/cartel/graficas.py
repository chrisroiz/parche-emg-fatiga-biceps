"""Gráficas del cartel v3 en la paleta azul cobalto / crema."""
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
sys.path.insert(0, "/Volumes/Chris's/INBI/Proyecto_Final_aco/adquisicion_EMG")
import analizar_envolvente as A  # noqa: E402

OUT = Path(__file__).parent / "img"
COB, OSC, MED, CLA, CORAL, TINTA, GRIS = "#2B3F98", "#172468", "#6F84D0", "#C9D3EE", "#E1735A", "#1B2340", "#6A6F86"
plt.rcParams.update({"svg.fonttype": "none", "font.family": "Helvetica Neue", "font.size": 11,
                     "axes.edgecolor": OSC, "axes.labelcolor": OSC, "xtick.color": OSC, "ytick.color": OSC,
                     "axes.facecolor": "none", "figure.facecolor": "none", "savefig.transparent": True})

def ejes(ax):
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)

# ---- pruebas de banco A–E
cond = ["A\nsin cables", "B\ncables libres", "C\nlaptop con\ncargador", "D\npowerbank con\ncargador", "E\nsolo\nbaterías"]
de = [6.80, 6.66, 77.53, 177.33, 5.99]
fig, ax = plt.subplots(figsize=(6.2, 3.5))
col = [MED, MED, CORAL, CORAL, COB]
b = ax.bar(cond, de, color=col, width=0.62)
for r, v in zip(b, de):
    ax.text(r.get_x() + r.get_width() / 2, v * 1.13, f"{v:.1f}", ha="center", fontsize=12, color=OSC, fontweight="bold")
ax.set_yscale("log"); ax.set_ylim(3, 400)
ax.set_ylabel("DE del ADC en reposo\n(cuentas, escala log)")
ax.tick_params(axis="x", labelsize=10, length=0)
ejes(ax)
fig.savefig(OUT / "banco.svg", bbox_inches="tight"); plt.close(fig)

# ---- envolvente de una señal de tendencia conocida
d = Path("/Volumes/Chris's/INBI/Registros_EMG_PRUEBAS_SIMULADOR/S09")
ruta = next(d.glob("S09_E01_*.csv"))
a = A.analizar_archivo(ruta, ruta.name, "S09", "E01", "OK")
c, r = a.curvas, a.resultados
fig, ax = plt.subplots(figsize=(6.4, 3.5))
ax.axvspan(A.TRANSITORIO_S, A.TRANSITORIO_S + A.BASAL_S, color=CLA, lw=0)
ax.axvspan(c["dur_contr"] - A.FINAL_S, c["dur_contr"], color="#F5D3C9", lw=0)
ax.axhline(100, color=GRIS, lw=0.7, ls=":")
tr = c["transitorio"]
ax.plot(c["tc"][tr], c["env_pct"][tr], "o", color=GRIS, ms=3.5, mfc="white")
ax.plot(c["tc"][c["usar"]], c["env_pct"][c["usar"]], "o-", color=COB, ms=3, lw=1)
x = np.array([c["tc"][c["usar"]].min(), c["tc"][c["usar"]].max()])
ax.plot(x, r["intercepto_pct"] + r["pendiente_pct_s"] * x, "--", color=CORAL, lw=2)
ytop = ax.get_ylim()[1]
ax.text(A.TRANSITORIO_S + A.BASAL_S / 2, ytop, "BASAL", ha="center", va="top", fontsize=10, color=OSC, fontweight="bold")
ax.text(c["dur_contr"] - A.FINAL_S / 2, ytop, "FINAL", ha="center", va="top", fontsize=10, color="#9C3B26", fontweight="bold")
ax.text(0.63 * c["dur_contr"], ax.get_ylim()[0] + 0.04 * (ytop - ax.get_ylim()[0]), f"pendiente {r['pendiente_pct_s']:+.2f} %/s · R² = {r['r2']:.2f}",
        ha="center", va="bottom", fontsize=11, color="#9C3B26", fontweight="bold")
ax.set_xlim(0, c["dur_contr"])
ax.set_xlabel("Tiempo desde el inicio de la contracción (s)")
ax.set_ylabel("Envolvente (% del basal)")
ejes(ax)
fig.savefig(OUT / "envolvente.svg", bbox_inches="tight"); plt.close(fig)
print(r["pendiente_pct_s"], r["r2"])
