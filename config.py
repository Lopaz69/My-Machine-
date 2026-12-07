"""Lo único que cambia entre la Mac (pruebas) y la Raspberry Pi (equipo final).

Los dispositivos se buscan por PARTE de su nombre, sin importar mayúsculas, en el
orden de la lista. Para ver los nombres que hay:  python -m sounddevice
"""
import os
import sys

EN_MAC = sys.platform == "darwin"

if EN_MAC:
    # Crunchyroll sale por BlackHole y de ahí lo escuchamos
    ENTRADAS = ["BlackHole"]
    # Por dónde sale la voz en español
    SALIDAS = ["Audífonos externos", "Bocinas de MacBook Pro"]
    # Traductor: Gemma 4B en Ollama (~1 s en la Mac); NLLB solo de respaldo
    MOTOR = "qwen"
    CARPETA_NLLB = "nllb-600m"
else:
    # Raspberry Pi: el audio de la tele entra por un adaptador de audio USB (entrada de línea/mic)
    ENTRADAS = ["USB"]
    # La voz en español: por el adaptador USB (a una bocina) o, si no hay, por HDMI a la tele
    SALIDAS = ["USB", "hdmi"]
    # Traductor: en la Pi Gemma 4B tardaría ~5-10 s por frase, así que NLLB directo.
    # NLLB 1.3B traduce casi como Gemma 4B (14_comparar_traductor.py); si en la Pi
    # resulta lento (15_medir_piezas.py), cambiar a "nllb-600m".
    MOTOR = "nllb"
    CARPETA_NLLB = "nllb-1.3b"
    if not os.path.isdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), CARPETA_NLLB)):
        CARPETA_NLLB = "nllb-600m"   # si no se copió la carpeta grande, que al menos funcione

# Cambia groserías e insultos por palabras suaves después de traducir (modo_ninos.py)
MODO_NINOS = True
# ¿Se permiten insultos leves (idiota, estúpido, imbécil, desgraciado)? La niña tiene más
# de 10 años: True. Para alguien más chico, False y también se cambian por "tonto".
INSULTOS_LEVES = True

# Qué glosario de serie usar además del general (archivos en glosarios/):
#   "jjk", "blue_lock", o "ninguna" para una serie que todavía no tiene archivo
SERIE = "spy_family"
