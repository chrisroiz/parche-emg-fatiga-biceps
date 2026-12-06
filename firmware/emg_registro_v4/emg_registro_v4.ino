/*
  Parche inteligente EMG - Fase 1 (banco) - version 4 (registro)
  ESP32-WROOM-32 + modulo EMG analogico + OLED I2C 128x64

  Basada en emg_fase1_oled_v3.ino. Librerias: "Adafruit SH110X" (SH1106)
  y/o "Adafruit SSD1306".

  Cadena: SIG -> R1 100k -> nodo ADC (R2 10k a 3V3, R3 10k a GND) -> GPIO34

  Novedades de la v4:
    - MODO_REGISTRO 1: salida para la app de grabacion en Python.
        * El ADC se sigue leyendo a 1 kHz, pero se promedian bloques de 10
          lecturas: 100 valores por segundo.
        * Cada bloque lleva un contador de secuencia (seq) que aumenta en la
          tarea de muestreo aunque el bloque no quepa en la cola. Asi la app
          puede detectar bloques perdidos (huecos en seq).
        * Formato de datos (una linea por bloque, sin espacios):
              D,<seq>,<t_ms>,<adc_prom>,<emg>
          donde t_ms = millis() al cerrar el bloque y emg = |adc_prom - basal|.
        * Lineas de informacion (siempre empiezan con '#'):
              #INFO,firmware=v4,fs_adc=1000,fs_salida=100,baud=115200
              #CAL,basal=<x.x>,ruido=<x.xx>,umbral=<x.x>
              #AVISO,oled_no_encontrada   (solo si la OLED no responde)
        * Comandos por el puerto serie (un caracter, sin importar mayusculas):
              c -> recalibrar (igual que el boton BOOT)
              i -> reimprimir #INFO y la ultima #CAL
        * Fuera de esas lineas no se imprime nada mas.
        * La OLED muestra lo mismo que en la v3: cada punto de la grafica es el
          promedio de 5 bloques (50 lecturas, igual que la v3), 20 puntos/s,
          128 columnas = 6.4 s en pantalla, refresco cada 50 ms (~20 cuadros/s).
    - MODO_REGISTRO 0: comportamiento identico a la v3 (Serial Plotter).

  Serial Plotter / Monitor Serie / app: 115200 baud.
  Boton BOOT (GPIO0): recalibrar con el brazo relajado.
*/
#include <Wire.h>
#include <Adafruit_GFX.h>

// 1 = salida para la app de registro (100 valores/s)
// 0 = salida para el Serial Plotter, identica a la v3 (20 valores/s)
#define MODO_REGISTRO 1

// 1 = pantalla 1.3" (SH1106)   0 = pantalla 0.96" (SSD1306)
#define OLED_SH1106 1

#if OLED_SH1106
  #include <Adafruit_SH110X.h>
  #define BLANCO SH110X_WHITE
#else
  #include <Adafruit_SSD1306.h>
  #define BLANCO SSD1306_WHITE
#endif

// ===================== AJUSTES =====================
const int   PLOT_HZ        = 20;     // puntos por segundo en la grafica de la OLED (y en el Serial Plotter en modo 0)
const bool  MOSTRAR_CRUDO  = false;  // solo modo 0. true: cuentas ADC sin procesar
const float TOPE_PLOT      = 300;    // solo modo 0. tope fijo del eje Y en el Serial Plotter (cuentas)
const float ESCALA_MIN_OLED= 150;    // la OLED nunca hace zoom por debajo de esto
const float K_UMBRAL       = 3.0;    // umbral = K x desviacion estandar del reposo
// ===================================================

const int PIN_EMG  = 34;
const int PIN_SDA  = 21;
const int PIN_SCL  = 22;
const int PIN_BOOT = 0;

const int OLED_W = 128;
const int OLED_H = 64;
const uint8_t OLED_ADDR = 0x3C;      // si no enciende, prueba 0x3D
const int ROTACION = 0;              // 0, 1, 2 o 3: gira la imagen 90 grados cada paso
#if OLED_SH1106
  Adafruit_SH1106G oled(OLED_W, OLED_H, &Wire, -1);
#else
  Adafruit_SSD1306 oled(OLED_W, OLED_H, &Wire, -1);
#endif
bool oledOk = false;

const int FS_ADC = 1000;             // lecturas del ADC por segundo (tarea de muestreo)
#if MODO_REGISTRO
  const int FS_SALIDA = 100;                          // bloques por segundo enviados a la app
  const int N_VENT    = FS_ADC / FS_SALIDA;           // 10 lecturas por bloque
  const int BLOQUES_POR_PUNTO_OLED = FS_SALIDA / PLOT_HZ;  // 5 bloques = 50 lecturas por punto
  const uint32_t BAUDIOS = 115200;
#else
  const int N_VENT = FS_ADC / PLOT_HZ;                // 50 lecturas por valor (igual que la v3)
#endif

