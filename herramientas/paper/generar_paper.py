"""Paper del sistema EMG con la estructura «Código Ciencia» (Word, python-docx)."""
import json
from pathlib import Path

import pandas as pd
from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

RAIZ = Path(__file__).resolve().parents[2]
SP = Path(__file__).resolve().parent
FIG = RAIZ / "docs" / "figuras"   # las fotos (foto_*.jpg) no están en el repositorio
SALIDA = RAIZ / "docs" / "paper" / "Paper_Sistema_EMG_fatiga_biceps_v2.docx"
R = json.load(open(SP / "resultados.json"))
suj = pd.read_csv(SP / "por_sujeto.csv")

NAVY = RGBColor(0x0B, 0x25, 0x45)
AZUL = RGBColor(0x1D, 0x6F, 0xB8)
CORAL = RGBColor(0xE4, 0x57, 0x2E)

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
for lado in ("left_margin", "right_margin", "top_margin", "bottom_margin"):
    setattr(sec, lado, Inches(0.9))

normal = doc.styles["Normal"]
normal.font.name = "Times New Roman"
normal.font.size = Pt(11)
normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
normal.paragraph_format.space_after = Pt(5)
normal.paragraph_format.line_spacing = 1.12
for nivel, tam in ((1, 13.5), (2, 11.5), (3, 11)):
    h = doc.styles[f"Heading {nivel}"]
    h.font.size = Pt(tam)
    h.font.bold = True
    h.font.color.rgb = NAVY if nivel == 1 else AZUL
    h.paragraph_format.space_before = Pt(10 if nivel == 1 else 7)
    h.paragraph_format.space_after = Pt(3)
    h.paragraph_format.keep_with_next = True
    rpr = h.element.get_or_add_rPr()
    fuentes = rpr.find(qn("w:rFonts"))
    if fuentes is None:
        fuentes = OxmlElement("w:rFonts")
        rpr.append(fuentes)
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fuentes.set(qn(a), "Arial")
    for a in ("w:asciiTheme", "w:hAnsiTheme", "w:cstheme", "w:eastAsiaTheme"):
        if fuentes.get(qn(a)) is not None:
            del fuentes.attrib[qn(a)]

cont = {"t": 0, "f": 0}


def P(texto="", neg=None, alin=WD_ALIGN_PARAGRAPH.JUSTIFY, tam=None, cur=False, color=None, despues=None):
    p = doc.add_paragraph()
    if neg:
        r = p.add_run(neg)
        r.bold = True
        if tam: r.font.size = Pt(tam)
    r = p.add_run(texto)
    r.italic = cur
    if tam: r.font.size = Pt(tam)
    if color: r.font.color.rgb = color
    p.alignment = alin
    if despues is not None: p.paragraph_format.space_after = Pt(despues)
    return p


def H(t, n=1):
    doc.add_heading(t, level=n)


def lista(items, num=False):
    for it in items:
        p = doc.add_paragraph(style="List Number" if num else "List Bullet")
        if isinstance(it, tuple):
            p.add_run(it[0]).bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)
        p.paragraph_format.space_after = Pt(1)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def sombra(celda, color):
    tcPr = celda._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def tabla(enc, filas, titulo, anchos, tam=8.5):
    cont["t"] += 1
    c = doc.add_paragraph()
    c.add_run(f"Tabla {cont['t']}. ").bold = True
    c.add_run(titulo)
    c.paragraph_format.keep_with_next = True
    c.paragraph_format.space_after = Pt(2)
    t = doc.add_table(rows=1, cols=len(enc))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, e in enumerate(enc):
        cel = t.rows[0].cells[i]
        cel.text = ""
        r = cel.paragraphs[0].add_run(e)
        r.bold = True
        r.font.size = Pt(tam)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        sombra(cel, "0B2545")
    for k, fila in enumerate(filas):
        celdas = t.add_row().cells
        for i, v in enumerate(fila):
            celdas[i].text = ""
            r = celdas[i].paragraphs[0].add_run(str(v))
            r.font.size = Pt(tam)
            if k % 2:
                sombra(celdas[i], "EAF2F8")
    for fila in t.rows:
        for i, w in enumerate(anchos):
            fila.cells[i].width = Inches(w)
        for cel in fila.cells:
            for p in cel.paragraphs:
                p.paragraph_format.space_after = Pt(0)
                p.paragraph_format.line_spacing = 1.0
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def figura(archivo, pie, ancho):
    cont["f"] += 1
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(FIG / archivo), width=Inches(ancho))
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.space_after = Pt(1)
    c = doc.add_paragraph()
    c.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = c.add_run(f"Figura {cont['f']}. ")
    r.bold = True
    r.font.size = Pt(9)
    c.add_run(pie).font.size = Pt(9)


