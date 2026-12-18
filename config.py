"""Lo único que cambia entre la Mac y Windows (pruebas) y la Raspberry Pi (equipo final).

Los dispositivos se buscan por PARTE de su nombre, sin importar mayúsculas, en el
orden de la lista. Para ver los nombres que hay:  python -m sounddevice
"""
import os
import sys

EN_MAC = sys.platform == "darwin"
EN_WINDOWS = sys.platform == "win32"
CARPETA = os.path.dirname(os.path.abspath(__file__))

# Ajustes de las librerías. Tienen que ir ANTES de importar ctranslate2 y transformers: por eso
# todos los archivos importan config primero.
# En la Pi, los hilos de CTranslate2 (OpenMP) se quedan "dando vueltas" esperando trabajo y le
# quitan núcleos a los demás modelos: con PASSIVE, opus-mt bajó de 1.35 a 0.65 s por frase
# (medido el 2026-12-15).
if not EN_MAC and not EN_WINDOWS:
    os.environ.setdefault("OMP_WAIT_POLICY", "PASSIVE")
# Quita el aviso "PyTorch was not found" al empezar: no hace falta PyTorch y parecía un error
os.environ.setdefault("TRANSFORMERS_NO_ADVISORY_WARNINGS", "1")

if EN_MAC:
    # Crunchyroll sale por BlackHole y de ahí lo escuchamos
    ENTRADAS = ["BlackHole"]
    # Por dónde sale la voz en español
    SALIDAS = ["Audífonos externos", "Bocinas de MacBook Pro"]
    # La voz NUNCA debe salir por donde escuchamos: el programa se oiría a sí mismo
    EVITAR_SALIDAS = ["BlackHole", "Traductor"]
    # Traductor: Gemma 4B en Ollama (~1 s en la Mac); NLLB solo de respaldo
    MOTOR = "qwen"
    CARPETA_NLLB = "nllb-600m"
    PIN_BOTON = PIN_LED = None   # sin botón: Enter en la terminal (boton.py)
elif EN_WINDOWS:
    # El navegador manda el audio a VB-CABLE ("CABLE Input") y lo escuchamos en "CABLE Output"
    ENTRADAS = ["CABLE Output"]
    # La voz en español: por audífonos o bocinas (nombres en español o en inglés).
    # Si no hay ninguno de estos, la salida de Windows, siempre que no sea el cable.
    SALIDAS = ["Auriculares", "Headphones", "Altavoces", "Speakers"]
    EVITAR_SALIDAS = ["CABLE"]
    # Traductor: NLLB, que no necesita Ollama ni tarjeta de video. Con Ollama y gemma3:4b
    # instalados (y una computadora rápida) se puede cambiar a "qwen".
    MOTOR = "nllb"
    CARPETA_NLLB = "nllb-1.3b" if os.path.isdir(os.path.join(CARPETA, "nllb-1.3b")) else "nllb-600m"
    PIN_BOTON = PIN_LED = None
else:
    # Raspberry Pi: el audio de la tele entra por un adaptador de audio USB (entrada de línea/mic)
    ENTRADAS = ["USB"]
    # La voz en español: SIEMPRE por el conector de 3.5 mm (auxiliar) de la Pi 4 ("bcm2835
    # Headphones") a una bocina. Antes buscaba primero un adaptador USB, y al conectar el de la
    # entrada la voz se iba por él (lo pidió el equipo, 2026-12-16). HDMI solo si no hay
    # conector de 3.5 mm (la Pi 5 no lo tiene).
    SALIDAS = ["Headphones", "hdmi"]
    EVITAR_SALIDAS = []
    # Traductor: opus-mt. Medido en la Pi 4 de 4 GB (2026-12-15, 27 frases): opus-mt 0.7-0.9 s
    # por frase, NLLB 600M 5.4-7.5 s y NLLB 1.3B 10-13 s: solo opus-mt alcanza para doblar en
    # vivo. Calificado a mano en 81 frases traduce parecido a NLLB 600M; los nombres le llegan
    # como números para que no los cambie (ver MARCAS en glosario.py).
    # Si no se copió la carpeta opus-ja-es, NLLB 600M (funciona, pero con ~7 s de atraso).
    MOTOR = "opus" if os.path.isdir(os.path.join(CARPETA, "opus-ja-es")) else "nllb"
    CARPETA_NLLB = "nllb-600m"
    # Botón de pausa y LED (boton.py). Pines propuestos a mecatrónica: cambiar si usan otros
    PIN_BOTON = 17    # pin físico 11; el otro lado del botón a GND (pin 9)
    PIN_LED = 27      # pin físico 13, con resistencia de 330 Ω a GND (pin 14)

