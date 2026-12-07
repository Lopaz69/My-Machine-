"""¿Por qué no se tradujo una frase? Revisa un pedazo de la grabación.
Uso: python 11_revisar_minuto.py grabaciones/grabacion.wav 12:30 12:50

Muestra dos cosas del mismo pedazo:
  1. Qué dicen los personajes según el reconocedor, SIN detector de voz (lo que "debería" salir)
  2. Qué frases encuentra el detector de voz (VAD) con la seguridad actual y con una más baja
Si una frase sale en 1 pero no en 2, el culpable es el VAD (no oyó la voz por la música/ruido).
Si sale en los dos, el culpable es algún filtro de 8_personajes.py."""
import sys

import numpy as np
import sherpa_onnx

from traducir import cargar_reconocedor, entender, leer_wav

FRECUENCIA = 16000
SEGURIDADES = [0.6, 0.4]   # la de 8_personajes.py y una más "sensible"
PEDAZO = 4                 # segundos por pedazo al reconocer sin VAD


def a_segundos(texto):
    minuto, segundo = texto.split(":")
    return int(minuto) * 60 + float(segundo)


def hora(segundos):
    minuto, segundo = divmod(segundos, 60)
    return f"{int(minuto)}:{segundo:04.1f}"


def frases_del_vad(audio, seguridad):
    config = sherpa_onnx.VadModelConfig()
    config.silero_vad.model = "silero_vad.onnx"
    config.silero_vad.min_silence_duration = 0.25
    config.silero_vad.min_speech_duration = 0.3
    config.silero_vad.threshold = seguridad
    config.silero_vad.max_speech_duration = 6
    config.sample_rate = FRECUENCIA
    vad = sherpa_onnx.VoiceActivityDetector(config, buffer_size_in_seconds=60)
    frases = []
    for i in range(0, len(audio), 512):
        vad.accept_waveform(audio[i:i + 512])
        while not vad.empty():
            frases.append((vad.front.start, np.array(vad.front.samples, dtype=np.float32)))
            vad.pop()
    vad.flush()
    while not vad.empty():
        frases.append((vad.front.start, np.array(vad.front.samples, dtype=np.float32)))
        vad.pop()
    return frases


def main():
    if len(sys.argv) != 4:
        print(__doc__)
        return
    ruta, desde, hasta = sys.argv[1], a_segundos(sys.argv[2]), a_segundos(sys.argv[3])
    frecuencia, audio = leer_wav(ruta)
    if frecuencia != FRECUENCIA:
        raise ValueError("La grabación debe ser de 16000 Hz (hazla con grabar.py)")
    audio = audio[int(desde * FRECUENCIA):int(hasta * FRECUENCIA)]
    reconocedor = cargar_reconocedor()

    print(f"\n1️⃣  Sin detector de voz, de {sys.argv[2]} a {sys.argv[3]}, en pedazos de {PEDAZO} s:")
    for i in range(0, len(audio), PEDAZO * FRECUENCIA):
        texto = entender(reconocedor, FRECUENCIA, audio[i:i + PEDAZO * FRECUENCIA]).strip()
        print(f"   🕐 {hora(desde + i / FRECUENCIA)}  {texto or '(nada)'}")

    for seguridad in SEGURIDADES:
        print(f"\n2️⃣  Detector de voz con seguridad {seguridad}:")
        frases = frases_del_vad(audio, seguridad)
        if not frases:
            print("   (no encontró ninguna voz)")
        for inicio, muestras in frases:
            texto = entender(reconocedor, FRECUENCIA, muestras).strip()
            print(f"   🕐 {hora(desde + inicio / FRECUENCIA)}  ({len(muestras) / FRECUENCIA:.1f} s)  "
                  f"{texto or '(nada)'}")
    print()


if __name__ == "__main__":
    main()
