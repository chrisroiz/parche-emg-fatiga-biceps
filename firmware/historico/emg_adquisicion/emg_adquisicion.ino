/*
  Adquisición de EMG de superficie a frecuencia de muestreo fija.

  Envía por el puerto serial una línea por muestra:
      tiempo_us,valor
  - tiempo_us : micros() del Arduino en el instante de la lectura
  - valor     : lectura del ADC (0-1023 en Arduino UNO/Nano)

  IMPORTANTE
  - La velocidad del puerto (BAUDIOS) debe coincidir con la que use el
    script de Python (grabar_emg.py --baudios) y el Monitor/Plotter serie.
  - Cierren el Serial Plotter antes de grabar con Python: el puerto solo
    puede abrirlo un programa a la vez.
*/

const int PIN_EMG = A0;                 // salida del módulo EMG
const unsigned long FS_HZ = 1000;       // frecuencia de muestreo (Hz)
const unsigned long BAUDIOS = 500000;   // 1000 muestras/s necesitan > 115200 baudios

const unsigned long PERIODO_US = 1000000UL / FS_HZ;
unsigned long proxima_muestra;

void setup() {
  Serial.begin(BAUDIOS);
  delay(200);
  Serial.println("# EMG listo");
  Serial.print("# fs_hz=");
  Serial.println(FS_HZ);
  proxima_muestra = micros();
}

void loop() {
  // Muestreo a intervalos fijos (sin delay(), que haría variar la frecuencia)
  if ((long)(micros() - proxima_muestra) >= 0) {
    proxima_muestra += PERIODO_US;
    unsigned long t = micros();
    int valor = analogRead(PIN_EMG);
    Serial.print(t);
    Serial.print(',');
    Serial.println(valor);
  }
}
