# Hardware

![Esquema eléctrico](esquema.png)

## Lista de componentes

| Componente | Especificación | Función |
|---|---|---|
| Módulo EMG analógico genérico | Entradas E1, E2, REF; salida SIG; ±Vs | Amplificación y envolvente |
| Electrodos Ag/AgCl (3) | Desechables con gel; 20 mm entre centros | Interfaz electrodo-piel |
| Pilas de 9 V (2) | En serie con punto medio a GND | Rieles ±9 V aislados de la red |
| R1 | 100 kΩ, 1/4 W | Acoplamiento y limitación de corriente al ADC |
| R2, R3 | 10 kΩ, 1/4 W | Divisor de polarización ≈ 1.57 V |
| ESP32-WROOM-32 DevKit | 38 pines; ADC1 GPIO34, 12 bits, 11 dB | Muestreo, procesamiento y comunicación |
| OLED 1.3" SH1106 | 128×64, I²C 0x3C (GPIO21/22) | Visualización y estado REPOSO/ACTIVO |
| Botón BOOT (GPIO0) | Integrado en la tarjeta | Recalibración en reposo |
| Computadora en batería | USB a 115200 baud | App de registro y análisis |

El firmware también admite una OLED de 0.96" SSD1306 (`#define OLED_SH1106 0`).

## Conexiones

| Desde | Hacia |
|---|---|
| BT1 (+) | +Vs del módulo EMG |
| BT1 (−) y BT2 (+) | GND común (punto medio) |
| BT2 (−) | −Vs del módulo EMG |
| SIG del módulo | R1 (100 kΩ) → nodo ADC |
| Nodo ADC | GPIO34 · R2 (10 kΩ) a 3V3 · R3 (10 kΩ) a GND |
| OLED VCC / GND | 3V3 / GND |
| OLED SCL / SDA | GPIO22 / GPIO21 |
| Electrodos | E1 y E2 sobre el vientre del bíceps (SENIAM, 20 mm); REF sobre zona ósea |

![Ilustración en protoboard](protoboard.svg)

En el montaje real la ESP32 va insertada en la protoboard; la ilustración la muestra aparte para identificar cada pin.

## Nodo del ADC

El equivalente de Thevenin del nodo es

**Vn = 0.0476 · V_SIG + 1.571 V**

La señal se atenúa unas 21 veces y queda centrada a media escala del ADC (≈ 1,800–1,950 cuentas en reposo). Esto basta para una envolvente de volts, pero no para sEMG cruda de milivolts.

## Bioseguridad eléctrica

- La etapa analógica funciona solo con pilas de 9 V. La computadora opera en batería, sin cargador, y no se conectan equipos referidos a la red durante una medición. En las pruebas de banco, el cargador elevó la desviación del ADC hasta 26 veces.
- R1 limita la corriente hacia el ADC (< 0.1 mA con ±9 V), pero no es una protección del paciente.
- El enlace USB une galvánicamente la computadora con el circuito; para la versión final se propone un aislador USB o un enlace inalámbrico.
- Antes de conectar electrodos a una persona se deben medir las corrientes de fuga. Referencia: IEC 60601-1, parte aplicada BF (100 µA en condición normal, 500 µA en primer defecto).

## Archivos

- `esquema.svg` / `esquema.png`: esquema eléctrico, generado con `herramientas/paper/esquema.py` (schemdraw).
- `protoboard.svg`: ilustración de las conexiones; la fuente interactiva está en `herramientas/cartel/protoboard_fuente.html`.