// Cola con espacio para 64 bloques (0.64 s a 100 Hz): cubre las pausas del
// loop (dibujar la OLED tarda ~30 ms; el antirrebote del boton, 300 ms).
const int LARGO_COLA = 64;

// Lo que la tarea de muestreo entrega al loop por cada bloque
struct Bloque {
  uint32_t seq;       // numero de bloque (aumenta aunque el bloque se pierda)
  uint32_t t_ms;      // millis() al cerrar el bloque
  float    adc_prom;  // promedio de N_VENT lecturas (cuentas ADC)
};
QueueHandle_t cola;

float basal = 0, ruido = 0, umbral = 0, suave = 0;
float graf[OLED_W];
int   pos = 0;
bool  calibrado = false;             // true despues de la primera calibracion exitosa

#if MODO_REGISTRO
  float accOled = 0;                 // suma de bloques para el siguiente punto de la OLED
  int   nOled   = 0;                 // bloques acumulados en accOled
#endif

// ---------- Muestreo a 1 kHz en el nucleo 0 ----------
void tareaMuestreo(void *p) {
  TickType_t t = xTaskGetTickCount();
  uint32_t acc = 0;
  int n = 0;
  uint32_t seq = 0;
  for (;;) {
    vTaskDelayUntil(&t, pdMS_TO_TICKS(1));
    acc += analogRead(PIN_EMG);
    if (++n >= N_VENT) {
      Bloque b;
      b.seq      = seq++;            // avanza siempre, entre o no a la cola
      b.t_ms     = millis();
      b.adc_prom = (float)acc / n;
      xQueueSend(cola, &b, 0);       // si la cola esta llena, el bloque se pierde
      acc = 0;
      n = 0;
    }
  }
}

void mensaje(const char *l1, const char *l2) {
  if (!oledOk) return;
  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.println(l1);
  oled.println(l2);
  oled.display();
}

// ---------- Lineas para la app (solo modo registro) ----------
#if MODO_REGISTRO
void imprimirInfo() {
  Serial.print("#INFO,firmware=v4,fs_adc=");
  Serial.print(FS_ADC);
  Serial.print(",fs_salida=");
  Serial.print(FS_SALIDA);
  Serial.print(",baud=");
  Serial.println(BAUDIOS);
}

void imprimirCal() {
  if (!calibrado) return;            // todavia no hay calibracion que reportar
  Serial.print("#CAL,basal=");
  Serial.print(basal, 1);
  Serial.print(",ruido=");
  Serial.print(ruido, 2);
  Serial.print(",umbral=");
  Serial.println(umbral, 1);
}

// D,<seq>,<t_ms>,<adc_prom>,<emg>
void enviarDato(const Bloque &b) {
  float emg = fabsf(b.adc_prom - basal);   // distancia al reposo, igual que la v3
  Serial.print("D,");
  Serial.print(b.seq);
  Serial.print(',');
  Serial.print(b.t_ms);
  Serial.print(',');
  Serial.print(b.adc_prom, 1);
  Serial.print(',');
  Serial.println(emg, 1);
}
#endif

// ---------- Calibracion: media y desviacion estandar en reposo ----------
// Dura 4 s: el primer medio segundo se descarta y los 3.5 s siguientes se usan
// para calcular basal y ruido. En modo registro, si ya habia una calibracion,
// los bloques se siguen enviando a la app (con el basal anterior) para que el
// flujo de datos no se interrumpa ni aparezcan huecos en seq.
void calibrar() {
  mensaje("Calibrando 4 s", "Brazo RELAJADO");
  double s = 0, s2 = 0;
  int n = 0;
  uint32_t t0 = millis();
  Bloque b;
  while (millis() - t0 < 4000) {
    if (xQueueReceive(cola, &b, pdMS_TO_TICKS(100)) == pdTRUE) {
#if MODO_REGISTRO
      if (calibrado) enviarDato(b);
#endif
      // se usa la hora del bloque: los que ya esperaban en la cola quedan fuera
      if ((int32_t)(b.t_ms - t0) >= 500) {
        s += b.adc_prom; s2 += (double)b.adc_prom * b.adc_prom; n++;
      }
    }
  }
  if (n < 2) return;
  basal = s / n;
  ruido = sqrt(max(0.0, s2 / n - (s / n) * (s / n)));
  umbral = max(2.0f, K_UMBRAL * ruido);
  suave = 0;
  for (int i = 0; i < OLED_W; i++) graf[i] = 0;
  calibrado = true;
#if MODO_REGISTRO
  accOled = 0;
  nOled = 0;
  imprimirCal();
#endif
}

// ---------- Grafica de la OLED ----------
// Recibe el promedio de 50 lecturas (igual que cada valor de la v3), calcula
// emg y su version suavizada, y guarda un punto en el bufer circular.
// Devuelve el emg sin suavizar (lo usa la salida del modo 0).
float agregarPuntoOled(float prom) {
  float emg = fabsf(prom - basal);      // distancia al reposo
  suave = 0.7f * suave + 0.3f * emg;    // suavizado ligero (constante ~0.15 s a 20 Hz)
  graf[pos] = suave;
  pos = (pos + 1) % OLED_W;             // 128 columnas a 20 Hz = 6.4 s en pantalla
  return emg;
}

