#!/usr/bin/env python3
"""
Grabación de EMG desde Arduino siguiendo un protocolo con fases guiadas.

Uso básico
    python grabar_emg.py --probar                 # prueba la conexión 3 s, no guarda nada
    python grabar_emg.py --sujeto S01             # graba el protocolo completo de un sujeto
    python grabar_emg.py --sujeto S01 --ensayo cvm   # repite solo un ensayo

Qué guarda (en la carpeta datos/)
    datos/S01/S01_cvm_r2_i1.csv   una fila por muestra: muestra, t_arduino_us, t_s, valor, fase
    datos/participantes.csv       datos de cada sujeto (edad, sexo, lado dominante, consentimiento)
    datos/bitacora.csv            un renglón por intento: fecha, calidad y si se aceptó o se repitió

Requisitos
    pip install pyserial numpy matplotlib
    Cerrar el Serial Plotter/Monitor de Arduino antes de grabar (el puerto solo admite un programa).
"""
import argparse
import csv
import json
import sys
import time
from datetime import datetime
from pathlib import Path

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("Falta pyserial. Instálalo con:  python -m pip install pyserial")

AQUI = Path(__file__).resolve().parent
ADC_MAX = 1023


# ------------------------------------------------------------------ utilidades
def elegir_puerto(puerto):
    if puerto:
        return puerto
    puertos = list(list_ports.comports())
    if not puertos:
        sys.exit("No se encontró ningún puerto serial. ¿Está conectado el Arduino por USB?")
    print("\nPuertos disponibles:")
    for i, p in enumerate(puertos):
        print(f"  [{i}] {p.device}  {p.description}")
    if len(puertos) == 1:
        print(f"Usando {puertos[0].device}")
        return puertos[0].device
    i = int(input("Número del puerto del Arduino: "))
    return puertos[i].device


def abrir(puerto, baudios):
    s = serial.serial_for_url(puerto, baudrate=baudios, timeout=0.2)
    time.sleep(2.0)            # el Arduino se reinicia al abrir el puerto
    s.reset_input_buffer()
    return s


def leer_linea(s):
    """Devuelve (t_us, valor) o None si la línea no es una muestra válida."""
    crudo = s.readline()
    if not crudo:
        return None
    try:
        texto = crudo.decode("ascii").strip()
        if not texto or texto.startswith("#"):
            return None
        t, v = texto.split(",")
        return int(t), int(v)
    except (UnicodeDecodeError, ValueError):
        return "invalida"


def calidad(t_us, valores, invalidas, fs_esperada):
    """Métricas de calidad de un registro."""
    n = len(valores)
    if n < 2:
        return dict(n=n, duracion_s=0, fs_est=0, huecos=0, saturacion_pct=0, lineas_invalidas=invalidas,
                    media=0, desv=0)
    dt = [((b - a) % 2**32) for a, b in zip(t_us[:-1], t_us[1:])]
    dur = sum(dt) / 1e6
    periodo = 1e6 / fs_esperada
    huecos = sum(1 for d in dt if d > 1.5 * periodo)
    sat = sum(1 for v in valores if v <= 2 or v >= ADC_MAX - 2)
    media = sum(valores) / n
    desv = (sum((v - media) ** 2 for v in valores) / n) ** 0.5
    return dict(n=n, duracion_s=round(dur, 3), fs_est=round((n - 1) / dur, 1) if dur else 0, huecos=huecos,
                saturacion_pct=round(100 * sat / n, 2), lineas_invalidas=invalidas,
                media=round(media, 1), desv=round(desv, 1))


def anexar_csv(ruta, fila):
    nuevo = not ruta.exists()
    with ruta.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(fila))
        if nuevo:
            w.writeheader()
        w.writerow(fila)