def figuras_lado(a, b, pie_a, pie_b, ancho=3.1):
    t = doc.add_table(rows=2, cols=2)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for j, (arch, pie) in enumerate(((a, pie_a), (b, pie_b))):
        cont["f"] += 1
        p = t.rows[0].cells[j].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.add_run().add_picture(str(FIG / arch), width=Inches(ancho))
        p2 = t.rows[1].cells[j].paragraphs[0]
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p2.add_run(f"Figura {cont['f']}. ")
        r.bold = True
        r.font.size = Pt(9)
        p2.add_run(pie).font.size = Pt(9)
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


def aviso(texto):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    cel = t.rows[0].cells[0]
    sombra(cel, "FDECE7")
    cel.text = ""
    r = cel.paragraphs[0].add_run("Aviso sobre los datos. ")
    r.bold = True
    r.font.color.rgb = CORAL
    r.font.size = Pt(9.5)
    cel.paragraphs[0].add_run(texto).font.size = Pt(9.5)
    cel.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    doc.add_paragraph().paragraph_format.space_after = Pt(1)


# ====================================================== TÍTULO Y DATOS DE IDENTIFICACIÓN
p = P("Parche inteligente EMG para el monitoreo de la fatiga neuromuscular en el bíceps braquial: "
      "desarrollo y validación técnica de un sistema de bajo costo", alin=WD_ALIGN_PARAGRAPH.CENTER, tam=16)
p.runs[-1].bold = True
p.runs[-1].font.color.rgb = NAVY
tabla(["Dato", "Identificación"],
      [["Integrantes", "Laura Jazmín Urzúa Villafaña (214422196) · Christofer Martín Rojas Ruiz (219802817) · "
                       "Juan Gibrán Neri González (223994879) · Júpiter Vega Echevarría (223994933) · "
                       "Moisés Alberto Gracia Miranda (217586777) · Genaro Israel Díaz Alcantar (220609222)"],
       ["Carrera y semestre", "Ingeniería Biomédica, 7.º semestre"],
       ["Institución", "Universidad de Guadalajara, Centro Universitario de Tlajomulco (CUTlajo)"],
       ["Unidad de aprendizaje", "Electrofisiología Molecular II"],
       ["Profesor", "José Guadalupe López Zazueta"],
       ["Fecha", "Diciembre de 2026"]],
      "Datos de identificación del proyecto.", [1.6, 5.1], tam=9)
aviso("El sistema funciona de extremo a extremo y se realizó una prueba funcional preliminar de adquisición en un "
      "integrante del equipo; el estudio con voluntarios está condicionado a la verificación de seguridad eléctrica, la autorización del responsable "
      "académico y el consentimiento informado. Los resultados de «registros» S01–S09 provienen del modo simulador "
      "del propio sistema y sirven solo para validar la cadena de adquisición y el algoritmo; no son datos "
      "fisiológicos. Las pruebas de banco A–E sí son mediciones reales del prototipo.")

# ====================================================== 1. RESUMEN
H("1. Resumen")
resumen = (
    "La fatiga neuromuscular reduce la capacidad de sostener la fuerza y se asocia con lesiones laborales, "
    "deportivas y en rehabilitación, pero su monitoreo objetivo depende de equipos de electromiografía costosos. "
    "Se desarrolló un sistema de bajo costo para registrar la envolvente de la electromiografía de superficie "
    "(sEMG) del bíceps braquial durante una contracción isométrica sostenida. Integra un módulo EMG analógico "
    "alimentado por baterías, una red resistiva de polarización, un ESP32-WROOM-32 que muestrea a 1 kHz y envía "
    "100 valores/s con contador de secuencia, una pantalla OLED de estado y una aplicación en Python que registra "
    "cada ensayo con control de calidad automático. El algoritmo calcula la envolvente en ventanas de 1 s, la "
    "normaliza respecto de un segmento basal y estima su pendiente; el grupo se evalúa con la prueba de Wilcoxon. "
    "El firmware compiló sin advertencias, las pruebas de banco mostraron que operar sin cargador reduce la "
    "desviación del ADC de hasta 177 a 6 cuentas, y la aplicación superó siete pruebas funcionales sin pérdida de "
    "datos; una prueba funcional preliminar en un integrante del equipo confirmó la adquisición sobre el bíceps. Con siete registros simulados de comportamiento conocido, el algoritmo detectó la tendencia en todos "
    "los casos (pendiente media 0.56 %/s; IC 95 % 0.30–0.83; Wilcoxon exacto p = 0.016) con un error absoluto "
    f"mediano de {R['mediana_abs']:.2f} %/s. El sistema queda listo para el estudio piloto con voluntarios.")
