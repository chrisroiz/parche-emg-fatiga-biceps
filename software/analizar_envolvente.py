#!/usr/bin/env python3
"""
Análisis de la envolvente EMG – fatiga neuromuscular del bíceps braquial
Proyecto: "Parche inteligente EMG para el monitoreo de la fatiga neuromuscular
en el bíceps braquial" (Ingeniería Biomédica, UdeG CUTlajo).

Lee los registros de tipo 'contraccion' con estado OK en la bitácora de
~/Desktop/Registros_EMG/ (generados por app_registro_emg.py) y aplica el
protocolo:

  1. Validación de cada archivo: monotonía de t_s, huecos de seq, frecuencia.
  2. Nivel de reposo = mediana de adc antes de inicio_contraccion (mín. 2 s).
     Señal = |adc - nivel de reposo|.
  3. Envolvente = media de la señal en ventanas de 1 s con paso de 0.5 s
     (traslape 50 %), solo entre inicio_contraccion y fin_contraccion.
  4. Segmentos: se excluyen los primeros 2 s (transitorio); basal = 5 s
     siguientes; final = últimos 5 s. Contracciones < 12 s se excluyen.
  5. Normalización: % del basal (basal = 100 %).
  6. Por participante: regresión lineal, Spearman, envolvente inicial y final.
  7. Grupo: descriptivos, Shapiro-Wilk, Wilcoxon, t pareada (si procede),
     tamaños de efecto, IC 95 % de la pendiente, Spearman envolvente-Borg.

Uso:
    python analizar_envolvente.py
    python analizar_envolvente.py --incluir-revisar
    python analizar_envolvente.py --carpeta-datos ~/Desktop/Registros_EMG_PRUEBAS_SIMULADOR
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")  # solo archivos PNG, sin ventanas
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

# ============================================================================
# Configuración del protocolo
# ============================================================================
VERSION = "1.0"
CARPETA_ESTUDIO = Path.home() / "Desktop" / "Registros_EMG"
CARPETA_SIMULADOR = Path.home() / "Desktop" / "Registros_EMG_PRUEBAS_SIMULADOR"
NOMBRE_BITACORA = "bitacora_registros.csv"

ALFA = 0.05
FS_ESPERADA_HZ = 100.0
TOLERANCIA_FS_PCT = 2.0         # aviso si la frecuencia efectiva se aleja más que esto
MAX_PERDIDAS_PCT = 1.0
REPOSO_MIN_S = 2.0
VENTANA_S = 1.0
PASO_S = 0.5
MIN_FRACCION_VENTANA = 0.5      # una ventana con menos de 50 % de muestras se descarta
TRANSITORIO_S = 2.0
BASAL_S = 5.0
FINAL_S = 5.0
CONTRACCION_MIN_S = TRANSITORIO_S + BASAL_S + FINAL_S     # 12 s
N_MIN_WILCOXON = 6              # con n < 6, Wilcoxon bilateral no puede dar p < 0.05

COLUMNAS = ("t_s", "seq", "t_esp_ms", "adc", "emg", "evento")
EVENTO_INICIO = "inicio_contraccion"
EVENTO_FIN = "fin_contraccion"
EPS = 1e-6

ETIQUETA_SIM = "DATOS DE SIMULADOR"
SUFIJO_SIM = "_DATOS_DE_SIMULADOR"
DPI = 300
AZUL = "#1f4e9c"
AZUL_CLARO = "#cfdaee"
GRIS = "#6b6b6b"
GRIS_CLARO = "#dddddd"


# ============================================================================
# Utilidades
# ============================================================================
def a_numero(valor: object) -> float:
    """Texto -> número (acepta coma decimal). NaN si está vacío o no es número."""
    try:
        return float(str(valor).strip().replace(",", "."))
    except ValueError:
        return math.nan


def num_ensayo(ensayo: str) -> int:
    m = re.search(r"\d+", str(ensayo))
    return int(m.group()) if m else 10**6


def fmt(x: float, dec: int = 2) -> str:
    return "—" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{dec}f}"


def fmt_p(p: float) -> str:
    if p is None or math.isnan(p):
        return "—"
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def leer_metadatos(ruta: Path) -> dict[str, str]:
    """Encabezado '# clave: valor' de un CSV de registro."""
    datos = {}
    with open(ruta, encoding="utf-8") as f:
        for linea in f:
            if not linea.startswith("#"):
                break
            contenido = linea[1:].strip()
            if ": " in contenido:
                clave, valor = contenido.split(": ", 1)
                datos[clave.strip()] = valor.strip()
            elif contenido.endswith(":"):
                datos[contenido[:-1].strip()] = ""
    return datos


# ============================================================================
# 1–6. Análisis de un registro
# ============================================================================
@dataclass
class Analisis:
    """Resultado del análisis de un archivo (válido o excluido)."""
    archivo: str
    sujeto: str
    ensayo: str
    estado_bitacora: str
    meta: dict = field(default_factory=dict)
    validacion: dict = field(default_factory=dict)
    valido: bool = False
    motivo_exclusion: str = ""
    advertencias: list[str] = field(default_factory=list)
    resultados: dict = field(default_factory=dict)
    curvas: dict = field(default_factory=dict)

    def excluir(self, motivo: str) -> Analisis:
        self.valido, self.motivo_exclusion = False, motivo
        return self


def validar_senal(t: np.ndarray, seq: np.ndarray) -> dict:
    """Paso 1: monotonía de t_s, huecos de seq y frecuencia efectiva."""
    saltos = np.diff(seq)
    perdidas = int(np.sum(saltos[saltos > 1] - 1))
    duracion = float(t[-1] - t[0])
    return {
        "n_muestras": int(len(t)),
        "t_monotono": bool(np.all(np.diff(t) > 0)),
        "seq_retrocede": bool(np.any(saltos <= 0)),
        "muestras_perdidas": perdidas,
        "perdidas_pct": 100 * perdidas / (len(t) + perdidas),
        "duracion_s": duracion,
        "frecuencia_hz": (len(t) - 1) / duracion if duracion > 0 else math.nan,
    }


def calcular_envolvente(t: np.ndarray, senal: np.ndarray, t_ini: float, t_fin: float):
    """Paso 3: media de la señal en ventanas [s, s + 1 s) con paso de 0.5 s,
    completamente dentro de [t_ini, t_fin]. Devuelve inicio de cada ventana y media."""
    n_ventanas = int(math.floor((t_fin - t_ini - VENTANA_S) / PASO_S + EPS)) + 1
    inicios = t_ini + PASO_S * np.arange(max(n_ventanas, 0))
    acumulada = np.concatenate(([0.0], np.cumsum(senal)))
    i0 = np.searchsorted(t, inicios - EPS, side="left")
    i1 = np.searchsorted(t, inicios + VENTANA_S - EPS, side="left")
    cuenta = i1 - i0
    medias = np.full(len(inicios), np.nan)
    llenas = cuenta >= MIN_FRACCION_VENTANA * VENTANA_S * FS_ESPERADA_HZ
    medias[llenas] = (acumulada[i1] - acumulada[i0])[llenas] / cuenta[llenas]
    return inicios, medias


def analizar_archivo(ruta: Path, archivo: str, sujeto: str, ensayo: str, estado: str) -> Analisis:
    a = Analisis(archivo=archivo, sujeto=sujeto, ensayo=ensayo, estado_bitacora=estado)
    if not ruta.exists():
        return a.excluir("el archivo no existe")
    try:
        a.meta = leer_metadatos(ruta)
        df = pd.read_csv(ruta, comment="#")
    except Exception as e:  # noqa: BLE001
        return a.excluir(f"no se pudo leer ({e})")
    faltan = [c for c in COLUMNAS if c not in df.columns]
    if faltan:
        return a.excluir(f"faltan columnas {faltan}")
    if len(df) < 2:
        return a.excluir("el archivo no tiene datos")

    t = df["t_s"].to_numpy(float)
    adc = df["adc"].to_numpy(float)
    seq = df["seq"].to_numpy(np.int64)
    eventos = df["evento"].fillna("").astype(str).str.strip().to_numpy()

    # ---- 1. validación
    v = a.validacion = validar_senal(t, seq)
    if not v["t_monotono"]:
        return a.excluir("t_s no es estrictamente creciente")
    if v["seq_retrocede"]:
        return a.excluir("seq retrocede o se repite (posible reinicio de la placa)")
    if v["perdidas_pct"] > MAX_PERDIDAS_PCT:
        a.advertencias.append(f"se perdió el {v['perdidas_pct']:.2f} % de las muestras")
    if abs(v["frecuencia_hz"] - FS_ESPERADA_HZ) > FS_ESPERADA_HZ * TOLERANCIA_FS_PCT / 100:
        a.advertencias.append(f"frecuencia efectiva {v['frecuencia_hz']:.2f} Hz (se esperaban 100 Hz)")

    i_ini = np.flatnonzero(eventos == EVENTO_INICIO)
    i_fin = np.flatnonzero(eventos == EVENTO_FIN)
    if len(i_ini) != 1 or len(i_fin) != 1:
        return a.excluir(f"se esperaba 1 evento de inicio y 1 de fin "
                         f"(hay {len(i_ini)} y {len(i_fin)})")
    t_ini, t_fin = float(t[i_ini[0]]), float(t[i_fin[0]])
    dur_contr = t_fin - t_ini
    if dur_contr <= 0:
        return a.excluir("el fin de la contracción está antes del inicio")
    if dur_contr < CONTRACCION_MIN_S - EPS:
        return a.excluir(f"la contracción duró {dur_contr:.1f} s (< {CONTRACCION_MIN_S:g} s): "
                         "no se puede segmentar")

    # ---- 2. nivel de reposo
    en_reposo = t < t_ini
    reposo_s = t_ini - t[0]
    if not en_reposo.any():
        return a.excluir("no hay muestras de reposo antes del inicio de la contracción")
    if reposo_s < REPOSO_MIN_S:
        a.advertencias.append(f"solo hay {reposo_s:.2f} s de reposo antes del inicio "
                              f"(mínimo {REPOSO_MIN_S:g} s)")
    nivel_reposo = float(np.median(adc[en_reposo]))
    senal = np.abs(adc - nivel_reposo)

    # ---- 3. envolvente
    inicios, env = calcular_envolvente(t, senal, t_ini, t_fin)
    tc = inicios + VENTANA_S / 2 - t_ini              # centro de la ventana, desde el inicio
    ini_rel, fin_rel = inicios - t_ini, inicios + VENTANA_S - t_ini
    invalidas = int(np.isnan(env).sum())
    if invalidas:
        a.advertencias.append(f"{invalidas} ventana(s) con menos del "
                              f"{MIN_FRACCION_VENTANA:.0%} de las muestras (descartadas)")

    # ---- 4. segmentación (ventanas completamente dentro de cada segmento)
    es_transitorio = ini_rel < TRANSITORIO_S - EPS
    es_basal = (ini_rel >= TRANSITORIO_S - EPS) & (fin_rel <= TRANSITORIO_S + BASAL_S + EPS)
    es_final = (ini_rel >= dur_contr - FINAL_S - EPS) & (fin_rel <= dur_contr + EPS)
    basal_cuentas = float(np.nanmean(env[es_basal])) if np.any(~np.isnan(env[es_basal])) else math.nan
    if not basal_cuentas > 0:
        return a.excluir("la envolvente del segmento basal es cero o no se pudo calcular")

    # ---- 5. normalización
    env_pct = 100 * env / basal_cuentas

    # ---- 6. regresión y Spearman (ventanas después del transitorio)
    usar = ~es_transitorio & ~np.isnan(env_pct)
    if usar.sum() < 3:
        return a.excluir("menos de 3 ventanas para la regresión")
    reg = stats.linregress(tc[usar], env_pct[usar])
    sp = stats.spearmanr(tc[usar], env_pct[usar])

    a.valido = True
    env_final = float(np.nanmean(env_pct[es_final]))
    env_inicial = float(np.nanmean(env_pct[es_basal]))
    a.resultados = {
        "tiempo_fallo_s": dur_contr,
        "t_inicio_contraccion_s": t_ini,
        "reposo_disponible_s": reposo_s,
        "nivel_reposo_adc": nivel_reposo,
        "basal_cuentas": basal_cuentas,
        "final_cuentas": float(np.nanmean(env[es_final])),
        "n_ventanas_total": int(len(env)),
        "n_ventanas_regresion": int(usar.sum()),
        "n_ventanas_basal": int(es_basal.sum()),
        "n_ventanas_final": int(es_final.sum()),
        "n_ventanas_invalidas": invalidas,
        "pendiente_pct_s": float(reg.slope),
        "intercepto_pct": float(reg.intercept),
        "r2": float(reg.rvalue ** 2),
        "p_regresion": float(reg.pvalue),
        "spearman_rho": float(sp.statistic),
        "spearman_p": float(sp.pvalue),
        "env_inicial_pct": env_inicial,
        "env_final_pct": env_final,
        "diferencia_final_inicial_pct": env_final - env_inicial,
    }
    a.curvas = {"tc": tc, "env_pct": env_pct, "transitorio": es_transitorio,
                "usar": usar, "dur_contr": dur_contr}
    return a


# ============================================================================
# Selección de registros a partir de la bitácora
# ============================================================================
def leer_bitacora(carpeta: Path) -> pd.DataFrame:
    ruta = carpeta / NOMBRE_BITACORA
    if not ruta.exists():
        sys.exit(f"ERROR: no existe la bitácora {ruta}\n"
                 "Revisa --carpeta-datos o graba registros con app_registro_emg.py.")
    return pd.read_csv(ruta, encoding="utf-8-sig", dtype=str, keep_default_na=False)


def analizar_todo(carpeta: Path, incluir_revisar: bool) -> dict:
    """Analiza todas las contracciones de la bitácora y elige un ensayo por sujeto."""
    bit = leer_bitacora(carpeta)
    contr = bit[bit["tipo"] == "contraccion"].copy()
    estados_ok = {"OK", "REVISAR"} if incluir_revisar else {"OK"}
    contr["_orden"] = contr["ensayo"].map(num_ensayo)
    contr = contr.sort_values(["sujeto", "_orden", "fecha"])
    no_incluidos = contr[~contr["estado"].isin(estados_ok)]
    candidatos = contr[contr["estado"].isin(estados_ok)]

    analisis = [analizar_archivo(carpeta / f["archivo"], f["archivo"], f["sujeto"],
                                 f["ensayo"], f["estado"])
                for _, f in candidatos.iterrows()]

    # Un ensayo por sujeto: el primero válido
    elegidos, adicionales = [], []
    for sujeto in dict.fromkeys(a.sujeto for a in analisis):
        validos = [a for a in analisis if a.sujeto == sujeto and a.valido]
        if validos:
            elegidos.append(validos[0])
            adicionales.extend(validos[1:])

    # CSV de contracciones que no están en la bitácora (no se analizan)
    en_bitacora = set(bit["archivo"])
    sueltos = sorted(p.relative_to(carpeta).as_posix() for p in carpeta.glob("S*/*_contraccion_*.csv")
                     if p.relative_to(carpeta).as_posix() not in en_bitacora)

    origenes = {a.meta.get("origen", "desconocido") for a in analisis if a.meta}
    return {"bitacora": bit, "contracciones": contr, "no_incluidos": no_incluidos,
            "analisis": analisis, "elegidos": elegidos, "adicionales": adicionales,
            "sueltos": sueltos, "origenes": origenes}


def tabla_por_sujeto(elegidos: list[Analisis], adicionales: list[Analisis]) -> pd.DataFrame:
    filas = []
    for a in elegidos:
        otros = [x.ensayo for x in adicionales if x.sujeto == a.sujeto]
        filas.append({
            "sujeto": a.sujeto, "ensayo": a.ensayo, "archivo": a.archivo,
            "estado_bitacora": a.estado_bitacora, "origen": a.meta.get("origen", ""),
            "carga_kg": a_numero(a.meta.get("carga_kg", "")),
            "motivo_terminacion": a.meta.get("motivo_terminacion", ""),
            **a.resultados,
            "borg_inicial": a_numero(a.meta.get("borg_inicial", "")),
            "borg_final": a_numero(a.meta.get("borg_final", "")),
            "muestras_perdidas": a.validacion["muestras_perdidas"],
            "perdidas_pct": a.validacion["perdidas_pct"],
            "frecuencia_hz": a.validacion["frecuencia_hz"],
            "otros_ensayos_validos_no_usados": " ".join(otros),
            "advertencias": "; ".join(a.advertencias),
        })
    return pd.DataFrame(filas)


# ============================================================================
# 7. Estadística de grupo
# ============================================================================
def descriptivos(x) -> dict:
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    n = len(x)
    if n == 0:
        return {"n": 0, **{k: math.nan for k in ("media", "de", "mediana", "q1", "q3", "riq", "minimo", "maximo")}}
    q1, q3 = np.percentile(x, [25, 75])
    return {"n": n, "media": x.mean(), "de": x.std(ddof=1) if n > 1 else math.nan,
            "mediana": float(np.median(x)), "q1": q1, "q3": q3, "riq": q3 - q1,
            "minimo": x.min(), "maximo": x.max()}


def prueba_shapiro(x) -> dict:
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 3:
        return {"n": len(x), "W": math.nan, "p": math.nan, "nota": "se necesitan al menos 3 datos"}
    if np.ptp(x) == 0:
        return {"n": len(x), "W": math.nan, "p": math.nan, "nota": "todos los valores son iguales"}
    r = stats.shapiro(x)
    return {"n": len(x), "W": float(r.statistic), "p": float(r.pvalue), "nota": ""}


def prueba_wilcoxon(d) -> dict:
    """Wilcoxon de rangos con signo, bilateral, de d contra 0.

    p: exacto si no hay empates ni ceros (n <= 50); con empates o ceros y
    n <= 13, por permutación exhaustiva; si no, aproximación normal.
    Z (para r = Z / sqrt(n)) se calcula siempre con la aproximación normal de
    W+ (suma de rangos de las diferencias positivas), con corrección por
    empates y sin corrección de continuidad, porque la prueba exacta no da Z.
    """
    d = np.asarray(d, float)
    d = d[~np.isnan(d)]
    nz = d[d != 0]
    n = len(nz)
    base = {"n_total": len(d), "n": n, "ceros": len(d) - n, "W_mas": math.nan, "W_menos": math.nan,
            "W": math.nan, "p": math.nan, "metodo": "", "Z": math.nan, "r": math.nan,
            "p_min_exacto": 2 / 2 ** n if n else math.nan, "nota": ""}
    if n == 0:
        return {**base, "nota": "todas las diferencias son cero"}
    abs_d = np.abs(nz)
    rangos = stats.rankdata(abs_d)
    w_mas, w_menos = float(rangos[nz > 0].sum()), float(rangos[nz < 0].sum())
    _, repeticiones = np.unique(abs_d, return_counts=True)
    hay_empates = bool(np.any(repeticiones > 1))
    if not hay_empates and base["ceros"] == 0 and n <= 50:
        metodo, nombre = "exact", "exacto"
    elif n <= 13:
        metodo, nombre = stats.PermutationMethod(), "exacto por permutaciones (hay empates o ceros)"
    else:
        metodo, nombre = "asymptotic", "aproximación normal"
    res = stats.wilcoxon(d, zero_method="wilcox", alternative="two-sided", method=metodo)
    varianza = n * (n + 1) * (2 * n + 1) / 24 - np.sum(repeticiones ** 3 - repeticiones) / 48
    z = (w_mas - n * (n + 1) / 4) / math.sqrt(varianza) if varianza > 0 else math.nan
    return {**base, "W_mas": w_mas, "W_menos": w_menos, "W": float(res.statistic),
            "p": float(res.pvalue), "metodo": nombre, "Z": z, "r": z / math.sqrt(n)}


def analisis_grupo(tabla: pd.DataFrame) -> dict:
    """Paso 7: todo lo de grupo en un diccionario (para el CSV y el resumen)."""
    n = len(tabla)
    g: dict = {"n": n, "descriptivos": {}}
    variables = {
        "pendiente_pct_s": "Pendiente de la envolvente (%/s)",
        "env_final_pct": "Envolvente final (% del basal)",
        "tiempo_fallo_s": "Tiempo hasta el fallo (s)",
        "borg_inicial": "Borg CR10 inicial",
        "borg_final": "Borg CR10 final",
    }
    g["nombres"] = variables
    for col in variables:
        g["descriptivos"][col] = descriptivos(tabla[col]) if n else descriptivos([])
    if n == 0:
        return g

    inicial = tabla["env_inicial_pct"].to_numpy(float)
    final = tabla["env_final_pct"].to_numpy(float)
    dif = final - inicial
    pend = tabla["pendiente_pct_s"].to_numpy(float)

    g["shapiro_dif"] = prueba_shapiro(dif)
    g["shapiro_pend"] = prueba_shapiro(pend)
    g["wilcoxon_dif"] = prueba_wilcoxon(dif)
    g["wilcoxon_pend"] = prueba_wilcoxon(pend)

    # t pareada solo si Shapiro-Wilk no rechaza la normalidad de las diferencias
    sh = g["shapiro_dif"]
    if not math.isnan(sh["p"]) and sh["p"] >= ALFA and n >= 2:
        t = stats.ttest_rel(final, inicial)
        sd = dif.std(ddof=1)
        g["t_pareada"] = {"aplicada": True, "t": float(t.statistic), "gl": n - 1, "p": float(t.pvalue),
                          "d_cohen": float(dif.mean() / sd) if sd > 0 else math.nan,
                          "media_dif": float(dif.mean())}
    else:
        motivo = ("Shapiro-Wilk rechazó la normalidad de las diferencias" if not math.isnan(sh["p"])
                  else f"no se pudo evaluar la normalidad ({sh['nota']})")
        g["t_pareada"] = {"aplicada": False, "motivo": motivo}

    # IC 95 % de la media de la pendiente (distribución t)
    if n >= 2:
        media, sd = pend.mean(), pend.std(ddof=1)
        mitad = stats.t.ppf(1 - ALFA / 2, n - 1) * sd / math.sqrt(n)
        g["ic_pendiente"] = (float(media - mitad), float(media + mitad))
    else:
        g["ic_pendiente"] = (math.nan, math.nan)

    # Spearman envolvente final vs Borg final
    pares = tabla[["env_final_pct", "borg_final"]].dropna()
    if len(pares) >= 3 and pares["borg_final"].nunique() > 1 and pares["env_final_pct"].nunique() > 1:
        sp = stats.spearmanr(pares["env_final_pct"], pares["borg_final"])
        g["spearman_borg"] = {"n": len(pares), "rho": float(sp.statistic), "p": float(sp.pvalue), "nota": ""}
    else:
        g["spearman_borg"] = {"n": len(pares), "rho": math.nan, "p": math.nan,
                              "nota": "se necesitan al menos 3 pares con Borg final variable"}
    return g


def filas_csv_grupo(g: dict) -> list[dict]:
    """Formato largo: una fila por (sección, variable, medida)."""
    filas = []

    def agregar(seccion, variable, medida, valor, nota=""):
        filas.append({"seccion": seccion, "variable": variable, "medida": medida,
                      "valor": valor, "nota": nota})

    for col, nombre in g["nombres"].items():
        for medida, valor in g["descriptivos"][col].items():
            agregar("descriptivos", nombre, medida, valor)
    if g["n"] == 0:
        return filas
    for clave, nombre in (("shapiro_dif", "Diferencia final − inicial (%)"),
                          ("shapiro_pend", "Pendiente (%/s)")):
        s = g[clave]
        agregar("shapiro_wilk", nombre, "n", s["n"], s["nota"])
        agregar("shapiro_wilk", nombre, "W", s["W"])
        agregar("shapiro_wilk", nombre, "p", s["p"])
    for clave, nombre in (("wilcoxon_dif", "Envolvente final vs inicial"),
                          ("wilcoxon_pend", "Pendiente vs 0")):
        w = g[clave]
        for medida in ("n", "ceros", "W_mas", "W_menos", "W", "p", "Z", "r", "p_min_exacto"):
            agregar("wilcoxon", nombre, medida, w[medida], w["metodo"] if medida == "p" else w["nota"] if medida == "n" else "")
    t = g["t_pareada"]
    if t["aplicada"]:
        for medida in ("t", "gl", "p", "d_cohen", "media_dif"):
            agregar("t_pareada", "Envolvente final vs inicial", medida, t[medida])
    else:
        agregar("t_pareada", "Envolvente final vs inicial", "aplicada", "no", t["motivo"])
    agregar("ic95", "Media de la pendiente (%/s)", "limite_inferior", g["ic_pendiente"][0])
    agregar("ic95", "Media de la pendiente (%/s)", "limite_superior", g["ic_pendiente"][1])
    s = g["spearman_borg"]
    agregar("spearman", "Envolvente final vs Borg final", "n", s["n"], s["nota"])
    agregar("spearman", "Envolvente final vs Borg final", "rho", s["rho"])
    agregar("spearman", "Envolvente final vs Borg final", "p", s["p"])
    return filas


# ============================================================================
# Figuras
# ============================================================================
def estilo_ejes(ax) -> None:
    for lado in ("top", "right"):
        ax.spines[lado].set_visible(False)
    ax.tick_params(labelsize=8)


def marcar_simulador(fig, sim: bool) -> None:
    if sim:
        fig.text(0.995, 0.995, ETIQUETA_SIM, ha="right", va="top", fontsize=9,
                 color="#9e1c1c", fontweight="bold")


def figura_sujeto(a: Analisis, carpeta: Path, sim: bool, sufijo: str) -> Path:
    c, r = a.curvas, a.resultados
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    ax.axvspan(TRANSITORIO_S, TRANSITORIO_S + BASAL_S, color=AZUL_CLARO, lw=0,
               label=f"Basal ({TRANSITORIO_S:g}–{TRANSITORIO_S + BASAL_S:g} s)")
    ax.axvspan(c["dur_contr"] - FINAL_S, c["dur_contr"], color=GRIS_CLARO, lw=0,
               label=f"Final (últimos {FINAL_S:g} s)")
    ax.axhline(100, color=GRIS, lw=0.6, ls=":")
    tr = c["transitorio"]
    ax.plot(c["tc"][tr], c["env_pct"][tr], "o", color=GRIS, ms=3, mfc="white",
            label=f"Transitorio (primeros {TRANSITORIO_S:g} s, excluido)")
    ax.plot(c["tc"][c["usar"]], c["env_pct"][c["usar"]], "o-", color=AZUL, ms=2.5, lw=0.8,
            label="Envolvente (ventanas de 1 s, paso 0.5 s)")
    x = np.array([c["tc"][c["usar"]].min(), c["tc"][c["usar"]].max()])
    ax.plot(x, r["intercepto_pct"] + r["pendiente_pct_s"] * x, "--", color="#333333", lw=1.2,
            label=f"Regresión: {r['pendiente_pct_s']:+.2f} %/s, R² = {r['r2']:.2f}")
    ax.set_xlabel("Tiempo desde el inicio de la contracción (s)", fontsize=9)
    ax.set_ylabel("Envolvente (% del basal)", fontsize=9)
    ax.set_title(f"{a.sujeto} · {a.ensayo}", fontsize=9, loc="left")
    ax.set_xlim(0, c["dur_contr"])
    ax.legend(fontsize=7, frameon=False, loc="best")
    estilo_ejes(ax)
    marcar_simulador(fig, sim)
    ruta = carpeta / f"{a.sujeto}_{a.ensayo}_envolvente{sufijo}.png"
    fig.savefig(ruta, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta


def figura_pareada(tabla: pd.DataFrame, carpeta: Path, sim: bool, sufijo: str) -> Path:
    fig, ax = plt.subplots(figsize=(4.2, 4.4))
    for _, f in tabla.iterrows():
        ax.plot([0, 1], [f["env_inicial_pct"], f["env_final_pct"]], color=GRIS, lw=0.9,
                marker="o", ms=4, mfc=GRIS, mec=GRIS)
        ax.text(1.04, f["env_final_pct"], f["sujeto"], fontsize=6.5, va="center", color=GRIS)
    ax.plot([0, 1], [tabla["env_inicial_pct"].mean(), tabla["env_final_pct"].mean()],
            color=AZUL, lw=2.4, marker="s", ms=6, label="Media del grupo")
    ax.set_xticks([0, 1], [f"Inicial\n(basal, {TRANSITORIO_S:g}–{TRANSITORIO_S + BASAL_S:g} s)",
                           f"Final\n(últimos {FINAL_S:g} s)"], fontsize=8)
    ax.set_xlim(-0.3, 1.3)
    ax.set_ylabel("Envolvente (% del basal)", fontsize=9)
    ax.legend(fontsize=7, frameon=False, loc="upper left")
    estilo_ejes(ax)
    marcar_simulador(fig, sim)
    ruta = carpeta / f"grupo_inicial_vs_final{sufijo}.png"
    fig.savefig(ruta, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta


def figura_pendientes(tabla: pd.DataFrame, carpeta: Path, sim: bool, sufijo: str) -> Path:
    pend = tabla["pendiente_pct_s"].to_numpy(float)
    fig, ax = plt.subplots(figsize=(3.4, 4.4))
    ax.boxplot(pend, widths=0.45, patch_artist=True, showfliers=False,
               boxprops={"facecolor": AZUL_CLARO, "edgecolor": AZUL},
               medianprops={"color": AZUL, "lw": 1.6},
               whiskerprops={"color": AZUL}, capprops={"color": AZUL})
    dispersion = np.random.default_rng(0).uniform(-0.07, 0.07, len(pend))
    ax.scatter(1 + dispersion, pend, s=16, color=GRIS, zorder=3)
    ax.axhline(0, color=GRIS, lw=0.8, ls="--")
    ax.set_xticks([1], [f"Participantes (n = {len(pend)})"], fontsize=8)
    ax.set_ylabel("Pendiente de la envolvente (%/s)", fontsize=9)
    estilo_ejes(ax)
    marcar_simulador(fig, sim)
    ruta = carpeta / f"grupo_pendientes{sufijo}.png"
    fig.savefig(ruta, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return ruta


# ============================================================================
# Resumen en texto
# ============================================================================
def texto_resumen(datos: dict, tabla: pd.DataFrame, g: dict, carpeta: Path,
                  incluir_revisar: bool, sim: bool) -> str:
    L: list[str] = []
    linea = "=" * 78
    L += [linea, "ANÁLISIS DE LA ENVOLVENTE EMG – fatiga del bíceps braquial", linea]
    if sim:
        L += ["", f"*** {ETIQUETA_SIM}: NO SON DATOS REALES DEL ESTUDIO ***"]
    L += ["",
          f"Fecha del análisis: {datetime.now():%Y-%m-%d %H:%M}",
          f"Carpeta de datos:   {carpeta}",
          f"Script:             analizar_envolvente.py v{VERSION}",
          f"Criterio:           registros 'contraccion' con estado "
          f"{'OK o REVISAR' if incluir_revisar else 'OK'} en la bitácora; α = {ALFA}"]

    # ---- registros
    contr, analisis = datos["contracciones"], datos["analisis"]
    conteo = contr["estado"].value_counts().to_dict()
    L += ["", "1. REGISTROS", "-" * 78,
          f"Contracciones en la bitácora: {len(contr)} "
          f"({', '.join(f'{k}: {v}' for k, v in sorted(conteo.items()))})",
          f"Participantes analizados: {len(datos['elegidos'])}"]
    if len(datos["no_incluidos"]):
        L.append("No incluidos por su estado en la bitácora:")
        L += [f"  - {f['archivo']} ({f['estado']})" for _, f in datos["no_incluidos"].iterrows()]
    excluidos = [a for a in analisis if not a.valido]
    if excluidos:
        L.append("Excluidos al analizar:")
        L += [f"  - {a.archivo}: {a.motivo_exclusion}" for a in excluidos]
    if datos["adicionales"]:
        L.append("Ensayos válidos adicionales NO usados (se usa el primero de cada sujeto):")
        L += [f"  - {a.sujeto} {a.ensayo} ({a.archivo})" for a in datos["adicionales"]]
    if datos["sueltos"]:
        L.append("Archivos de contracción que no están en la bitácora (no se analizaron):")
        L += [f"  - {s}" for s in datos["sueltos"]]
    con_aviso = [a for a in analisis if a.advertencias]
    if con_aviso:
        L.append("Advertencias:")
        L += [f"  - {a.archivo}: {'; '.join(a.advertencias)}" for a in con_aviso]
    L += ["", "Validación de cada archivo (paso 1):",
          f"  {'archivo':48s} {'t_s mon.':>8s} {'perdidas':>9s} {'%':>6s} {'Hz':>7s}"]
    for a in analisis:
        v = a.validacion
        if v:
            L.append(f"  {a.archivo:48s} {'sí' if v['t_monotono'] else 'NO':>8s} "
                     f"{v['muestras_perdidas']:9d} {v['perdidas_pct']:6.2f} {v['frecuencia_hz']:7.2f}")

    # ---- método
    L += ["", "2. MÉTODO", "-" * 78,
          f"- Nivel de reposo: mediana de adc entre el inicio del registro y inicio_contraccion "
          f"(mínimo {REPOSO_MIN_S:g} s). Señal = |adc − nivel de reposo|.",
          f"- Envolvente: media de la señal en ventanas de {VENTANA_S:g} s con paso de {PASO_S:g} s "
          "(traslape 50 %), solo entre inicio_contraccion y fin_contraccion.",
          f"- Segmentos: transitorio = primeros {TRANSITORIO_S:g} s (excluido); basal = "
          f"{TRANSITORIO_S:g}–{TRANSITORIO_S + BASAL_S:g} s; final = últimos {FINAL_S:g} s. Solo "
          "cuentan las ventanas completamente dentro de cada segmento.",
          "- Normalización: cada ventana en % de la media del segmento basal (basal = 100 %).",
          "- Regresión lineal y Spearman de la envolvente normalizada contra el tiempo desde el inicio "
          f"de la contracción, con todas las ventanas después del transitorio ({TRANSITORIO_S:g} s "
          "hasta el fin). El intercepto es el valor de la recta en el inicio de la contracción.",
          "- Tiempo hasta el fallo = fin_contraccion − inicio_contraccion."]

    # ---- por participante
    L += ["", "3. RESULTADOS POR PARTICIPANTE", "-" * 78]
    if tabla.empty:
        L.append("No hay participantes con registros válidos.")
    else:
        L.append(f"  {'Sujeto':6s} {'Ens.':4s} {'Fallo(s)':>8s} {'Pend.%/s':>9s} {'R²':>5s} "
                 f"{'p reg':>7s} {'rho':>6s} {'Final%':>7s} {'Borg i/f':>9s}")
        for _, f in tabla.iterrows():
            L.append(f"  {f['sujeto']:6s} {f['ensayo']:4s} {f['tiempo_fallo_s']:8.1f} "
                     f"{f['pendiente_pct_s']:+9.3f} {f['r2']:5.2f} {fmt_p(f['p_regresion']):>7s} "
                     f"{f['spearman_rho']:6.2f} {f['env_final_pct']:7.1f} "
                     f"{fmt(f['borg_inicial'], 1):>4s}/{fmt(f['borg_final'], 0):<4s}")

    # ---- grupo
    L += ["", "4. RESULTADOS DE GRUPO", "-" * 78]
    n = g["n"]
    if n == 0:
        L.append("Sin participantes: no hay análisis de grupo.")
        return "\n".join(L) + "\n"
    L.append(f"n = {n} participantes")
    L.append(f"  {'Variable':34s} {'n':>2s} {'media':>8s} {'DE':>7s} {'mediana':>8s} "
             f"{'RIQ (Q1–Q3)':>17s} {'mín':>7s} {'máx':>7s}")
    for col, nombre in g["nombres"].items():
        d = g["descriptivos"][col]
        riq = f"{fmt(d['riq'])} ({fmt(d['q1'], 1)}–{fmt(d['q3'], 1)})"
        L.append(f"  {nombre:34s} {d['n']:2d} {fmt(d['media']):>8s} {fmt(d['de']):>7s} "
                 f"{fmt(d['mediana']):>8s} {riq:>17s} {fmt(d['minimo']):>7s} {fmt(d['maximo']):>7s}")

    sh, shp = g["shapiro_dif"], g["shapiro_pend"]
    L += ["", "Normalidad (Shapiro-Wilk):",
          f"  Diferencias final − inicial: W = {fmt(sh['W'], 3)}, p = {fmt_p(sh['p'])} "
          f"{'→ no se rechaza la normalidad' if sh['p'] >= ALFA else '→ se rechaza la normalidad' if not math.isnan(sh['p']) else sh['nota']}",
          f"  Pendientes:                  W = {fmt(shp['W'], 3)}, p = {fmt_p(shp['p'])}"]

    def bloque_wilcoxon(titulo: str, w: dict, unidad: str) -> list[str]:
        if w["n"] == 0:
            return [f"  {titulo}: {w['nota']}"]
        signif = "significativo" if w["p"] < ALFA else "no significativo"
        return [f"  {titulo}:",
                f"    n = {w['n']} (pares con diferencia ≠ 0), W+ = {w['W_mas']:g}, W− = {w['W_menos']:g}, "
                f"p = {fmt_p(w['p'])} ({w['metodo']}) → {signif} a α = {ALFA}",
                f"    Z = {fmt(w['Z'])}, r = Z/√n = {fmt(w['r'])}  {unidad}"]

    L += ["", "Wilcoxon de rangos con signo (bilateral):"]
    L += bloque_wilcoxon("Envolvente final vs inicial", g["wilcoxon_dif"], "(r > 0: final mayor que inicial)")
    L += bloque_wilcoxon("Pendientes vs 0", g["wilcoxon_pend"], "(r > 0: pendientes positivas)")
    if n < N_MIN_WILCOXON:
        L += ["", f"  ADVERTENCIA: con n = {n} < {N_MIN_WILCOXON}, el p exacto bilateral más pequeño "
                  f"posible es 2/2^{n} = {2 / 2 ** n:.4f} > {ALFA}.",
              "  Wilcoxon NO puede salir significativo aunque todos los participantes cambien en la "
              "misma dirección."]

    t = g["t_pareada"]
    L += ["", "t pareada (final vs inicial):"]
    if t["aplicada"]:
        L.append(f"  t({t['gl']}) = {t['t']:.3f}, p = {fmt_p(t['p'])}; diferencia media = "
                 f"{t['media_dif']:.2f} %; d de Cohen (d_z = media / DE de las diferencias) = {t['d_cohen']:.2f}")
    else:
        L.append(f"  No se aplicó: {t['motivo']}.")

    lo, hi = g["ic_pendiente"]
    dp = g["descriptivos"]["pendiente_pct_s"]
    L += ["", f"Media de la pendiente: {fmt(dp['media'], 3)} %/s, IC 95 % [{fmt(lo, 3)}, {fmt(hi, 3)}] "
              "(distribución t)"]
    s = g["spearman_borg"]
    if math.isnan(s["rho"]):
        L.append(f"Spearman envolvente final vs Borg final: no se calculó ({s['nota']}).")
    else:
        L.append(f"Spearman envolvente final vs Borg final: rho = {s['rho']:.3f}, p = {fmt_p(s['p'])} "
                 f"(n = {s['n']})")

    # ---- notas
    censurados = tabla[tabla["motivo_terminacion"].str.contains("60 s", na=False)]
    L += ["", "5. NOTAS", "-" * 78,
          "- Tamaño de efecto de Wilcoxon: la prueba exacta no produce Z, así que Z se obtiene de la "
          "aproximación normal del estadístico W+ (suma de rangos de las diferencias positivas): "
          "Z = (W+ − n(n+1)/4) / √(n(n+1)(2n+1)/24 − Σ(t³−t)/48), con corrección por empates y sin "
          "corrección de continuidad; r = Z/√n, con n = pares con diferencia distinta de cero. "
          "Referencia orientativa: |r| ≈ 0.1 pequeño, 0.3 mediano, 0.5 grande.",
          "- El valor p de la regresión de cada participante es solo descriptivo: las ventanas se "
          "traslapan 50 % y no son independientes, así que ese p es optimista. La inferencia del "
          "estudio es la de grupo (Wilcoxon de las pendientes contra 0).",
          "- La envolvente inicial vale 100 % por definición (es la referencia de la normalización)."]
    if len(censurados):
        L.append(f"- {len(censurados)} participante(s) terminaron por «60 s alcanzados» "
                 f"({', '.join(censurados['sujeto'])}): su tiempo hasta el fallo es un mínimo "
                 "(dato censurado), no un fallo real.")
    if sim:
        L += ["", f"*** {ETIQUETA_SIM}: estos resultados solo prueban el script. ***"]
    return "\n".join(L) + "\n"


# ============================================================================
def main() -> int:
    parser = argparse.ArgumentParser(description="Análisis de la envolvente EMG (fatiga del bíceps).")
    parser.add_argument("--carpeta-datos", type=Path, default=CARPETA_ESTUDIO,
                        help=f"carpeta con la bitácora y las carpetas S## (por defecto {CARPETA_ESTUDIO})")
    parser.add_argument("--incluir-revisar", action="store_true",
                        help="incluir también los registros con estado REVISAR")
    args = parser.parse_args()
    carpeta = args.carpeta_datos.expanduser().resolve()
    if not carpeta.is_dir():
        sys.exit(f"ERROR: no existe la carpeta {carpeta}")

    print(f"Analizando {carpeta}" + (" (incluye REVISAR)" if args.incluir_revisar else ""))
    datos = analizar_todo(carpeta, args.incluir_revisar)
    origenes = datos["origenes"]
    if "simulador" in origenes and len(origenes - {"simulador"}) > 0:
        sys.exit(f"ERROR: la carpeta mezcla datos de simulador y reales ({sorted(origenes)}). "
                 "No se analizan juntos.")
    sim = "simulador" in origenes or carpeta == CARPETA_SIMULADOR.resolve()
    sufijo = SUFIJO_SIM if sim else ""
    if sim:
        print(f"*** {ETIQUETA_SIM} ***")

    nombre = f"{datetime.now():%Y%m%d-%H%M%S}{sufijo}"
    salida = carpeta / "analisis" / nombre
    extra = 1
    while salida.exists():                       # nunca sobrescribir un análisis anterior
        extra += 1
        salida = carpeta / "analisis" / f"{nombre}_{extra}"
    salida.mkdir(parents=True)

    for a in datos["analisis"]:
        estado = "válido" if a.valido else f"EXCLUIDO: {a.motivo_exclusion}"
        aviso = f"  [aviso: {'; '.join(a.advertencias)}]" if a.advertencias else ""
        print(f"  {a.archivo}: {estado}{aviso}")

    tabla = tabla_por_sujeto(datos["elegidos"], datos["adicionales"])
    g = analisis_grupo(tabla)
    tabla.to_csv(salida / f"resultados_por_sujeto{sufijo}.csv", index=False, float_format="%.6g")
    pd.DataFrame(filas_csv_grupo(g)).to_csv(salida / f"resultados_grupo{sufijo}.csv",
                                            index=False, float_format="%.6g")
    figuras = [figura_sujeto(a, salida, sim, sufijo) for a in datos["elegidos"]]
    if len(tabla):
        figuras.append(figura_pareada(tabla, salida, sim, sufijo))
        figuras.append(figura_pendientes(tabla, salida, sim, sufijo))
    resumen = texto_resumen(datos, tabla, g, carpeta, args.incluir_revisar, sim)
    (salida / f"resumen{sufijo}.txt").write_text(resumen, encoding="utf-8")

    print(f"\nParticipantes analizados: {len(tabla)}  ·  figuras: {len(figuras)}")
    print(f"Resultados en: {salida}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