# ------------------------------------------------------------------ participantes
def registrar_participante(carpeta, sujeto, protocolo):
    ruta = carpeta / "participantes.csv"
    if ruta.exists():
        with ruta.open(encoding="utf-8") as f:
            if any(r["sujeto"] == sujeto for r in csv.DictReader(f)):
                print(f"El sujeto {sujeto} ya está registrado en participantes.csv.")
                return
    print(f"\n=== Registro del participante {sujeto} ===")
    print("Lee en voz alta el consentimiento informado (ver la guía) antes de continuar.")
    if input("¿El participante dio su consentimiento? [s/n]: ").strip().lower() != "s":
        sys.exit("Sin consentimiento no se registra. Fin.")
    fila = dict(
        sujeto=sujeto,
        fecha=datetime.now().strftime("%Y-%m-%d"),
        edad=input("Edad (años): ").strip(),
        sexo=input("Sexo (F/M/otro): ").strip(),
        lado_dominante=input("Lado dominante (D/I): ").strip(),
        musculo=protocolo.get("musculo", ""),
        actividad_fisica=input("Actividad física (ninguna/ocasional/regular): ").strip(),
        notas=input("Notas (vello, cicatrices, lesiones, etc.): ").strip(),
        consentimiento="si",
    )
    anexar_csv(ruta, fila)
    print("Participante guardado.\n")


# ------------------------------------------------------------------ grabación
def grabar_ensayo(s, fases, fs):
    """Graba un ensayo mostrando la fase actual. Devuelve listas de muestras."""
    t_us, valores, etiquetas = [], [], []
    invalidas = 0
    limites, acumulado = [], 0.0
    for nombre, seg in fases:
        acumulado += seg
        limites.append((acumulado, nombre))
    total = acumulado
    s.reset_input_buffer()
    s.readline()                    # descarta la línea que quedó a medias al vaciar el búfer
    inicio = time.monotonic()
    fase_mostrada = None
    while True:
        transcurrido = time.monotonic() - inicio
        if transcurrido >= total:
            break
        fase = next(n for lim, n in limites if transcurrido < lim)
        if fase != fase_mostrada:
            restante = next(lim for lim, n in limites if transcurrido < lim) - transcurrido
            aviso = "  >>> CONTRAE <<<" if fase == "contraccion" else "  ... relaja ..."
            print(f"\a\n[{transcurrido:5.1f} s] {fase.upper():12s}{aviso}  ({restante:.0f} s)")
            fase_mostrada = fase
        r = leer_linea(s)
        if r is None:
            continue
        if r == "invalida":
            invalidas += 1
            continue
        t_us.append(r[0]); valores.append(r[1]); etiquetas.append(fase)
    print("\a[fin del ensayo]")
    return t_us, valores, etiquetas, invalidas


def guardar_registro(ruta, t_us, valores, etiquetas):
    t0 = t_us[0] if t_us else 0
    with ruta.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["muestra", "t_arduino_us", "t_s", "valor", "fase"])
        for i, (t, v, e) in enumerate(zip(t_us, valores, etiquetas)):
            w.writerow([i, t, f"{((t - t0) % 2**32) / 1e6:.6f}", v, e])


def graficar(t_us, valores, etiquetas, titulo):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("(matplotlib no está instalado; se omite la gráfica)")
        return
    t0 = t_us[0]
    t = [((x - t0) % 2**32) / 1e6 for x in t_us]
    fig, ax = plt.subplots(figsize=(11, 3.5))
    ax.plot(t, valores, lw=0.5, color="black")
    inicio = 0
    for i in range(1, len(etiquetas) + 1):
        if i == len(etiquetas) or etiquetas[i] != etiquetas[inicio]:
            if etiquetas[inicio] == "contraccion":
                ax.axvspan(t[inicio], t[i - 1], color="tab:orange", alpha=0.2)
            inicio = i
    ax.set_xlabel("Tiempo (s)"); ax.set_ylabel("ADC (0-1023)"); ax.set_title(titulo + "  (naranja = contracción)")
    fig.tight_layout(); plt.show()


# ------------------------------------------------------------------ modos
def probar(s, fs):
    print("Leyendo 3 s del Arduino...")
    t_us, valores, inval = [], [], 0
    fin = time.monotonic() + 3
    while time.monotonic() < fin:
        r = leer_linea(s)
        if r is None:
            continue
        if r == "invalida":
            inval += 1
            continue
        t_us.append(r[0]); valores.append(r[1])
    q = calidad(t_us, valores, inval, fs)
    print(json.dumps(q, indent=1, ensure_ascii=False))
    if q["n"] == 0:
        print("No llegaron muestras. Revisa: velocidad (baudios) igual en Arduino y Python, "
              "Serial Plotter cerrado, sketch cargado.")
    elif abs(q["fs_est"] - fs) > 0.05 * fs:
        print(f"La frecuencia medida ({q['fs_est']} Hz) no coincide con la esperada ({fs} Hz). "
              "Sube la velocidad del puerto o baja FS_HZ en el sketch.")
    else:
        print(f"Conexión correcta: {q['fs_est']} Hz, valores entre {min(valores)} y {max(valores)}.")