assert len(resumen.split()) <= 250, len(resumen.split())
P(resumen)
P("electromiografía de superficie; fatiga neuromuscular; envolvente; bíceps braquial; ESP32.",
  neg="Palabras clave: ")

# ====================================================== 2. PLANTEAMIENTO
H("2. Planteamiento del problema")
P("Alrededor de 1,710 millones de personas viven con afecciones musculoesqueléticas, primera causa de "
  "discapacidad en el mundo (OMS, 2022). En el trabajo, los movimientos repetitivos y las posturas sostenidas "
  "favorecen molestias y lesiones, por lo que en México la NOM-036-1-STPS-2018 regula los factores de riesgo "
  "ergonómico en el manejo manual de cargas; en el deporte, la fatiga altera la técnica y eleva el riesgo de "
  "lesión; y en rehabilitación, seguir la actividad muscular ayuda a dosificar el ejercicio terapéutico.")
P("La fatiga suele evaluarse de forma subjetiva (escalas de esfuerzo percibido) o con electromiógrafos de "
  "laboratorio costosos y poco portátiles. Los módulos EMG de bajo costo son accesibles, pero entregan una señal "
  "procesada cuya fidelidad no está caracterizada, y sus registros suelen ser cortos, sin control de calidad ni "
  "trazabilidad de las muestras. El problema que se aborda es la falta de un sistema accesible, caracterizado y "
  "reproducible para seguir la evolución de la actividad eléctrica del bíceps durante un esfuerzo sostenido.")

# ====================================================== 3. JUSTIFICACIÓN
H("3. Justificación")
P("Desarrollar tecnología biomédica accesible y local permite llevar el monitoreo muscular a laboratorios "
  "docentes, clínicas de rehabilitación y centros deportivos que no pueden adquirir equipos comerciales. El "
  "sistema usa componentes disponibles en el mercado nacional, software libre y un protocolo documentado, lo que "
  "facilita replicarlo y mejorarlo. Además, relaciona los mecanismos iónicos de la contracción con cambios "
  "cuantificables de la señal, aporta evidencia propia sobre el efecto de la alimentación en la interferencia y "
  "sienta las bases de un parche portátil de alerta preventiva. Es factible dentro del semestre porque el "
  "prototipo de banco ya existía y la fatiga del bíceps puede inducirse de forma segura y controlada.")

# ====================================================== 4. HIPÓTESIS
H("4. Hipótesis")
P("El sistema propuesto registra la envolvente sEMG del bíceps braquial a 100 valores por segundo con menos de "
  "1 % de muestras perdidas y una latencia de visualización inferior a 200 ms, y su algoritmo detecta un cambio "
  "temporal significativo de la envolvente normalizada (pendiente distinta de cero; Wilcoxon bilateral, "
  "p < 0.05) durante una contracción isométrica sostenida en al menos seis registros.", cur=True)
P("Estadísticamente: H₀: β = 0 frente a Hₐ: β ≠ 0, con β la pendiente de la envolvente contra el tiempo; y "
  "mediana(envolvente final − inicial) = 0 frente a ≠ 0. No se asume una dirección, porque la amplitud puede "
  "subir por reclutamiento o bajar por fallo de la excitación.")

# ====================================================== 5. OBJETIVOS
H("5. Objetivos")
P("Desarrollar y validar técnicamente un sistema portátil de bajo costo, basado en un módulo EMG analógico y un "
  "ESP32, que registre y analice la envolvente sEMG del bíceps braquial durante una contracción isométrica "
  "sostenida, como base de un parche de monitoreo de la fatiga neuromuscular.", neg="Objetivo general. ")
