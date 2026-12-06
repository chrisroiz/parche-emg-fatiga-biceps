# Firmware

## `emg_registro_v4/` (versión actual)

- Tarjeta: ESP32-WROOM-32 DevKit (núcleo `esp32:esp32`; probado con la versión 3.3.12 y arduino-cli 1.6.0).
- Librerías: Adafruit GFX, Adafruit SH110X (OLED SH1106) y Adafruit SSD1306 (si se usa la pantalla de 0.96").
- Muestreo del ADC1 (GPIO34) a 1 kHz en una tarea de FreeRTOS fijada al núcleo 0. Promedia bloques de 10 lecturas y envía 100 líneas por segundo.

### Protocolo serie (115200 baud)

| Línea | Significado |
|---|---|
| `#INFO,firmware=v4,fs_adc=1000,fs_salida=100,baud=115200` | Encabezado al iniciar |
| `#CAL,basal=…,ruido=…,umbral=…` | Resultado de la calibración en reposo (umbral = basal + 3σ) |
| `D,seq,t_ms,adc,emg` | Un dato cada 10 ms; `seq` numerado permite detectar pérdidas |

Comandos que recibe:
- `c`: recalibrar (igual que el botón BOOT).
- `i`: reimprimir `#INFO` y la última `#CAL`.

### Compilar y cargar

```bash
arduino-cli core install esp32:esp32
arduino-cli lib install "Adafruit GFX Library" "Adafruit SH110X" "Adafruit SSD1306"
arduino-cli compile --fqbn esp32:esp32:esp32 firmware/emg_registro_v4
arduino-cli board list          # para ver el puerto
arduino-cli upload --fqbn esp32:esp32:esp32 -p <puerto> firmware/emg_registro_v4
```

También se puede abrir `emg_registro_v4.ino` en el Arduino IDE 2 y seleccionar «ESP32 Dev Module».

## `historico/emg_adquisicion/`

Primera versión de la adquisición, usada con `software/historico/grabar_emg.py`. Se conserva como referencia.