# ---------- Velocidad (para la Raspberry Pi 4; medir con 15_medir_piezas.py) ----------
# NLLB_BEAM: cuántas traducciones compara NLLB antes de elegir. 2 = como hasta ahora;
# 1 = más rápido (en la Mac: 16 % con 600M, 30 % con 1.3B) y la calidad cambia poco: en 81
# frases cambiaron 56 traducciones, unas mejores y otras peores (2026-12-07)
NLLB_BEAM = 2
# opus-mt (MOTOR = "opus", el de la Pi): el traductor chico, japonés → español.
# OPUS_BEAM: lo mismo que NLLB_BEAM; en la Pi 4, beam 2 = 0.94 s y beam 1 = 0.72 s por frase
CARPETA_OPUS = "opus-ja-es"
OPUS_BEAM = 2
# DOS_PASOS: con MOTOR = "opus", traducir japonés → inglés → español (fugumt-ja-en + opus-en-es)
# en vez de directo. Medido en la Mac (2026-12-17): conserva 62 de 64 nombres y términos (directo
# 52) y se come menos frases; con las 81 frases de frases_prueba se parece un poco más a la
# traducción correcta (39.1 contra 37.6). Pero tarda el doble, así que en vivo (8_personajes.py)
# va apagado. episodio.py lo prende solo, porque ahí el traductor va adelante de la imagen.
DOS_PASOS = False
# REVISAR_CADA: mientras alguien habla, cada cuántos segundos de audio se vuelve a reconocer la
# frase para cortarla si ya solo suena música (🎵 en 8_personajes.py). En la Pi cada vez tarda
# ~0.8 s y hacerlo cada 0.5 s atrasaba el doblaje hasta 16 s; solo ayudó en 4 de 153 frases
# (prueba de 13 min, 2026-12-15). En la Pi va apagado (None): esas frases se cortan a los 6 s.
REVISAR_CADA = 0.5 if EN_MAC or EN_WINDOWS else None
# HILOS: cuántos núcleos usa cada modelo. En 8_personajes.py el reconocedor (hilo principal) y
# la huella + traductor + voz (otro hilo) trabajan al mismo tiempo; en la Pi, con 4 núcleos cada
# uno se estorbaban. Medido en la Pi 4 con 24 frases (2026-12-15): con 2 y 2 = 2.31 s por
# frase, con 4 y 4 = 3.10 s, y todo en fila con 4 = 2.58 s. None = como siempre (4).
HILOS = None if EN_MAC or EN_WINDOWS else 2
# PERSONAJES: True = una voz distinta por personaje (huella de voz CAM++). False = una sola
# voz para todos, por si en la Pi la huella de voz atrasa demasiado
PERSONAJES = True
# VOCES: una por personaje, en el orden en que van apareciendo. es_AR-daniela-high es un
# modelo "high" de verdad (114 MB; las otras pesan 63 MB): en la Pi 4 tarda 3.3 s por cada
# segundo de voz y las otras 0.43 s (medido 2026-12-16, 9 frases, 2 hilos). En la prueba de
# 13 min le tocaron 22 frases y atrasaba a todas las que venían detrás. En la Pi va en su lugar
# la mujer ("F") de es_ES-sharvard-medium, que trae un hombre y una mujer y es tan rápida como
# las otras; si no se copió ese modelo, la Pi se queda con 3 voces.
VOCES = ["es_MX-claude-high", "es_MX-ald-medium", "es_AR-daniela-high", "es_ES-davefx-medium"]
if not EN_MAC and not EN_WINDOWS:
    if os.path.exists(os.path.join(CARPETA, "es_ES-sharvard-medium.onnx")):
        VOCES[VOCES.index("es_AR-daniela-high")] = "es_ES-sharvard-medium:F"
    else:
        VOCES.remove("es_AR-daniela-high")

# Voces para los otros idiomas (idiomas.py). La japonesa trae dos: ":female" y ":male", y
# necesita la librería pyopenjtalk-plus (requirements.txt). Su licencia (CC BY-NC-SA 4.0) es
# solo para uso no comercial.
VOZ_JAPONES = "ja_JP-hi_fi_captain-medium:female"
VOZ_INGLES = "en_US-lessac-medium"

# Cambia groserías e insultos por palabras suaves después de traducir (modo_ninos.py)
MODO_NINOS = True
# ¿Se permiten insultos leves (idiota, estúpido, imbécil, desgraciado)? La niña tiene más
# de 10 años: True. Para alguien más chico, False y también se cambian por "tonto".
INSULTOS_LEVES = True

# Qué glosario de serie usar además del general (archivos en glosarios/):
#   "auto"     → lo detecta solo por los nombres que oye (para la Pi: nadie edita esto)
#   "ninguna"  → solo el general
#   o una serie fija: "jjk", "spy_family", "demon_slayer", "my_hero_academia", "one_piece",
#   "naruto", "dragon_ball", "frieren", "blue_lock" (para pruebas con una grabación)
SERIE = "auto"