P("", neg="Objetivos específicos.")
lista([("Hardware: ", "integrar y documentar el módulo EMG, la red de polarización, el ESP32 y la pantalla OLED "
         "con un esquema eléctrico completo y un análisis de aislamiento y seguridad, operando solo con baterías."),
       ("Firmware y software: ", "implementar un firmware que muestree a 1 kHz y entregue 100 valores/s trazables, "
         "y una aplicación de registro con control de calidad automático."),
       ("Algoritmo: ", "implementar el cálculo de la envolvente normalizada, su pendiente y la estadística de grupo, "
         "y verificar su precisión con señales de comportamiento conocido."),
       ("Validación en sujeto: ", "aplicar el protocolo isométrico en 10 a 12 voluntarios con consentimiento "
         "informado, una vez verificada la seguridad eléctrica.")], num=True)

# ====================================================== 6. MARCO TEÓRICO
H("6. Marco teórico y fundamentos electrofisiológicos")
H("6.1. Generación del potencial de acción muscular", 2)
P("La motoneurona alfa libera acetilcolina en la unión neuromuscular; los receptores nicotínicos generan el "
  "potencial de placa, que abre canales de Na⁺ dependientes de voltaje y dispara un potencial de acción que se "
  "propaga por el sarcolema y los túbulos T. Este activa los receptores de dihidropiridina y de rianodina, se "
  "libera Ca²⁺ del retículo sarcoplásmico y se produce la contracción; la salida de K⁺ repolariza y la bomba "
  "Na⁺/K⁺-ATPasa restablece los gradientes. La sEMG registra la suma de los potenciales de acción de las "
  "unidades motoras (PAUM) bajo los electrodos, con amplitudes de microvoltios a milivoltios y contenido útil "
  "entre 20 y 450 Hz.")
P("Durante una contracción sostenida se acumulan K⁺ extracelular, H⁺ y fosfato inorgánico; la despolarización "
  "inactiva canales de Na⁺, reduce la velocidad de conducción y comprime el espectro hacia frecuencias bajas "
  "(Cifrek et al., 2009; McManus et al., 2020). Para sostener la fuerza se reclutan unidades adicionales según el "
  "principio de tamaño (Henneman et al., 1965), lo que tiende a elevar la amplitud. Por eso la envolvente puede "
  "cambiar en ambas direcciones y no es, por sí sola, prueba de fatiga.")
H("6.2. Instrumentación analógica y filtrado de bioseñales", 2)
lista([("Electrodos y configuración bipolar: ", "dos electrodos Ag/AgCl sobre el vientre muscular, separados "
         "20 mm y alineados con las fibras, más una referencia sobre tejido inactivo (Hermens et al., 2000)."),
       ("Amplificador de instrumentación: ", "amplifica la diferencia entre electrodos y rechaza la señal común "
         "(CMRR alto); en el INA128, G = 1 + 50 kΩ/R_G."),
       ("Filtrado: ", "un pasa-altas de 10–20 Hz retira el offset y el artefacto de movimiento; un pasa-bajas de "
         "450–500 Hz evita el aliasing; un notch de 60 Hz atenúa la red eléctrica."),
       ("Rectificación y envolvente: ", "la media rectificada (MAV) o el RMS en ventanas siguen la amplitud; "
         "muchos módulos comerciales entregan la envolvente ya calculada."),
       ("Muestreo y conversión: ", "por Nyquist, fs > 2·f_máx; 1 kHz basta para la envolvente y se requieren "
         "≥ 2 kHz para la señal cruda. El ADC del ESP32 es de 12 bits y no lineal, por lo que se usan "
         "valores relativos (% del basal)."),
       ("Promedio por bloques: ", "promediar N lecturas es un filtro de media móvil con ganancia "
         "|sin(πfN/fs)/(N·sin(πf/fs))|, que se anula en múltiplos de fs/N.")])

# ====================================================== 7. METODOLOGÍA
H("7. Metodología (diseño e implementación)")
P("La Figura 1 resume la arquitectura: el cuerpo humano genera la señal, el sensor la capta, la red resistiva la "
  "acondiciona, el ESP32 la digitaliza y procesa, y la OLED y la aplicación actúan como salida y alerta.")
figura("bloques.png", "Diagrama de bloques del sistema: cuerpo humano → sensor → acondicionamiento → "
       "microcontrolador → actuador/alerta.", 6.7)
H("7.1. Hardware", 2)
figura("esquema.png", "Esquema eléctrico completo del prototipo: baterías con punto medio, módulo EMG, red de "
       "polarización, ESP32, OLED, botón de recalibración y enlace USB.", 6.7)
