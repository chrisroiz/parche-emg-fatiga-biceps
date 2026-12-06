# Datos del simulador

> **No son señales fisiológicas.** Estos registros los generó el modo simulador de `software/app_registro_emg.py` (cada CSV lleva `# origen: simulador`). Sirven para probar el flujo completo y para validar el algoritmo de análisis con tendencias conocidas.

## Contenido

- `S01/` … `S09/`: un CSV por registro, en el formato de la app: metadatos en líneas `#` y columnas `t_s, seq, t_esp_ms, adc, emg, evento`.
- `bitacora_registros.csv`: un renglón por registro con su duración, las muestras perdidas, la escala de Borg y el estado del control de calidad (OK, REVISAR o INCOMPLETO).
- `analisis/`: salidas de `analizar_envolvente.py` (tablas, resumen y figuras con el sufijo `_DATOS_DE_SIMULADOR`).

Los códigos S01–S09 son identificadores ficticios; no corresponden a personas.

## Reproducir el análisis

```bash
python software/analizar_envolvente.py --carpeta-datos datos/simulador
```

El script crea una carpeta nueva con fecha y hora dentro de `datos/simulador/analisis/`. Resultado esperado:
- 7 registros válidos (S07 se excluye porque su contracción duró 11 s y el mínimo es 12 s);
- pendiente media de 0.56 %/s, IC 95 % de 0.30 a 0.83;
- Wilcoxon exacto, final vs. inicial: p = 0.016.