void dibujar() {
  if (!oledOk) return;
  float maxv = 0;
  for (int i = 0; i < OLED_W; i++) if (graf[i] > maxv) maxv = graf[i];
  float escala = max(ESCALA_MIN_OLED, maxv * 1.15f);

  oled.clearDisplay();
  oled.setTextSize(1);
  oled.setCursor(0, 0);
  oled.print("EMG ");
  oled.print((int)suave);
  oled.setCursor(80, 0);
  oled.print(suave > umbral ? "ACTIVO" : "REPOSO");

  const int y0 = 11, alto = OLED_H - y0;
  // linea punteada del umbral
  int yU = OLED_H - 1 - (int)(umbral / escala * (alto - 1));
  if (yU >= y0) for (int x = 0; x < OLED_W; x += 4) oled.drawPixel(x, yU, BLANCO);

  int prevY = OLED_H - 1;
  for (int x = 0; x < OLED_W; x++) {
    float val = graf[(pos + x) % OLED_W];          // del mas viejo al mas nuevo
    int y = OLED_H - 1 - (int)(val / escala * (alto - 1));
    if (y < y0) y = y0;
    if (x > 0) oled.drawLine(x - 1, prevY, x, y, BLANCO);
    prevY = y;
  }
  oled.display();
}

// ---------- Procesamiento de cada bloque recibido ----------
#if MODO_REGISTRO
// Envia el bloque a la app y acumula 5 bloques para un punto de la OLED
void procesarBloque(const Bloque &b) {
  enviarDato(b);
  accOled += b.adc_prom;
  if (++nOled >= BLOQUES_POR_PUNTO_OLED) {
    agregarPuntoOled(accOled / nOled);
    accOled = 0;
    nOled = 0;
  }
}

// Lee los comandos que llegan por el puerto serie (un caracter cada uno)
void atenderComandos() {
  while (Serial.available() > 0) {
    char c = (char)tolower(Serial.read());
    if (c == 'c') {
      calibrar();
    } else if (c == 'i') {
      imprimirInfo();
      imprimirCal();
    }
    // cualquier otro caracter (incluidos '\r' y '\n') se ignora
  }
}
#else
// Modo 0: exactamente la salida de la v3 para el Serial Plotter
void procesarBloque(const Bloque &b) {
  float v = b.adc_prom;
  float emg = agregarPuntoOled(v);
  if (MOSTRAR_CRUDO) {
    Serial.print("adc:");   Serial.print(v, 1);
    Serial.print(",basal:"); Serial.println(basal, 1);
  } else {
    Serial.print("emg:");     Serial.print(emg, 1);
    Serial.print(",suave:");  Serial.print(suave, 1);
    Serial.print(",umbral:"); Serial.print(umbral, 1);
    Serial.print(",cero:0,tope:"); Serial.println(TOPE_PLOT, 0);
  }
}
#endif

void setup() {
#if MODO_REGISTRO
  Serial.setTxBufferSize(1024);      // bufer de salida: el loop no se bloquea al imprimir
  Serial.begin(BAUDIOS);
#else
  Serial.begin(115200);
#endif
  delay(200);
#if MODO_REGISTRO
  imprimirInfo();
#endif
  analogReadResolution(12);
  analogSetPinAttenuation(PIN_EMG, ADC_11db);
  pinMode(PIN_BOOT, INPUT_PULLUP);

  Wire.begin(PIN_SDA, PIN_SCL);
#if OLED_SH1106
  oledOk = oled.begin(OLED_ADDR, true);
#else
  oledOk = oled.begin(SSD1306_SWITCHCAPVCC, OLED_ADDR);
#endif
  Wire.setClock(400000);
  if (oledOk) {
    oled.setRotation(ROTACION);
    oled.setTextColor(BLANCO);
    oled.clearDisplay();
    oled.display();
  } else {
#if MODO_REGISTRO
    Serial.println("#AVISO,oled_no_encontrada");
#else
    Serial.println("OLED no encontrada");
#endif
  }

  cola = xQueueCreate(LARGO_COLA, sizeof(Bloque));
  xTaskCreatePinnedToCore(tareaMuestreo, "muestreo", 2048, NULL, 2, NULL, 0);
  calibrar();
}

void loop() {
  Bloque b;
  while (xQueueReceive(cola, &b, 0) == pdTRUE) {
    procesarBloque(b);
  }

  static uint32_t tDib = 0;
  if (millis() - tDib >= 50) {
    tDib = millis();
    dibujar();
  }

#if MODO_REGISTRO
  atenderComandos();
#endif

  if (digitalRead(PIN_BOOT) == LOW) {
    delay(300);
    calibrar();
  }
}
