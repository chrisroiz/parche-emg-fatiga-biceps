#!/usr/bin/env python3
"""
App de registro EMG
Proyecto: "Parche inteligente EMG para el monitoreo de la fatiga neuromuscular
en el bíceps braquial" (Ingeniería Biomédica, UdeG CUTlajo).

Recibe por el puerto serie las líneas del firmware emg_registro_v4
(MODO_REGISTRO 1) y guarda cada registro en un CSV, organizado por sujeto:

    ~/Desktop/Registros_EMG/S01/S01_E01_contraccion_20261126-101530.csv
    ~/Desktop/Registros_EMG/bitacora_registros.csv

Formato que envía la placa (115200 baud):
    D,<seq>,<t_ms>,<adc_prom>,<emg>           una línea por bloque (100 por segundo)
    #INFO,firmware=v4,fs_adc=1000,...         al arrancar o con el comando 'i'
    #CAL,basal=...,ruido=...,umbral=...       después de cada calibración
Comandos que se le pueden enviar: 'c' (recalibrar), 'i' (reimprimir #INFO y #CAL).

Uso:
    python app_registro_emg.py               con la placa conectada por USB
    python app_registro_emg.py --simulador   sin placa, con datos falsos (pruebas)
"""
from __future__ import annotations

import argparse
import csv
import errno
import math
import queue
import re
import sys
import threading
import time
import tkinter as tk
import traceback
from collections import deque
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from tkinter import messagebox, ttk

import numpy as np
import pandas as pd
import serial
import serial.tools.list_ports
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

# ============================================================================
# Configuración
# ============================================================================
VERSION_APP = "1.0"
BAUDIOS = 115200

CARPETA_ESCRITORIO = Path.home() / "Desktop"
CARPETA_ESTUDIO = CARPETA_ESCRITORIO / "Registros_EMG"
CARPETA_SIMULADOR = CARPETA_ESCRITORIO / "Registros_EMG_PRUEBAS_SIMULADOR"
NOMBRE_BITACORA = "bitacora_registros.csv"

# Texto que identifica al ESP32 entre los puertos (CP210x, CH340...)
PATRONES_PUERTO = ("usbserial", "SLAB", "wchusbserial")
MSG_PUERTO_OCUPADO = ("El puerto está ocupado. Cierra el Monitor Serie o el "
                      "Serial Plotter de Arduino IDE")

PERIODO_COLA_MS = 50          # cada cuánto la interfaz vacía la cola de líneas
PERIODO_GRAFICA_MS = 100      # refresco máximo de la gráfica y del cronómetro
VENTANA_GRAFICA_S = 10.0      # segundos visibles en la gráfica
ESCALA_MIN_GRAFICA = 30.0     # el eje Y nunca baja de esto (cuentas ADC)
AVISO_SIN_DATOS_S = 2.0       # avisar si no llegan datos durante este tiempo
MAX_SIN_DATOS_PARA_GRABAR_S = 1.0

TIPOS_REGISTRO = ("contraccion", "reposo", "prueba")
PARO_AUTOMATICO_S = {"contraccion": 75, "reposo": 10, "prueba": 75}
EDAD_MIN, EDAD_MAX = 18, 40
ANGULO_DEFECTO = 90

# Campos del participante: (clave en el CSV, etiqueta en pantalla)
CAMPOS_SUJETO = (
    ("edad", "Edad (años)"),
    ("sexo", "Sexo"),
    ("lateralidad", "Lateralidad"),
    ("brazo_evaluado", "Brazo evaluado"),
    ("carga_kg", "Carga de la mancuerna (kg)"),
    ("angulo_codo_grados", "Ángulo del codo (°)"),
    ("temperatura_ambiente_c", "Temperatura ambiente (°C)"),
    ("actividad_fisica", "Actividad física habitual"),
)
OPCIONES_CAMPO = {
    "sexo": ("F", "M", "Prefiero no decir"),
    "lateralidad": ("diestro", "zurdo", "ambidiestro"),
    "brazo_evaluado": ("derecho", "izquierdo"),
}
CAMPOS_NUMERICOS = ("edad", "carga_kg", "angulo_codo_grados", "temperatura_ambiente_c")
OPCIONES_BORG = ("", "0", "0.5") + tuple(str(i) for i in range(1, 11))
OPCIONES_MOTIVO = ("", "fallo técnico", "60 s alcanzados", "dolor o molestia",
                   "retiro voluntario", "otro")

LISTA_VERIFICACION = (
    "Consentimiento informado firmado",
    "Laptop desconectada del cargador",
    "Sin otros equipos conectados a la red eléctrica (osciloscopio, etc.)",
    "Piel limpia y electrodos colocados según SENIAM",
    "Sistema calibrado con el brazo relajado",
)

# Control de calidad
MAX_PERDIDAS_PCT = 1.0
MIN_CONTRACCION_S = 10.0
DESCANSO_MIN = 3
MSG_REPETIR = (f"Se sugiere repetir el registro después de un descanso de al "
               f"menos {DESCANSO_MIN} minutos.")

EVENTO_INICIO = "inicio_contraccion"
EVENTO_FIN = "fin_contraccion"
COLUMNAS_CSV = ("t_s", "seq", "t_esp_ms", "adc", "emg", "evento")
COLUMNAS_BITACORA = ("archivo", "sujeto", "ensayo", "tipo", "fecha", "duracion_s",
                     "muestras_recibidas", "muestras_perdidas", "frecuencia_efectiva_hz",
                     "carga_kg", "borg_inicial", "borg_final", "motivo_terminacion",
                     "estado", "observaciones")
SUFIJOS_NOMBRE = ("",) + tuple(f"_{c}" for c in "bcdefghijklmnopqrstuvwxyz")

# Simulador
PROB_PERDIDA_SIM = 0.002      # probabilidad de "perder" un bloque en el simulador
ARRANQUE_SIM_MS = 300         # millis() simulado al terminar el setup()

# Colores
AZUL = "#1f4e9c"
GRIS = "#7f7f7f"
ROJO = "#c62828"
VERDE = "#2e7d32"
NARANJA = "#e65100"


# ============================================================================
# Utilidades
# ============================================================================
def parsear_dato(texto: str) -> tuple[int, int, float, float] | None:
    """Convierte 'D,seq,t_ms,adc,emg' en una tupla; None si la línea está mal."""
    partes = texto.split(",")
    if len(partes) != 5 or partes[0] != "D":
        return None
    try:
        return int(partes[1]), int(partes[2]), float(partes[3]), float(partes[4])
    except ValueError:
        return None


def parsear_clave_valor(texto: str) -> dict[str, str]:
    """'#CAL,basal=1890.2,ruido=2.31' -> {'basal': '1890.2', 'ruido': '2.31'}"""
    resultado = {}
    for parte in texto.split(",")[1:]:
        if "=" in parte:
            clave, valor = parte.split("=", 1)
            resultado[clave.strip()] = valor.strip()
    return resultado


def a_float(texto: str) -> float | None:
    """Número con punto o coma decimal; None si está vacío o no es número."""
    try:
        return float(str(texto).strip().replace(",", "."))
    except ValueError:
        return None


def una_linea(valor: object) -> str:
    """Quita saltos de línea para que cada metadato ocupe una sola línea."""
    return " / ".join(p.strip() for p in str(valor).splitlines() if p.strip())


def normalizar_sujeto(texto: str) -> str | None:
    """'s3', '3', 'S03' -> 'S03'. None si no es un código válido."""
    m = re.fullmatch(r"[sS]?(\d{1,3})", texto.strip())
    if not m or int(m.group(1)) == 0:
        return None
    return f"S{int(m.group(1)):02d}"


