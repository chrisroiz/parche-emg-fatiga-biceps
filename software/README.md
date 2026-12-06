# App de registro EMG

Esta app de escritorio graba los registros del parche EMG (firmware `emg_registro_v4`) y los guarda ordenados por sujeto en el Escritorio.

Proyecto: *Parche inteligente EMG para el monitoreo de la fatiga neuromuscular en el bíceps braquial*.

---

## 1. Instalación en macOS (una sola vez)

Abre la **Terminal** y entra a la carpeta del proyecto:

```bash
cd parche-emg-fatiga-biceps/software
```

1. Revisa que tengas Python 3.10 o más nuevo y que `tkinter` funcione:

   ```bash
   python3 --version
   python3 -c "import tkinter; print('tkinter OK')"
   ```

   Si alguno de los dos falla, ve a [Problemas comunes](#5-problemas-comunes).

2. Crea el entorno virtual. Se hace solo la primera vez y genera la carpeta `.venv`:

   ```bash
   python3 -m venv .venv
   ```

3. Actívalo. Repite este paso cada vez que abras una Terminal nueva:

   ```bash
   source .venv/bin/activate
   ```

   Cuando está activo, el prompt empieza con `(.venv)`.

4. Instala las dependencias dentro del entorno:

   ```bash
   pip install -r requirements.txt
   ```

## 2. Uso con la placa

1. Sube `emg_registro_v4/emg_registro_v4.ino` a la placa con `#define MODO_REGISTRO 1`. Elige la placa **ESP32 Dev Module**.
2. **Cierra el Monitor Serie y el Serial Plotter de Arduino IDE.** El puerto solo puede usarlo un programa a la vez.
3. Con el entorno activo, ejecuta:

   ```bash
   python app_registro_emg.py
   ```

4. Elige el puerto. La app preselecciona el que contiene `usbserial`, `SLAB` o `wchusbserial`. Presiona **Conectar**.
   - Al abrir el puerto, el ESP32 puede reiniciarse y calibrar durante 4 s. Mantén el brazo **relajado**.
   - Arriba aparece la última calibración recibida: basal, ruido y umbral. Para repetirla, presiona **Recalibrar (brazo relajado)**.

5. Llena los datos del participante.
   - El ID (`S01`, `S02`, …) se propone solo. Para volver a un sujeto anterior, escríbelo y presiona Enter.
   - No hay campo de nombre: los datos se identifican solo con el código anónimo.
   - Al volver a un sujeto que ya tiene registros, la app carga los datos de su último registro. Revísalos.

6. Marca las 5 casillas de la **lista de verificación**. Sin ellas no se habilita **Grabar**. Se reinician cada vez que cambias de sujeto.

7. Graba con el teclado o con los botones:

   | Acción | Tecla | Botón |
   |---|---|---|
   | Empezar a grabar | barra espaciadora | ● Grabar |
   | Marcar inicio de contracción | `I` | Marcar inicio de contracción |
   | Marcar fin o fallo | `F` | Marcar fin / fallo |
   | Detener y guardar | barra espaciadora | ■ Detener |

   - Las teclas no funcionan mientras escribes en un campo. Presiona **Esc** o haz clic en la gráfica para salir del campo.
   - Cada registro admite un inicio y un fin. El fin solo se puede marcar después del inicio.
   - **Paro automático:** 75 s en `contraccion` (5 s de reposo previo + hasta 60 s de contracción + margen), 10 s en `reposo` y 75 s en `prueba`. Se puede cambiar o desactivar.

8. Al detener se abre la ventana **Control de calidad**. Ahí completas el Borg final, el motivo de terminación y las observaciones, y luego presionas **Guardar registro**. Si el estado sale `REVISAR`, se sugiere repetir el registro tras un descanso de al menos 3 minutos.

### Dónde quedan los archivos

```
~/Desktop/Registros_EMG/
├── bitacora_registros.csv                        una fila por registro
├── S01/
│   ├── S01_E01_reposo_20261126-101210.csv
│   ├── S01_E01_contraccion_20261126-101530.csv
│   └── S01_E02_contraccion_20261126-102301.csv
└── S02/ …
```

- El número de ensayo (`E01`, `E02`, …) se cuenta por separado para cada sujeto y cada tipo.
- Ningún archivo se sobrescribe. Si el nombre ya existe, se agrega `_b`, `_c`, etc.
- Cada CSV empieza con un encabezado de líneas `# clave: valor`. Contiene los datos del formulario, la fecha y hora, el puerto, las líneas `#INFO` y `#CAL` y el control de calidad. Después vienen los datos:

  ```
  t_s,seq,t_esp_ms,adc,emg,evento
  0.000,512,9431,1889.6,1.2,
  0.010,513,9441,1890.3,0.5,
  ```

  - `t_s` sale del reloj de la placa (`t_esp_ms`), no del de la computadora.
  - `evento` está vacío, o vale `inicio_contraccion` o `fin_contraccion`.

- Para leer un CSV en Python:

  ```python
  import pandas as pd
  df = pd.read_csv(ruta, comment="#")
  ```

### Estados en la bitácora

| Estado | Significado |
|---|---|
| `OK` | Pasó el control de calidad. |
| `REVISAR` | Se perdió más del 1 % de las muestras, falta el evento de inicio o de fin en una `contraccion`, la contracción duró menos de 10 s, o el EMG nunca superó el umbral. |
| `INCOMPLETO` | La placa se desconectó o se reinició a mitad del registro. Se guardó lo grabado hasta ese momento. |

## 3. Modo simulador (probar sin la placa)

```bash
python app_registro_emg.py --simulador
```

- La ventana muestra **MODO SIMULADOR – NO ES UN REGISTRO REAL** todo el tiempo.
- Los archivos van a `~/Desktop/Registros_EMG_PRUEBAS_SIMULADOR/`, **nunca** a la carpeta del estudio. El CSV lleva `# origen: simulador`.
- La señal falsa "se contrae" al marcar el inicio (`I`) y se relaja al marcar el fin (`F`). Cada conexión simula un sujeto distinto.
- El botón **Simular desconexión** sirve para probar qué pasa si se desconecta el cable.

## 4. Análisis de la envolvente (`analizar_envolvente.py`)

El script lee la bitácora y analiza los registros `contraccion` con estado `OK`. Trabaja sobre la columna `adc` de cada CSV.

```bash
python analizar_envolvente.py
```

Para incluir también los registros `REVISAR`:

```bash
python analizar_envolvente.py --incluir-revisar
```

Para analizar otra carpeta, por ejemplo la del simulador:

```bash
python analizar_envolvente.py --carpeta-datos ~/Desktop/Registros_EMG_PRUEBAS_SIMULADOR
```

Los resultados quedan en `<carpeta de datos>/analisis/<fecha-hora>/`:

| Archivo | Contenido |
|---|---|
| `resultados_por_sujeto.csv` | Una fila por participante, con el primer ensayo válido de cada uno. |
| `resultados_grupo.csv` | Descriptivos y pruebas, en formato largo: sección, variable, medida, valor. |
| `resumen.txt` | Resumen legible: registros excluidos y por qué, método, resultados y notas. |
| `S##_E##_envolvente.png` | Una figura por sujeto. |
| `grupo_inicial_vs_final.png` | Líneas pareadas de todos los sujetos. |
| `grupo_pendientes.png` | Diagrama de caja de las pendientes. |

Las figuras se guardan a 300 dpi.

Si los datos vienen del simulador (`# origen: simulador`), la carpeta, cada archivo y cada figura llevan la etiqueta **DATOS DE SIMULADOR**. El script se niega a analizar juntos datos reales y simulados.

Los parámetros del protocolo están al inicio del script: ventana, paso, transitorio, basal, final, α, etc.

## 5. Problemas comunes

**"El puerto está ocupado"**
Hay otro programa usando el puerto. Casi siempre es el Monitor Serie o el Serial Plotter de Arduino IDE: ciérralo, o cierra el IDE completo, y vuelve a **Conectar**.

**`ModuleNotFoundError: No module named '_tkinter'` o `tkinter` falla**
El Python que usas no trae Tk.
- Si instalaste Python desde python.org, reinstálalo con el instalador oficial de [python.org](https://www.python.org/downloads/macos/), que ya incluye Tk.
- Si usas Homebrew, instala Tk para tu versión:

  ```bash
  brew install python-tk
  ```

  Si usas una versión concreta, como Python 3.12, el paquete es `python-tk@3.12`.

Después borra la carpeta `.venv` y créala otra vez (sección 1), para que el entorno use el Python corregido.

**No aparece el puerto en la lista**
1. Usa un cable USB **de datos**. Algunos cables solo cargan.
2. Presiona **Actualizar puertos**.
3. Comprueba si macOS ve la placa:

   ```bash
   ls /dev/cu.*
   ```

   Debe aparecer algo como `/dev/cu.usbserial-0001` o `/dev/cu.SLAB_USBtoUART`.

4. Si no aparece, falta el driver del chip USB de la placa. Para el **CP210x**, descarga el "CP210x VCP Mac OSX Driver" de Silicon Labs. Después autorízalo en **Ajustes del Sistema → Privacidad y seguridad** y reinicia la Mac. Si la placa tiene el chip **CH340**, el puerto se llama `wchusbserial` y necesita el driver de WCH.

**"Sin acceso al Escritorio" o `PermissionError` al guardar**
macOS pide permiso para que la Terminal escriba en el Escritorio. Dáselo en **Ajustes del Sistema → Privacidad y seguridad → Archivos y carpetas → Terminal → Escritorio**.

**"Todavía no se recibe la calibración (#CAL)"**
Espera unos segundos después de conectar. Si no llega, presiona **Recalibrar (brazo relajado)**. Revisa también que la placa tenga el firmware v4 con `MODO_REGISTRO 1`.

**La app dice "sin datos hace N s"**
- Durante una calibración es normal: dura 4 s.
- Si sigue, revisa el cable. Si la placa se desconecta mientras grabas, la app guarda lo grabado y lo marca `INCOMPLETO`.