tabla(["Componente", "Especificación", "Función"],
      [["Módulo EMG analógico genérico", "Entradas E1, E2, REF; salida SIG; ±Vs", "Amplificación y envolvente"],
       ["Electrodos Ag/AgCl (3)", "Desechables con gel; 20 mm entre centros", "Interfaz electrodo-piel"],
       ["Pilas de 9 V (2)", "Serie con punto medio a GND", "Rieles ±9 V aislados de la red"],
       ["R1", "100 kΩ, 1/4 W", "Acoplamiento y limitación de corriente al ADC"],
       ["R2, R3", "10 kΩ, 1/4 W", "Divisor de polarización ≈ 1.57 V"],
       ["ESP32-WROOM-32 DevKit", "38 pines; ADC1 GPIO34, 12 bits, 11 dB", "Muestreo, procesamiento, comunicación"],
       ["OLED 1.3\" SH1106", "128×64, I²C 0x3C (GPIO21/22)", "Visualización y estado REPOSO/ACTIVO"],
       ["Botón BOOT (GPIO0)", "Integrado en la tarjeta", "Recalibración en reposo"],
       ["Laptop en batería", "USB 115200 baud", "Aplicación de registro y análisis"]],
      "Lista de componentes.", [1.9, 2.5, 2.3])
P("El equivalente de Thevenin del nodo es Vn = 0.0476·V_SIG + 1.571 V: la señal se atenúa ~21 veces y queda "
  "centrada a media escala del ADC (≈ 1,800–1,950 cuentas en reposo), adecuado para una envolvente de volts pero "
  "insuficiente para sEMG cruda de milivolts, que se reserva para una segunda fase con INA128.")
P("Análisis de aislamiento y seguridad eléctrica. ", neg=None).runs[0].bold = True
lista(["La etapa analógica funciona solo con pilas de 9 V; la laptop opera en batería, sin cargador, y no se "
       "conectan osciloscopios ni equipos referidos a la red durante una medición (las pruebas C y D mostraron que "
       "el cargador eleva la interferencia de forma marcada).",
       "R1 limita la corriente hacia el ADC (< 0.1 mA con ±9 V), pero no es una protección del paciente.",
       "El enlace USB une galvánicamente la laptop con el circuito; por eso se exige operar en batería y se propone "
       "un aislador USB o un enlace inalámbrico para la versión final.",
       "Antes de conectar electrodos a una persona se medirán las corrientes de fuga y se verificará el aislamiento "
       "con la IEC 60601-1 como referencia (para partes aplicadas tipo BF: 100 µA en condición normal y 500 µA en "
       "primer defecto). El prototipo no está certificado y no tiene fines diagnósticos."])

H("7.2. Firmware y software", 2)
P("El firmware v4 (emg_registro_v4.ino) ejecuta una tarea FreeRTOS en el núcleo 0 que lee el ADC cada 1 ms, "
  "promedia bloques de 10 lecturas y los pasa a una cola con un número de secuencia que avanza aunque el bloque "
  "se pierda. El lazo principal calcula emg = |adc − basal|, envía una línea D,seq,t_ms,adc,emg por USB, dibuja "
  "la OLED a ~20 cuadros/s con el estado REPOSO/ACTIVO (umbral = 3 DE del reposo) y atiende el botón BOOT y los "
  "comandos «c» (recalibrar) e «i» (información). La aplicación (app_registro_emg.py) lee el puerto en un hilo "
  "independiente, detecta huecos en la secuencia, ubica los eventos de inicio y fin en la muestra más cercana con "
  "el reloj de la placa, aplica el control de calidad y guarda un CSV por ensayo más una bitácora. El análisis "
  "(analizar_envolvente.py) calcula la envolvente media en ventanas de 1 s con paso de 0.5 s, excluye 2 s de "
  "transitorio, normaliza al basal (2–7 s), estima la pendiente por regresión lineal y aplica Shapiro-Wilk, "
  "Wilcoxon de rangos con signo, t pareada si procede, IC 95 % y tamaños de efecto. El código fuente comentado se "
  "entrega como anexo digital (los tres archivos citados y su README). La Figura 3 muestra la lógica de control.")
figura("flujo.png", "Diagrama de flujo del algoritmo principal: firmware del ESP32 (izquierda) y aplicación y "
       "análisis en la computadora (derecha).", 5.4)

