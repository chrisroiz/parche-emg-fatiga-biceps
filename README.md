<div align="center">

# Parche inteligente EMG

### Monitoreo de la fatiga neuromuscular en el bíceps braquial

Desarrollo y validación técnica de un sistema de bajo costo de electromiografía de superficie (sEMG)

![Plataforma](https://img.shields.io/badge/plataforma-ESP32-2B3F98?style=flat-square)
![Python](https://img.shields.io/badge/python-3.13-2B3F98?style=flat-square)
![Firmware](https://img.shields.io/badge/firmware-v4-2B3F98?style=flat-square)
![Estado](https://img.shields.io/badge/estado-fase%201%20concluida-E1735A?style=flat-square)
![Licencia](https://img.shields.io/badge/licencia-MIT%20%7C%20CC%20BY%204.0-6F84D0?style=flat-square)

Proyecto final de **Electrofisiología Molecular II** · Ingeniería Biomédica<br>
Universidad de Guadalajara · Centro Universitario de Tlajomulco (CUTlajo) · Diciembre de 2026

</div>

---

## Documentos del proyecto

| Documento | Descripción | Archivo |
|---|---|---|
| **Artículo** | Versión final del paper: marco teórico, métodos, validación técnica y estudio comparativo. | [PDF](docs/paper/Paper_Sistema_EMG_fatiga_biceps.pdf) |
| **Presentación** | Diapositivas utilizadas en la exposición del proyecto. | [PDF](docs/presentacion/Parche_EMG_presentacion.pdf) |
| **Cartel científico** | Cartel de 90 × 120 cm, listo para imprimir y en versión editable. | [PDF](docs/cartel/Cartel_Parche_EMG_90x120cm.pdf) · [PowerPoint](docs/cartel/Cartel_Parche_EMG_90x120cm.pptx) |
| **Video** | Grabación de la demostración del prototipo. | [Google Drive](https://drive.google.com/drive/folders/1K596mV762FZhCzeSrpk00RDb-dRtm3fG?usp=sharing) |

<p align="center">
  <img src="docs/cartel/vista_previa.png" alt="Cartel del proyecto" width="720">
</p>

## Resumen

La fatiga neuromuscular reduce la capacidad de mantener la fuerza y se asocia con molestias y lesiones en el trabajo, el deporte y la rehabilitación. Este proyecto presenta un sistema portátil de bajo costo que registra la envolvente sEMG del bíceps braquial con un ESP32, la muestra en una pantalla OLED, la guarda con trazabilidad desde una aplicación de escritorio y analiza su evolución durante una contracción isométrica sostenida.

**Hipótesis.** El sistema registra la envolvente a 100 valores/s con menos de 1 % de muestras perdidas y latencia menor a 200 ms, y su algoritmo detecta un cambio significativo de la envolvente normalizada durante la contracción.

> **Alcance de la fase 1.** El trabajo corresponde a una validación técnica. Se realizó una prueba funcional preliminar en un integrante del equipo; el estudio piloto con voluntarios está planteado, pero aún no se ha ejecutado. Los registros de [`datos/simulador/`](datos/simulador/) se generaron con el modo simulador de la aplicación y **no son señales fisiológicas**: sirven para probar el flujo completo y validar el algoritmo con tendencias conocidas.

## Arquitectura del sistema

```
Bíceps ──► Electrodos Ag/AgCl ──► Módulo EMG ──► Red resistiva ──► ESP32 (ADC 1 kHz) ──► OLED + app ──► Análisis
          E1 · E2 · REF          amplifica,      0–3.3 V            bloques de 10 ms       CSV con      envolvente
                                 rectifica,      Vn = 0.0476·VSIG   umbral media + 3σ      control de   normalizada,
                                 suaviza         + 1.571 V                                 calidad      regresión
```

| Etapa | Implementación |
|---|---|
| **Adquisición** | El ESP32 muestrea el ADC (GPIO34) a 1 kHz en una tarea de FreeRTOS, promedia bloques de 10 lecturas y envía por USB la línea `D,seq,t_ms,adc,emg` cada 10 ms. Calibra el reposo al encender, con el botón BOOT o con el comando `c`, y muestra REPOSO / ACTIVO en la OLED. |
| **Registro** | La aplicación de escritorio pide la lista de verificación de seguridad, grafica en vivo, marca el inicio y el fin de la contracción, detecta muestras perdidas con `seq` y clasifica cada registro como OK, REVISAR o INCOMPLETO. |
| **Análisis** | `analizar_envolvente.py` calcula la envolvente MAV (ventanas de 1 s, paso de 0.5 s), la normaliza al segmento basal (2–7 s), ajusta una recta y compara el segmento final contra el inicial con la prueba de Wilcoxon. |

## Resultados principales

| Prueba | Resultado |
|---|---|
| Desviación del ADC en reposo: con cargador → solo baterías | 177.3 → 6.0 cuentas |
| Muestras perdidas por registro | < 0.3 % |
| Tendencias detectadas por el algoritmo (n = 7 señales de prueba) | 7 / 7, error mediano de 0.08 %/s |
| Pendiente media de la envolvente | 0.56 %/s (IC 95 %: 0.30–0.83) |
| Envolvente final respecto al basal | 118.9 ± 6.8 % |
| Wilcoxon exacto, final vs. inicial | p = 0.016 |
| Latencia de la gráfica en la aplicación (peor caso) | ≈ 180 ms |

## Estructura del repositorio

```
parche-emg-fatiga-biceps/
├── firmware/            Firmware del ESP32 (emg_registro_v4) y versiones anteriores
├── software/            Aplicación de registro (Tkinter), análisis de la envolvente y dependencias
├── hardware/            Componentes, conexiones, esquema eléctrico e ilustración en protoboard
├── datos/simulador/     Registros de prueba del modo simulador, bitácora y resultados del análisis
├── docs/
│   ├── paper/           Artículo final (PDF) y versiones anteriores
│   ├── presentacion/    Diapositivas de la exposición (PDF)
│   ├── cartel/          Cartel de 90 × 120 cm (PDF y PowerPoint) y versiones anteriores
│   └── figuras/         Figuras del paper (PNG) y del cartel (SVG)
└── herramientas/        Scripts que generan las figuras, el paper y el cartel
```

## Reproducir el prototipo

### 1. Armar el hardware

Consulta [`hardware/README.md`](hardware/README.md) para la lista de componentes, la tabla de conexiones y las medidas de bioseguridad.

> **Seguridad eléctrica.** La etapa analógica funciona solo con pilas de 9 V y la computadora debe operar con batería, sin cargador. El prototipo no cuenta con certificación eléctrica: no debe conectarse a una persona sin verificar antes las corrientes de fuga (IEC 60601-1, parte aplicada tipo BF).

### 2. Cargar el firmware

```bash
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit GFX Library" "Adafruit SH110X" "Adafruit SSD1306"
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/emg_registro_v4
arduino-cli upload  --fqbn esp32:esp32:esp32 -p /dev/cu.usbserial-XXXX firmware/emg_registro_v4
```

Detalles en [`firmware/README.md`](firmware/README.md).

### 3. Instalar y abrir la aplicación

```bash
cd software
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app_registro_emg.py
```

Sin la placa conectada, el flujo completo puede probarse con el **modo simulador** de la aplicación. La guía completa está en [`software/README.md`](software/README.md).

### 4. Analizar los registros

```bash
python software/analizar_envolvente.py --carpeta-datos datos/simulador
```

Con los datos incluidos se obtienen los valores reportados en el paper: 7 registros válidos, pendiente media de 0.56 %/s (IC 95 %: 0.30–0.83) y Wilcoxon exacto p = 0.016.

## Limitaciones y trabajo futuro

- La salida del módulo EMG es una envolvente analógica no caracterizada, por lo que no permite calcular la frecuencia mediana. Una segunda fase usará un amplificador de instrumentación (INA128) para registrar la sEMG cruda.
- El bloque de 10 ms atenúa solo parcialmente la interferencia de 60 Hz.
- El ADC del ESP32 es no lineal; por ello las comparaciones se expresan en porcentaje del basal.
- Quedan pendientes la verificación de seguridad eléctrica y el estudio piloto con 10 a 12 voluntarios.

## Autores

| | |
|---|---|
| **Equipo** | Laura Jazmín Urzúa Villafaña · Christofer Martín Rojas Ruiz · Juan Gibrán Neri González · Júpiter Vega Echevarría · Moisés Alberto Gracia Miranda · Genaro Israel Díaz Alcantar |
| **Profesor** | José Guadalupe López Zazueta |
| **Institución** | Universidad de Guadalajara, Centro Universitario de Tlajomulco (CUTlajo) |

## Licencia y cita

- Código (`firmware/`, `software/`, `herramientas/`): [MIT](LICENSE).
- Documentos, figuras y datos (`docs/`, `hardware/`, `datos/`): [CC BY 4.0](LICENSE-docs.md).

Si utilizas este trabajo, cítalo con los datos de [`CITATION.cff`](CITATION.cff).
