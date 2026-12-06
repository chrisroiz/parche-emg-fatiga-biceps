#!/usr/bin/env python3
"""
Revisa un registro grabado con grabar_emg.py.

    python ver_registro.py datos/S01/S01_cvm_r1_i1.csv

Muestra: señal cruda con las fases, señal rectificada con su envolvente RMS (100 ms)
y el espectro de potencia (Welch). Imprime la RMS en reposo y en contracción.
"""
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy import signal

if len(sys.argv) < 2:
    sys.exit("Uso: python ver_registro.py ruta/al/archivo.csv")

df = pd.read_csv(sys.argv[1])
t, x = df.t_s.to_numpy(), df.valor.to_numpy().astype(float)
fs = (len(t) - 1) / (t[-1] - t[0])
x = x - np.median(x)                                   # quita el nivel de reposo del ADC
b, a = signal.butter(4, [20, min(450, 0.45 * fs)], btype="bandpass", fs=fs)
xf = signal.filtfilt(b, a, x)                           # banda típica del EMG de superficie
n = max(1, int(0.1 * fs))
rms = np.sqrt(np.convolve(xf ** 2, np.ones(n) / n, mode="same"))

fig, axs = plt.subplots(3, 1, figsize=(11, 8))
axs[0].plot(t, x, lw=0.5, color="black"); axs[0].set_ylabel("ADC (centrado)")
axs[1].plot(t, np.abs(xf), lw=0.4, color="0.6", label="rectificada (20-450 Hz)")
axs[1].plot(t, rms, lw=1.5, color="tab:blue", label="RMS 100 ms"); axs[1].legend(loc="upper right")
for ax in axs[:2]:
    c = df.fase.eq("contraccion").to_numpy()
    ax.fill_between(t, 0, 1, where=c, transform=ax.get_xaxis_transform(), color="tab:orange", alpha=0.15)
axs[1].set_xlabel("Tiempo (s)")
f, P = signal.welch(xf, fs=fs, nperseg=min(len(xf), int(fs)))
axs[2].semilogy(f, P, color="black"); axs[2].set_xlabel("Frecuencia (Hz)"); axs[2].set_ylabel("PSD")
fig.suptitle(f"{sys.argv[1]}  ·  fs ≈ {fs:.0f} Hz  ·  naranja = contracción")
fig.tight_layout()
for fase, g in df.groupby("fase"):
    i = g.index.to_numpy()
    print(f"{fase:12s} RMS = {np.sqrt(np.mean(xf[i] ** 2)):.2f} (unidades ADC)  ·  {len(i) / fs:.1f} s")
plt.show()