H("7.3. Protocolo de prueba", 2)
lista(["Participantes: 10 a 12 voluntarios de 18 a 40 años, sin lesión ni dolor del miembro superior, sin "
       "marcapasos ni alergia a adhesivos; sin ejercicio intenso 24 h ni cafeína 3 h antes.",
       "Consentimiento informado verbal y por escrito (Declaración de Helsinki; Reglamento de la Ley General de "
       "Salud en Materia de Investigación), con retiro libre y datos identificados solo por código anónimo.",
       "Ubicación de electrodos según SENIAM: a un tercio de la línea acromion–fosa cubital desde la fosa, 20 mm "
       "entre centros, alineados con las fibras; referencia sobre una prominencia ósea del codo; piel limpia y seca.",
       "Tareas: (1) verificación de 10 s en reposo; (2) sentado, codo a 90° ± 10°, antebrazo supinado, sostener una "
       "mancuerna de carga individualizada hasta el fallo técnico o 60 s, con 5 s de reposo previo; (3) Borg CR10 "
       "al inicio y al final; (4) registro del motivo de terminación. La aplicación exige completar una lista de "
       "verificación de cinco puntos antes de grabar y aplica un paro automático a los 75 s."])

# ====================================================== 8. RESULTADOS Y DISCUSIÓN
H("8. Resultados y discusión")
H("8.1. Señal registrada y caracterización de banco", 2)
figuras_lado("banco.png", "app_grabando.png",
             "Desviación estándar del ADC en reposo según la alimentación (pruebas de banco reales A–E).",
             "Aplicación durante el paso de reposo a contracción (modo simulador, señal sintética).", 3.2)
P("Las pruebas de banco (10,000 muestras a ~1 kHz, sin electrodos en personas) mostraron que la alimentación "
  "domina el ruido: con cargador conectado la desviación del ADC subió a 77.5 y 177.3 cuentas, mientras que con "
  "powerbank sin cargador fue de 6.0 cuentas, comparable a la condición sin cables (6.8). La Figura 5 muestra el "
  "monitor de la aplicación con la línea de umbral y el evento de inicio.")
figuras_lado("foto_prototipo.jpg", "foto_brazo_c.jpg",
             "Prototipo ensamblado: ESP32 en protoboard, módulo EMG, OLED SH1106 y pilas de 9 V.",
             "Prueba funcional preliminar en un integrante del equipo: electrodos sobre el bíceps y señal en la OLED.", 2.2)
P("La prueba funcional preliminar (Figura 7) se realizó en un integrante del equipo con los electrodos colocados "
  "sobre el bíceps según SENIAM, el sistema alimentado con baterías y la computadora sin cargador. La pantalla OLED "
  "mostró la señal y el cambio de REPOSO a ACTIVO al contraer el músculo, lo que confirma la cadena de adquisición "
  "sobre tejido real. Esta prueba no forma parte de los registros del estudio: los datos de voluntarios se "
  "obtendrán en el estudio piloto, tras la verificación de seguridad eléctrica y el consentimiento informado.")
H("8.2. Tiempos de respuesta del sistema", 2)
figura("tiempos.png", "Tiempos de cada etapa: valores de diseño del firmware y la aplicación; *el error de "
       "ubicación de eventos se midió en las pruebas con el simulador.", 5.2)
P(f"El firmware muestrea cada 1 ms y entrega un bloque cada 10 ms; enviar una línea a 115200 baud toma "
  f"{R['linea_ms']:.1f} ms (≈ 26 % de la capacidad del puerto a 100 líneas/s). La pantalla OLED refleja un cambio "
  "en ≈ 110 ms (bloque + punto de 50 ms + refresco de 50 ms), y la gráfica de la aplicación en ≈ 180 ms en el "
  "peor caso (bloque, transmisión, latencia USB de hasta ~16 ms, lectura de cola de 50 ms y refresco de 100 ms), "
  "dentro del límite de 200 ms de la hipótesis. Los eventos marcados con teclado quedaron a ≤ 30 ms del instante "
  "real. Estos valores son de diseño y de banco; se medirán de nuevo con la placa conectada a una persona.")
H("8.3. Precisión del algoritmo de detección de fatiga", 2)
aviso("Esta sección usa registros del modo simulador, generados con una tasa de aumento de amplitud conocida "
      "(«pendiente programada») para medir la precisión del algoritmo. No son datos de personas.")
filas = [[r.sujeto, f"{r.tiempo_fallo_s:.0f}", f"{r.pendiente_pct_s:+.2f}", f"{r.r2:.2f}",
          f"{r.env_final_pct:.1f}"] for _, r in suj.iterrows()]
