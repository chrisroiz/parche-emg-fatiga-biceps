# Parche inteligente EMG para el monitoreo de la fatiga neuromuscular en el bíceps braquial

Sistema portátil de bajo costo que registra la electromiografía de superficie (sEMG) del bíceps braquial con un ESP32, la muestra en una pantalla OLED, la guarda con trazabilidad desde una aplicación de escritorio y analiza la evolución de su envolvente durante una contracción isométrica sostenida.

Proyecto final de **Electrofisiología Molecular II** · Ingeniería Biomédica · Universidad de Guadalajara, Centro Universitario de Tlajomulco (CUTlajo) · diciembre de 2026.

![Cartel del proyecto](docs/cartel/vista_previa.png)

> **Estado:** prototipo funcional con validación técnica. Hasta ahora solo se hizo una prueba funcional preliminar en un integrante del equipo. Los registros de `datos/simulador/` se generaron con el modo simulador de la app y **no son señales fisiológicas**: sirven para probar el flujo completo y validar el algoritmo con tendencias conocidas.

---

## Contenido

| Carpeta | Qué hay |
|---|---|
| [`firmware/`](firmware/) | Firmware del ESP32 (`emg_registro_v4`) y la versión anterior de adquisición. |
| [`software/`](software/) | App de registro (Tkinter), script de análisis de la envolvente y dependencias. |
| [`hardware/`](hardware/) | Lista de componentes, conexiones, esquema eléctrico e ilustración en protoboard. |
| [`datos/simulador/`](datos/simulador/) | Registros de prueba del simulador, bitácora y resultados del análisis. |
| [`docs/`](docs/) | Paper (PDF y Word), cartel de 90 × 120 cm y figuras. |
| [`herramientas/`](herramientas/) | Scripts que generan las figuras, el paper y el cartel. |

## Cómo funciona

```
Bíceps ──► Electrodos Ag/AgCl ──► Módulo EMG ──► Red resistiva ──► ESP32 (ADC 1 kHz) ──► OLED + app ──► análisis
          E1 · E2 · REF          amplifica,      0–3.3 V            bloques de 10 ms       CSV con      envolvente
                                 rectifica,      Vn = 0.0476·VSIG   umbral media + 3σ      control de   normalizada,
                                 suaviza         + 1.571 V                                 calidad      regresión
```

1. **Adquisición.** El ESP32 muestrea el ADC (GPIO34) a 1 kHz en una tarea de FreeRTOS, promedia bloques de 10 lecturas y envía por USB una línea `D,seq,t_ms,adc,emg` cada 10 ms. Calibra el reposo al encender (o con el botón BOOT o el comando `c`) y muestra REPOSO/ACTIVO en la OLED.
2. **Registro.** La app pide la lista de verificación de seguridad, grafica en vivo, marca el inicio y el fin de la contracción, detecta muestras perdidas con `seq` y clasifica cada registro como OK, REVISAR o INCOMPLETO.
3. **Análisis.** `analizar_envolvente.py` calcula la envolvente MAV (ventanas de 1 s, paso de 0.5 s), la normaliza al segmento basal (2–7 s), ajusta una recta y compara el segmento final contra el inicial (Wilcoxon).

## Reproducir el prototipo

### 1. Armar el hardware
Consulta [`hardware/README.md`](hardware/README.md): componentes, tabla de conexiones y medidas de bioseguridad.

> ⚠️ La etapa analógica funciona solo con pilas de 9 V y la computadora debe estar en batería, sin cargador. El prototipo no tiene certificación eléctrica: no lo conectes a una persona sin verificar antes las corrientes de fuga (IEC 60601-1, parte aplicada BF).

### 2. Cargar el firmware
```bash
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit GFX Library" "Adafruit SH110X" "Adafruit SSD1306"
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/emg_registro_v4
arduino-cli upload  --fqbn esp32:esp32:esp32 -p /dev/cu.usbserial-XXXX firmware/emg_registro_v4
```
Detalles en [`firmware/README.md`](firmware/README.md).

### 3. Instalar y abrir la app
```bash
cd software
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app_registro_emg.py
```
Sin la placa conectada puedes probar todo con el **modo simulador** de la app. La guía completa está en [`software/README.md`](software/README.md).

### 4. Analizar los registros
```bash
python software/analizar_envolvente.py --carpeta-datos datos/simulador
```
Con los datos incluidos se obtienen los valores del paper: 7 registros válidos, pendiente media de 0.56 %/s (IC 95 %: 0.30–0.83) y Wilcoxon exacto p = 0.016.

## Resultados principales

| Prueba | Resultado |
|---|---|
| Desviación del ADC en reposo con cargador → solo baterías | 177.3 → 6.0 cuentas |
| Muestras perdidas por registro | < 0.3 % |
| Tendencias detectadas por el algoritmo (señales de prueba) | 7 / 7, error mediano de 0.08 %/s |
| Latencia de la gráfica en la app (peor caso) | ≈ 180 ms |

## Limitaciones y siguientes pasos

- La salida del módulo EMG es una envolvente analógica no caracterizada, por lo que no permite calcular la frecuencia mediana. Una segunda fase usará un amplificador de instrumentación (INA128) para registrar sEMG cruda.
- El bloque de 10 ms solo atenúa parcialmente la interferencia de 60 Hz.
- Pendiente: verificación de seguridad eléctrica y estudio piloto con 10 a 12 voluntarios.

## Autores

Laura Jazmín Urzúa Villafaña · Christofer Martín Rojas Ruiz · Juan Gibrán Neri González · Júpiter Vega Echevarría · Moisés Alberto Gracia Miranda · Genaro Israel Díaz Alcantar

Profesor: José Guadalupe López Zazueta

## Licencia

- Código (`firmware/`, `software/`, `herramientas/`): [MIT](LICENSE).
- Documentos, figuras y datos (`docs/`, `hardware/`, `datos/`): [CC BY 4.0](LICENSE-docs.md).

Si usas este trabajo, cítalo con los datos de [`CITATION.cff`](CITATION.cff).