def main():
    ap = argparse.ArgumentParser(description="Grabación guiada de EMG desde Arduino")
    ap.add_argument("--puerto", help="ej. /dev/cu.usbmodem1101 o COM3 (si se omite, se elige de una lista)")
    ap.add_argument("--baudios", type=int, default=500000)
    ap.add_argument("--fs", type=int, default=1000, help="frecuencia de muestreo configurada en el sketch")
    ap.add_argument("--sujeto", help="código del participante, ej. S01")
    ap.add_argument("--protocolo", default=str(AQUI / "protocolo.json"))
    ap.add_argument("--carpeta", default=str(AQUI / "datos"))
    ap.add_argument("--ensayo", help="grabar solo este ensayo (id del protocolo)")
    ap.add_argument("--graficar", action="store_true", help="mostrar la señal al terminar cada intento")
    ap.add_argument("--probar", action="store_true", help="solo probar la conexión 3 s")
    a = ap.parse_args()

    s = abrir(elegir_puerto(a.puerto), a.baudios)
    if a.probar:
        probar(s, a.fs); return
    if not a.sujeto:
        sys.exit("Indica el participante con --sujeto S01")

    protocolo = json.loads(Path(a.protocolo).read_text(encoding="utf-8"))
    carpeta = Path(a.carpeta); (carpeta / a.sujeto).mkdir(parents=True, exist_ok=True)
    registrar_participante(carpeta, a.sujeto, protocolo)
    ensayos = [e for e in protocolo["ensayos"] if not a.ensayo or e["id"] == a.ensayo]
    if not ensayos:
        sys.exit(f"No existe el ensayo '{a.ensayo}' en el protocolo.")

    for ens in ensayos:
        print(f"\n================ ENSAYO: {ens['id']} ================")
        print(ens["instruccion"])
        for rep in range(1, ens.get("repeticiones", 1) + 1):
            intento = 1
            while True:
                accion = input(f"\nRepetición {rep}/{ens.get('repeticiones', 1)} (intento {intento}). "
                               "Enter = grabar · s = saltar · q = salir: ").strip().lower()
                if accion == "q":
                    print("Sesión terminada."); return
                if accion == "s":
                    break
                for k in (3, 2, 1):
                    print(f"  {k}..."); time.sleep(1)
                t_us, val, eti, inval = grabar_ensayo(s, ens["fases"], a.fs)
                nombre = f"{a.sujeto}_{ens['id']}_r{rep}_i{intento}.csv"
                guardar_registro(carpeta / a.sujeto / nombre, t_us, val, eti)
                q = calidad(t_us, val, inval, a.fs)
                print(f"Calidad: {q['n']} muestras, {q['duracion_s']} s, fs={q['fs_est']} Hz, "
                      f"huecos={q['huecos']}, saturación={q['saturacion_pct']} %, líneas inválidas={inval}")
                if q["saturacion_pct"] > 1:
                    print("  AVISO: más de 1 % de muestras saturadas: baja la ganancia del módulo.")
                if q["huecos"] > 0:
                    print("  AVISO: hubo huecos (muestras perdidas): revisa la velocidad del puerto.")
                if a.graficar and q["n"]:
                    graficar(t_us, val, eti, nombre)
                ok = input("¿Aceptar este intento? [Enter = sí / r = repetir]: ").strip().lower() != "r"
                nota = input("Nota para la bitácora (opcional): ").strip()
                anexar_csv(carpeta / "bitacora.csv", dict(
                    fecha_hora=datetime.now().isoformat(timespec="seconds"), sujeto=a.sujeto, ensayo=ens["id"],
                    repeticion=rep, intento=intento, archivo=nombre, **q, aceptado="si" if ok else "no", nota=nota))
                if ok:
                    break
                intento += 1
            descanso = ens.get("descanso_entre_repeticiones_s", 0)
            if descanso and rep < ens.get("repeticiones", 1):
                print(f"Descanso de {descanso} s (no se graba)...")
                time.sleep(descanso)
    s.close()
    print(f"\nListo. Datos en {carpeta / a.sujeto}")


if __name__ == "__main__":
    main()