tabla(["Registro", "Duración (s)", "Pendiente (%/s)", "R²", "Final (% basal)"], filas,
      "Resultados por registro simulado (primer ensayo válido de cada uno).", [1.2, 1.1, 1.3, 0.8, 1.3])
figuras_lado("precision.png", "S09_E01_envolvente.png",
             "Pendiente programada frente a la medida por el algoritmo (la línea punteada es la identidad).",
             "Envolvente normalizada de un registro simulado con segmentos basal y final y recta de regresión.", 3.1)
P(f"El algoritmo detectó la tendencia en 7 de 7 registros, con un error absoluto mediano de "
  f"{R['mediana_abs']:.2f} %/s, error absoluto medio de {R['mae']:.2f} %/s y sesgo de {R['sesgo']:+.2f} %/s. "
  "En el grupo, la envolvente final fue 118.9 ± 6.8 % del basal; Wilcoxon exacto fue significativo para final "
  "contra inicial y para pendientes contra cero (W⁺ = 28, W⁻ = 0, p = 0.016; r = Z/√n = 0.89), la t pareada dio "
  "t(6) = 7.34, p < 0.001 (d = 2.77) y la pendiente media fue 0.56 %/s (IC 95 % 0.30–0.83). Además, el algoritmo "
  "excluyó correctamente una contracción de 11 s (< 12 s, no segmentable) y un registro con 1.8 % de pérdidas, y "
  "advirtió un registro con solo 1.6 s de reposo previo. Las pendientes con media rectificada y con RMS "
  f"concordaron (r = {R['r_mav_rms']:.2f}) y variaron menos de 0.01 %/s entre ventanas de 0.5, 1 y 2 s.")
H("8.4. Fallas y desviaciones respecto a lo esperado", 2)
lista([("Registro S05: ", "la pendiente medida (0.80 %/s) triplicó la programada (0.26 %/s); un cálculo "
         "independiente dio lo mismo, por lo que la causa es el ruido de esa señal sintética, no el algoritmo."),
       ("Interferencia de 60 Hz: ", f"el bloque de 10 ms de la v4 deja pasar el {R['H60_N10']*100:.0f} % de 60 Hz "
         "(la v3, con 50 ms, la anulaba); el residuo aparece como alias de 40 Hz y obliga a registrar solo con "
         "baterías."),
       ("Salida del módulo: ", "aún no se sabe si SIG es cruda, rectificada o suavizada, lo que impide el análisis "
         "espectral (frecuencia mediana) en esta fase."),
       ("Validación en sujeto: ", "solo se hizo una prueba funcional preliminar en un integrante del equipo; el estudio "
         "piloto con 10 a 12 voluntarios queda pendiente."),
       ("Inferencia individual: ", "el valor p de la regresión de cada registro es optimista por el traslape de "
         "las ventanas; la inferencia válida es la de grupo.")])

# ====================================================== 9. CONCLUSIONES
H("9. Conclusiones y trabajo futuro")
tabla(["Objetivo", "Evaluación", "Evidencia"],
      [["Hardware", "Cumplido", "Esquema completo, lista de componentes, operación con baterías, banco A–E"],
       ["Firmware y software", "Cumplido", "Compilación sin advertencias; 7 pruebas funcionales; pérdidas 0.16–0.29 %"],
       ["Algoritmo", "Cumplido (simulado)", "7/7 tendencias detectadas; error mediano 0.08 %/s; p = 0.016"],
       ["Validación en sujeto", "Parcial", "Prueba funcional preliminar realizada; estudio piloto pendiente de seguridad eléctrica y consentimientos"],
       ["Hipótesis", "Apoyada en lo técnico", "< 1 % de pérdidas, < 200 ms, detección significativa con n = 7"]],
      "Cumplimiento de los objetivos.", [1.6, 1.5, 3.6])
P("Se construyó un sistema de bajo costo que adquiere, registra con trazabilidad y analiza la envolvente sEMG "
  "del bíceps durante contracciones sostenidas, y se verificó que su algoritmo mide con precisión una tendencia "
  "conocida; la prueba funcional preliminar confirmó la adquisición sobre el bíceps. La hipótesis se apoya en sus "
  "aspectos técnicos; su parte fisiológica se comprobará en el estudio piloto con voluntarios.")