def formatear_reloj(segundos: float) -> str:
    segundos = max(0.0, segundos)
    minutos = int(segundos // 60)
    return f"{minutos:02d}:{segundos - minutos * 60:04.1f}"


def es_puerto_ocupado(error: Exception) -> bool:
    """True si el error al abrir indica que otro programa tiene el puerto."""
    if getattr(error, "errno", None) in (errno.EBUSY, errno.EAGAIN):
        return True
    texto = str(error).lower()
    return "busy" in texto or "exclusively lock" in texto or "temporarily unavailable" in texto


def listar_puertos() -> list[str]:
    return sorted(p.device for p in serial.tools.list_ports.comports())


def puerto_preferido(puertos: list[str]) -> str:
    """El primer puerto que parezca el ESP32; "" si ninguno lo parece
    (así no se preselecciona, por ejemplo, el puerto de Bluetooth)."""
    for p in puertos:
        if any(patron.lower() in p.lower() for patron in PATRONES_PUERTO):
            return p
    return ""


# ============================================================================
# Archivos: sujetos, ensayos, CSV y bitácora
# ============================================================================
def siguiente_sujeto(carpeta_base: Path) -> str:
    """Propone el siguiente código S## según las carpetas que ya existen."""
    numeros = [int(m.group(1)) for d in carpeta_base.glob("S*")
               if d.is_dir() and (m := re.fullmatch(r"S(\d+)", d.name))]
    return f"S{max(numeros, default=0) + 1:02d}"


def siguiente_ensayo(carpeta_base: Path, sujeto: str, tipo: str) -> str:
    """E01, E02... contando los archivos de ese sujeto y tipo."""
    patron = re.compile(rf"^{re.escape(sujeto)}_E(\d+)_{re.escape(tipo)}_")
    numeros = [int(m.group(1)) for f in (carpeta_base / sujeto).glob("*.csv")
               if (m := patron.match(f.name))]
    return f"E{max(numeros, default=0) + 1:02d}"


def leer_metadatos(ruta: Path) -> dict[str, str]:
    """Lee el encabezado '# clave: valor' de un CSV de registro."""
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


def metadatos_ultimo_registro(carpeta_base: Path, sujeto: str) -> dict[str, str]:
    """Metadatos del registro más reciente del sujeto ({} si no tiene)."""
    archivos = sorted((carpeta_base / sujeto).glob(f"{sujeto}_E*.csv"),
                      key=lambda p: p.stat().st_mtime)
    if not archivos:
        return {}
    try:
        return leer_metadatos(archivos[-1])
    except OSError:
        return {}


def escribir_csv_registro(carpeta: Path, nombre_base: str,
                          metadatos: dict[str, object], grab: Grabacion) -> Path:
    """Escribe el CSV del registro sin sobrescribir nunca un archivo existente.

    Si el nombre ya existe agrega _b, _c, ... La apertura en modo 'x' falla si
    el archivo existe, así que no hay forma de pisar otro registro.
    """
    carpeta.mkdir(parents=True, exist_ok=True)
    eventos = grab.columna_eventos()
    t0 = grab.t_esp[0]
    for sufijo in SUFIJOS_NOMBRE:
        ruta = carpeta / f"{nombre_base}{sufijo}.csv"
        try:
            archivo = open(ruta, "x", encoding="utf-8", newline="")
        except FileExistsError:
            continue
        with archivo:
            for clave, valor in metadatos.items():
                archivo.write(f"# {clave}: {una_linea(valor)}\n")
            archivo.write(",".join(COLUMNAS_CSV) + "\n")
            for seq, t_esp, adc, emg, ev in zip(grab.seq, grab.t_esp, grab.adc,
                                                 grab.emg, eventos):
                archivo.write(f"{(t_esp - t0) / 1000:.3f},{seq},{t_esp},"
                              f"{adc:.1f},{emg:.1f},{ev}\n")
        return ruta
    raise FileExistsError(f"Ya existen demasiados archivos llamados {nombre_base}*.csv")


def agregar_a_bitacora(carpeta_base: Path, fila: dict[str, object]) -> Path:
    """Agrega una fila a la bitácora general (la crea con encabezado si no existe)."""
    ruta = carpeta_base / NOMBRE_BITACORA
    nueva = not ruta.exists() or ruta.stat().st_size == 0
    # utf-8-sig (con BOM) solo al crearla: así Excel muestra bien los acentos
    with open(ruta, "a", encoding="utf-8-sig" if nueva else "utf-8", newline="") as f:
        escritor = csv.DictWriter(f, fieldnames=COLUMNAS_BITACORA, extrasaction="ignore")
        if nueva:
            escritor.writeheader()
        escritor.writerow({k: una_linea(v) for k, v in fila.items()})
    return ruta


def verificar_csv(ruta: Path, n_esperado: int) -> str | None:
    """Relee el archivo con pandas tal como se usará en el análisis."""
    try:
        df = pd.read_csv(ruta, comment="#")
    except Exception as e:  # noqa: BLE001 - cualquier fallo de lectura se reporta
        return f"No se pudo releer el archivo con pandas: {e}"
    if tuple(df.columns) != COLUMNAS_CSV:
        return f"Columnas inesperadas: {list(df.columns)}"
    if len(df) != n_esperado:
        return f"Se esperaban {n_esperado} filas y se leyeron {len(df)}"
    return None


# ============================================================================
# Registro en memoria y control de calidad (sin interfaz)
# ============================================================================
class Grabacion:
    """Muestras y eventos de un registro en curso."""

    def __init__(self, sujeto: str, ensayo: str, tipo: str, puerto: str, origen: str,
                 linea_info: str, linea_cal: str, umbral: float | None,
                 paro_s: float | None, inicio: datetime | None = None):
        self.sujeto, self.ensayo, self.tipo = sujeto, ensayo, tipo
        self.puerto, self.origen = puerto, origen
        self.linea_info, self.linea_cal, self.umbral = linea_info, linea_cal, umbral
        self.paro_s = paro_s
        self.inicio = inicio or datetime.now()
        self.seq: list[int] = []
        self.t_esp: list[int] = []
        self.adc: list[float] = []
        self.emg: list[float] = []
        # Diferencia mínima (hora PC - hora placa) en ms: sirve para ubicar los
        # eventos (marcados con la hora de la PC) en la muestra más cercana.
        self.desfase_ms = math.inf
        self.eventos: list[tuple[str, float]] = []       # (nombre, hora PC en ms)
        self.recalibraciones: list[str] = []             # #CAL recibidas durante el registro

    # ---- muestras ----
    def agregar(self, seq: int, t_esp_ms: int, adc: float, emg: float,
                t_host_ms: float) -> bool:
        """Agrega una muestra. False si seq o el tiempo retroceden (la placa se reinició)."""
        if self.seq and (seq <= self.seq[-1] or t_esp_ms < self.t_esp[-1]):
            return False
        self.seq.append(seq)
        self.t_esp.append(t_esp_ms)
        self.adc.append(adc)
        self.emg.append(emg)
        self.desfase_ms = min(self.desfase_ms, t_host_ms - t_esp_ms)
        return True

    @property
    def n(self) -> int:
        return len(self.seq)

    @property
    def duracion_s(self) -> float:
        return (self.t_esp[-1] - self.t_esp[0]) / 1000 if self.n > 1 else 0.0

    @property
    def perdidas(self) -> int:
        """Bloques que faltan según los huecos en seq."""
        if self.n < 2:
            return 0
        saltos = np.diff(np.asarray(self.seq, dtype=np.int64))
        return int(np.sum(saltos[saltos > 1] - 1))

    @property
    def frecuencia_hz(self) -> float:
        return (self.n - 1) / self.duracion_s if self.duracion_s > 0 else 0.0

    # ---- eventos ----
    def marcar_evento(self, nombre: str, t_host_ms: float) -> None:
        self.eventos.append((nombre, t_host_ms))

    def tiene_evento(self, nombre: str) -> bool:
        return any(n == nombre for n, _ in self.eventos)

    def t_esp_de_host(self, t_host_ms: float) -> float:
        """Convierte una hora de la PC (ms) a la hora equivalente de la placa (ms)."""
        if math.isinf(self.desfase_ms):
            return float(self.t_esp[-1]) if self.t_esp else 0.0
        return t_host_ms - self.desfase_ms

    def indices_eventos(self) -> dict[str, int]:
        """Índice de la muestra más cercana a cada evento (sin repetir muestra)."""
        if not self.n:
            return {}
        t = np.asarray(self.t_esp, dtype=float)
        ocupados: set[int] = set()
        indices = {}
        for nombre, t_host in self.eventos:
            objetivo = self.t_esp_de_host(t_host)
            i = int(np.searchsorted(t, objetivo))
            i = min(max(i, 0), self.n - 1)
            if i > 0 and abs(t[i - 1] - objetivo) <= abs(t[i] - objetivo):
                i -= 1
            while i in ocupados and i < self.n - 1:   # dos eventos en la misma muestra
                i += 1
            ocupados.add(i)
            indices[nombre] = i
        return indices

    def columna_eventos(self) -> list[str]:
        columna = [""] * self.n
        for nombre, i in self.indices_eventos().items():
            columna[i] = nombre
        return columna


@dataclass
class Calidad:
    duracion_s: float
    recibidas: int
    perdidas: int
    perdidas_pct: float
    frecuencia_hz: float
    t_inicio_s: float | None
    t_fin_s: float | None
    duracion_contraccion_s: float | None
    emg_max: float
    umbral: float | None
    estado: str
    motivos: list[str]


def evaluar_calidad(grab: Grabacion, motivo_incompleto: str | None = None) -> Calidad:
    """Control de calidad del registro y estado OK / REVISAR / INCOMPLETO."""
    t_s = (np.asarray(grab.t_esp, dtype=float) - grab.t_esp[0]) / 1000
    emg = np.asarray(grab.emg, dtype=float)
    idx = grab.indices_eventos()
    i_ini, i_fin = idx.get(EVENTO_INICIO), idx.get(EVENTO_FIN)
    t_ini = float(t_s[i_ini]) if i_ini is not None else None
    t_fin = float(t_s[i_fin]) if i_fin is not None else None
    dur_contr = t_fin - t_ini if (t_ini is not None and t_fin is not None) else None

    # El máximo se busca dentro de la contracción si está marcada completa
    segmento = emg[i_ini:i_fin + 1] if dur_contr is not None and dur_contr > 0 else emg
    emg_max = float(segmento.max())

    perdidas = grab.perdidas
    pct = 100 * perdidas / (grab.n + perdidas) if grab.n else 0.0

    motivos = []
    if pct > MAX_PERDIDAS_PCT:
        motivos.append(f"Se perdió el {pct:.2f} % de las muestras (máximo {MAX_PERDIDAS_PCT:g} %).")
    if grab.tipo == "contraccion":
        if t_ini is None:
            motivos.append("Falta el evento de inicio de contracción.")
        if t_fin is None:
            motivos.append("Falta el evento de fin de contracción.")
        if dur_contr is not None and dur_contr < MIN_CONTRACCION_S:
            motivos.append(f"La contracción duró {dur_contr:.1f} s (mínimo {MIN_CONTRACCION_S:g} s).")
        if grab.umbral is None:
            motivos.append("No hay calibración (#CAL): no se pudo comparar con el umbral.")
        elif emg_max <= grab.umbral:
            motivos.append("El EMG nunca superó el umbral durante la contracción.")

    if motivo_incompleto:
        estado = "INCOMPLETO"
        motivos.insert(0, f"Registro incompleto: {motivo_incompleto}.")
    else:
        estado = "REVISAR" if motivos else "OK"
    return Calidad(grab.duracion_s, grab.n, perdidas, pct, grab.frecuencia_hz,
                   t_ini, t_fin, dur_contr, emg_max, grab.umbral, estado, motivos)


def texto_calidad(qc: Calidad, tipo: str) -> str:
    """Resumen legible del control de calidad (para la ventana y los avisos)."""
    oblig = "" if tipo == "contraccion" else " (opcional)"

    def evento(t: float | None) -> str:
        return f"sí (t = {t:.2f} s)" if t is not None else "NO"

    filas = [
        ("Duración del registro", f"{qc.duracion_s:.2f} s"),
        ("Muestras recibidas", f"{qc.recibidas}"),
        ("Muestras perdidas", f"{qc.perdidas} ({qc.perdidas_pct:.2f} %)"),
        ("Frecuencia efectiva", f"{qc.frecuencia_hz:.2f} Hz"),
        (f"Inicio de contracción{oblig}", evento(qc.t_inicio_s)),
        (f"Fin de contracción{oblig}", evento(qc.t_fin_s)),
    ]
    if qc.duracion_contraccion_s is not None:
        filas.append(("Duración de la contracción", f"{qc.duracion_contraccion_s:.2f} s"))
    if qc.umbral:
        filas.append(("EMG máximo", f"{qc.emg_max:.1f} (umbral {qc.umbral:.1f}; "
                                    f"{qc.emg_max / qc.umbral:.1f} veces)"))
    else:
        filas.append(("EMG máximo", f"{qc.emg_max:.1f} (sin umbral)"))
    ancho = max(len(etiqueta) for etiqueta, _ in filas) + 2
    return "\n".join(f"{etiqueta + ':':<{ancho}}{valor}" for etiqueta, valor in filas)


# ============================================================================
# Fuentes de datos: placa real (puerto serie) y simulador
# Ambas ponen en la cola:  ("linea", texto, hora_pc_ms)  o  ("error", mensaje)
# ============================================================================
class LectorSerie(threading.Thread):
    """Lee el puerto serie en un hilo aparte para que la interfaz no se congele."""

    def __init__(self, puerto: str, cola: queue.Queue):
        super().__init__(daemon=True, name="lector_serie")
        self.cola = cola
        self._parar = threading.Event()
        # Se abre aquí (en el hilo de la interfaz) para poder avisar si falla.
        # exclusive=True: ningún otro programa podrá abrirlo mientras lo usamos.
        self.ser = serial.Serial(puerto, BAUDIOS, timeout=0.2, exclusive=True)

    def run(self) -> None:
        pendiente = bytearray()
        try:
            while not self._parar.is_set():
                try:
                    datos = self.ser.read(self.ser.in_waiting or 1)
                except (serial.SerialException, OSError, TypeError, AttributeError) as e:
                    if not self._parar.is_set():
                        self.cola.put(("error", str(e) or "el puerto dejó de responder"))
                    return
                if not datos:
                    continue
                t_host_ms = time.monotonic() * 1000
                pendiente.extend(datos)
                while (i := pendiente.find(b"\n")) >= 0:
                    linea = bytes(pendiente[:i]).decode("ascii", errors="replace").strip()
                    del pendiente[:i + 1]
                    if linea:
                        self.cola.put(("linea", linea, t_host_ms))
                if len(pendiente) > 4096:          # basura sin saltos de línea
                    pendiente.clear()
        finally:
            try:
                self.ser.close()
            except Exception:  # noqa: BLE001
                pass

    def escribir(self, datos: bytes) -> None:
        try:
            self.ser.write(datos)
        except (serial.SerialException, OSError) as e:
            self.cola.put(("error", f"no se pudo enviar el comando: {e}"))

    def detener(self) -> None:
        self._parar.set()
        try:
            self.ser.cancel_read()
        except Exception:  # noqa: BLE001
            pass
        self.join(timeout=1.5)


class ModeloSenalSimulada:
    """Señal falsa parecida a la del módulo: reposo con ruido y contracción
    cuya amplitud crece con el tiempo (fatiga). Cada instancia es un 'sujeto'."""

    def __init__(self, rng: np.random.Generator):
        self.rng = rng
        self.basal = 1880 + rng.uniform(-40, 40)
        self.ruido = rng.uniform(1.5, 3.0)
        self.amplitud0 = rng.uniform(35, 80)
        self.fatiga = rng.normal(0.007, 0.004)   # aumento relativo de amplitud por segundo

    def adc(self, t_contraccion_s: float | None) -> float:
        """Promedio de un bloque (cuentas ADC). t_contraccion_s=None: reposo."""
        valor = self.basal + self.rng.normal(0, self.ruido)
        if t_contraccion_s is not None:
            rampa = min(1.0, t_contraccion_s / 0.4)
            ondulacion = 1 + 0.08 * math.sin(2 * math.pi * 0.3 * t_contraccion_s)
            amplitud = (self.amplitud0 * max(0.2, 1 + self.fatiga * t_contraccion_s)
                        * rampa * ondulacion)
            valor += amplitud * self.rng.normal(0, 1)
        return float(min(4095.0, max(0.0, valor)))


class SimuladorPlaca(threading.Thread):
    """Imita al firmware v4: líneas de arranque, #INFO, calibración de 4 s,
    #CAL y luego líneas D a 100 Hz. Responde a los comandos 'c' e 'i'."""

    def __init__(self, cola: queue.Queue, semilla: int | None = None):
        super().__init__(daemon=True, name="simulador")
        self.cola = cola
        self._parar = threading.Event()
        self._desconectar = threading.Event()
        self._comandos: queue.Queue = queue.Queue()
        self._contrayendo = False
        self.modelo = ModeloSenalSimulada(np.random.default_rng(semilla))
        self.rng = self.modelo.rng
        # Estado del "firmware" simulado
        self._seq = 0
        self._t_sig = ARRANQUE_SIM_MS + 10          # millis() del siguiente bloque
        self._calibrado = False
        self._cal_t0: float | None = ARRANQUE_SIM_MS
        self._cal_valores: list[float] = []
        self._basal = self._ruido = self._umbral = 0.0
        self._t_contr0: int | None = None

    # ---- misma interfaz que LectorSerie ----
    def escribir(self, datos: bytes) -> None:
        for c in datos.decode("ascii", errors="ignore").lower():
            self._comandos.put(c)

    def detener(self) -> None:
        self._parar.set()
        self.join(timeout=1.5)

    # ---- solo del simulador ----
    def fijar_contraccion(self, activa: bool) -> None:
        """La app lo llama al marcar inicio/fin para que la señal 'se contraiga'."""
        self._contrayendo = activa

    def simular_desconexion(self) -> None:
        self._desconectar.set()

    def _enviar(self, texto: str) -> None:
        self.cola.put(("linea", texto, time.monotonic() * 1000))

    def _linea_info(self) -> str:
        return f"#INFO,firmware=v4,fs_adc=1000,fs_salida=100,baud={BAUDIOS}"

    def _linea_cal(self) -> str:
        return (f"#CAL,basal={self._basal:.1f},ruido={self._ruido:.2f},"
                f"umbral={self._umbral:.1f}")

    def run(self) -> None:
        reloj0 = time.monotonic()
        self._enviar("ets Jun  8 2016 00:22:57")                       # texto de arranque
        self._enviar("rst:0x1 (POWERON_RESET),boot:0x13 (SPI_FAST_FLASH_BOOT)")
        self._enviar(self._linea_info())
        while not self._parar.is_set():
            if self._desconectar.is_set():
                self.cola.put(("error", "desconexión simulada (cable USB retirado)"))
                return
            ahora = (time.monotonic() - reloj0) * 1000 + ARRANQUE_SIM_MS
            self._atender_comandos(ahora)
            while self._t_sig <= ahora:
                self._generar_bloque(self._t_sig)
                self._t_sig += 10
            self._cerrar_calibracion(ahora)
            time.sleep(0.01)

    def _atender_comandos(self, ahora: float) -> None:
        while not self._comandos.empty():
            c = self._comandos.get()
            if c == "c" and self._cal_t0 is None:
                self._cal_t0, self._cal_valores = ahora, []
            elif c == "i":
                self._enviar(self._linea_info())
                if self._calibrado:
                    self._enviar(self._linea_cal())

    def _generar_bloque(self, t_ms: int) -> None:
        if self._contrayendo:
            if self._t_contr0 is None:
                self._t_contr0 = t_ms
            adc = self.modelo.adc((t_ms - self._t_contr0) / 1000)
        else:
            self._t_contr0 = None
            adc = self.modelo.adc(None)
        seq = self._seq
        self._seq += 1                                  # avanza aunque se "pierda"
        if self._cal_t0 is not None and t_ms - self._cal_t0 >= 500:
            self._cal_valores.append(adc)
        if self._calibrado and self.rng.random() >= PROB_PERDIDA_SIM:
            emg = abs(adc - self._basal)
            self._enviar(f"D,{seq},{t_ms},{adc:.1f},{emg:.1f}")

    def _cerrar_calibracion(self, ahora: float) -> None:
        if self._cal_t0 is None or ahora - self._cal_t0 < 4000:
            return
        if len(self._cal_valores) >= 2:
            v = np.asarray(self._cal_valores)
            self._basal, self._ruido = float(v.mean()), float(v.std())
            self._umbral = max(2.0, 3.0 * self._ruido)
            self._calibrado = True
            self._enviar(self._linea_cal())
        self._cal_t0 = None


# ============================================================================
# Interfaz
# ============================================================================
class AppRegistro:
    def __init__(self, raiz: tk.Tk, simulador: bool, carpeta_base: Path):
        self.raiz = raiz
        self.simulador = simulador
        self.carpeta_base = carpeta_base
        self.cola: queue.Queue = queue.Queue()
        self.fuente: LectorSerie | SimuladorPlaca | None = None
        self.puerto_actual = ""
        self.grabacion: Grabacion | None = None
        self.dialogo_cierre: tk.Toplevel | None = None
        self._guardar_dialogo = None            # función que guarda el registro pendiente
        self.linea_info = ""
        self.linea_cal = ""
        self.cal: dict[str, str] = {}
        self.ultimo_seq: int | None = None
        self.ultimo_dato_host = 0.0
        self.sujeto_aplicado = ""
        self._ultimo_error_mostrado = 0.0
        # Datos de la gráfica (últimos ~15 s)
        self.buf_t: deque[int] = deque(maxlen=1500)
        self.buf_emg: deque[float] = deque(maxlen=1500)
        self.hay_datos_nuevos = False
        self.lineas_evento: list = []           # (Line2D, t_esp_ms)
        self.ylim_sup = ESCALA_MIN_GRAFICA
        self.fondo_grafica = None

        self._crear_variables()
        self._construir_interfaz()
        self._configurar_teclas()
        self.actualizar_puertos()
        self.aplicar_sujeto(siguiente_sujeto(self.carpeta_base))
        self._actualizar_controles()
        self.raiz.protocol("WM_DELETE_WINDOW", self.al_cerrar)
        self._id_cola = self.raiz.after(PERIODO_COLA_MS, self._ciclo_cola)
        self._id_grafica = self.raiz.after(PERIODO_GRAFICA_MS, self._ciclo_grafica)

    # ------------------------------------------------------------------ variables
    def _crear_variables(self) -> None:
        self.v_puerto = tk.StringVar()
        self.v_conexion = tk.StringVar(value="Desconectado")
        self.v_cal = tk.StringVar(value="Calibración: todavía no se recibe #CAL")
        self.v_estado = tk.StringVar(value="Listo. Conecta la placa para empezar.")
        self.v_sujeto = tk.StringVar()
        self.v_aviso_sujeto = tk.StringVar()
        self.v_aviso_edad = tk.StringVar()
        self.vars_sujeto = {clave: tk.StringVar() for clave, _ in CAMPOS_SUJETO}
        self.vars_sujeto["angulo_codo_grados"].set(str(ANGULO_DEFECTO))
        self.vars_sujeto["edad"].trace_add("write", lambda *_: self._revisar_edad())
        self.v_tipo = tk.StringVar(value="contraccion")
        self.v_ensayo = tk.StringVar(value="E01")
        self.vars_ensayo = {clave: tk.StringVar() for clave in
                            ("borg_inicial", "borg_final", "motivo_terminacion")}
        self.v_paro_activo = tk.BooleanVar(value=True)
        self.v_paro_s = tk.StringVar(value=str(PARO_AUTOMATICO_S["contraccion"]))
        self.v_crono = tk.StringVar(value="00:00.0")
        self.v_paro_restante = tk.StringVar()
        self.vars_lista = [tk.BooleanVar(value=False) for _ in LISTA_VERIFICACION]

    # ------------------------------------------------------------------ construcción
    def _construir_interfaz(self) -> None:
        r = self.raiz
        r.title("Registro EMG – SIMULADOR" if self.simulador else "Registro EMG")
        ancho = min(1340, r.winfo_screenwidth() - 40)
        alto = min(820, r.winfo_screenheight() - 70)   # deja lugar a la barra de menús
        r.geometry(f"{ancho}x{alto}+20+30")
        r.minsize(min(1120, ancho), min(720, alto))
        if self.simulador:
            tk.Label(r, text="MODO SIMULADOR – NO ES UN REGISTRO REAL", bg=NARANJA,
                     fg="white", font=("Helvetica", 16, "bold"), pady=6).pack(fill="x")
        ttk.Label(r, textvariable=self.v_estado, anchor="w", padding=(8, 3),
                  relief="sunken").pack(fill="x", side="bottom")
        self._construir_barra_conexion(r)
        cuerpo = ttk.Frame(r, padding=(8, 4))
        cuerpo.pack(fill="both", expand=True)
        cuerpo.columnconfigure(1, weight=1)
        cuerpo.rowconfigure(0, weight=1)
        izq = ttk.Frame(cuerpo)
        izq.grid(row=0, column=0, sticky="ns", padx=(0, 10))
        der = ttk.Frame(cuerpo)
        der.grid(row=0, column=1, sticky="nsew")
        self._construir_formulario(izq)
        self._construir_grafica(der)
        self._construir_controles_grabacion(der)
        self._construir_lista_verificacion(der)

    def _construir_barra_conexion(self, padre: tk.Misc) -> None:
        barra = ttk.Frame(padre, padding=(8, 6, 8, 0))
        barra.pack(fill="x")
        ttk.Label(barra, text="Puerto:").pack(side="left")
        self.cb_puerto = ttk.Combobox(barra, textvariable=self.v_puerto, width=30, state="readonly")
        self.cb_puerto.pack(side="left", padx=4)
        self.btn_actualizar = ttk.Button(barra, text="Actualizar puertos", command=self.actualizar_puertos)
        self.btn_actualizar.pack(side="left", padx=2)
        self.btn_conectar = ttk.Button(barra, text="Conectar", command=self.conectar)
        self.btn_conectar.pack(side="left", padx=2)
        self.btn_desconectar = ttk.Button(barra, text="Desconectar", command=self.desconectar)
        self.btn_desconectar.pack(side="left", padx=2)
        if self.simulador:
            self.btn_sim_desc = ttk.Button(barra, text="Simular desconexión",
                                           command=self._simular_desconexion)
            self.btn_sim_desc.pack(side="left", padx=2)
        self.lbl_conexion = tk.Label(barra, textvariable=self.v_conexion, fg=GRIS,
                                     font=("Helvetica", 13, "bold"))
        self.lbl_conexion.pack(side="left", padx=12)

        barra2 = ttk.Frame(padre, padding=(8, 4, 8, 0))
        barra2.pack(fill="x")
        ttk.Label(barra2, textvariable=self.v_cal, font=("Menlo", 12)).pack(side="left")
        self.btn_recalibrar = ttk.Button(barra2, text="Recalibrar (brazo relajado)",
                                         command=self.recalibrar)
        self.btn_recalibrar.pack(side="left", padx=10)

    def _construir_formulario(self, padre: tk.Misc) -> None:
        lf = ttk.LabelFrame(padre, text="Participante", padding=8)
        lf.pack(fill="x")
        lf.columnconfigure(1, weight=1)
        ttk.Label(lf, text="ID de sujeto").grid(row=0, column=0, sticky="w", pady=2)
        self.ent_sujeto = ttk.Entry(lf, textvariable=self.v_sujeto, width=8)
        self.ent_sujeto.grid(row=0, column=1, sticky="w", pady=2)
        self.ent_sujeto.bind("<Return>", lambda e: self.aplicar_sujeto(self.v_sujeto.get()))
        self.ent_sujeto.bind("<FocusOut>", lambda e: self.aplicar_sujeto(self.v_sujeto.get()))
        self.btn_nuevo_sujeto = ttk.Button(lf, text="Nuevo sujeto", command=self.nuevo_sujeto)
        self.btn_nuevo_sujeto.grid(row=0, column=2, sticky="w", padx=(4, 0))
        ttk.Label(lf, textvariable=self.v_aviso_sujeto, foreground=NARANJA).grid(
            row=1, column=0, columnspan=3, sticky="w")
        for fila, (clave, etiqueta) in enumerate(CAMPOS_SUJETO, start=2):
            ttk.Label(lf, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=2, padx=(0, 6))
            if clave in OPCIONES_CAMPO:
                w = ttk.Combobox(lf, textvariable=self.vars_sujeto[clave], width=17,
                                 values=OPCIONES_CAMPO[clave], state="readonly")
            else:
                w = ttk.Entry(lf, textvariable=self.vars_sujeto[clave], width=19)
            w.grid(row=fila, column=1, columnspan=2 if clave != "edad" else 1, sticky="ew", pady=2)
            if clave == "edad":
                ttk.Label(lf, textvariable=self.v_aviso_edad, foreground=NARANJA).grid(
                    row=fila, column=2, sticky="w", padx=(4, 0))

        le = ttk.LabelFrame(padre, text="Ensayo", padding=8)
        le.pack(fill="x", pady=(8, 0))
        le.columnconfigure(1, weight=1)
        ttk.Label(le, text="Tipo de registro").grid(row=0, column=0, sticky="w", pady=2, padx=(0, 6))
        self.cb_tipo = ttk.Combobox(le, textvariable=self.v_tipo, values=TIPOS_REGISTRO,
                                    state="readonly", width=17)
        self.cb_tipo.grid(row=0, column=1, sticky="ew", pady=2)
        self.cb_tipo.bind("<<ComboboxSelected>>", lambda e: self._al_cambiar_tipo(), add="+")
        ttk.Label(le, text="Número de ensayo").grid(row=1, column=0, sticky="w", pady=2)
        ttk.Label(le, textvariable=self.v_ensayo, font=("Helvetica", 13, "bold")).grid(
            row=1, column=1, sticky="w", pady=2)
        filas = (("borg_inicial", "Borg CR10 al inicio", OPCIONES_BORG),
                 ("borg_final", "Borg CR10 al final", OPCIONES_BORG),
                 ("motivo_terminacion", "Motivo de terminación", OPCIONES_MOTIVO))
        for fila, (clave, etiqueta, opciones) in enumerate(filas, start=2):
            ttk.Label(le, text=etiqueta).grid(row=fila, column=0, sticky="w", pady=2)
            ttk.Combobox(le, textvariable=self.vars_ensayo[clave], values=opciones,
                         state="readonly", width=17).grid(row=fila, column=1, sticky="ew", pady=2)
        ttk.Label(le, text="Observaciones").grid(row=5, column=0, sticky="nw", pady=2)
        self.txt_obs = tk.Text(le, height=4, width=24, wrap="word", font=("Helvetica", 12))
        self.txt_obs.grid(row=5, column=1, sticky="ew", pady=2)

        lp = ttk.LabelFrame(padre, text="Paro automático", padding=8)
        lp.pack(fill="x", pady=(8, 0))
        self.chk_paro = ttk.Checkbutton(lp, text="Detener a los", variable=self.v_paro_activo)
        self.chk_paro.pack(side="left")
        self.ent_paro = ttk.Entry(lp, textvariable=self.v_paro_s, width=5)
        self.ent_paro.pack(side="left", padx=4)
        ttk.Label(lp, text="s de registro").pack(side="left")

        # Al elegir una opción en una lista, soltar el foco para que funcionen
        # la barra espaciadora y las teclas I / F.
        for cb in self._todos(padre, ttk.Combobox):
            cb.bind("<<ComboboxSelected>>", lambda e: self.raiz.focus_set(), add="+")

    def _construir_grafica(self, padre: tk.Misc) -> None:
        self.fig = Figure(figsize=(8, 3.6), dpi=100, layout="constrained")
        self.ax = self.fig.add_subplot(111)
        self.ax.set_xlim(-VENTANA_GRAFICA_S, 0)
        self.ax.set_ylim(0, self.ylim_sup)
        self.ax.set_xlabel("Tiempo (s, 0 = ahora)")
        self.ax.set_ylabel("EMG |adc − basal| (cuentas)")
        self.ax.grid(True, color="#dddddd", lw=0.6)
        # animated=True: estas líneas se redibujan solas (blitting), sin repintar ejes
        self.linea_emg, = self.ax.plot([], [], color=AZUL, lw=1.0, animated=True)
        self.linea_umbral = self.ax.axhline(0, color=GRIS, ls="--", lw=1.2, animated=True)
        self.linea_umbral.set_visible(False)
        self.canvas = FigureCanvasTkAgg(self.fig, master=padre)
        self.canvas.get_tk_widget().pack(fill="both", expand=True)
        self.canvas.get_tk_widget().bind("<Button-1>", lambda e: self.raiz.focus_set())
        self.canvas.mpl_connect("draw_event", self._al_dibujar_fondo)

    def _construir_controles_grabacion(self, padre: tk.Misc) -> None:
        botones = ttk.Frame(padre, padding=(0, 6, 0, 0))
        botones.pack(fill="x")
        self.btn_grabar = ttk.Button(botones, text="● Grabar  [espacio]", command=self.iniciar_grabacion)
        self.btn_inicio = ttk.Button(botones, text="Marcar inicio de contracción  [I]",
                                     command=lambda: self.marcar_evento(EVENTO_INICIO))
        self.btn_fin = ttk.Button(botones, text="Marcar fin / fallo  [F]",
                                  command=lambda: self.marcar_evento(EVENTO_FIN))
        self.btn_detener = ttk.Button(botones, text="■ Detener  [espacio]", command=self.detener_grabacion)
        for b in (self.btn_grabar, self.btn_inicio, self.btn_fin, self.btn_detener):
            b.pack(side="left", padx=(0, 6), ipady=4)

        reloj = ttk.Frame(padre, padding=(0, 4))
        reloj.pack(fill="x")
        self.lbl_grabando = tk.Label(reloj, text="  DETENIDO  ", bg="#e0e0e0", fg=GRIS,
                                     font=("Helvetica", 20, "bold"), padx=6, pady=4)
        self.lbl_grabando.pack(side="left")
        self.lbl_crono = tk.Label(reloj, textvariable=self.v_crono, font=("Menlo", 40, "bold"), fg=GRIS)
        self.lbl_crono.pack(side="left", padx=16)
        ttk.Label(reloj, textvariable=self.v_paro_restante, font=("Helvetica", 13)).pack(side="left")

    def _construir_lista_verificacion(self, padre: tk.Misc) -> None:
        lf = ttk.LabelFrame(padre, text="Lista de verificación previa (todas son necesarias para grabar)",
                            padding=8)
        lf.pack(fill="x", pady=(4, 0))
        self.chks_lista = []
        for i, (texto, var) in enumerate(zip(LISTA_VERIFICACION, self.vars_lista)):
            chk = ttk.Checkbutton(lf, text=texto, variable=var, command=self._actualizar_controles)
            chk.grid(row=i // 2, column=i % 2, sticky="w", padx=(0, 20), pady=1)
            self.chks_lista.append(chk)

    @staticmethod
    def _todos(padre: tk.Misc, clase: type) -> list:
        """Todos los widgets de una clase dentro de 'padre' (recursivo)."""
        encontrados = []
        for hijo in padre.winfo_children():
            if isinstance(hijo, clase):
                encontrados.append(hijo)
            encontrados.extend(AppRegistro._todos(hijo, clase))
        return encontrados

    # ------------------------------------------------------------------ teclado
    def _configurar_teclas(self) -> None:
        r = self.raiz
        # Que la barra espaciadora no "presione" botones ni casillas con foco:
        # solo la usa el atajo Grabar / Detener.
        for clase in ("TButton", "TCheckbutton", "TRadiobutton"):
            r.bind_class(clase, "<KeyPress-space>", lambda e: None)
        r.bind_all("<KeyPress-space>", self._tecla_espacio)
        for tecla in ("i", "I"):
            r.bind_all(f"<KeyPress-{tecla}>", lambda e: self._tecla_evento(EVENTO_INICIO))
        for tecla in ("f", "F"):
            r.bind_all(f"<KeyPress-{tecla}>", lambda e: self._tecla_evento(EVENTO_FIN))
        r.bind_all("<Escape>", lambda e: r.focus_set())

    def _escribiendo_en_campo(self) -> bool:
        try:
            w = self.raiz.focus_get()
        except (KeyError, tk.TclError):
            return False
        if isinstance(w, ttk.Combobox):
            return "readonly" not in w.state()
        return isinstance(w, (tk.Entry, ttk.Entry, tk.Text, tk.Spinbox))

    def _tecla_espacio(self, _evento=None) -> None:
        if self._escribiendo_en_campo() or self.dialogo_cierre is not None:
            return
        if self.grabacion is not None:
            self.detener_grabacion()
        elif "disabled" not in self.btn_grabar.state():
            self.iniciar_grabacion()

    def _tecla_evento(self, nombre: str) -> None:
        if self._escribiendo_en_campo() or self.dialogo_cierre is not None:
            return
        self.marcar_evento(nombre)

    # ------------------------------------------------------------------ conexión
    def actualizar_puertos(self) -> None:
        if self.simulador:
            self.cb_puerto.configure(values=["SIMULADOR"])
            self.v_puerto.set("SIMULADOR")
            return
        puertos = listar_puertos()
        self.cb_puerto.configure(values=puertos)
        if self.v_puerto.get() not in puertos:
            self.v_puerto.set(puerto_preferido(puertos))
        if not self.v_puerto.get():
            self.v_estado.set("No se encontró el puerto del ESP32 (usbserial / SLAB / wchusbserial). "
                              "Revisa el cable USB y el driver CP210x, y presiona «Actualizar puertos».")

    def conectar(self) -> None:
        if self.fuente is not None:
            return
        if self.simulador:
            self.fuente = SimuladorPlaca(self.cola)
            self.puerto_actual = "simulador"
        else:
            puerto = self.v_puerto.get()
            if not puerto:
                messagebox.showerror("Sin puerto", "Elige un puerto. Si no aparece ninguno, "
                                     "revisa el cable USB y presiona «Actualizar puertos».")
                return
            try:
                self.fuente = LectorSerie(puerto, self.cola)
            except (serial.SerialException, OSError, ValueError) as e:
                if es_puerto_ocupado(e):
                    messagebox.showerror("Puerto ocupado", MSG_PUERTO_OCUPADO)
                else:
                    messagebox.showerror("No se pudo conectar", f"No se pudo abrir {puerto}.\n\n{e}")
                return
            self.puerto_actual = puerto
        # Vaciar lo que haya quedado de una conexión anterior
        while not self.cola.empty():
            self.cola.get_nowait()
        self.linea_info, self.linea_cal, self.cal = "", "", {}
        self.v_cal.set("Calibración: esperando #CAL…")
        self.ultimo_seq = None
        self.ultimo_dato_host = time.monotonic() * 1000
        self._limpiar_grafica()
        self.fuente.start()
        self.v_conexion.set(f"Conectado: {self.puerto_actual}")
        self.lbl_conexion.configure(fg=VERDE)
        self.v_estado.set("Conectado. Si la placa se reinicia, calibra 4 s: mantén el brazo relajado.")
        # Si la placa no se reinició al abrir el puerto, pedirle #INFO y #CAL
        self.raiz.after(1500, self._pedir_info_si_falta)
        self.raiz.after(6000, self._pedir_info_si_falta)
        self._actualizar_controles()

    def _pedir_info_si_falta(self) -> None:
        if self.fuente is not None and not self.linea_cal:
            self.fuente.escribir(b"i")

    def desconectar(self) -> None:
        if self.fuente is None or self.grabacion is not None:
            return
        self.fuente.detener()
        self.fuente = None
        self.v_conexion.set("Desconectado")
        self.lbl_conexion.configure(fg=GRIS)
        self.v_estado.set("Desconectado.")
        self._actualizar_controles()

    def recalibrar(self) -> None:
        if self.fuente is None or self.grabacion is not None:
            return
        self.fuente.escribir(b"c")
        self.v_estado.set("Recalibrando: mantén el brazo RELAJADO 4 s…")

    def _simular_desconexion(self) -> None:
        if isinstance(self.fuente, SimuladorPlaca):
            self.fuente.simular_desconexion()

    def _al_perder_conexion(self, mensaje: str) -> None:
        """La placa se desconectó (o falló el puerto). Nunca debe cerrar la app."""
        if self.fuente is not None:
            self.fuente.detener()
        self.fuente = None
        self.v_conexion.set("SIN CONEXIÓN")
        self.lbl_conexion.configure(fg=ROJO)
        if self.grabacion is not None:
            self._finalizar_sin_dialogo(f"se perdió la conexión con la placa ({mensaje})",
                                        incompleto=True)
        else:
            self.v_estado.set(f"Se perdió la conexión con la placa: {mensaje}")
            messagebox.showwarning("Conexión perdida",
                                   f"Se perdió la conexión con la placa.\n\n{mensaje}\n\n"
                                   "Revisa el cable USB y vuelve a conectar.")
        self._actualizar_controles()

    # ------------------------------------------------------------------ líneas recibidas
    def _ciclo_cola(self) -> None:
        try:
            for _ in range(5000):
                try:
                    mensaje = self.cola.get_nowait()
                except queue.Empty:
                    break
                if mensaje[0] == "linea":
                    self._procesar_linea(mensaje[1], mensaje[2])
                elif mensaje[0] == "error":
                    self._al_perder_conexion(mensaje[1])
        except Exception as e:  # noqa: BLE001 - la app no debe caerse por un error inesperado
            self._reportar_error(e)
        finally:
            self._id_cola = self.raiz.after(PERIODO_COLA_MS, self._ciclo_cola)

    def _procesar_linea(self, texto: str, t_host_ms: float) -> None:
        if texto.startswith("D,"):
            dato = parsear_dato(texto)
            if dato is not None:
                self._procesar_dato(*dato, t_host_ms)
        elif texto.startswith("#CAL"):
            self.linea_cal = texto
            self.cal = parsear_clave_valor(texto)
            self.v_cal.set(f"Calibración ({datetime.now():%H:%M:%S}):  basal {self.cal.get('basal', '?')}"
                           f"  ·  ruido {self.cal.get('ruido', '?')}  ·  umbral {self.cal.get('umbral', '?')}"
                           "   (umbral = línea gris punteada)")
            self.v_estado.set("Calibración recibida.")
            if self.grabacion is not None:
                self.grabacion.recalibraciones.append(
                    f"t={self.grabacion.duracion_s:.2f} s: {texto}")
            self.hay_datos_nuevos = True
        elif texto.startswith("#INFO"):
            self.linea_info = texto
        elif texto.startswith("#AVISO"):
            self.v_estado.set(f"Aviso de la placa: {texto[1:]}")
        # Cualquier otra línea (texto de arranque del ESP32, basura) se ignora.

    def _procesar_dato(self, seq: int, t_esp: int, adc: float, emg: float, t_host_ms: float) -> None:
        if self.ultimo_seq is not None and seq <= self.ultimo_seq:
            # seq volvió a empezar: la placa se reinició
            self._limpiar_grafica()
            if self.grabacion is not None:
                self._finalizar_sin_dialogo("la placa se reinició durante el registro", incompleto=True)
        self.ultimo_seq = seq
        self.ultimo_dato_host = t_host_ms
        self.buf_t.append(t_esp)
        self.buf_emg.append(emg)
        self.hay_datos_nuevos = True
        grab = self.grabacion
        if grab is None:
            return
        grab.agregar(seq, t_esp, adc, emg, t_host_ms)
        if grab.paro_s is not None and grab.duracion_s >= grab.paro_s:
            self.detener_grabacion(automatico=True)

    # ------------------------------------------------------------------ sujeto y ensayo
    def nuevo_sujeto(self) -> None:
        self.aplicar_sujeto(siguiente_sujeto(self.carpeta_base))

    def aplicar_sujeto(self, texto: str) -> None:
        """Cambia de sujeto: reinicia la lista de verificación y carga sus datos."""
        if self.grabacion is not None:
            self.v_sujeto.set(self.sujeto_aplicado)
            return
        sujeto = normalizar_sujeto(texto)
        if sujeto is None:
            self.v_aviso_sujeto.set("ID no válido: usa S01, S02, …")
            return
        self.v_aviso_sujeto.set("")
        self.v_sujeto.set(sujeto)
        if sujeto == self.sujeto_aplicado:
            return
        self.sujeto_aplicado = sujeto
        for var in self.vars_lista:
            var.set(False)
        previos = metadatos_ultimo_registro(self.carpeta_base, sujeto)
        for clave, var in self.vars_sujeto.items():
            var.set(previos.get(clave, ""))
        if not self.vars_sujeto["angulo_codo_grados"].get():
            self.vars_sujeto["angulo_codo_grados"].set(str(ANGULO_DEFECTO))
        self._limpiar_campos_ensayo()
        self._actualizar_ensayo()
        if previos:
            self.v_estado.set(f"{sujeto}: se cargaron los datos de su último registro. Revísalos.")
        else:
            self.v_estado.set(f"Sujeto {sujeto}. Completa sus datos y la lista de verificación.")
        self._actualizar_controles()

    def _actualizar_ensayo(self) -> None:
        if self.sujeto_aplicado:
            self.v_ensayo.set(siguiente_ensayo(self.carpeta_base, self.sujeto_aplicado, self.v_tipo.get()))

    def _al_cambiar_tipo(self) -> None:
        self.v_paro_s.set(str(PARO_AUTOMATICO_S.get(self.v_tipo.get(), 75)))
        self._actualizar_ensayo()

    def _revisar_edad(self) -> None:
        texto = self.vars_sujeto["edad"].get().strip()
        edad = a_float(texto)
        if not texto:
            self.v_aviso_edad.set("")
        elif edad is None:
            self.v_aviso_edad.set("no es un número")
        elif not EDAD_MIN <= edad <= EDAD_MAX:
            self.v_aviso_edad.set(f"⚠ fuera de {EDAD_MIN}–{EDAD_MAX}")
        else:
            self.v_aviso_edad.set("")

    def _observaciones(self) -> str:
        return self.txt_obs.get("1.0", "end").strip()

    def _limpiar_campos_ensayo(self) -> None:
        for var in self.vars_ensayo.values():
            var.set("")
        self.txt_obs.delete("1.0", "end")

    # ------------------------------------------------------------------ grabación
    def _validar_antes_de_grabar(self) -> str | None:
        """Devuelve un mensaje de error, o None si se puede grabar."""
        sujeto = normalizar_sujeto(self.v_sujeto.get())
        if sujeto is None:
            return "El ID de sujeto no es válido (usa S01, S02, …)."
        if sujeto != self.sujeto_aplicado:
            self.aplicar_sujeto(sujeto)
            return ("Cambiaste de sujeto: la lista de verificación se reinició. "
                    "Revísala de nuevo antes de grabar.")
        for clave in CAMPOS_NUMERICOS:
            texto = self.vars_sujeto[clave].get().strip()
            if texto and a_float(texto) is None:
                etiqueta = dict(CAMPOS_SUJETO)[clave]
                return f"«{etiqueta}» debe ser un número (escribiste «{texto}»)."
        if self.v_paro_activo.get():
            paro = a_float(self.v_paro_s.get())
            if paro is None or paro <= 0:
                return "El tiempo de paro automático debe ser un número mayor que 0."
        if not self.linea_cal:
            if self.fuente is not None:
                self.fuente.escribir(b"i")
            return ("Todavía no se recibe la calibración (#CAL) de la placa. "
                    "Espera unos segundos o presiona «Recalibrar (brazo relajado)».")
        if time.monotonic() * 1000 - self.ultimo_dato_host > MAX_SIN_DATOS_PARA_GRABAR_S * 1000:
            return "No están llegando datos de la placa. Revisa la conexión."
        return None

    def iniciar_grabacion(self) -> None:
        if self.grabacion is not None or self.fuente is None or not all(v.get() for v in self.vars_lista):
            return
        error = self._validar_antes_de_grabar()
        if error:
            messagebox.showwarning("No se puede grabar todavía", error)
            return
        tipo = self.v_tipo.get()
        umbral = a_float(self.cal.get("umbral", ""))
        paro = a_float(self.v_paro_s.get()) if self.v_paro_activo.get() else None
        self.grabacion = Grabacion(
            sujeto=self.sujeto_aplicado,
            ensayo=siguiente_ensayo(self.carpeta_base, self.sujeto_aplicado, tipo),
            tipo=tipo, puerto=self.puerto_actual,
            origen="simulador" if self.simulador else "placa",
            linea_info=self.linea_info, linea_cal=self.linea_cal, umbral=umbral, paro_s=paro)
        self.v_ensayo.set(self.grabacion.ensayo)
        self._quitar_lineas_evento()
        self.v_crono.set("00:00.0")
        self.lbl_grabando.configure(text="  ● GRABANDO  ", bg=ROJO, fg="white")
        self.lbl_crono.configure(fg=ROJO)
        self.raiz.focus_set()
        self.v_estado.set(f"Grabando {self.grabacion.sujeto} {self.grabacion.ensayo} {tipo}…  "
                          "I = inicio de contracción · F = fin / fallo · espacio = detener")
        self._actualizar_controles()

    def marcar_evento(self, nombre: str) -> None:
        grab = self.grabacion
        if grab is None or grab.tiene_evento(nombre):
            return
        if nombre == EVENTO_FIN and not grab.tiene_evento(EVENTO_INICIO):
            return
        t_host = time.monotonic() * 1000
        grab.marcar_evento(nombre, t_host)
        t_esp = grab.t_esp_de_host(t_host)
        color = VERDE if nombre == EVENTO_INICIO else ROJO
        linea = self.ax.axvline(0, color=color, ls="-", lw=1.5, animated=True)
        self.lineas_evento.append((linea, t_esp))
        if isinstance(self.fuente, SimuladorPlaca):
            self.fuente.fijar_contraccion(nombre == EVENTO_INICIO)
        t_rel = (t_esp - grab.t_esp[0]) / 1000 if grab.n else 0.0
        texto = "Inicio de contracción" if nombre == EVENTO_INICIO else "Fin de contracción"
        self.v_estado.set(f"{texto} marcado en t ≈ {t_rel:.2f} s.")
        self.hay_datos_nuevos = True
        self._actualizar_controles()

    def _terminar_grabacion(self) -> Grabacion | None:
        """Saca el registro en curso de 'grabando' y deja la interfaz en reposo."""
        grab = self.grabacion
        self.grabacion = None
        self.lbl_grabando.configure(text="  DETENIDO  ", bg="#e0e0e0", fg=GRIS)
        self.lbl_crono.configure(fg=GRIS)
        self.v_paro_restante.set("")
        if isinstance(self.fuente, SimuladorPlaca):
            self.fuente.fijar_contraccion(False)
        self._actualizar_controles()
        if grab is not None and grab.n == 0:
            messagebox.showwarning("Registro vacío", "No se recibió ninguna muestra: no se guardó nada.")
            return None
        return grab

    def detener_grabacion(self, automatico: bool = False) -> None:
        """Detener (botón, barra espaciadora o paro automático): muestra el control
        de calidad, pide los datos finales (Borg final, motivo) y guarda."""
        grab = self._terminar_grabacion()
        if grab is None:
            return
        self._abrir_dialogo_cierre(grab, evaluar_calidad(grab), automatico)

    def _finalizar_sin_dialogo(self, motivo: str, incompleto: bool) -> None:
        """Guarda de inmediato lo grabado (desconexión, reinicio o cierre de ventana)."""
        grab = self._terminar_grabacion()
        if grab is None:
            return
        qc = evaluar_calidad(grab, motivo if incompleto else None)
        # El motivo también queda en las observaciones (se ve en la bitácora)
        ruta = self._guardar(grab, qc, f"{self._observaciones()} [{motivo}]".strip())
        titulo = "Registro INCOMPLETO" if incompleto else "Registro guardado"
        texto = (f"{motivo[0].upper() + motivo[1:]}.\n\nSe guardó lo grabado hasta ese momento"
                 + (f" en:\n{ruta}" if ruta else "") + f"\n\nEstado: {qc.estado}\n\n"
                 + texto_calidad(qc, grab.tipo))
        messagebox.showwarning(titulo, texto)

    # ------------------------------------------------------------------ ventana de cierre
    def _abrir_dialogo_cierre(self, grab: Grabacion, qc: Calidad, automatico: bool) -> None:
        d = tk.Toplevel(self.raiz)
        d.title("Control de calidad del registro")
        d.transient(self.raiz)
        d.resizable(False, False)
        self.dialogo_cierre = d
        marco = ttk.Frame(d, padding=16)
        marco.pack(fill="both", expand=True)
        titulo = f"{grab.sujeto} · {grab.ensayo} · {grab.tipo}"
        if automatico:
            titulo += "   (paro automático)"
        ttk.Label(marco, text=titulo, font=("Helvetica", 15, "bold")).pack(anchor="w")
        ttk.Label(marco, text=texto_calidad(qc, grab.tipo), font=("Menlo", 12),
                  justify="left").pack(anchor="w", pady=8)
        color = VERDE if qc.estado == "OK" else NARANJA
        tk.Label(marco, text=f" Estado: {qc.estado} ", bg=color, fg="white",
                 font=("Helvetica", 15, "bold"), padx=6, pady=3).pack(anchor="w")
        if qc.motivos:
            ttk.Label(marco, text="\n".join("• " + m for m in qc.motivos), foreground=NARANJA,
                      wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))
        if qc.estado == "REVISAR":
            ttk.Label(marco, text=MSG_REPETIR, foreground=ROJO, wraplength=560,
                      font=("Helvetica", 13, "bold")).pack(anchor="w", pady=(6, 0))

        campos = ttk.LabelFrame(marco, text="Completa antes de guardar", padding=8)
        campos.pack(fill="x", pady=(12, 8))
        ttk.Label(campos, text="Borg CR10 al final").grid(row=0, column=0, sticky="w", pady=2)
        ttk.Combobox(campos, textvariable=self.vars_ensayo["borg_final"], values=OPCIONES_BORG,
                     state="readonly", width=20).grid(row=0, column=1, sticky="w", pady=2)
        ttk.Label(campos, text="Motivo de terminación").grid(row=1, column=0, sticky="w", pady=2, padx=(0, 8))
        ttk.Combobox(campos, textvariable=self.vars_ensayo["motivo_terminacion"], values=OPCIONES_MOTIVO,
                     state="readonly", width=20).grid(row=1, column=1, sticky="w", pady=2)
        ttk.Label(campos, text="Observaciones").grid(row=2, column=0, sticky="nw", pady=2)
        txt = tk.Text(campos, height=3, width=44, wrap="word", font=("Helvetica", 12))
        txt.insert("1.0", self._observaciones())
        txt.grid(row=2, column=1, sticky="w", pady=2)

        def guardar() -> None:
            if self.dialogo_cierre is None:
                return
            obs = txt.get("1.0", "end").strip()
            self.dialogo_cierre = None
            self._guardar_dialogo = None
            d.grab_release()
            d.destroy()
            ruta = self._guardar(grab, qc, obs)
            if ruta is not None:
                aviso = f"\n\n{MSG_REPETIR}" if qc.estado == "REVISAR" else ""
                messagebox.showinfo("Registro guardado", f"Se guardó en:\n{ruta}\n\n"
                                    f"Estado: {qc.estado}{aviso}")

        ttk.Button(marco, text="Guardar registro", command=guardar).pack(anchor="e")
        d.protocol("WM_DELETE_WINDOW", guardar)      # cerrar la ventana también guarda
        self._guardar_dialogo = guardar

        def tomar_foco() -> None:
            # grab_set falla si la ventana todavía no es visible: reintentar
            if self.dialogo_cierre is not d or not d.winfo_exists():
                return
            try:
                d.grab_set()
            except tk.TclError:
                d.after(50, tomar_foco)
                return
            d.focus_set()

        d.after(10, tomar_foco)

    # ------------------------------------------------------------------ guardar
    def _metadatos(self, grab: Grabacion, qc: Calidad, observaciones: str) -> dict[str, object]:
        meta: dict[str, object] = {
            "registro": "Parche inteligente EMG - biceps braquial",
            "version_app": VERSION_APP,
            "origen": grab.origen,
            "sujeto": grab.sujeto,
            "ensayo": grab.ensayo,
            "tipo_registro": grab.tipo,
            "fecha_inicio": f"{grab.inicio:%Y-%m-%d}",
            "hora_inicio": f"{grab.inicio:%H:%M:%S}",
            "puerto": grab.puerto,
        }
        for clave, var in self.vars_sujeto.items():
            valor = var.get().strip()
            meta[clave] = valor.replace(",", ".") if clave in CAMPOS_NUMERICOS else valor
        for clave, var in self.vars_ensayo.items():
            meta[clave] = var.get().strip()
        meta["observaciones"] = observaciones
        meta["lista_verificacion"] = "completa (" + "; ".join(LISTA_VERIFICACION) + ")"
        meta["paro_automatico_s"] = f"{grab.paro_s:g}" if grab.paro_s is not None else "desactivado"
        meta["info_firmware"] = grab.linea_info or "(no recibida)"
        meta["calibracion"] = grab.linea_cal or "(no recibida)"
        meta["recalibraciones_durante_registro"] = " | ".join(grab.recalibraciones) or "ninguna"
        meta["duracion_s"] = f"{qc.duracion_s:.3f}"
        meta["muestras_recibidas"] = qc.recibidas
        meta["muestras_perdidas"] = qc.perdidas
        meta["perdidas_pct"] = f"{qc.perdidas_pct:.3f}"
        meta["frecuencia_efectiva_hz"] = f"{qc.frecuencia_hz:.3f}"
        meta["t_inicio_contraccion_s"] = f"{qc.t_inicio_s:.3f}" if qc.t_inicio_s is not None else ""
        meta["t_fin_contraccion_s"] = f"{qc.t_fin_s:.3f}" if qc.t_fin_s is not None else ""
        meta["emg_max"] = f"{qc.emg_max:.1f}"
        meta["estado"] = qc.estado
        meta["motivos_estado"] = " ".join(qc.motivos) or "ninguno"
        meta["columnas"] = ("t_s = segundos desde la primera muestra (reloj de la placa); "
                            "seq = número de bloque; t_esp_ms = millis() de la placa; "
                            "adc = promedio de 10 lecturas (cuentas); emg = |adc - basal|; "
                            "evento = inicio_contraccion / fin_contraccion")
        return meta

    def _guardar(self, grab: Grabacion, qc: Calidad, observaciones: str) -> Path | None:
        """Escribe el CSV y la fila de la bitácora. Devuelve la ruta del CSV."""
        nombre = f"{grab.sujeto}_{grab.ensayo}_{grab.tipo}_{grab.inicio:%Y%m%d-%H%M%S}"
        metadatos = self._metadatos(grab, qc, observaciones)
        try:
            ruta = escribir_csv_registro(self.carpeta_base / grab.sujeto, nombre, metadatos, grab)
        except OSError as e:
            # Último recurso: no perder los datos aunque falle la carpeta del estudio
            try:
                ruta = escribir_csv_registro(Path.home(), f"RESCATE_{nombre}", metadatos, grab)
                messagebox.showerror("Error al guardar",
                                     f"No se pudo guardar en {self.carpeta_base}:\n{e}\n\n"
                                     f"Se guardó una copia de rescate en:\n{ruta}\n"
                                     "(no se agregó a la bitácora)")
            except OSError as e2:
                messagebox.showerror("Error al guardar", f"No se pudo guardar el registro:\n{e}\n{e2}")
            return None
        fila = {
            "archivo": ruta.relative_to(self.carpeta_base).as_posix(),
            "sujeto": grab.sujeto, "ensayo": grab.ensayo, "tipo": grab.tipo,
            "fecha": f"{grab.inicio:%Y-%m-%d %H:%M:%S}",
            "duracion_s": f"{qc.duracion_s:.2f}",
            "muestras_recibidas": qc.recibidas, "muestras_perdidas": qc.perdidas,
            "frecuencia_efectiva_hz": f"{qc.frecuencia_hz:.2f}",
            "carga_kg": metadatos["carga_kg"],
            "borg_inicial": metadatos["borg_inicial"], "borg_final": metadatos["borg_final"],
            "motivo_terminacion": metadatos["motivo_terminacion"],
            "estado": qc.estado, "observaciones": observaciones,
        }
        try:
            agregar_a_bitacora(self.carpeta_base, fila)
        except OSError as e:
            messagebox.showerror("Error en la bitácora",
                                 f"El registro se guardó en:\n{ruta}\n\npero no se pudo escribir "
                                 f"la bitácora:\n{e}\n\nAnótalo a mano.")
        problema = verificar_csv(ruta, grab.n)
        if problema:
            messagebox.showerror("Revisión del archivo", f"{ruta}\n\n{problema}")
        self._limpiar_campos_ensayo()
        self._actualizar_ensayo()
        self.v_estado.set(f"Guardado: {fila['archivo']}  ·  estado {qc.estado}")
        return ruta

    # ------------------------------------------------------------------ gráfica
    def _limpiar_grafica(self) -> None:
        self.buf_t.clear()
        self.buf_emg.clear()
        self._quitar_lineas_evento()
        self.hay_datos_nuevos = True

    def _quitar_lineas_evento(self) -> None:
        for linea, _ in self.lineas_evento:
            linea.remove()
        self.lineas_evento.clear()

    def _al_dibujar_fondo(self, _evento) -> None:
        """Tras cada redibujo completo (cambio de tamaño o de escala) se guarda el
        fondo (ejes, cuadrícula, etiquetas) para luego pintar solo las líneas."""
        self.fondo_grafica = self.canvas.copy_from_bbox(self.ax.bbox)
        self._pintar_lineas()

    def _pintar_lineas(self) -> None:
        for artista in [self.linea_emg, self.linea_umbral] + [l for l, _ in self.lineas_evento]:
            if artista.get_visible():
                self.ax.draw_artist(artista)

    def _actualizar_grafica(self) -> None:
        if self.buf_t:
            t = np.fromiter(self.buf_t, dtype=float)
            e = np.fromiter(self.buf_emg, dtype=float)
            t_rel = (t - t[-1]) / 1000
            visibles = t_rel >= -VENTANA_GRAFICA_S - 0.1
            t_rel, e = t_rel[visibles], e[visibles]
            self.linea_emg.set_data(t_rel, e)
            for linea, t_ev in self.lineas_evento:
                x = (t_ev - t[-1]) / 1000
                linea.set_xdata([x, x])
                linea.set_visible(x >= -VENTANA_GRAFICA_S)
            maximo = float(e.max()) if e.size else 0.0
        else:
            self.linea_emg.set_data([], [])
            maximo = 0.0
        umbral = a_float(self.cal.get("umbral", ""))
        if umbral is not None:
            self.linea_umbral.set_ydata([umbral, umbral])
        self.linea_umbral.set_visible(umbral is not None)

        # Escala Y con histéresis: solo cambia (y redibuja todo) si hace falta
        necesario = max(ESCALA_MIN_GRAFICA, 2 * (umbral or 0), 1.15 * maximo)
        if necesario > self.ylim_sup or necesario < 0.4 * self.ylim_sup:
            self.ylim_sup = max(ESCALA_MIN_GRAFICA, necesario * 1.25)
            self.ax.set_ylim(0, self.ylim_sup)
            self.canvas.draw_idle()          # el fondo se vuelve a capturar en draw_event
            return
        if self.fondo_grafica is None:
            self.canvas.draw_idle()
            return
        self.canvas.restore_region(self.fondo_grafica)
        self._pintar_lineas()
        self.canvas.blit(self.ax.bbox)

    def _ciclo_grafica(self) -> None:
        try:
            if self.hay_datos_nuevos:
                self.hay_datos_nuevos = False
                self._actualizar_grafica()
            self._actualizar_cronometro()
            self._vigilar_datos()
        except Exception as e:  # noqa: BLE001
            self._reportar_error(e)
        finally:
            self._id_grafica = self.raiz.after(PERIODO_GRAFICA_MS, self._ciclo_grafica)

    def _actualizar_cronometro(self) -> None:
        grab = self.grabacion
        if grab is None:
            return
        self.v_crono.set(formatear_reloj(grab.duracion_s))
        if grab.paro_s is not None:
            self.v_paro_restante.set(f"Paro automático en {max(0.0, grab.paro_s - grab.duracion_s):.0f} s")
        else:
            self.v_paro_restante.set("Paro automático desactivado")

    def _vigilar_datos(self) -> None:
        if self.fuente is None:
            return
        sin_datos_s = (time.monotonic() * 1000 - self.ultimo_dato_host) / 1000
        if sin_datos_s > AVISO_SIN_DATOS_S:
            self.v_conexion.set(f"Conectado, sin datos hace {sin_datos_s:.0f} s (¿calibrando?)")
            self.lbl_conexion.configure(fg=NARANJA)
        elif len(self.buf_t) > 1:
            t = self.buf_t
            recientes = sum(1 for x in t if x >= t[-1] - 2000) / 2
            self.v_conexion.set(f"Conectado: {self.puerto_actual}  ·  {recientes:.0f} muestras/s")
            self.lbl_conexion.configure(fg=VERDE)

    # ------------------------------------------------------------------ estado de botones
    @staticmethod
    def _habilitar(widget: tk.Misc, activo: bool) -> None:
        if isinstance(widget, tk.Text):
            widget.configure(state="normal" if activo else "disabled")
        elif isinstance(widget, ttk.Combobox):
            widget.state(["!disabled", "readonly"] if activo else ["disabled"])
        else:
            widget.state(["!disabled"] if activo else ["disabled"])

    def _actualizar_controles(self) -> None:
        conectado = self.fuente is not None
        grabando = self.grabacion is not None
        lista_ok = all(v.get() for v in self.vars_lista)
        h = self._habilitar
        h(self.cb_puerto, not conectado and not self.simulador)
        h(self.btn_actualizar, not conectado and not self.simulador)
        h(self.btn_conectar, not conectado)
        h(self.btn_desconectar, conectado and not grabando)
        if self.simulador:
            h(self.btn_sim_desc, conectado)
        h(self.btn_recalibrar, conectado and not grabando)
        h(self.btn_grabar, conectado and not grabando and lista_ok)
        h(self.btn_inicio, grabando and not self.grabacion.tiene_evento(EVENTO_INICIO))
        h(self.btn_fin, grabando and self.grabacion.tiene_evento(EVENTO_INICIO)
          and not self.grabacion.tiene_evento(EVENTO_FIN))
        h(self.btn_detener, grabando)
        for w in (self.ent_sujeto, self.btn_nuevo_sujeto, self.cb_tipo, self.chk_paro,
                  self.ent_paro, *self.chks_lista):
            h(w, not grabando)
        if not grabando and conectado and not lista_ok:
            faltan = sum(not v.get() for v in self.vars_lista)
            self.btn_grabar.configure(text=f"● Grabar  (faltan {faltan} casillas)")
        else:
            self.btn_grabar.configure(text="● Grabar  [espacio]")

    # ------------------------------------------------------------------ errores y cierre
    def _reportar_error(self, error: Exception) -> None:
        """Muestra un error inesperado sin cerrar la app (máximo uno cada 10 s)."""
        traceback.print_exc()
        ahora = time.monotonic()
        if ahora - self._ultimo_error_mostrado > 10:
            self._ultimo_error_mostrado = ahora
            messagebox.showerror("Error inesperado", f"{type(error).__name__}: {error}\n\n"
                                 "La app sigue funcionando. Si estabas grabando, detén y revisa el archivo.")

    def al_cerrar(self) -> None:
        if self._guardar_dialogo is not None:       # había un registro esperando guardarse
            self._guardar_dialogo()
        if self.grabacion is not None:
            seguir = messagebox.askyesno(
                "Se está grabando",
                "Hay un registro en curso.\n\n¿Detenerlo, guardar lo grabado y cerrar la app?")
            if not seguir:
                return
            self._finalizar_sin_dialogo("registro detenido al cerrar la ventana", incompleto=False)
        if self.fuente is not None:
            self.fuente.detener()
            self.fuente = None
        for id_after in (self._id_cola, self._id_grafica):
            self.raiz.after_cancel(id_after)
        self.raiz.destroy()


# ============================================================================
def main() -> int:
    parser = argparse.ArgumentParser(description="App de registro EMG (firmware v4).")
    parser.add_argument("--simulador", action="store_true",
                        help="usar datos falsos, sin placa (se guardan en "
                             f"{CARPETA_SIMULADOR})")
    args = parser.parse_args()

    raiz = tk.Tk()
    carpeta = CARPETA_SIMULADOR if args.simulador else CARPETA_ESTUDIO
    try:
        carpeta.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        raiz.withdraw()
        messagebox.showerror(
            "Sin acceso al Escritorio",
            f"No se pudo crear la carpeta:\n{carpeta}\n\n{e}\n\n"
            "En macOS, permite el acceso a la carpeta Escritorio a la Terminal en:\n"
            "Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas.")
        raiz.destroy()
        return 1
    AppRegistro(raiz, simulador=args.simulador, carpeta_base=carpeta)
    raiz.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
