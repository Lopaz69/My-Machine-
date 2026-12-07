"""Lo único que cambia entre la Mac y Windows (pruebas) y la Raspberry Pi (equipo final).

Los dispositivos se buscan por PARTE de su nombre, sin importar mayúsculas, en el
orden de la lista. Para ver los nombres que hay:  python -m sounddevice
"""
import os
import sys

EN_MAC = sys.platform == "darwin"
EN_WINDOWS = sys.platform == "win32"
CARPETA = os.path.dirname(os.path.abspath(__file__))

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
    # La voz en español: por el adaptador USB (a una bocina); si no hay, por el conector de
    # 3.5 mm de la Pi 4 ("bcm2835 Headphones"; la Pi 5 no lo tiene) o por HDMI a la tele
    SALIDAS = ["USB", "Headphones", "hdmi"]
    EVITAR_SALIDAS = []
    # Traductor: en la Pi Gemma 4B tardaría ~5-10 s por frase, así que NLLB directo.
    # NLLB 1.3B traduce casi como Gemma 4B (14_comparar_traductor.py); si en la Pi
    # resulta lento (15_medir_piezas.py), cambiar a "nllb-600m".
    MOTOR = "nllb"
    CARPETA_NLLB = "nllb-1.3b"
    if not os.path.isdir(os.path.join(CARPETA, CARPETA_NLLB)):
        CARPETA_NLLB = "nllb-600m"   # si no se copió la carpeta grande, que al menos funcione
    # Botón de pausa y LED (boton.py). Pines propuestos a mecatrónica: cambiar si usan otros
    PIN_BOTON = 17    # pin físico 11; el otro lado del botón a GND (pin 9)
    PIN_LED = 27      # pin físico 13, con resistencia de 330 Ω a GND (pin 14)

# ---------- Velocidad (para la Raspberry Pi 4; medir con 15_medir_piezas.py) ----------
# NLLB_BEAM: cuántas traducciones compara NLLB antes de elegir. 2 = como hasta ahora;
# 1 = más rápido (en la Mac: 16 % con 600M, 30 % con 1.3B) y la calidad cambia poco: en 81
# frases cambiaron 56 traducciones, unas mejores y otras peores (2026-12-07)
NLLB_BEAM = 2
# PERSONAJES: True = una voz distinta por personaje (huella de voz CAM++). False = una sola
# voz para todos, por si en la Pi la huella de voz atrasa demasiado
PERSONAJES = True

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