P("Mejoras propuestas para una versión comercial o clínica:", neg=None).runs[0].bold = True
lista(["aislamiento galvánico (aislador USB o enlace inalámbrico) y ensayos de corriente de fuga según IEC 60601-1;",
       "cadena analógica propia con INA128 y filtrado 20–450 Hz para obtener la señal cruda y la frecuencia mediana;",
       "filtro digital de 60 Hz o bloque de 50 ms con ventana deslizante;",
       "alerta háptica o con LED basada en umbrales individuales y una placa de circuito impreso compacta tipo parche;",
       "estudio piloto con 10–12 voluntarios y, después, validación frente a un electromiógrafo de referencia."])

# ====================================================== 10. REFERENCIAS
H("10. Referencias bibliográficas")
refs = [
    "Cifrek, M., Medved, V., Tonković, S., & Ostojić, S. (2009). Surface EMG based muscle fatigue evaluation in "
    "biomechanics. Clinical Biomechanics, 24(4), 327–340. https://doi.org/10.1016/j.clinbiomech.2009.01.010",
    "De Luca, C. J. (1997). The use of surface electromyography in biomechanics. Journal of Applied "
    "Biomechanics, 13(2), 135–163.",
    "Fritz, C. O., Morris, P. E., & Richler, J. J. (2012). Effect size estimates: Current use, calculations, and "
    "interpretation. Journal of Experimental Psychology: General, 141(1), 2–18.",
    "Henneman, E., Somjen, G., & Carpenter, D. O. (1965). Functional significance of cell size in spinal "
    "motoneurons. Journal of Neurophysiology, 28(3), 560–580. https://doi.org/10.1152/jn.1965.28.3.560",
    "Hermens, H. J., Freriks, B., Disselhorst-Klug, C., & Rau, G. (2000). Development of recommendations for SEMG "
    "sensors and sensor placement procedures. Journal of Electromyography and Kinesiology, 10(5), 361–374. "
    "https://doi.org/10.1016/S1050-6411(00)00027-4",
    "International Electrotechnical Commission. (2020). IEC 60601-1:2005+AMD1:2012+AMD2:2020. Medical electrical "
    "equipment – Part 1: General requirements for basic safety and essential performance.",
    "McManus, L., De Vito, G., & Lowery, M. M. (2020). Analysis and biophysics of surface EMG for "
    "physiotherapists and kinesiologists. Frontiers in Neurology, 11, 576729. "
    "https://doi.org/10.3389/fneur.2020.576729",
    "Merletti, R., & Parker, P. A. (Eds.). (2004). Electromyography: Physiology, engineering, and non-invasive "
    "applications. Wiley-IEEE Press.",
    "Organización Mundial de la Salud. (2022). Musculoskeletal health [Nota descriptiva].",
    "Secretaría de Salud. (1987). Reglamento de la Ley General de Salud en Materia de Investigación para la "
    "Salud. Diario Oficial de la Federación.",
    "Secretaría del Trabajo y Previsión Social. (2018). NOM-036-1-STPS-2018, Factores de riesgo ergonómico en el "
    "trabajo – Parte 1: Manejo manual de cargas. Diario Oficial de la Federación.",
    "Shapiro, S. S., & Wilk, M. B. (1965). An analysis of variance test for normality (complete samples). "
    "Biometrika, 52(3–4), 591–611.",
    "Sun, J., Liu, G., Sun, Y., Lin, K., Zhou, Z., & Cai, J. (2022). Application of surface electromyography in "
    "exercise fatigue: A review. Frontiers in Systems Neuroscience, 16, 893275. "
    "https://doi.org/10.3389/fnsys.2022.893275",
    "Virtanen, P., et al. (2020). SciPy 1.0: Fundamental algorithms for scientific computing in Python. Nature "
    "Methods, 17, 261–272.",
    "Wilcoxon, F. (1945). Individual comparisons by ranking methods. Biometrics Bulletin, 1(6), 80–83.",
    "World Medical Association. (2013). Declaration of Helsinki: Ethical principles for medical research "
    "involving human subjects. JAMA, 310(20), 2191–2194.",
]
for ref in refs:
    p = doc.add_paragraph(ref)
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.35)
    p.paragraph_format.space_after = Pt(2)
    for r in p.runs:
        r.font.size = Pt(9.5)

for s in doc.sections:
    p = s.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for tipo, texto in (("begin", None), (None, "PAGE"), ("end", None)):
        if tipo:
            e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), tipo); r._r.append(e)
        else:
            e = OxmlElement("w:instrText"); e.set(qn("xml:space"), "preserve"); e.text = texto; r._r.append(e)
    r.font.size = Pt(9)

doc.save(SALIDA)
print("guardado", SALIDA, "| palabras del resumen:", len(resumen.split()))
